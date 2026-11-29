#!/usr/bin/env python3
"""Losslessly recompress every PNG under icons/ with oxipng.

Smaller files load faster in Quantumult X / Clash, especially through the CDN
on mobile networks. Every result is decoded and compared pixel-for-pixel with
the original before it is written; the colour type is kept unchanged so no
client sees a different PNG flavour.

    python scripts/optimize-png.py           # rewrite files that shrink
    python scripts/optimize-png.py --check   # exit 1 if any file can shrink >2 %
"""
import argparse
import sys
from io import BytesIO
from pathlib import Path

import oxipng
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def pixels(data: bytes) -> tuple:
    with Image.open(BytesIO(data)) as im:
        im.load()
        return im.mode, im.size, im.convert('RGBA').tobytes()


def optimise(data: bytes) -> bytes:
    return oxipng.optimize_from_memory(
        data,
        level=4,
        color_type_reduction=False,
        grayscale_reduction=False,
        strip=oxipng.StripChunks.safe(),
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()
    before = after = 0
    pending = []
    for path in sorted((ROOT / 'icons').rglob('*.png')):
        data = path.read_bytes()
        new = optimise(data)
        before += len(data)
        if len(new) >= len(data):
            after += len(data)
            continue
        if pixels(new) != pixels(data):
            print(f'skip {path.relative_to(ROOT)}: pixels differ after optimisation', file=sys.stderr)
            after += len(data)
            continue
        after += len(new)
        if args.check:
            if len(new) < len(data) * 0.98:
                pending.append(f'{path.relative_to(ROOT)} {len(data)} -> {len(new)}')
        else:
            path.write_bytes(new)
    print(f'PNG total: {before / 1024:.0f} KB -> {after / 1024:.0f} KB')
    if pending:
        print('未压缩的 PNG（运行 python scripts/optimize-png.py）：')
        print('\n'.join('  ' + p for p in pending))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
