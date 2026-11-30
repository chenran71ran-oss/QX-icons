#!/usr/bin/env python3
"""Build one day/night "universal" icon per app, for QX and Clash, from one source.

Outputs (new versioned names so QX / Clash Verge never show a cached old file):
    icons/qx/universal/<Name>-uni-v1.png      108x108, rendered at 8x (864 px)
    icons/clash/universal/<Name>-uni-v1.png   512x512, rendered at 4x (2048 px)

Both sizes come from the same render function, so the style is identical.

Source per app:
  - official vector (locked in icons/sources/official-lock.json), or
  - App Store artwork as fallback (Cue, GrokBot, GlobalSpeed), shown as a disc.

Day/night rule (one file works on light and dark backgrounds):
  - official colours are kept;
  - cut-outs that are white / black in the real logo are filled (e.g. the
    Telegram plane, the GitHub cat), so the logo never takes the panel colour;
  - an outline is added only where a fill lacks contrast with a background:
      fill too dark for dark panels   -> light outline (#F5F7FA)
      fill too light for light panels -> same-hue mid-tone outline, which
                                         clears 3:1 on light and dark panels
  - monochrome marks (ChatGPT, X, GitHub, Grok, Manus, Speedtest, TikTok body)
    therefore become "dark mark + light outline".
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
VERSION = 'v1'
QX_DIR = ROOT / 'icons/qx/universal'
CLASH_DIR = ROOT / 'icons/clash/universal'

# Backgrounds every icon must work on (worst cases of iOS / Clash panels).
LIGHT_BGS = ((255, 255, 255), (242, 242, 247))
DARK_BGS = ((0, 0, 0), (44, 44, 46))
MIN_CONTRAST = 3.0                    # WCAG 2.x non-text contrast
LIGHT_RING = (245, 247, 250)

OUTLINE = 0.030                       # outline width, fraction of canvas
MARGIN = 0.048                        # mark inset, fraction of canvas (room for outline)

MONO = '#0D0D0D'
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
    'GitHub': ('vector', '#181717', 'hull:#FFFFFF'),   # cat reaches the rim: fill inside the disc
    'Instagram': ('vector', 'url(#ig)', None),
    'Netflix': ('vector', '#E50914', None),
    'Reddit': ('vector', '#FF4500', '#FFFFFF'),
    'Speedtest': ('vector', '#141526', None),
    'Spotify': ('vector', '#1ED760', '#121212'),
    'Telegram': ('vector', '#26A5E4', '#FFFFFF'),
    'TikTok': ('vector', '#000000', None),
    'X': ('vector', '#000000', None),
    'YouTube': ('vector', '#FF0000', '#FFFFFF'),
    'Cue': ('appstore', 'icons/apps/Cue.png', None),
    'GrokBot': ('appstore', 'icons/apps/GrokBot.png', None),
    'GlobalSpeed': ('appstore', 'icons/apps/GlobalSpeed.jpg', None),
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


def weak(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per pixel: fill lacks contrast on (dark panels, light panels)."""
    lum = luminance(rgb)
    weak_dark = np.min([contrast(lum, l) for l in L_DARK], axis=0) < MIN_CONTRAST
    weak_light = np.min([contrast(lum, l) for l in L_LIGHT], axis=0) < MIN_CONTRAST
    return weak_dark, weak_light


def mid_shade(rgb: np.ndarray) -> np.ndarray:
    """Same hue at a luminance that clears 3:1 on every light AND dark panel.

    With panels #FFFFFF/#F2F2F7 and #000000/#2C2C2E the window is roughly
    L = 0.18-0.26; aim for its geometric middle.
    """
    hi = (min(L_LIGHT) + 0.05) / MIN_CONTRAST - 0.05
    lo = MIN_CONTRAST * (max(L_DARK) + 0.05) - 0.05
    target = float(np.sqrt((lo + 0.05) * (hi + 0.05)) - 0.05)
    base = np.clip(np.asarray(rgb, dtype=np.float64), 1, 255)
    a, b = 0.0, 255.0 / base.max()            # scale the colour (keeps the hue)
    for _ in range(40):
        k = (a + b) / 2
        (a, b) = (k, b) if luminance(base * k) < target else (a, k)
    shade = base * ((a + b) / 2)
    if luminance(shade) < target - 0.01:       # too dark even at full brightness: mix in white
        w0, w1 = 0.0, 1.0
        for _ in range(40):
            w = (w0 + w1) / 2
            (w0, w1) = (w, w1) if luminance(shade + (255 - shade) * w) < target else (w0, w)
        shade = shade + (255 - shade) * ((w0 + w1) / 2)
    return shade


NEED = 0.15   # share of a shape's edge that must be weak before it gets an outline


def add_outline(im: Image.Image) -> Image.Image:
    """Outline each separate shape uniformly (never patchy along a gradient).

    edge too dark for dark panels only -> light outline #F5F7FA
                                          (dark mark + light outline)
    edge too light for light panels     -> same-hue mid-tone outline that
    (alone or mixed, e.g. gradients)       clears 3:1 on light AND dark panels
    """
    canvas = im.width
    width = OUTLINE * canvas
    a = np.asarray(im).astype(np.float64)
    solid = a[..., 3] > 127
    labels, count = ndimage.label(solid, structure=np.ones((3, 3)))
    dist, (iy, ix) = ndimage.distance_transform_edt(~solid, return_indices=True)
    owner = labels[iy, ix]
    edge = (~solid) & (dist <= width + 0.5)
    ring = np.zeros_like(a)
    for comp in range(1, count + 1):
        zone = edge & (owner == comp)
        if not zone.any():
            continue
        colours = a[iy[zone], ix[zone], :3]
        wd, wl = weak(colours)
        if wl.mean() >= NEED:
            colour = mid_shade(np.median(colours[wl], axis=0))
        elif wd.mean() >= NEED:
            colour = np.array(LIGHT_RING, dtype=np.float64)
        else:
            continue
        ring[zone, :3] = colour
        ring[zone, 3] = np.clip(width + 0.5 - dist[zone], 0, 1) * 255
    out = Image.fromarray(ring.astype(np.uint8))
    out.alpha_composite(im)
    return out


def downsample(im: Image.Image, size: int) -> Image.Image:
    # Resize in premultiplied space so transparent pixels never bleed colour.
    return im.convert('RGBa').resize((size, size), Image.Resampling.LANCZOS).convert('RGBA')


def build(name: str, size: int, ss: int) -> Image.Image:
    kind, src, cutout = APPS[name]
    canvas = size * ss
    im = vector_mark(name, src, canvas) if kind == 'vector' else appstore_disc(src, canvas)
    if cutout:
        im = fill_cutouts(im, cutout)
    return downsample(add_outline(im), size)


def qx_path(name: str) -> Path:
    return QX_DIR / f'{name}-uni-{VERSION}.png'


def clash_path(name: str) -> Path:
    return CLASH_DIR / f'{name}-uni-{VERSION}.png'


def main() -> None:
    QX_DIR.mkdir(parents=True, exist_ok=True)
    CLASH_DIR.mkdir(parents=True, exist_ok=True)
    for name in APPS:
        build(name, 108, 8).save(qx_path(name), optimize=True)
        build(name, 512, 4).save(clash_path(name), optimize=True)
        print(f'{name}: QX 108 (8x) + Clash 512 (4x)')


if __name__ == '__main__':
    main()
