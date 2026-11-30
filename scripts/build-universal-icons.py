#!/usr/bin/env python3
"""Build one day/night "universal" icon per app, for QX and Clash, from one source.

Outputs (new versioned names so QX / Clash Verge never show a cached old file):
    icons/qx/universal/<Name>-uni-v2.png      108x108, rendered at 8x (864 px)
    icons/clash/universal/<Name>-uni-v2.png   512x512, rendered at 4x (2048 px)
    ...-uni-v2p.png                            backplate alternative for monochrome marks

Both sizes come from the same render function, so the style is identical.

Source per app:
  - official vector (locked in icons/sources/official-lock.json), or
  - App Store artwork as fallback (Cue, GrokBot, GlobalSpeed), shown as a disc.

Day/night rule (one file works on light and dark backgrounds), v2 — no outlines:
  - colourful marks keep their official colours unchanged;
  - cut-outs that are white / black in the real logo are filled (e.g. the
    Telegram plane, the GitHub cat), so the logo never takes the panel colour;
  - monochrome marks (ChatGPT, X, GitHub, Grok, Manus, Speedtest, TikTok body)
    use neutral grey #767676, which clears WCAG 3:1 on white, #F2F2F7, black
    and #2C2C2E without any outline;
  - alternative "-uni-v2p": the official dark mark on a white disc (backplate).
(v1 used outlines; on-device QX tests showed them as hard frames, so v2 drops them.)
"""
from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
VEC = ROOT / 'icons/sources/clash-transparent'
VERSION = 'v2'
QX_DIR = ROOT / 'icons/qx/universal'
CLASH_DIR = ROOT / 'icons/clash/universal'

# Backgrounds every icon must work on (worst cases of iOS / Clash panels).
LIGHT_BGS = ((255, 255, 255), (242, 242, 247))
DARK_BGS = ((0, 0, 0), (44, 44, 46))
MIN_CONTRAST = 3.0                    # WCAG 2.x non-text contrast

MARGIN = 0.03                         # mark inset, fraction of canvas
PLATE_MARK = 0.70                     # mark size inside the backplate disc

MONO = '#767676'                      # neutral grey: >= 3:1 on light and dark panels
PLATE = '#FFFFFF'
INSTAGRAM_GRADIENT = ('<defs><linearGradient id="ig" x1="0" y1="1" x2="1" y2="0">'
                      '<stop stop-color="#FEDA75"/><stop offset=".3" stop-color="#FA7E1E"/>'
                      '<stop offset=".55" stop-color="#D62976"/><stop offset=".8" stop-color="#962FBF"/>'
                      '<stop offset="1" stop-color="#4F5BD5"/></linearGradient></defs>')

# name: (source, fill for un-coloured paths, colour for logo cut-outs or None)
APPS: dict[str, tuple[str, str | None, str | None]] = {
    'ChatGPT': ('vector', MONO, None),
    'Claude': ('vector', None, None),
    'Gemini': ('vector', None, None),
    'Google': ('vector', None, None),
    'Grok': ('vector', MONO, None),
    'Manus': ('vector', MONO, None),
    'Muse': ('vector', None, None),
    'Emby': ('vector', '#52B54B', '#FFFFFF'),
    'GitHub': ('vector', MONO, 'hull:#FFFFFF'),   # cat reaches the rim: fill inside the disc
    'Instagram': ('vector', 'url(#ig)', None),
    'Netflix': ('vector', '#E50914', None),
    'Reddit': ('vector', '#FF4500', '#FFFFFF'),
    'Speedtest': ('vector', MONO, None),
    'Spotify': ('vector', '#1ED760', '#121212'),
    'Telegram': ('vector', '#26A5E4', '#FFFFFF'),
    'TikTok': ('vector', MONO, None),        # grey body, official cyan / red layers
    'X': ('vector', MONO, None),
    'YouTube': ('vector', '#FF0000', '#FFFFFF'),
    'Cue': ('appstore', 'icons/apps/Cue.png', None),
    'GrokBot': ('appstore', 'icons/apps/GrokBot.png', None),
    'GlobalSpeed': ('appstore', 'icons/apps/GlobalSpeed.jpg', None),
}

