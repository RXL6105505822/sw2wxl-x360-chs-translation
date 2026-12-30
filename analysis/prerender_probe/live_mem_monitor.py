"""Continuously sample SW2.exe process memory for G1T/TL headers.

Usage: python live_mem_monitor.py <logfile> [seconds]
Writes one summary line per sample. Intended to catch transient texture packs while
the game shows the chapter-title narrative screen. Read-only.
"""
import ctypes
import ctypes.wintypes as wt
import struct
import subprocess
import sys
import time
from pathlib import Path

log_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("live_monitor.log")
duration = int(sys.argv[2]) if len(sys.argv) > 2 else 360
log_path.parent.mkdir(parents=True, exist_ok=True)

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)


class MBI(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wt.DWORD),
        ("PartitionId", wt.WORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wt.DWORD),
        ("Protect", wt.DWORD),
        ("Type", wt.DWORD),
    ]


k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.restype = wt.BOOL
k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.OpenProcess.restype = wt.HANDLE
k32.CloseHandle.argtypes = [wt.HANDLE]


def find_pid():
    try:
        out = subprocess.check_output(["tasklist", "/FI", "IMAGENAME eq SW2.exe", "/FO", "CSV", "/NH"]).decode("mbcs", "replace")
    except Exception:
        return None
    for line in out.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[0].lower() == "sw2.exe":
            return int(parts[1])
    return None


def read_mem(h, addr, n):
    b = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(addr), b, n, ctypes.byref(got)):
        return b.raw[:got.value]
    return None


def scan(h):
    tl_headers = {}
    xb_headers = {}
    g1t_summary = {}
    total = 0
    addr = 0
    buf = ctypes.create_string_buffer(2 * 1024 * 1024)
    while addr < 0x7FFFFFFFFFFFFFFF:
        mbi = MBI()
        r = k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
        if not r:
            break
        base = addr
        size = mbi.RegionSize
        # committed, readable, private memory only (heap); skip mapped modules/files
        if mbi.State == 0x1000 and mbi.Type == 0x20000 and (mbi.Protect & 0xEE) and not (mbi.Protect & 0x100):
            pos = base
            rem = size
            overlap = b""
            while rem > 0:
                chunk = min(rem, len(buf) - 1)
                got = ctypes.c_size_t(0)
                if k32.ReadProcessMemory(h, ctypes.c_void_p(pos), buf, chunk, ctypes.byref(got)):
                    data = overlap + buf.raw[: got.value]
                    total += got.value
                    data_base = pos - len(overlap)
                    # TL magic (PC little-endian and big-endian)
                    for mag in (b"\x59\x3b\x03\x00", b"\x00\x03\x3b\x59"):
                        st = 0
                        while True:
                            j = data.find(mag, st)
                            if j < 0:
                                break
                            a = data_base + j
                            hdr = data[j : j + 48]
                            if len(hdr) >= 48:
                                key = hdr[:48].hex()
                                tl_headers[key] = tl_headers.get(key, 0) + 1
                            st = j + 1
                    # G1TG big-endian headers
                    st = 0
                    while True:
                        j = data.find(b"G1TG", st)
                        if j < 0:
                            break
                        a = data_base + j
                        hdr = data[j : j + 48]
                        if len(hdr) >= 48:
                            key = hdr[:48].hex()
                            xb_headers[key] = xb_headers.get(key, 0) + 1
                        st = j + 1
                    # GT1G little-endian headers: summarize by fsize/hsize/num and first image dims
                    st = 0
                    while True:
                        j = data.find(b"GT1G", st)
                        if j < 0:
                            break
                        a = data_base + j
                        hdr = data[j : j + 64]
                        if len(hdr) >= 48:
                            try:
                                magic, ver, fsize, hsize, num, u14, u18 = struct.unpack_from("<4s4s5I", hdr, 0)
                                if hsize <= 0x200 and num <= 50:
                                    ih = None
                                    if num >= 1 and 28 + 8 * num <= len(hdr):
                                        arr = struct.unpack_from("<" + "I" * (num * 2), hdr, 28)
                                        offs = arr[num:]
                                        ih = hsize + offs[0]
                                    dims = None
                                    if ih is not None:
                                        hb = read_mem(h, a + ih, 8)
                                        if hb and len(hb) >= 8:
                                            b0, pf, pd = hb[0], hb[1], hb[2]
                                            if b0 == 1:
                                                dims = (1 << ((pd >> 4) & 0xF), 1 << (pd & 0xF), pf, b0)
                                            else:
                                                dims = (1 << (pd & 0xF), 1 << ((pd >> 4) & 0xF), pf, b0)
                                    key = f"v={ver.decode('latin1')} fs={fsize} hs={hsize:x} n={num} dims={dims}"
                                    g1t_summary[key] = g1t_summary.get(key, 0) + 1
                            except Exception:
                                pass
                        st = j + 1
                    overlap = data[-3:]
                pos += chunk
                rem -= chunk
        addr = base + size
    return tl_headers, xb_headers, g1t_summary, total


def fmt_headers(d):
    items = []
    for k, n in sorted(d.items(), key=lambda kv: -kv[1]):
        b = bytes.fromhex(k)
        # decode TL header fields for readability
        try:
            if b[:4] == b"\x59\x3b\x03\x00":
                vals = struct.unpack_from("<6I", b, 0)
                items.append(f"TLpc(cnt={vals[1]},a={vals[4]:x},b={vals[5]:x})x{n}")
            elif b[:4] == b"\x00\x03\x3b\x59":
                vals = struct.unpack_from(">6I", b, 0)
                items.append(f"TLbe(cnt={vals[1]},a={vals[4]:x},b={vals[5]:x})x{n}")
            else:
                items.append(b.hex()[:32] + f"x{n}")
        except Exception:
            items.append(k[:32] + f"x{n}")
    return "; ".join(items)


with log_path.open("a", encoding="utf-8") as f:
    f.write(f"=== monitor start {time.strftime('%Y-%m-%d %H:%M:%S')} duration={duration}s ===\n")
    f.flush()
    start = time.time()
    while time.time() - start < duration:
        pid = find_pid()
        ts = time.strftime("%H:%M:%S")
        if not pid:
            f.write(f"[{ts}] no SW2.exe\n")
            f.flush()
            time.sleep(3)
            continue
        h = k32.OpenProcess(0x0410, False, pid)
        if not h:
            f.write(f"[{ts}] pid={pid} open failed\n")
            f.flush()
            time.sleep(3)
            continue
        try:
            tl, xb, g1t, total = scan(h)
            # classify g1t keys that look unusual/large
            big = [k for k in g1t if any(s in k for s in ("dims=(512, 1024", "dims=(1024, 512", "dims=(512, 512", "dims=(1024, 1024", "dims=(1024, 2048", "dims=(2048, 1024", "dims=(1024, 512", "dims=(2048, 2048", "n=2", "n=3", "n=4", "n=5", "n=6"))]
            f.write(f"[{ts}] pid={pid} read={total//1024//1024}MB TL[{fmt_headers(tl)}] XB[{fmt_headers(xb)}] G1T_unique={len(g1t)} big={big[:8]}\n")
            f.flush()
        except Exception as e:
            f.write(f"[{ts}] err {e!r}\n")
            f.flush()
        finally:
            k32.CloseHandle(h)
        time.sleep(1.0)
    f.write(f"=== monitor end {time.strftime('%Y-%m-%d %H:%M:%S')} ===\n")
