"""Render QX glyphs that are cut-outs of an official mark.

Simple Icons draws Spotify and Telegram as a disc with the logo cut out. The
QX glyph style shows only the inner mark (bars / paper plane), so we take the
official cut-out subpaths verbatim instead of hand-drawing an approximation.
"""
from io import BytesIO
from pathlib import Path
import re

import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
VECTOR = ROOT / 'icons/sources/clash-transparent'
GLYPH = ROOT / 'icons/qx/glyph'
SIZE = 108
SCALE = 8

MARKS = {
    # name: (colour, start of the first cut-out subpath relative to the disc's start point)
    'Spotify': '#1ED760',
    'Telegram': '#26A5E4',
}


def inner_path(svg_text: str) -> str:
    """Drop the outer disc subpath; make the first inner subpath absolute."""
    d = re.search(r' d="([^"]+)"', svg_text).group(1)
    start = re.match(r'M([\d.]+) ([\d.]+)', d)
    sx, sy = float(start.group(1)), float(start.group(2))
    # After 'z' the pen returns to the disc's start point, so the next
    # relative 'm' is relative to (sx, sy).
    first_close = re.search(r'[zZ]m(-?[\d.]+)[ ,]?(-?[\d.]+)', d)
    mx, my = float(first_close.group(1)), float(first_close.group(2))
    rest = d[first_close.end():]
    return f'M{sx + mx:.3f} {sy + my:.3f}{rest}'


def render(name: str, colour: str) -> tuple[Image.Image, str]:
    path = inner_path((VECTOR / f'{name}.svg').read_text())
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path fill="{colour}" d="{path}"/></svg>')
    big = Image.open(BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=2048,
                                              output_height=2048))).convert('RGBA')
    big = big.crop(big.getchannel('A').getbbox())
    box = SIZE * SCALE
    big.thumbnail((box, box), Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', (box, box), (0, 0, 0, 0))
    canvas.alpha_composite(big, ((box - big.width) // 2, (box - big.height) // 2))
    return canvas.resize((SIZE, SIZE), Image.Resampling.LANCZOS), svg


def main() -> None:
    for name, colour in MARKS.items():
        image, svg = render(name, colour)
        image.save(GLYPH / f'{name}.png', optimize=True)
        (GLYPH / f'{name}.svg').write_text(svg + '\n')
        print('wrote', (GLYPH / f'{name}.png').relative_to(ROOT))


if __name__ == '__main__':
    main()
