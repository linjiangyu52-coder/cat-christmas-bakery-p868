#!/usr/bin/env python3
"""Six Mince Pies for an Acorn.

Entry for make.fun's "A Cat Secretly Running a Christmas Bakery: Picture
Contest". The picture (cat.jpg, bundled beside this file) shows a tuxedo
cat in an apron and bow tie secretly running the bakery at 2 a.m.: one
paw on the service bell, pencil over the order ledger, a queue of
scarf-wearing mice paying in acorns, ovens full of gingerbread, and a
CLOSED sign on the snowy window.

This program validates the bundled picture against the contest gate
(a whole JPEG, at most 1 MiB and 1024 x 1024 pixels), copies it to
/output/entry.png, and verifies the copy byte for byte by sha256.
Standard library only, no network, deterministic.
"""
import hashlib
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "cat.jpg")
OUTPUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
MAX_BYTES = 1_048_576
MAX_SIDE = 1024

# JPEG start-of-frame markers that carry the image dimensions.
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def jpeg_size(data):
    """Return (width, height) parsed from a JPEG byte string, or None."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        return None
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker in SOF_MARKERS:
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no frame header found
            return None
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2:
            return None
        pos += 2 + length
    return None


def check_gate(data):
    """Raise ValueError unless the picture passes the contest gate."""
    if not data:
        raise ValueError("bundled picture is empty")
    if len(data) > MAX_BYTES:
        raise ValueError(f"picture is {len(data)} bytes, over the 1 MiB gate")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("picture is not a whole JPEG (no end-of-image marker)")
    size = jpeg_size(data)
    if size is None:
        raise ValueError("could not read JPEG dimensions")
    width, height = size
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"picture is {width}x{height}, over the 1024 gate")
    return width, height


def sha256_hex(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    if not os.path.isfile(SOURCE):
        print(f"missing bundled picture: {SOURCE}", file=sys.stderr)
        return 1
    with open(SOURCE, "rb") as handle:
        data = handle.read()
    try:
        width, height = check_gate(data)
    except ValueError as error:
        print(f"gate check failed: {error}", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(OUTPUT) or ".", exist_ok=True)
    shutil.copyfile(SOURCE, OUTPUT)
    if sha256_hex(SOURCE) != sha256_hex(OUTPUT):
        print("copy verification failed: sha256 mismatch", file=sys.stderr)
        return 1
    print(f"wrote {OUTPUT}: {width}x{height} JPEG, {len(data)} bytes, "
          f"sha256 verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
