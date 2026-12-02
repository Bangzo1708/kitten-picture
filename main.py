"""Cutest Kitten Picture Showdown -- entry program (round 2).

Writes the kitten picture to /output/entry.png by copying the
bundled asset, then validates the result against the competition
gate: a whole PNG, at most 1 MiB, at most 1024x1024 pixels.

Stdlib only. Deterministic: the same asset bytes always produce
the same output bytes.

Usage:
    python3 main.py            # writes to /output/entry.png
    OUTPUT_DIR=/tmp/out python3 main.py
"""

import hashlib
import os
import shutil
import struct
import sys
import zlib
from pathlib import Path

MAX_BYTES = 1_048_576          # gate: 1 MiB
MAX_DIMENSION = 1024           # gate: 1024x1024 px
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
ASSET_NAME = "kitten.png"


def asset_path():
    """The bundled picture, resolved next to this file, never by CWD."""
    return Path(__file__).resolve().parent / "assets" / ASSET_NAME


def output_dir():
    return Path(os.environ.get("OUTPUT_DIR", "/output"))


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def read_chunks(data):
    """Yield (type, payload) for every chunk of a PNG byte string."""
    pos = len(PNG_SIGNATURE)
    while pos + 8 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            fail("truncated PNG chunk")
        yield ctype, data[pos + 8:pos + 8 + length]
        pos = end
    if pos != len(data):
        fail("trailing bytes after the last PNG chunk")


def validate_png(data):
    """Check the bytes are a whole, decodable PNG within the gate.

    Returns (width, height). Exits non-zero with a message on failure.
    """
    if len(data) > MAX_BYTES:
        fail(f"file is {len(data)} bytes, over the 1 MiB gate")
    if not data.startswith(PNG_SIGNATURE):
        fail("not a PNG file (bad signature)")

    width = height = None
    idat = bytearray()
    seen_iend = False
    for ctype, payload in read_chunks(data):
        if ctype == b"IHDR":
            if len(payload) != 13:
                fail("malformed IHDR chunk")
            width, height, depth, colour = struct.unpack(">IIBB", payload[:10])
            if depth != 8 or colour != 2:
                fail(f"unexpected PNG format: depth {depth}, colour {colour}")
        elif ctype == b"IDAT":
            idat += payload
        elif ctype == b"IEND":
            seen_iend = True
    if width is None:
        fail("PNG has no IHDR chunk")
    if not seen_iend:
        fail("PNG is truncated (no IEND chunk)")
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        fail(f"image is {width}x{height}, over the 1024x1024 gate")

    # A whole PNG must decompress to exactly one filter byte + RGB
    # bytes per row; anything else means the pixel data is corrupt.
    try:
        raw = zlib.decompress(bytes(idat))
    except zlib.error as exc:
        fail(f"IDAT data does not decompress: {exc}")
    expected = height * (1 + width * 3)
    if len(raw) != expected:
        fail(f"decompressed pixels are {len(raw)} bytes, expected {expected}")
    return width, height


def main():
    src = asset_path()
    if not src.is_file():
        fail(f"bundled asset missing: {src}")

    # Fail fast on a bad asset instead of copying it and only then
    # noticing the output is invalid: validate the source first.
    asset_data = src.read_bytes()
    asset_w, asset_h = validate_png(asset_data)
    print(f"asset OK: {src} ({len(asset_data)} bytes, {asset_w}x{asset_h})")

    outdir = output_dir()
    outdir.mkdir(parents=True, exist_ok=True)
    dest = outdir / "entry.png"

    shutil.copyfile(src, dest)

    data = dest.read_bytes()
    width, height = validate_png(data)
    digest = hashlib.sha256(data).hexdigest()

    print(f"wrote {dest} ({len(data)} bytes, {width}x{height})")
    print(f"sha256: {digest}")
    print("gate: PASS (whole PNG, <= 1 MiB, <= 1024x1024)")


if __name__ == "__main__":
    main()
