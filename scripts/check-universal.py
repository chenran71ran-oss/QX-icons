#!/usr/bin/env python3
"""Gate for the day/night universal icons (icons/qx/universal, icons/clash/universal).

1. contrast     Each icon is composited on 2 light and 2 dark panel colours.
                Along the icon's edge, a WCAG >= 3:1 boundary must be visible
                within a few pixels (the outline or the mark itself) for at
                least 90 % of the edge. Any failing background is an error.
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
EDGE_SHARE = 0.90          # share of the edge that must show a >= 3:1 boundary
CONSIST_MEAN = 3.0
CONSIST_P99 = 48


def composite(im: Image.Image, bg) -> np.ndarray:
    canvas = Image.new('RGBA', im.size, (*bg, 255))
    canvas.alpha_composite(im)
    return np.asarray(canvas.convert('RGB')).astype(np.float64)


def edge_visibility(im: Image.Image, bg) -> float:
    """Share of the icon's edge with a >= 3:1 boundary within reach."""
    size = im.width
    rgb = composite(im, bg)
    lum = build.luminance(rgb)
    # Contrast between pixels 2 apart bridges the 1 px anti-aliasing ramp.
    e = np.zeros_like(lum)
    for dy, dx in ((0, 2), (2, 0), (2, 2), (2, -2)):
        shifted = np.roll(np.roll(lum, dy, 0), dx, 1)
        e = np.maximum(e, build.contrast(lum, shifted))
    reach = max(3, round(size * 0.035)) * 2 + 1
    e = ndimage.maximum_filter(e, size=reach)
    figure = np.asarray(im)[..., 3] > 127
    edge = figure & ~ndimage.binary_erosion(figure)
    if not edge.any():
        return 0.0
    return float((e[edge] >= build.MIN_CONTRAST).mean())


def premul(im: Image.Image) -> np.ndarray:
    x = np.asarray(im.convert('RGBA')).astype(np.float64)
    x[..., :3] *= x[..., 3:4] / 255
    return x


def main() -> int:
    errors, rows = [], []
    expected = set()
    for name in build.APPS:
        qx, clash = build.qx_path(name), build.clash_path(name)
        expected |= {qx, clash}
        for p in (qx, clash):
            if not p.exists():
                errors.append(f'{p.relative_to(ROOT)}: 缺少文件（运行 scripts/build-universal-icons.py）')
        if not (qx.exists() and clash.exists()):
            continue
        qi, ci = Image.open(qx).convert('RGBA'), Image.open(clash).convert('RGBA')
        worst = []
        for label, im in (('QX', qi), ('Clash', ci)):
            for bg_name, bg in BACKGROUNDS.items():
                share = edge_visibility(im, bg)
                worst.append(share)
                if share < EDGE_SHARE:
                    errors.append(f'{label} {name}: {bg_name} 背景下只有 {share:.0%} 的边缘达到 3:1（要求 ≥ {EDGE_SHARE:.0%}）')
        small = ci.convert('RGBa').resize(qi.size, Image.Resampling.LANCZOS).convert('RGBA')
        d = np.abs(premul(small) - premul(qi))
        mean, p99 = float(d.mean()), float(np.percentile(d, 99))
        if mean > CONSIST_MEAN or p99 > CONSIST_P99:
            errors.append(f'{name}: Clash 版缩到 108 后与 QX 版样式不一致（平均差 {mean:.1f}，p99 {p99:.0f}）')
        rows.append(f'  {name:12} 边缘对比最差 {min(worst):.0%}   QX↔Clash 平均差 {mean:.2f}')
    for d in (build.QX_DIR, build.CLASH_DIR):
        for p in d.glob('*.png'):
            if p not in expected:
                errors.append(f'{p.relative_to(ROOT)}: 不在 build-universal-icons.py 的清单里')
    print('通用图标（白天/黑夜同一文件）')
    print('\n'.join(rows))
    for e in errors:
        print('✗', e)
    print(f'\n{len(build.APPS)} 个 App × QX/Clash × 4 种背景：{len(errors)} 个错误')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
