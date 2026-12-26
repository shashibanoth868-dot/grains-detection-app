#!/usr/bin/env python3
"""Generate PNG PWA icons (192, 512, maskable 512, apple 180) using only stdlib.

Chrome requires PNG icons (192px + 512px) before it offers PWA install;
SVG-only icons do not trigger the install prompt on Android.
Run: python3 tools/make_icons.py
"""
import math
import os
import struct
import zlib

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icons")

BLUE = (29, 78, 216)
BLUE2 = (37, 99, 235)
STEM = (253, 230, 138)
GRAIN_L = (251, 191, 36)
GRAIN_R = (245, 158, 11)


def pixel(x, y, s, maskable=False):
    """Colour at (x, y) in an s x s icon. Wheat stalk on blue."""
    # Normalise to 512-space; maskable keeps art inside the safe zone.
    scale = 512.0 / s
    px, py = x * scale, y * scale
    if maskable:
        px = 256 + (px - 256) / 0.8
        py = 256 + (py - 256) / 0.8
    # Background: subtle vertical gradient.
    t = py / 512.0
    col = tuple(int(BLUE[i] + (BLUE2[i] - BLUE[i]) * t) for i in range(3))
    # Stem.
    if abs(px - 256) < 9 and 112 < py < 432:
        col = STEM
    # Grain pairs (rotated ellipses).
    for cy in (154, 210, 266, 322, 379):
        for cx, ang, grain in ((200, -35, GRAIN_L), (312, 35, GRAIN_R)):
            a = math.radians(ang)
            dx, dy = px - cx, py - cy
            rx = dx * math.cos(a) + dy * math.sin(a)
            ry = -dx * math.sin(a) + dy * math.cos(a)
            if (rx / 51.2) ** 2 + (ry / 28.2) ** 2 <= 1:
                col = grain
    # Top grain.
    if ((px - 256) / 30.7) ** 2 + ((py - 123) / 56.3) ** 2 <= 1:
        col = STEM
    return col


def write_png(path, size, maskable=False):
    raw = bytearray()
    for y in range(size):
        raw.append(0)  # filter: none
        for x in range(size):
            raw.extend(pixel(x, y, size, maskable))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    print(path, size, len(png), "bytes")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write_png(os.path.join(OUT, "icon-192.png"), 192)
    write_png(os.path.join(OUT, "icon-512.png"), 512)
    write_png(os.path.join(OUT, "maskable-512.png"), 512, maskable=True)
    write_png(os.path.join(OUT, "apple-touch-icon.png"), 180)