# Backplate alternative: official dark colour on a white disc.
PLATE_APPS: dict[str, tuple[str, str | None]] = {
    'ChatGPT': ('#0D0D0D', None),
    'Grok': ('#0D0D0D', None),
    'Manus': ('#0D0D0D', None),
    'X': ('#000000', None),
    'GitHub': ('#181717', 'hull:#FFFFFF'),
    'Speedtest': ('#141526', None),
    'TikTok': ('#000000', None),
}


# ---------------------------------------------------------------- colour
def _lin(c: np.ndarray) -> np.ndarray:
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def luminance(rgb) -> np.ndarray:
    rgb = np.asarray(rgb, dtype=np.float64)
    lin = _lin(rgb)
    return lin[..., 0] * 0.2126 + lin[..., 1] * 0.7152 + lin[..., 2] * 0.0722


def contrast(l1, l2):
    hi, lo = np.maximum(l1, l2), np.minimum(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


L_LIGHT = [float(luminance(c)) for c in LIGHT_BGS]
L_DARK = [float(luminance(c)) for c in DARK_BGS]


# ---------------------------------------------------------------- sources
def svg_text(name: str, fill: str | None) -> str:
    path = ROOT / 'icons/sources/Muse-official.svg' if name == 'Muse' else VEC / f'{name}.svg'
    text = re.sub(r' style="[^"]*"', '', path.read_text())
    if fill:
        text = text.replace('currentColor', fill)
        head = text.split('>', 1)[0]
        if 'fill=' not in head:
            text = text.replace('<svg ', f'<svg fill="{fill}" ', 1)
        if fill.startswith('url(#ig)'):
            text = re.sub(r'(<svg[^>]*>)', r'\1' + INSTAGRAM_GRADIENT, text, count=1)
    return text


def fit(im: Image.Image, canvas: int) -> Image.Image:
    """Crop to the mark and centre it inside the margin, keeping aspect ratio."""
    im = im.crop(im.getchannel('A').getbbox())
    box = round(canvas * (1 - 2 * MARGIN))
    s = box / max(im.size)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.Resampling.LANCZOS)
    out = Image.new('RGBA', (canvas, canvas), (0, 0, 0, 0))
    out.alpha_composite(im, ((canvas - im.width) // 2, (canvas - im.height) // 2))
    return out


def vector_mark(name: str, fill: str | None, canvas: int) -> Image.Image:
    # Render oversize, then fit, so the mark is sharp at any canvas.
    png = cairosvg.svg2png(bytestring=svg_text(name, fill).encode(), output_width=canvas, output_height=canvas)
    return fit(Image.open(BytesIO(png)).convert('RGBA'), canvas)


def appstore_disc(rel: str, canvas: int) -> Image.Image:
    art = ImageOps.fit(Image.open(ROOT / rel).convert('RGBA'), (canvas, canvas), Image.Resampling.LANCZOS)
    inner = round(canvas * (1 - 2 * MARGIN))
    art = art.resize((inner, inner), Image.Resampling.LANCZOS)
    yy, xx = np.mgrid[:inner, :inner]
    r = inner / 2
    d = np.sqrt((xx + 0.5 - r) ** 2 + (yy + 0.5 - r) ** 2)
    mask = np.clip(r - d + 0.5, 0, 1)
    a = np.asarray(art).astype(np.float64)
    a[..., 3] *= mask
    out = Image.new('RGBA', (canvas, canvas), (0, 0, 0, 0))
    out.alpha_composite(Image.fromarray(a.astype(np.uint8)), ((canvas - inner) // 2,) * 2)
    return out


# ---------------------------------------------------------------- day/night
def convex_hull(mask: np.ndarray) -> np.ndarray:
    from scipy.spatial import ConvexHull
    ys, xs = np.nonzero(mask)
    pts = np.column_stack([xs, ys])
    hull = pts[ConvexHull(pts).vertices]
    img = Image.new('L', (mask.shape[1], mask.shape[0]), 0)
    ImageDraw.Draw(img).polygon([tuple(map(float, p)) for p in hull], fill=255)
    return np.asarray(img) > 127


def fill_cutouts(im: Image.Image, colour: str) -> Image.Image:
    """Paint the logo's cut-outs with the logo's real inner colour.

    'colour' fills enclosed holes; 'hull:colour' fills everything inside the
    mark's outer outline (for cut-outs that touch the rim, e.g. the GitHub cat).
    """
    a = np.asarray(im)
    solid = a[..., 3] > 127
    if colour.startswith('hull:'):
        colour = colour[5:]
        holes = convex_hull(solid) & ~solid
    else:
        holes = ndimage.binary_fill_holes(solid) & ~solid
    rgb = tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))
    layer = np.zeros_like(a)
    layer[holes] = (*rgb, 255)
    # Grow by 1 px under the mark so the anti-aliased seam has no gap.
    grown = ndimage.binary_dilation(holes, iterations=2) & (a[..., 3] > 0)
    layer[grown] = (*rgb, 255)
    base = Image.fromarray(layer)
    base.alpha_composite(im)
    return base


def downsample(im: Image.Image, size: int) -> Image.Image:
    # Resize in premultiplied space so transparent pixels never bleed colour.
    return im.convert('RGBa').resize((size, size), Image.Resampling.LANCZOS).convert('RGBA')


def plate_mark(name: str, canvas: int) -> Image.Image:
    fill, cutout = PLATE_APPS[name]
    inner = round(canvas * (1 - 2 * MARGIN))
    mark = vector_mark(name, fill, canvas)
    if cutout:
        mark = fill_cutouts(mark, cutout)
    mark = mark.crop(mark.getchannel('A').getbbox())
    box = round(inner * PLATE_MARK)
    s = box / max(mark.size)
    mark = mark.resize((max(1, round(mark.width * s)), max(1, round(mark.height * s))), Image.Resampling.LANCZOS)
    yy, xx = np.mgrid[:canvas, :canvas]
    r = inner / 2
    d = np.sqrt((xx + 0.5 - canvas / 2) ** 2 + (yy + 0.5 - canvas / 2) ** 2)
    disc = np.zeros((canvas, canvas, 4), np.uint8)
    disc[..., :3] = tuple(int(PLATE[i:i + 2], 16) for i in (1, 3, 5))
    disc[..., 3] = (np.clip(r - d + 0.5, 0, 1) * 255).astype(np.uint8)
    out = Image.fromarray(disc)
    out.alpha_composite(mark, ((canvas - mark.width) // 2, (canvas - mark.height) // 2))
    return out


def build(name: str, size: int, ss: int, plate: bool = False) -> Image.Image:
    canvas = size * ss
    if plate:
        return downsample(plate_mark(name, canvas), size)
    kind, src, cutout = APPS[name]
    im = vector_mark(name, src, canvas) if kind == 'vector' else appstore_disc(src, canvas)
    if cutout:
        im = fill_cutouts(im, cutout)
    return downsample(im, size)


def qx_path(name: str, plate: bool = False) -> Path:
    return QX_DIR / f'{name}-uni-{VERSION}{"p" if plate else ""}.png'


def clash_path(name: str, plate: bool = False) -> Path:
    return CLASH_DIR / f'{name}-uni-{VERSION}{"p" if plate else ""}.png'


def variants():
    """(name, plate) for every file this script owns."""
    return [(n, False) for n in APPS] + [(n, True) for n in PLATE_APPS]


def main() -> None:
    QX_DIR.mkdir(parents=True, exist_ok=True)
    CLASH_DIR.mkdir(parents=True, exist_ok=True)
    for name, plate in variants():
        build(name, 108, 8, plate).save(qx_path(name, plate), optimize=True)
        build(name, 512, 4, plate).save(clash_path(name, plate), optimize=True)
        print(f'{name}{" (backplate)" if plate else ""}: QX 108 (8x) + Clash 512 (4x)')


if __name__ == '__main__':
    main()
