#!/usr/bin/env python3
"""Gate for the day/night universal icons (icons/qx/universal, icons/clash/universal).

1. legibility   Each icon is composited on 2 light and 2 dark panel colours.
                Along the mark's edge, a clear boundary must be visible within
                a few pixels for at least 90 % of the edge: WCAG contrast >= 3:1
                OR colour difference ΔE76 >= 25 (e.g. Spotify green on white is
                low in luminance contrast but plainly visible). Any failing
                background is an error. For backplate icons ("-uni-v2p") the
                mark is judged against its plate.
2. consistency  The Clash 512 file, scaled to 108, must look like the QX file
                (same source, same style) — premultiplied mean |Δ| <= 3.
3. coverage     Every app in build-universal-icons.py has both files; no strays.

Official shape, resolution and file size are checked by verify-official-icons.py
and check-icons.py.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build', ROOT / 'scripts/build-universal-icons.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

BACKGROUNDS = {
    '浅色 #FFFFFF': (255, 255, 255), '浅色 #F2F2F7': (242, 242, 247),
    '深色 #000000': (0, 0, 0), '深色 #2C2C2E': (44, 44, 46),
}
EDGE_SHARE = 0.90          # share of the edge that must show a clear boundary
MIN_DELTA_E = 25.0         # CIE76 colour difference counted as clearly visible
# App Store artwork discs keep Apple's soft gradients / glows inside, which we do
# not alter; their content is held to a lower bar.
ARTWORK_EDGE_SHARE = 0.60
CONSIST_MEAN = 3.0
CONSIST_P99 = 48


def composite(im: Image.Image, bg) -> np.ndarray:
    canvas = Image.new('RGBA', im.size, (*bg, 255))
    canvas.alpha_composite(im)
    return np.asarray(canvas.convert('RGB')).astype(np.float64)


def lab(rgb: np.ndarray) -> np.ndarray:
    lin = build._lin(rgb)
    xyz = lin @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def edge_visibility(im: Image.Image, bg, plate: bool = False, artwork: bool = False) -> float:
    """Share of the mark's edge with a clear boundary (3:1 or ΔE >= 25) within reach."""
    size = im.width
    rgb = composite(im, bg)
    lum = build.luminance(rgb)
    lb = lab(rgb)
    # Compare pixels 2 apart, which bridges the 1 px anti-aliasing ramp.
    ok = np.zeros(lum.shape, bool)
    for dy, dx in ((0, 2), (2, 0), (2, 2), (2, -2)):
        sl = np.roll(np.roll(lum, dy, 0), dx, 1)
        slb = np.roll(np.roll(lb, dy, 0), dx, 1)
        ok |= (build.contrast(lum, sl) >= build.MIN_CONTRAST) | \
              (np.sqrt(((lb - slb) ** 2).sum(-1)) >= MIN_DELTA_E)
    reach = max(3, round(size * 0.035)) * 2 + 1
    e = ndimage.maximum_filter(ok.astype(np.uint8), size=reach).astype(bool)
    a = np.asarray(im)
    figure = a[..., 3] > 127
    rim = np.zeros_like(figure)
    if plate or artwork:
        # Disc icons: judge the content against the disc, not the disc's rim
        # against the panel (a white disc on a white panel is fine, like any
        # App Store icon). Plate colour = backplate, or the artwork's rim colour.
        rim = figure & ~ndimage.binary_erosion(figure, iterations=max(2, reach // 2))
        if plate:
            plate_rgb = np.array([int(build.PLATE[i:i + 2], 16) for i in (1, 3, 5)])
        else:
            plate_rgb = np.median(a[rim][:, :3], axis=0)
        figure = figure & (np.abs(a[..., :3].astype(int) - plate_rgb).sum(-1) > 60)
    edge = figure & ~ndimage.binary_erosion(figure) & ~rim
    if not edge.any():
        return 0.0
    return float(e[edge].mean())


def premul(im: Image.Image) -> np.ndarray:
    x = np.asarray(im.convert('RGBA')).astype(np.float64)
    x[..., :3] *= x[..., 3:4] / 255
    return x


def main() -> int:
    errors, rows = [], []
    expected = set()
    for name, plate in build.variants():
        label = f'{name}{" 底板" if plate else ""}'
        qx, clash = build.qx_path(name, plate), build.clash_path(name, plate)
        expected |= {qx, clash}
        for p in (qx, clash):
            if not p.exists():
                errors.append(f'{p.relative_to(ROOT)}: 缺少文件（运行 scripts/build-universal-icons.py）')
        if not (qx.exists() and clash.exists()):
            continue
        qi, ci = Image.open(qx).convert('RGBA'), Image.open(clash).convert('RGBA')
        worst = []
        for client, im in (('QX', qi), ('Clash', ci)):
            for bg_name, bg in BACKGROUNDS.items():
                artwork = build.APPS[name][0] == 'appstore'
                need = ARTWORK_EDGE_SHARE if artwork else EDGE_SHARE
                share = edge_visibility(im, bg, plate, artwork)
                worst.append(share)
                if share < need:
                    errors.append(f'{client} {label}: {bg_name} 背景下只有 {share:.0%} 的边缘清晰可辨（要求 ≥ {need:.0%}）')
        small = ci.convert('RGBa').resize(qi.size, Image.Resampling.LANCZOS).convert('RGBA')
        d = np.abs(premul(small) - premul(qi))
        mean, p99 = float(d.mean()), float(np.percentile(d, 99))
        if mean > CONSIST_MEAN or p99 > CONSIST_P99:
            errors.append(f'{label}: Clash 版缩到 108 后与 QX 版样式不一致（平均差 {mean:.1f}，p99 {p99:.0f}）')
        rows.append(f'  {label:14} 边缘可辨最差 {min(worst):.0%}   QX↔Clash 平均差 {mean:.2f}')
    for d in (build.QX_DIR, build.CLASH_DIR):
        for p in d.glob('*.png'):
            if p not in expected:
                errors.append(f'{p.relative_to(ROOT)}: 不在 build-universal-icons.py 的清单里')
    print('通用图标（白天/黑夜同一文件）')
    print('\n'.join(rows))
    for e in errors:
        print('✗', e)
    print(f'\n{len(build.variants())} 个图标 × QX/Clash × 4 种背景：{len(errors)} 个错误')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
