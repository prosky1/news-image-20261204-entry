#!/usr/bin/env python3
"""Entrypoint for news-image-20261204.

Copy-mode program: it reads the pre-rendered entry.png that sits next to
this file and writes the identical bytes to the output location. It does
not render anything, does not use the network, and never writes into the
program's own (read-only) folder, so it is safe to run twice and always
produces the same output bytes.
"""

import os
import sys


def output_path():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return os.path.join(out_dir, "entry.png")


PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1024 * 1024  # kit limit: image must be at most 1 MiB


def read_entry(src):
    """Return the entry.png bytes, failing loudly on any problem."""
    if not os.path.isfile(src):
        raise SystemExit(f"entry.png not found next to program: {src}")
    with open(src, "rb") as fh:
        data = fh.read()
    if not data.startswith(PNG_MAGIC):
        raise SystemExit("entry.png is not a PNG file")
    if len(data) > MAX_BYTES:
        raise SystemExit(f"entry.png is {len(data)} bytes, over the 1 MiB limit")
    return data


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    dst = output_path()
    data = read_entry(src)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "wb") as fh:
        fh.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
