"""Generates a lightweight multi-resolution Windows .ico file without external imaging dependencies."""
import struct
import zlib
from pathlib import Path


def _create_rgba_pixels(size: int) -> bytes:
    rows = bytearray()
    cx, cy = (size - 1) / 2.0, (size - 1) / 2.0
    radius = size * 0.45
    inner_radius = size * 0.28

    for y in range(size):
        rows.append(0)
        for x in range(size):
            dx = x - cx
            dy = y - cy
            dist = (dx * dx + dy * dy) ** 0.5
            if dist <= radius:
                if dist <= inner_radius:
                    r, g, b, a = 96, 165, 250, 255
                else:
                    r, g, b, a = 37, 99, 235, 255
            else:
                r, g, b, a = 0, 0, 0, 0
            rows.extend((r, g, b, a))
    return bytes(rows)


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def _make_png(size: int) -> bytes:
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    raw = _create_rgba_pixels(size)
    idat = zlib.compress(raw, level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def generate_ico(output_path: Path) -> None:
    sizes = [16, 32, 48, 64]
    images = [_make_png(s) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(sizes))
    dir_entries = bytearray()
    offset = 6 + 16 * len(sizes)

    for size, png_bytes in zip(sizes, images):
        w = size if size < 256 else 0
        h = size if size < 256 else 0
        dir_entries.extend(
            struct.pack("<BBBBHHII", w, h, 0, 0, 1, 32, len(png_bytes), offset)
        )
        offset += len(png_bytes)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(header + bytes(dir_entries) + b"".join(images))


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "leo_icon.ico"
    generate_ico(target)
    print(f"Generated {target}")
