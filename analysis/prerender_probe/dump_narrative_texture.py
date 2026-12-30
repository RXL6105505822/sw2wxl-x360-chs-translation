"""While the game shows the chapter narrative screen, grab any large (>=1024) G1T
texture from SW2.exe memory and save decoded PNGs. Read-only on the game.
Usage: python dump_narrative_texture.py <outdir> [seconds]
"""
import ctypes
import ctypes.wintypes as wt
import hashlib
import io
import struct
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image

outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("analysis/prerender_probe/narrative_dump")
duration = int(sys.argv[2]) if len(sys.argv) > 2 else 420
outdir.mkdir(parents=True, exist_ok=True)
log = outdir / "dump.log"

k32 = ctypes.WinDLL("kernel32", use_last_error=True)


class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                ("AllocationProtect", wt.DWORD), ("PartitionId", wt.WORD),
                ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD),
                ("Protect", wt.DWORD), ("Type", wt.DWORD)]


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


def readmem(h, addr, n):
    b = ctypes.create_string_buffer(n)
    got = ctypes.c_size_t(0)
    if k32.ReadProcessMemory(h, ctypes.c_void_p(addr), b, n, ctypes.byref(got)):
        return b.raw[:got.value]
    return None


def dds(w, h, data):
    return (struct.pack("<4s7I44x", b"DDS ", 124, 0x00081007, h, w, w * h, 0, 1)
            + struct.pack("<II4s5I", 32, 0x4, b"DXT5", 0, 0, 0, 0, 0)
            + struct.pack("<5I", 0x1000, 0, 0, 0, 0) + data)


def swab16(d):
    b = bytearray(d)
    for i in range(0, len(b) - 1, 2):
        b[i], b[i + 1] = b[i + 1], b[i]
    return bytes(b)


seen_hashes = set()
seen_addrs = set()
start = time.time()
with log.open("a", encoding="utf-8") as lf:
    lf.write(f"=== dump start {time.strftime('%Y-%m-%d %H:%M:%S')} duration={duration}s ===\n")
    lf.flush()
    while time.time() - start < duration:
        pid = find_pid()
        if not pid:
            time.sleep(1)
            continue
        h = k32.OpenProcess(0x0410, False, pid)
        if not h:
            time.sleep(1)
            continue
        try:
            addr = 0
            buf = ctypes.create_string_buffer(2 * 1024 * 1024)
            found_this_round = 0
            while addr < 0x7FFFFFFFFFFFFFFF:
                mbi = MBI()
                if not k32.VirtualQueryEx(h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi)):
                    break
                base, size = addr, mbi.RegionSize
                if mbi.State == 0x1000 and mbi.Type == 0x20000 and (mbi.Protect & 0xEE) and not (mbi.Protect & 0x100):
                    pos, rem, overlap = base, size, b""
                    while rem > 0:
                        chunk = min(rem, len(buf) - 1)
                        got = ctypes.c_size_t(0)
                        if k32.ReadProcessMemory(h, ctypes.c_void_p(pos), buf, chunk, ctypes.byref(got)):
                            data = overlap + buf.raw[: got.value]
                            dbase = pos - len(overlap)
                            st = 0
                            while True:
                                j = data.find(b"GT1G", st)
                                if j < 0:
                                    break
                                a = dbase + j
                                st = j + 1
                                if a in seen_addrs:
                                    continue
                                hdr = data[j:j + 64]
                                if len(hdr) < 48:
                                    continue
                                try:
                                    magic, ver, fsize, hsize, num, u14, u18 = struct.unpack_from("<4s4s5I", hdr, 0)
                                except Exception:
                                    continue
                                if ver != b"0500" or hsize > 0x100 or num > 20:
                                    continue
                                if not (2_000_000 <= fsize <= 2_200_000 or 1_000_000 <= fsize <= 1_100_000):
                                    continue
                                try:
                                    arr = struct.unpack_from("<" + "I" * (num * 2), hdr, 28)
                                    offs = arr[num:]
                                except Exception:
                                    continue
                                for ii, ioff in enumerate(offs[:4]):
                                    ih = hsize + ioff
                                    hb = readmem(h, a + ih, 16)
                                    if not hb or len(hb) < 8:
                                        continue
                                    b0, pf, pd = hb[0], hb[1], hb[2]
                                    if pf != 8:
                                        continue
                                    if b0 == 1:
                                        w, hh = 1 << ((pd >> 4) & 0xF), 1 << (pd & 0xF)
                                    else:
                                        w, hh = 1 << (pd & 0xF), 1 << ((pd >> 4) & 0xF)
                                    if max(w, hh) < 1024:
                                        continue
                                    raw = readmem(h, a + ih + 8, w * hh)
                                    if not raw or len(raw) < w * hh:
                                        continue
                                    if b0 == 1:
                                        raw = swab16(raw)
                                    sh = hashlib.sha1(raw).hexdigest()
                                    if sh in seen_hashes:
                                        seen_addrs.add(a)
                                        continue
                                    seen_hashes.add(sh)
                                    seen_addrs.add(a)
                                    try:
                                        im = Image.open(io.BytesIO(dds(w, hh, raw))).convert("RGB")
                                        fn = outdir / f"t{time.strftime('%H%M%S')}_{a:x}_{w}x{hh}_{sh[:8]}.png"
                                        im.save(fn)
                                        lf.write(f"[{time.strftime('%H:%M:%S')}] SAVED {fn.name} fsize={fsize} addr={hex(a)} dims={w}x{hh} b0={b0} pd={hex(pd)}\n")
                                        lf.flush()
                                        found_this_round += 1
                                    except Exception as e:
                                        lf.write(f"[{time.strftime('%H:%M:%S')}] decode err addr={hex(a)} {w}x{hh}: {e}\n")
                                        lf.flush()
                            overlap = data[-3:]
                        pos += chunk
                        rem -= chunk
                addr = base + size
        except Exception as e:
            lf.write(f"[{time.strftime('%H:%M:%S')}] scan err {e!r}\n")
            lf.flush()
        finally:
            k32.CloseHandle(h)
        time.sleep(0.8)
    lf.write(f"=== dump end {time.strftime('%Y-%m-%d %H:%M:%S')} unique={len(seen_hashes)} ===\n")
