"""Minimal BC3 / DXT5 encoder + byte-swap helpers (numpy only).

Xbox 360 G1TG 0040 image data is a standard BC3 stream whose 16-bit words are
stored big-endian; therefore:

    stored = swab16(standard_bc3_stream)
    standard_bc3_stream = swab16(stored)

The DDS decoder path used throughout the probe is PIL's DXT5 decoder over
little-endian DDS, so encoding takes an RGBA uint8 array and emits the standard
little-endian BC3 block stream.
"""
from __future__ import annotations

import numpy as np


def swab16(data: bytes) -> bytes:
    b = bytearray(data)
    n = len(b) - (len(b) & 1)
    for i in range(0, n, 2):
        b[i], b[i + 1] = b[i + 1], b[i]
    return bytes(b)


# --------------------------------------------------------------------------
# DXT5 helpers (all vectorised over blocks)
# --------------------------------------------------------------------------
_ALPHA_OFFSETS_A0 = (0, -1, 1, -2, 2)
_ALPHA_OFFSETS_A1 = (0, 1, -1, 2, -2)


def _alpha_palette(a0, a1):
    """(B, C) endpoints -> (B, C, 8) float palette for a0>a1 8-alpha mode."""
    a0 = a0.astype(np.float32)
    a1 = a1.astype(np.float32)
    levels = [a0, a1]
    for i in range(2, 8):
        levels.append(((8 - i) * a0 + (i - 1) * a1) / 7.0)
    return np.stack(levels, axis=-1)


def _encode_alpha(a):
    """a: (nb, 16) uint8 -> (a0, a1, indices) as arrays."""
    nb = a.shape[0]
    a = a.astype(np.int16)
    amin = a.min(axis=1)
    amax = a.max(axis=1)
    a0 = amax.copy()
    a1 = amin.copy()
    idx = np.zeros((nb, 16), dtype=np.uint8)

    nonuniform = amax > amin
    if nonuniform.any():
        sel = np.nonzero(nonuniform)[0]
        chunk = 4096
        for start in range(0, len(sel), chunk):
            ids = sel[start:start + chunk]
            vals = a[ids]  # (B,16)
            mx = amax[ids]
            mn = amin[ids]
            a0c = np.stack([np.clip(mx + d, 0, 255) for d in _ALPHA_OFFSETS_A0], axis=1)  # (B,K)
            a1c = np.stack([np.clip(mn + d, 0, 255) for d in _ALPHA_OFFSETS_A1], axis=1)
            K = a0c.shape[1]
            # build all K*K candidate pairs
            A0 = np.repeat(a0c, K, axis=1)  # (B,K*K)
            A1 = np.tile(a1c, (1, K))
            valid = A0 > A1
            pal = _alpha_palette(A0, A1)  # (B,K*K,8)
            pal = np.rint(pal).astype(np.int16)
            diff = np.abs(vals[:, None, :, None] - pal[:, :, None, :])  # (B,K*K,16,8)
            best = diff.argmin(axis=-1)  # (B,K*K,16)
            err = np.take_along_axis(diff, best[..., None], axis=-1)[..., 0].sum(axis=-1)  # (B,K*K)
            err = np.where(valid, err, 10 ** 9)
            pick = err.argmin(axis=1)
            r = np.arange(len(ids))
            a0[ids] = A0[r, pick]
            a1[ids] = A1[r, pick]
            idx[ids] = best[r, pick].astype(np.uint8)

    indices = np.zeros((nb, 6), dtype=np.uint8)
    bits = idx.astype(np.uint64) << (3 * np.arange(16, dtype=np.uint64))[None, :]
    packed = bits.sum(axis=1)
    for k in range(6):
        indices[:, k] = (packed >> np.uint64(8 * k)) & np.uint64(0xFF)
    return a0.astype(np.uint8), a1.astype(np.uint8), indices


