#!/usr/bin/env python3
"""Copy-mode entrypoint, news-image-20261204 (reviser rewrite).

The entry image is rendered once, ahead of time, and shipped inside this
repo as entry.png. At grade time this program only has to hand those exact
bytes to the grader: it locates the PNG sitting beside the script, checks
that it really is a PNG within the kit's size budget, and publishes it to
the output directory. Publishing is atomic (temp file + rename + fsync),
so a half-written file can never be observed, and running the program
twice yields byte-identical output. Nothing is rendered, fetched, or
written back into the program folder, which the grader mounts read-only.
"""

import os
import sys
import tempfile
from pathlib import Path

PNG_SIGNATURE = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
SIZE_LIMIT = 1 << 20  # kit cap: the image may not exceed one mebibyte
IMAGE_NAME = "entry.png"


def fail(message):
    """Abort with a clear, single-line diagnostic on stderr."""
    print(f"entrypoint error: {message}", file=sys.stderr)
    raise SystemExit(1)


def load_image():
    """Read the bundled entry.png after validating it.

    Returns the raw bytes. Any problem (missing file, wrong format,
    oversize) stops the program before anything is written.
    """
    bundled = Path(__file__).resolve().parent / IMAGE_NAME
    if not bundled.is_file():
        fail(f"bundled image missing: {bundled}")
    payload = bundled.read_bytes()
    if payload[: len(PNG_SIGNATURE)] != PNG_SIGNATURE:
        fail("bundled image does not start with the PNG signature")
    if len(payload) > SIZE_LIMIT:
        fail(f"bundled image is {len(payload)} bytes, limit is {SIZE_LIMIT}")
    if len(payload) == 0:
        fail("bundled image is empty")
    return payload


def publish(payload):
    """Atomically place payload at <output dir>/entry.png."""
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    # Best effort: keep the output directory traversable by the grader user.
    try:
        os.chmod(out_dir, 0o755)
    except OSError:
        pass
    target = out_dir / IMAGE_NAME

    fd, staging = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(staging, target)
        # mkstemp stages with mode 0600; the grader reads the output as a
        # different user, so relax the published file to world-readable.
        os.chmod(target, 0o644)
        # Persist the rename itself so the directory entry survives a crash
        # before the grader reads the output (best effort on odd filesystems).
        try:
            dir_fd = os.open(out_dir, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    except BaseException:
        # Never leave a stray staging file behind on failure.
        try:
            os.unlink(staging)
        except OSError:
            pass
        raise
    return target


def run():
    image_bytes = load_image()
    written = publish(image_bytes)
    # Final sanity check: what landed on disk must match what we read.
    if written.read_bytes() != image_bytes:
        fail("output verification failed: bytes on disk differ from source")
    return 0


if __name__ == "__main__":
    sys.exit(run())
