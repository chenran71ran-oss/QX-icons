"""Redraw every QX Grok theme variant from the official vector mark.

The old variants were traced from App Store raster artwork, so their ring
weight differed from xAI's mark and from each other, and some edges were soft.
Each theme keeps its colour, slot size and tile, matched to sibling icons
(X, GitHub, ...) in the same directory; only the mark geometry changes.

Source: icons/sources/clash-transparent/Grok.svg (Lobe Icons, pinned commit,
SHA-256 locked in icons/sources/official-lock.json).
"""
from io import BytesIO
from pathlib import Path
import re

import cairosvg
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'icons/sources/clash-transparent/Grok.svg'
QX = ROOT / 'icons/qx'
SIZE = 108
SS = 8  # supersampling

# Transparent themes: (mark colour, mark box l,t,r,b, output mode)
PLAIN = {
    'glyph': ('#333333', (0, 0, 108, 108), 'RGBA'),
    'solid': ('#4B5C78', (0, 0, 108, 108), 'RGBA'),
    'white': ('#FFFFFF', (2, 2, 106, 106), 'RGBA'),
    'black': ('#000000', (2, 2, 106, 106), 'RGBA'),
    'day-night': ('#767676', (2, 2, 106, 106), 'RGBA'),
}
# v14: black mark with a 1px white rim, grayscale+alpha (as v14/X, GitHub, ...).
V14 = ('#000000', '#FFFFFF', 1.0, (4, 4, 104, 104))
# Contrast theme: dark mark with a light outline (as contrast/X, GitHub, ...).
CONTRAST = ('#353535', '#F5F7FA', 3.0, (5, 5, 103, 103))
# Tile themes: black mark on the existing white tile, inside this box.
TILE = {
    'brand': (15, 15, 92, 92),
    'compact': (4, 4, 104, 104),
    'rounded': (4, 4, 104, 104),
}


def path_data() -> tuple[str, str]:
    text = SOURCE.read_text()
    rule = re.search(r'fill-rule="([^"]+)"', text)
    return re.search(r' d="([^"]+)"', text).group(1), rule.group(1) if rule else 'nonzero'


def mark_bounds(d: str, rule: str) -> tuple[float, float, float, float]:
    """Bounding box of the mark in SVG units (render at 100 px/unit)."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path fill="#000" fill-rule="{rule}" d="{d}"/></svg>')
    im = Image.open(BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=2400,
                                             output_height=2400)))
    l, t, r, b = im.convert('RGBA').getchannel('A').getbbox()
    return l / 100, t / 100, r / 100, b / 100


def mark_svg(box, fill, outline=None, outline_px=0.0) -> str:
    d, rule = path_data()
    x0, y0, x1, y1 = mark_bounds(d, rule)
    bl, bt, br, bb = box
    scale = min((br - bl) / (x1 - x0), (bb - bt) / (y1 - y0))
    tx = bl + ((br - bl) - (x1 - x0) * scale) / 2 - x0 * scale
    ty = bt + ((bb - bt) - (y1 - y0) * scale) / 2 - y0 * scale
    group = f'<g transform="translate({tx:.4f} {ty:.4f}) scale({scale:.5f})">'
    if outline:
        width = 2 * outline_px / scale
        group += (f'<path fill="{outline}" fill-rule="{rule}" stroke="{outline}" '
                  f'stroke-width="{width:.4f}" stroke-linejoin="round" d="{d}"/>')
    group += f'<path fill="{fill}" fill-rule="{rule}" d="{d}"/></g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {SIZE} {SIZE}">{group}</svg>'


def render(svg: str) -> Image.Image:
    big = cairosvg.svg2png(bytestring=svg.encode(), output_width=SIZE * SS, output_height=SIZE * SS)
    return Image.open(BytesIO(big)).convert('RGBA').resize((SIZE, SIZE), Image.Resampling.LANCZOS)


def blank_tile(path: Path) -> Image.Image:
    """Keep the theme's tile (shape + antialiased edge), remove the old mark."""
    old = Image.open(path).convert('RGBA')
    a = np.asarray(old).copy()
    vis = a[..., 3] > 0
    cols, counts = np.unique(a[vis][:, :3], axis=0, return_counts=True)
    a[..., :3] = cols[counts.argmax()]
    return Image.fromarray(a)


def save(im: Image.Image, path: Path, mode: str = 'RGBA') -> None:
    (im.convert(mode) if mode != 'RGBA' else im).save(path, optimize=True)
    print('wrote', path.relative_to(ROOT))


def main() -> None:
    for theme, (colour, box, mode) in PLAIN.items():
        save(render(mark_svg(box, colour)), QX / theme / 'Grok.png', mode)
    fill, outline, px, box = V14
    save(render(mark_svg(box, fill, outline, px)), QX / 'v14/Grok.png', 'LA')
    fill, outline, px, box = CONTRAST
    save(render(mark_svg(box, fill, outline, px)), QX / 'contrast/Grok.png')
    for theme, box in TILE.items():
        path = QX / theme / 'Grok.png'
        # Take the tile from the sibling X icon, never from Grok's own previous
        # output, so the result is byte-stable across weekly re-runs.
        tile = blank_tile(QX / theme / 'X.png')
        tile.alpha_composite(render(mark_svg(box, '#000000')))
        save(tile, path)


if __name__ == '__main__':
    main()
