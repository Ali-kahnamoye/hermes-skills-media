#!/usr/bin/env python3
"""Probe a user-supplied image for truncation before analyzing it.

Usage:
    python probe_image.py [--out DIR] [--band 0.35] FILE [FILE ...]

For each file prints: byte size, round-size flag, JPEG trailer (FFD9)
presence, decoded dimensions, last row with real detail, and the usable
share of height. Writes <stem>.usable.jpg with the top band at native
resolution, so a vision model sees pixels instead of a grey block.

Why this exists: chat/phone-sync transfers cap files at a round byte count
(100000, 300000, 500000, ...). The result keeps a valid JPEG header with a
missing body: image libraries still report the full (huge) dimensions, while
most pixels past the cut decode to flat grey.
"""
import argparse
import os
import sys


def byte_stats(path):
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        head = fh.read(4)
        fh.seek(max(0, size - 8192))
        tail = fh.read()
    return size, head.hex(), size > 8192 and b"\xff\xd9" in tail, head[:2] == b"\xff\xd8"


def round_cap(size):
    for step in (1_000_000, 500_000, 250_000, 200_000, 100_000, 50_000, 10_000):
        if size >= step and size % step == 0:
            return step
    return None


def last_detail_row(im, step=16, samples=48, thresh=25):
    gray = im.convert("L")
    w, h = gray.size
    if w < 2 or h < 2:
        return 0
    dx = max(1, w // samples)
    last = 0
    for y in range(0, h, step):
        row = [gray.getpixel((x, y)) for x in range(0, w, dx)]
        if row and (max(row) - min(row)) > thresh:
            last = y
    return last


def probe(path, out_dir, band):
    size, head, has_eoi, is_jpeg = byte_stats(path)
    cap = round_cap(size)
    print(f"\n{path}")
    print(f"  bytes            : {size:,}" + (f"   <-- exactly {cap:,} (byte cap in transfer path)" if cap else ""))
    print(f"  container        : {'JPEG' if is_jpeg else 'not JPEG'}  trailer FFD9: {'yes' if has_eoi else 'NO (truncated)'}")

    try:
        from PIL import Image, ImageFile
    except ImportError:
        print("  PIL              : missing -> pip install pillow (byte stats above still stand)")
        return

    ImageFile.LOAD_TRUNCATED_IMAGES = True
    try:
        im = Image.open(path)
        w, h = im.size
        im.load()
    except Exception as exc:  # HEIC, JPEG2000, hard corruption
        print(f"  decode           : FAILED ({exc}) -> convert first (heif-convert / magick)")
        return

    last = last_detail_row(im)
    share = 100.0 * last / h if h else 0.0
    print(f"  dimensions       : {w}x{h}")
    print(f"  real detail to   : y={last} ({share:.1f}% of height decodes)")
    if share > 98:
        print("  verdict          : intact")
    elif share < 2:
        print("  verdict          : nothing usable - ask for a resend")
    else:
        print("  verdict          : truncated - analyze the crop, never the whole file")
        os.makedirs(out_dir, exist_ok=True)
        stem = os.path.splitext(os.path.basename(path))[0]
        crop = im.crop((0, 0, w, max(1, int(h * band))))
        dest = os.path.join(out_dir, f"{stem}.usable.jpg")
        crop.save(dest, quality=92)
        print(f"  crop             : {dest} ({crop.size[0]}x{crop.size[1]}) -> vision_analyze this")


def main(argv):
    ap = argparse.ArgumentParser(description="Detect truncated/byte-capped images and crop the usable band.")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", default=os.environ.get("TMPDIR", "."), help="directory for .usable.jpg crops")
    ap.add_argument("--band", type=float, default=0.35, help="fraction of height to crop (default 0.35)")
    args = ap.parse_args(argv)
    for path in args.files:
        if not os.path.exists(path):
            print(f"\n{path}\n  missing")
            continue
        try:
            probe(path, args.out, args.band)
        except Exception as exc:
            print(f"\n{path}\n  probe error: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
