"""Rebuild icons whose old sources were broken or too low-resolution.

- Liangxin: icons/subscriptions/Liangxin.png was a truncated PNG (CRC error in
  IDAT), so the QX policy icon rendered as an almost blank white disc.
- Emby-Reverse: the old source was 52x53 and the QX file was a 1254x1254,
  640 KB raster with jagged edges and stray pixels.

Both are now drawn from vector sources in icons/sources/repaired/ and exported
with the same circle geometry as the other QX policy icons.
"""
from io import BytesIO
from pathlib import Path

import cairosvg
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'icons/sources/repaired'
QX = 108
SCALE = 4
PAD = 5  # same inset as the QX circle mask in sync-icons.yml


def render(svg: Path, size: int) -> Image.Image:
    data = cairosvg.svg2png(url=str(svg), output_width=size, output_height=size)
    return Image.open(BytesIO(data)).convert('RGBA')


def circle_mask(size: int, pad: int) -> Image.Image:
    mask = Image.new('L', (size, size), 0)
    ImageDraw.Draw(mask).ellipse((pad, pad, size - pad - 1, size - pad - 1), fill=255)
    return mask


def qx_circle(svg: Path) -> Image.Image:
    big = QX * SCALE
    im = render(svg, big)
    im.putalpha(ImageChops.multiply(im.getchannel('A'), circle_mask(big, PAD * SCALE)))
    return im.resize((QX, QX), Image.Resampling.LANCZOS)


def save(im: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, format='PNG', optimize=True)
    print('wrote', path.relative_to(ROOT), im.size)


def main() -> None:
    liangxin = SRC / 'Liangxin.svg'
    # 432x432 source, like RackNerd / RackSmart; sync-icons.yml derives
    # qx/subscriptions/Liangxin.png and Liangxin-circle-v2.png from it.
    big = render(liangxin, 432 * SCALE)
    big.putalpha(ImageChops.multiply(big.getchannel('A'), circle_mask(432 * SCALE, 19 * SCALE)))
    save(big.resize((432, 432), Image.Resampling.LANCZOS), ROOT / 'icons/subscriptions/Liangxin.png')
    # New versioned name: QX caches by URL and the v2 URL has served the
    # broken image for months.
    circle = qx_circle(liangxin)
    for name in ('Liangxin.png', 'Liangxin-circle-v2.png', 'Liangxin-circle-v3.png'):
        save(circle, ROOT / 'icons/qx/subscriptions' / name)

    emby = SRC / 'Emby-Reverse.svg'
    big = render(emby, 512 * SCALE)
    big.putalpha(ImageChops.multiply(big.getchannel('A'), circle_mask(512 * SCALE, 24 * SCALE)))
    save(big.resize((512, 512), Image.Resampling.LANCZOS), ROOT / 'icons/apps/Emby-Reverse.png')
    save(qx_circle(emby), ROOT / 'icons/qx/apps/Emby-Reverse-circle.png')


if __name__ == '__main__':
    main()