def _rgb565_encode(rgb_u8):
    r = rgb_u8[..., 0].astype(np.int32)
    g = rgb_u8[..., 1].astype(np.int32)
    b = rgb_u8[..., 2].astype(np.int32)
    r5 = (r * 31 + 127) // 255
    g6 = (g * 63 + 127) // 255
    b5 = (b * 31 + 127) // 255
    return (r5 << 11) | (g6 << 5) | b5


def _rgb565_decode(c):
    c = c.astype(np.int32)
    r5 = (c >> 11) & 31
    g6 = (c >> 5) & 63
    b5 = c & 31
    r = (r5 << 3) | (r5 >> 2)
    g = (g6 << 2) | (g6 >> 4)
    b = (b5 << 3) | (b5 >> 2)
    return np.stack([r, g, b], axis=-1).astype(np.float32)


def _encode_color(rgb):
    """rgb: (nb, 16, 3) uint8 -> (c0, c1, indices4)."""
    nb = rgb.shape[0]
    rgb_i = rgb.astype(np.int16)
    mn = rgb_i.min(axis=1)  # (nb,3)
    mx = rgb_i.max(axis=1)
    c_hi = _rgb565_encode(mx)  # (nb,)
    c_lo = _rgb565_encode(mn)
    c0 = np.maximum(c_hi, c_lo)
    c1 = np.minimum(c_hi, c_lo)

    p0 = _rgb565_decode(c0)
    p1 = _rgb565_decode(c1)
    p2 = (2.0 * p0 + p1) / 3.0
    p3 = (p0 + 2.0 * p1) / 3.0
    pal = np.stack([p0, p1, p2, p3], axis=1)  # (nb,4,3)
    diff = np.abs(rgb[:, None, :, :].astype(np.float32) - pal[:, :, None, :])  # (nb,4,16,3)
    d2 = (diff ** 2).sum(axis=-1)  # (nb,4,16)
    idx = d2.argmin(axis=1).astype(np.uint8)  # (nb,16)

    # Uniform / degenerate blocks: c0 == c1 -> keep index 0.
    same = c0 == c1
    if same.any():
        idx[same] = 0

    packed = (idx.astype(np.uint32) << (2 * np.arange(16, dtype=np.uint32))[None, :]).sum(axis=1)
    idx_bytes = np.stack([(packed >> np.uint32(8 * k)) & np.uint32(0xFF) for k in range(4)], axis=1).astype(np.uint8)
    return c0.astype(np.uint16), c1.astype(np.uint16), idx_bytes


def encode_bc3(rgba: np.ndarray) -> bytes:
    """rgba: (H,W,4) uint8, H%4==0, W%4==0 -> standard BC3 stream bytes."""
    rgba = np.asarray(rgba, dtype=np.uint8)
    h, w, ch = rgba.shape
    assert ch == 4 and h % 4 == 0 and w % 4 == 0
    blocks = rgba.reshape(h // 4, 4, w // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4)
    nb = blocks.shape[0]

    a0, a1, aidx = _encode_alpha(blocks[:, :, 3])
    c0, c1, cidx = _encode_color(blocks[:, :, :3])

    out = np.empty((nb, 16), dtype=np.uint8)
    out[:, 0] = a0
    out[:, 1] = a1
    out[:, 2:8] = aidx
    out[:, 8] = (c0 & 0xFF).astype(np.uint8)
    out[:, 9] = (c0 >> 8).astype(np.uint8)
    out[:, 10] = (c1 & 0xFF).astype(np.uint8)
    out[:, 11] = (c1 >> 8).astype(np.uint8)
    out[:, 12:16] = cidx
    return out.reshape(-1).tobytes()


def dds_dxt5_header(w: int, h: int) -> bytes:
    import struct

    return (
        struct.pack("<4s7I44x", b"DDS ", 124, 0x00081007, h, w, w * h, 0, 1)
        + struct.pack("<II4s5I", 32, 0x4, b"DXT5", 0, 0, 0, 0, 0)
        + struct.pack("<5I", 0x1000, 0, 0, 0, 0)
    )


def decode_dxt5(data: bytes, w: int, h: int):
    import io
    from PIL import Image

    return Image.open(io.BytesIO(dds_dxt5_header(w, h) + data)).convert("RGBA")
