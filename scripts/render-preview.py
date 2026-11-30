#!/usr/bin/env python3
"""Render the light/dark review sheet for the universal icons.

    python scripts/render-preview.py   ->  docs/preview/universal-<version>.png

Per app: QX 108 on 2 light + 2 dark panels, Clash 512 (scaled to 108) on a
light and a dark panel, QX at its real on-screen size (~32 pt), and the
current QX circle icon for comparison.
"""
import importlib.util
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build', ROOT / 'scripts/build-universal-icons.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
OUT = ROOT / f'docs/preview/universal-{build.VERSION}.png'

CELL, LABEL, HEAD = 124, 150, 64
COLUMNS = [
    ('QX 浅 #FFF', 'qx', (255, 255, 255), 108),
    ('QX 浅 #F2F2F7', 'qx', (242, 242, 247), 108),
    ('QX 深 #000', 'qx', (0, 0, 0), 108),
    ('QX 深 #2C2C2E', 'qx', (44, 44, 46), 108),
    ('Clash 浅', 'clash', (255, 255, 255), 108),
    ('Clash 深', 'clash', (30, 30, 30), 108),
    ('实际尺寸 浅', 'qx', (255, 255, 255), 40),
    ('实际尺寸 深', 'qx', (0, 0, 0), 40),
    ('底板版 浅', 'plate', (255, 255, 255), 108),
    ('底板版 深', 'plate', (28, 28, 30), 108),
    ('现有 QX 圆形', 'old', (255, 255, 255), 108),
    ('现有 QX 圆形', 'old', (0, 0, 0), 108),
]


def font(size):
    for f in ('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
              '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'):
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def main() -> None:
    names = list(build.APPS)
    w = LABEL + CELL * len(COLUMNS)
    h = HEAD + CELL * len(names)
    sheet = Image.new('RGB', (w, h), (128, 128, 132))
    d = ImageDraw.Draw(sheet)
    f_head, f_name = font(15), font(19)
    for i, (title, *_rest) in enumerate(COLUMNS):
        d.text((LABEL + i * CELL + 6, 22), title, fill=(255, 255, 255), font=f_head)
    for r, name in enumerate(names):
        y = HEAD + r * CELL
        d.text((10, y + CELL // 2 - 12), name, fill=(255, 255, 255), font=f_name)
        qx = Image.open(build.qx_path(name)).convert('RGBA')
        clash = Image.open(build.clash_path(name)).convert('RGBA')
        plate_path = build.qx_path(name, plate=True)
        plate = Image.open(plate_path).convert('RGBA') if plate_path.exists() else None
        old_path = ROOT / 'icons/qx/apps' / f'{name}-circle-v2.png'
        old = Image.open(old_path).convert('RGBA') if old_path.exists() else None
        for c, (_, src, bg, size) in enumerate(COLUMNS):
            x = LABEL + c * CELL
            tile = Image.new('RGBA', (CELL - 4, CELL - 4), (*bg, 255))
            im = {'qx': qx, 'clash': clash, 'old': old, 'plate': plate}[src]
            if im is not None:
                im = im.convert('RGBa').resize((size, size), Image.Resampling.LANCZOS).convert('RGBA')
                tile.alpha_composite(im, ((tile.width - size) // 2, (tile.height - size) // 2))
            sheet.paste(tile.convert('RGB'), (x + 2, y + 2))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT, optimize=True)
    print('wrote', OUT.relative_to(ROOT), sheet.size)


if __name__ == '__main__':
    main()
