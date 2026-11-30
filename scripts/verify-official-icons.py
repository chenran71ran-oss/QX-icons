#!/usr/bin/env python3
"""Verify that brand icons are the official artwork, unmodified.

Offline (always):
  1. identity   App Store metadata matches the pinned app (trackId + developer),
                so a lookup can never silently swap in another app's icon.
  2. derivation Every QX circle / Clash mark is a faithful render of its stored
                official source (App Store artwork or pinned vector).
  3. lock       Vector sources match the SHA-256 recorded in official-lock.json.
  4. shape      Hand-made theme variants (glyph, solid, contrast, ...) keep the
                official silhouette and are not mislabelled as another brand.
  5. mirrors    Utility mirror downloads did not fail (upstream moved / 404).

Online (--online, run in GitHub Actions where Apple is reachable):
  6. Apple      Live lookup: same trackId / developer; local artwork matches the
                current App Store artwork (a mismatch is reported as drift).
  7. upstream   Pinned SVG URLs still serve exactly the locked bytes.

    python scripts/verify-official-icons.py
    python scripts/verify-official-icons.py --online
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
import urllib.request
from io import BytesIO
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
VECTOR = ROOT / 'icons/sources/clash-transparent'
LOCK = ROOT / 'icons/sources/official-lock.json'

# Pinned identities. trackId is permanent on the App Store; the developer name
# guards against a wrong ID being typed in. Update deliberately, never blindly.
APP_STORE = {
    # name: (trackId, developer, meta file)
    'ChatGPT': (6448311069, 'OpenAI OpCo, LLC', 'appstore'),
    'Claude': (6473753684, 'Anthropic PBC', 'appstore'),
    'Gemini': (6477489729, 'Google LLC', 'appstore'),
    'Google': (284815942, 'Google LLC', 'appstore'),
    'X': (333903271, 'X Corp.', 'appstore'),
    'Telegram': (686449807, 'Telegram FZ-LLC', 'appstore'),
    'Instagram': (389801252, 'Instagram, Inc.', 'appstore'),
    'Reddit': (1064216828, 'REDDIT, INC.', 'appstore'),
    'GitHub': (1477376905, 'GitHub', 'appstore'),
    'TikTok': (835599320, 'TIKTOK PTE. LTD.', 'appstore'),
    'Emby': (992180193, 'Embi LLC', 'appstore'),
    'Speedtest': (300704847, 'Ookla', 'appstore'),
    'GlobalSpeed': (1668623776, 'China Academy of Telecommunication Research of MIIT', 'appstore'),
    'Spotify': (324684580, 'Spotify', 'appstore'),
    'Netflix': (363590051, 'Netflix, Inc.', 'appstore'),
    'Muse': (6760173601, 'Meta Platforms, Inc.', 'ai'),
    'Manus': (6740909540, 'BUTTERFLY EFFECT PTE. LTD.', 'ai'),
    'Grok': (6670324846, 'X Corp.', 'ai'),
    'Cue': (6808613358, 'BUTTERFLY EFFECT PTE. LTD.', 'ai'),
    'GrokBot': (6794501026, 'X Corp.', 'ai'),
}
META = {'appstore': ROOT / 'icons/apps/appstore-meta.json', 'ai': ROOT / 'icons/apps/ai-appstore-meta.json'}

# Marks with an official vector source (silhouette reference for variants).
VECTOR_MARKS = ['ChatGPT', 'Claude', 'Gemini', 'Manus', 'Grok', 'Google', 'Emby', 'Speedtest',
                'Spotify', 'X', 'Telegram', 'Instagram', 'GitHub', 'Reddit', 'Netflix', 'TikTok', 'Muse']
VARIANT_DIRS = ['glyph', 'solid', 'white', 'black', 'day-night', 'v14', 'contrast', 'brand', 'compact', 'rounded']
# Day/night universal set: official shape is checked on the Clash 512 files
# (enough resolution for thin details); each QX 108 file is required by
# check-universal.py to match its Clash twin, so it inherits the result.
UNIVERSAL_DIRS = [ROOT / 'icons/clash/universal']

SHAPE_PASS = 0.90       # IoU with the official silhouette (after weight tolerance)
WEIGHT_DOWN = 2         # allowed thinning, px at the icon's own size
WEIGHT_UP = 4           # allowed thickening / added outline (universal icons add ~3 px)
DERIVE_MEAN = 2.0       # mean |Δ| per channel (0-255) for re-derived renders
DERIVE_P99 = 32         # 99th percentile |Δ|

# Accepted deviations: path -> reason. Remove when fixed; --strict ignores it.
KNOWN = {
    # (none at the moment)
}


class Result:
    def __init__(self, strict: bool):
        self.strict, self.errors, self.warnings, self.ok, self.known = strict, [], [], [], []

    def error(self, path: str, msg: str) -> None:
        if path in KNOWN and not self.strict:
            self.known.append(f'{path}: {msg} — 已登记：{KNOWN[path]}')
        else:
            self.errors.append(f'{path}: {msg}')


# ---------------------------------------------------------------- helpers
def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={'User-Agent': 'QX-icons-verify/1.0'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def rgba(path: Path) -> Image.Image:
    with Image.open(path) as im:
        return im.convert('RGBA')


def diff(a: Image.Image, b: Image.Image) -> tuple[float, float]:
    """Mean and p99 of |Δ| on premultiplied RGBA (transparent RGB is ignored)."""
    def pm(im):
        x = np.asarray(im.convert('RGBA'), dtype=np.float32)
        x[..., :3] *= x[..., 3:4] / 255
        return x
    d = np.abs(pm(a) - pm(b))
    return float(d.mean()), float(np.percentile(d, 99))


def circle_from(src: Image.Image, inset: tuple[int, int, int, int], size: int = 108) -> Image.Image:
    im = ImageOps.fit(src.convert('RGBA'), (size, size), method=Image.Resampling.LANCZOS)
    mask = Image.new('L', (size * 4, size * 4), 0)
    ImageDraw.Draw(mask).ellipse(inset, fill=255)
    mask = mask.resize((size, size), Image.Resampling.LANCZOS)
    im.putalpha(ImageChops.multiply(im.getchannel('A'), mask))
    return im


SYNC_INSET = (20, 20, 432 - 20 - 1, 432 - 20 - 1)   # sync-icons.yml qx_png (pad 5 @ 4x)
AI_INSET = (20, 20, 411, 411)                        # sync-ai-icons.py


def load_script(stem: str):
    """Import a sibling script (hyphenated name) to reuse its exact render code."""
    path = ROOT / 'scripts' / f'{stem}.py'
    spec = importlib.util.spec_from_file_location(stem.replace('-', '_'), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def svg_source(name: str) -> Path:
    return ROOT / 'icons/sources/Muse-official.svg' if name == 'Muse' else VECTOR / f'{name}.svg'


def svg_alpha(name: str, px: int = 256) -> np.ndarray:
    """Official mark as a float alpha map (0-255)."""
    text = re.sub(r' style="[^"]*"', '', svg_source(name).read_text()).replace('currentColor', '#000')
    if 'fill=' not in text.split('>', 1)[0]:
        text = text.replace('<svg ', '<svg fill="#000" ', 1)
    png = cairosvg.svg2png(bytestring=text.encode(), output_width=px, output_height=px)
    return np.asarray(Image.open(BytesIO(png)).convert('RGBA'))[..., 3].astype(np.float32)


def fill_holes(m: np.ndarray) -> np.ndarray:
    im = Image.fromarray(np.pad((~m).astype(np.uint8) * 255, 1, constant_values=255)).copy()
    ImageDraw.floodfill(im, (0, 0), 0)
    return m | (np.asarray(im)[1:-1, 1:-1] > 0)


def moments(m: np.ndarray) -> tuple[float, float, float]:
    ys, xs = np.nonzero(m)
    cx, cy = xs.mean(), ys.mean()
    return cx, cy, float(np.sqrt(((xs - cx) ** 2 + (ys - cy) ** 2).mean()))


def references(name: str) -> list[tuple[str, str, np.ndarray]]:
    """Official silhouette, plus its cut-outs (e.g. Spotify bars, Telegram plane).

    Each entry is (name, layer, 256 px alpha) — the alpha is only used to
    measure position and size; the comparison raster is re-rendered by cairo
    at the candidate's own scale.
    """
    alpha = svg_alpha(name)
    solid = alpha > 127
    holes = fill_holes(solid) & ~solid
    refs = [(name, 'solid', alpha)]
    if holes.sum() > solid.sum() * 0.15:
        refs.append((name, 'holes', holes.astype(np.float32) * 255))
    return refs


def candidates(path: Path) -> list[np.ndarray]:
    """Possible 'mark' layers of a themed icon: alpha, dark, light, coloured, non-tile."""
    im = rgba(path)
    if im.width > 216:   # judge large (Clash 512) files at 216 px: detailed enough, still fast
        im = im.convert('RGBa').resize((216, 216), Image.Resampling.LANCZOS).convert('RGBA')
    a = np.asarray(im).astype(int)
    vis = a[..., 3] > 127
    rgb = a[..., :3]
    lum = (rgb * [299, 587, 114]).sum(-1) / 1000
    sat = rgb.max(-1) - rgb.min(-1)
    layers = [vis]
    layers += [vis & (lum < 110), vis & (lum >= 150), vis & (sat > 60),
               vis & ~((lum >= 225) & (sat < 30)),   # strip a white outline (contrast)
               vis & ~((lum < 40) & (sat < 30))]     # strip a black outline
    if vis.any():
        cols, counts = np.unique(rgb[vis] // 16, axis=0, return_counts=True)
        dominant = cols[counts.argmax()] * 16 + 8
        layers.append(vis & (np.abs(rgb - dominant).sum(-1) > 90))
        layers.append(vis & (np.abs(rgb - dominant).sum(-1) <= 20))   # the main fill alone
    # Outlines (universal icons, contrast theme) thicken the silhouette; eroded
    # copies strip a uniform outline so the mark itself can be compared.
    inside = ndimage.distance_transform_edt(vis)
    layers += [inside > w for w in (2.0, 3.24, 4.5)]   # 3.24 px = universal outline at 108
    return [layer for layer in layers
            if layer.sum() > max(30, vis.sum() * 0.05) and not is_tile(layer)]


def is_tile(m: np.ndarray) -> bool:
    """A background tile: large and (rounded-)square, i.e. fills its bounding box.

    A disc fills ~79 % of its box, a rounded-square tile ~95 %; so full-size
    circular logos (Spotify, Telegram) are kept as candidate marks.
    """
    ys, xs = np.nonzero(m)
    box = (ys.max() - ys.min() + 1) * (xs.max() - xs.min() + 1)
    return box > 0.6 * m.size and m.sum() / box > 0.9


_RENDER_CACHE: dict = {}


def render_at(name: str, layer: str, px: int) -> Image.Image:
    """Official mark rendered by cairo at px×px (same rasteriser as the icons)."""
    key = (name, layer, px)
    if key not in _RENDER_CACHE:
        alpha = svg_alpha(name, px)
        if layer == 'holes':
            solid = alpha > 127
            alpha = (fill_holes(solid) & ~solid).astype(np.float32) * 255
        _RENDER_CACHE[key] = Image.fromarray(alpha.astype(np.float32))
    return _RENDER_CACHE[key]


def rasterise_like(ref, cand: np.ndarray, scale: float = 1.0,
                   shift: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
    """Render the official mark at the candidate's size and position, on its pixel grid.

    Thin details fade exactly as they do in a real 108 px icon, so the
    comparison measures geometry rather than resolution loss. Position and
    size start from image moments; `scale` / `shift` refine them (faded thin
    strokes bias the moments slightly).
    """
    name, layer, ref_alpha = ref
    rcx, rcy, rr = moments(ref_alpha > 127)
    ccx, ccy, cr = moments(cand)
    px = max(8, round(ref_alpha.shape[0] * cr / rr * scale))
    k = px / ref_alpha.shape[0]
    small = render_at(name, layer, px)
    dx, dy = ccx - rcx * k + shift[0], ccy - rcy * k + shift[1]
    h, w = cand.shape
    out = small.transform((w, h), Image.Transform.AFFINE, (1, 0, -dx, 0, 1, -dy),
                          resample=Image.Resampling.BILINEAR)
    return np.asarray(out) > 127


def morph(m: np.ndarray, k: int) -> np.ndarray:
    if k == 0:
        return m
    im = Image.fromarray(m.astype(np.uint8) * 255).copy()
    f = ImageFilter.MaxFilter(2 * abs(k) + 1) if k > 0 else ImageFilter.MinFilter(2 * abs(k) + 1)
    return np.asarray(im.filter(f)) > 127


def iou(a: np.ndarray, b: np.ndarray) -> float:
    return float((a & b).sum() / max(1, (a | b).sum()))


SCALES = (0.95, 0.975, 1.0, 1.025, 1.05)
SHIFTS = [(0, 0), (-0.5, 0), (0.5, 0), (0, -0.5), (0, 0.5)]


def shape_score(cands, refs, refine: bool = True) -> tuple[float, int]:
    """Best IoU over mark layers, references, fit refinement and stroke weight."""
    best = (0.0, 0)
    for c in cands:
        for r in refs:
            # 1) refine size / sub-pixel position at the original weight
            fit = max(((iou(c, rasterise_like(r, c, s, sh)), s, sh)
                       for s in (SCALES if refine else (1.0,))
                       for sh in (SHIFTS if refine else [(0, 0)])), key=lambda x: x[0])
            native = rasterise_like(r, c, fit[1], fit[2])
            # 2) tolerate an intentional stroke-weight change
            for k in range(-WEIGHT_DOWN, WEIGHT_UP + 1):
                v = iou(c, morph(native, k))
                if v > best[0]:
                    best = (v, k)
    return best


# ---------------------------------------------------------------- checks
def check_identity(res: Result) -> dict:
    metas = {k: json.loads(p.read_text(encoding='utf-8')) for k, p in META.items()}
    for name, (track, dev, which) in APP_STORE.items():
        item = metas[which]['apps'].get(name)
        where = META[which].relative_to(ROOT).as_posix()
        if not item:
            res.error(where, f'缺少 {name} 的 App Store 元数据')
            continue
        if item.get('trackId') != track:
            res.error(where, f'{name} trackId={item.get("trackId")}，应为 {track}（可能拿到了别的 App）')
        if item.get('sellerName') != dev:
            res.error(where, f'{name} 开发者为「{item.get("sellerName")}」，应为「{dev}」')
        art = item.get('artworkUrl512', '')
        if not art.startswith('https://') or 'mzstatic.com' not in art:
            res.error(where, f'{name} artwork 不是 Apple CDN 地址：{art}')
    res.ok.append(f'身份：{len(APP_STORE)} 个 App 的 trackId 与开发者均与固定值一致')
    for k, m in metas.items():
        errs = m.get('utility_errors') or {}
        for f, e in errs.items():
            res.error(f'icons/utility/{f}', f'上游镜像下载失败（{e}），本地为旧副本；上游可能已改路径')
    return metas


def check_derivation(res: Result) -> None:
    n = 0
    for name, (_, _, which) in APP_STORE.items():
        if name == 'Muse':
            continue  # rendered from the official SVG, checked below
        src = ROOT / 'icons/apps' / (f'{name}.png' if which == 'ai' else f'{name}.jpg')
        inset = AI_INSET if which == 'ai' else SYNC_INSET
        expected = circle_from(rgba(src), inset)
        for fn in (f'{name}.png', f'{name}-circle-v2.png'):
            p = ROOT / 'icons/qx/apps' / fn
            if not p.exists():
                res.error(p.relative_to(ROOT).as_posix(), '缺少 QX 圆形图标')
                continue
            mean, p99 = diff(rgba(p), expected)
            n += 1
            if mean > DERIVE_MEAN or p99 > DERIVE_P99:
                res.error(p.relative_to(ROOT).as_posix(),
                          f'与官方 App Store 源图不一致（平均差 {mean:.1f}，p99 {p99:.0f}）：被手改或未同步')
    # Muse from the official SVG.
    want = load_script('render-muse-icon').render(108, True)
    for fn in ('Muse.png', 'Muse-circle-v2.png', 'Muse-circle-v3.png'):
        p = ROOT / 'icons/qx/apps' / fn
        mean, p99 = diff(rgba(p), want)
        n += 1
        if mean > DERIVE_MEAN or p99 > DERIVE_P99:
            res.error(p.relative_to(ROOT).as_posix(), f'与 Muse 官方 SVG 渲染不一致（平均差 {mean:.1f}）')
    # Clash transparent marks from pinned vectors.
    gen = load_script('generate-clash-transparent-icons')
    expected = {}
    for name in gen.NAMES:
        expected[f'{name}-transparent-v1.png'] = gen.render(name)
    for name in ['ChatGPT', 'Manus', 'Grok']:
        expected[f'light/{name}-transparent-v1.png'] = gen.render(name, light=True)
    expected['ChatGPT-transparent-v2.png'] = gen.render('ChatGPT')
    expected['light/ChatGPT-transparent-v2.png'] = gen.render('ChatGPT', light=True)
    for name, spec_ in json.loads(gen.APP_MANIFEST.read_text())['icons'].items():
        text = (ROOT / spec_['file']).read_text()
        fill = spec_['color']
        if name == 'Instagram':
            text = text.replace('</title>', '</title><defs><linearGradient id="instagram-brand" x1="0" y1="1" x2="1" y2="0"><stop stop-color="#FEDA75"/><stop offset=".3" stop-color="#FA7E1E"/><stop offset=".55" stop-color="#D62976"/><stop offset=".8" stop-color="#962FBF"/><stop offset="1" stop-color="#4F5BD5"/></linearGradient></defs>')
            fill = 'url(#instagram-brand)'
        text = text.replace('<svg ', f'<svg fill="{fill}" ', 1)
        expected[f'{name}-transparent-v1.png'] = gen.export(text)
        if spec_.get('light_color'):
            expected[f'light/{name}-transparent-v1.png'] = gen.export(
                text.replace(f'fill="{fill}"', f'fill="{spec_["light_color"]}"', 1))
    for name in ['ChatGPT', 'Manus', 'Grok', 'GitHub', 'X', 'Speedtest', 'TikTok']:
        v = 'v2' if name == 'ChatGPT' else 'v1'
        expected[f'{name}-light-v3.png'] = expected[f'light/{name}-transparent-{v}.png']
    for rel, want in expected.items():
        p = ROOT / 'icons/clash/apps' / rel
        if not p.exists():
            res.error(p.relative_to(ROOT).as_posix(), '缺少 Clash 透明标志')
            continue
        mean, p99 = diff(rgba(p), want)
        n += 1
        if mean > DERIVE_MEAN or p99 > DERIVE_P99:
            res.error(p.relative_to(ROOT).as_posix(), f'与官方矢量渲染不一致（平均差 {mean:.1f}，p99 {p99:.0f}）')
    res.ok.append(f'派生：{n} 个 QX 圆形 / Clash 标志与官方源逐像素复核')


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def lock_entries() -> dict:
    entries = {}
    for manifest in (VECTOR / 'sources.json', VECTOR / 'apps-sources.json'):
        for name, spec in json.loads(manifest.read_text())['icons'].items():
            entries[spec['file']] = spec['url']
    muse = json.loads((ROOT / 'icons/sources/Muse-source.json').read_text())
    entries['icons/sources/Muse-official.svg'] = muse['source']
    return entries


def check_lock(res: Result, write: bool) -> None:
    entries = lock_entries()
    if write:
        LOCK.write_text(json.dumps({f: {'url': u, 'sha256': sha256(ROOT / f)} for f, u in sorted(entries.items())},
                                   indent=2) + '\n')
        print(f'wrote {LOCK.relative_to(ROOT)}')
    lock = json.loads(LOCK.read_text())
    for f in entries:
        if f not in lock:
            res.error(f, '不在 official-lock.json 中（运行 --update-lock 前先核对来源）')
        elif sha256(ROOT / f) != lock[f]['sha256']:
            res.error(f, '内容与锁定的官方源 SHA-256 不一致：矢量源被修改过')
    res.ok.append(f'锁定：{len(entries)} 个官方矢量源 SHA-256 一致')


def check_shapes(res: Result) -> None:
    refs = {n: references(n) for n in VECTOR_MARKS}
    n = 0
    for folder in [ROOT / 'icons/qx' / d for d in VARIANT_DIRS] + UNIVERSAL_DIRS:
        for p in sorted(folder.glob('*.png')):
            name = p.stem.split('-uni-')[0]
            if name not in refs:
                continue
            rel = p.relative_to(ROOT).as_posix()
            c = candidates(p)
            own, k = shape_score(c, refs[name])
            # Mislabel test per layer: use the layer that best tells this brand
            # apart (e.g. Spotify bars vs Telegram plane inside identical discs).
            margins = []
            for layer in c:
                mine = shape_score([layer], refs[name], refine=False)[0]
                other = max((shape_score([layer], refs[m], refine=False)[0], m)
                            for m in VECTOR_MARKS if m != name)
                margins.append((mine - other[0], other))
            best_margin = max(m for m, _ in margins)
            worst_margin, (rival_score, rival) = min(margins, key=lambda x: x[0])
            # Mislabelled: some layer clearly prefers another brand and no
            # layer clearly prefers this one.
            mislabelled = best_margin <= 0.05 and worst_margin < -0.05
            n += 1
            if own < SHAPE_PASS:
                res.error(rel, f'与官方 {name} 图形吻合度 {own:.2f} < {SHAPE_PASS}：不是官方造型（重绘 / 变形）')
            elif mislabelled:
                res.error(rel, f'更像 {rival}（{rival_score:.2f}）而非 {name}（{own:.2f}）：疑似放错文件')
            elif k:
                res.warnings.append(f'{rel}: 造型官方，线宽调整 {k:+d}px（吻合度 {own:.2f}）')
    res.ok.append(f'造型：{n} 个主题变体与官方矢量轮廓比对')


def check_online(res: Result, metas: dict) -> None:
    for name, (track, dev, which) in APP_STORE.items():
        try:
            data = json.loads(get(f'https://itunes.apple.com/lookup?id={track}&country=us'))
        except Exception as e:  # noqa: BLE001
            res.errors.append(f'App Store {name}: 查询失败 {e}')
            continue
        if not data.get('results'):
            res.errors.append(f'App Store {name}: trackId {track} 已下架或不存在')
            continue
        item = data['results'][0]
        if item.get('sellerName') != dev:
            res.errors.append(f'App Store {name}: 开发者变为「{item.get("sellerName")}」，需人工确认')
        art = item.get('artworkUrl512') or item.get('artworkUrl100')
        if name == 'Muse':
            continue  # QX/Clash use the official SVG, not App Store artwork
        live = Image.open(BytesIO(get(art))).convert('RGBA')
        live = ImageOps.fit(live, (512, 512), method=Image.Resampling.LANCZOS)
        local = rgba(ROOT / 'icons/apps' / (f'{name}.png' if which == 'ai' else f'{name}.jpg')).resize((512, 512))
        mean, _ = diff(local, live)
        if mean > 4:
            res.warnings.append(f'App Store {name}: 官方图标已更新（平均差 {mean:.1f}），下次周同步会刷新')
    res.ok.append('在线：App Store 实时身份与 artwork 已核对')
    lock = json.loads(LOCK.read_text())
    for f, spec in lock.items():
        try:
            data = get(spec['url'])
        except Exception as e:  # noqa: BLE001
            res.warnings.append(f'{f}: 上游无法访问（{e}）')
            continue
        if hashlib.sha256(data).hexdigest() != spec['sha256']:
            # Muse's URL is not commit-pinned, so it may legitimately change.
            msg = f'{f}: 上游内容与锁定版本不同'
            (res.warnings if 'muse.ai' in spec['url'] else res.errors).append(msg)
    res.ok.append(f'在线：{len(lock)} 个上游矢量源已比对')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--online', action='store_true')
    ap.add_argument('--strict', action='store_true')
    ap.add_argument('--update-lock', action='store_true', help='rewrite official-lock.json from local files')
    args = ap.parse_args()
    res = Result(args.strict)
    metas = check_identity(res)
    check_lock(res, args.update_lock)
    check_derivation(res)
    check_shapes(res)
    if args.online:
        check_online(res, metas)
    for line in res.ok:
        print('✓', line)
    for line in res.known:
        print('·', line)
    for line in res.warnings:
        print('!', line)
    for line in res.errors:
        print('✗', line)
    print(f'\n官方图标校验：{len(res.errors)} 个错误，{len(res.warnings)} 个提示')
    return 1 if res.errors else 0


if __name__ == '__main__':
    sys.exit(main())
