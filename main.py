#!/usr/bin/env python3
"""Cutest Kitten Picture Showdown — entry program.

Writes the embedded AI-generated kitten picture to /output/entry.png.
Deterministic: the same bytes go in, the same bytes come out, every run.
Standard library only — no network, no randomness, no timestamps.
"""

import os
import shutil
import struct

ASSET_NAME = "kitten.png"
OUTPUT_DIR = "/output"
OUTPUT_NAME = "entry.png"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1048576
MAX_PIXELS = 1024


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "assets", ASSET_NAME)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    target = os.path.join(OUTPUT_DIR, OUTPUT_NAME)
    shutil.copyfile(source, target)
    size = os.path.getsize(target)
    with open(target, "rb") as handle:
        header = handle.read(33)
    if header[:8] != PNG_SIGNATURE:
        raise ValueError("output is not a whole PNG file")
    width, height = struct.unpack(">II", header[16:24])
    if size > MAX_BYTES or width > MAX_PIXELS or height > MAX_PIXELS:
        raise ValueError(
            "output fails the gate: {} bytes, {}x{} px".format(size, width, height)
        )
    print(
        "wrote {} ({} bytes, {}x{} px)".format(target, size, width, height)
    )


if __name__ == "__main__":
    main()
