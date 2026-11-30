#!/usr/bin/env python3
"""Strict quality gate for every icon in this repository.

Run:  python scripts/check-icons.py            # errors fail, known debt is listed
      python scripts/check-icons.py --strict   # known debt fails too
      python scripts/check-icons.py --json report.json

Rules are per directory (see RULES). Any problem not listed in KNOWN_ISSUES is
an error, so a new broken, blurry, oversized or mis-sized icon cannot land.
Standards are documented in docs/ICON-QUALITY.md.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageFile

# Never accept truncated files: the old Liangxin source was corrupt for months
# because the sync step enabled LOAD_TRUNCATED_IMAGES.
ImageFile.LOAD_TRUNCATED_IMAGES = False

ROOT = Path(__file__).resolve().parents[1]
ICONS = ROOT / 'icons'
KB = 1024


@dataclass
class Rule:
    formats: set[str]
    sizes: set[tuple[int, int]] | None = None   # exact allowed sizes
    min_side: int = 0                             # minimum for sources
    alpha: bool = False                           # needs transparency
    circle: bool = False                          # transparent corners, opaque centre
    mono_white: bool = False                      # QX server_remote template mask
    max_bytes: int = 64 * KB
    specks: bool = False                          # look for stray pixels
    min_coverage: float = 0.02                    # visible area / canvas


QX_POLICY = {(108, 108)}
QX_THEME = {(108, 108), (144, 144)}

# Longest prefix wins.
RULES: dict[str, Rule] = {
    'icons/qx/apps/': Rule({'PNG'}, QX_POLICY, alpha=True, circle=True, max_bytes=32 * KB, specks=True),
    'icons/qx/subscriptions/': Rule({'PNG'}, QX_POLICY, alpha=True, circle=True, max_bytes=32 * KB, specks=True),
    'icons/qx/proxy/': Rule({'PNG'}, {(144, 144)}, alpha=True, mono_white=True, max_bytes=16 * KB, specks=True),
    'icons/qx/utility/': Rule({'PNG'}, QX_POLICY, alpha=True, max_bytes=32 * KB, specks=True),
    'icons/qx/universal/': Rule({'PNG'}, QX_POLICY, alpha=True, max_bytes=32 * KB, specks=True),
    # On-device size test only (QX may or may not benefit from >108 px).
    'icons/qx/size-test/': Rule({'PNG'}, {(108, 108), (144, 144), (216, 216), (324, 324)}, alpha=True,
                                max_bytes=96 * KB),
    'icons/qx/': Rule({'PNG'}, QX_THEME, alpha=True, max_bytes=32 * KB, specks=True),
    'icons/clash/': Rule({'PNG'}, {(512, 512)}, alpha=True, max_bytes=128 * KB),
    'icons/clash/universal/': Rule({'PNG'}, {(512, 512)}, alpha=True, max_bytes=128 * KB, min_coverage=0.05),
    'icons/apps/': Rule({'PNG', 'JPEG'}, min_side=512, max_bytes=192 * KB),
    'icons/subscriptions/': Rule({'PNG'}, min_side=256, max_bytes=192 * KB),
    'icons/utility/': Rule({'PNG'}, min_side=256, max_bytes=192 * KB),
}

# Documented, accepted debt: path -> {check: reason}. Anything else is an error.
# Remove an entry as soon as the file is fixed; --strict ignores this list.
KNOWN_ISSUES: dict[str, dict[str, str]] = {
    'icons/qx/utility/WeChatPayCoupon.png': {
        'alpha': '第三方镜像（FoKit），原图即不透明方形；如需透明版需重绘',
    },
    'icons/utility/WeChatPayCoupon.png': {
        'min_side': '第三方镜像原图仅 144×144',
    },
    'icons/utility/Profile.png': {
        'min_side': 'Orz-3/mini 原图仅 108×108',
    },
    'icons/subscriptions/DMIT.png': {'min_side': '高清品牌源图缺失，仅存 108×108；待补 ≥432 源图'},
    'icons/subscriptions/RN-VPS.png': {'min_side': '高清品牌源图缺失，仅存 108×108；待补 ≥432 源图'},
    'icons/subscriptions/Haita.png': {'min_side': 'Workflow 内嵌 108×108 快照；待补 ≥432 源图'},
    'icons/subscriptions/Yuetutu.png': {'min_side': '高清品牌源图缺失，仅存 108×108；待补 ≥432 源图'},
}


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    known: list[str] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    def add(self, path: str, check: str, msg: str, strict: bool) -> None:
        reason = KNOWN_ISSUES.get(path, {}).get(check)
        line = f'{path}: [{check}] {msg}'
        if reason and not strict:
            self.known.append(f'{line} — 已登记：{reason}')
        else:
            self.errors.append(line)


def rule_for(rel: str) -> Rule | None:
    best = None
    for prefix in RULES:
        if rel.startswith(prefix) and (best is None or len(prefix) > len(best)):
            best = prefix
    return RULES[best] if best else None


def stray_specks(alpha, w: int, h: int) -> int:
    """Count tiny isolated islands (<=3 px) of visible pixels."""
    seen = bytearray(w * h)
    tiny = 0
    for start in range(w * h):
        if seen[start] or alpha[start] < 40:
            continue
        q = deque([start])
        seen[start] = 1
        size = 0
        while q:
            i = q.popleft()
            size += 1
            x, y = i % w, i // w
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1),
                           (x + 1, y + 1), (x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1)):
                if 0 <= nx < w and 0 <= ny < h:
                    j = ny * w + nx
                    if not seen[j] and alpha[j] >= 40:
                        seen[j] = 1
                        q.append(j)
        if size <= 3:
            tiny += 1
    return tiny


def check_raster(path: Path, rel: str, rule: Rule, rep: Report, strict: bool) -> None:
    size = path.stat().st_size
    try:
        with Image.open(path) as im:
            im.verify()  # CRC / structure
        with Image.open(path) as im:
            im.load()     # full decode, no truncation allowed
            fmt, mode, (w, h) = im.format, im.mode, im.size
            has_alpha = mode in ('RGBA', 'LA', 'PA') or 'transparency' in im.info
            rgba = im.convert('RGBA')
    except Exception as exc:  # noqa: BLE001
        rep.add(rel, 'decode', f'无法完整解码：{exc}', strict)
        return

    ext = path.suffix.lower()
    expected = {'.png': 'PNG', '.jpg': 'JPEG', '.jpeg': 'JPEG'}[ext]
    if fmt != expected:
        rep.add(rel, 'format', f'扩展名 {ext} 与实际格式 {fmt} 不符', strict)
    if fmt not in rule.formats:
        rep.add(rel, 'format', f'此目录只允许 {sorted(rule.formats)}，实际 {fmt}', strict)
    if rule.sizes and (w, h) not in rule.sizes:
        allowed = ', '.join(f'{a}×{b}' for a, b in sorted(rule.sizes))
        rep.add(rel, 'size', f'尺寸 {w}×{h}，此目录只允许 {allowed}', strict)
    if rule.min_side and min(w, h) < rule.min_side:
        rep.add(rel, 'min_side', f'源图 {w}×{h} 低于 {rule.min_side}px，派生图会发糊', strict)
    if w != h:
        rep.add(rel, 'square', f'非正方形 {w}×{h}', strict)
    if size > rule.max_bytes:
        rep.add(rel, 'bytes', f'{size // KB} KB 超过上限 {rule.max_bytes // KB} KB（拖慢加载）', strict)

    a = rgba.getchannel('A')
    lo, hi = a.getextrema()
    if hi == 0:
        rep.add(rel, 'empty', '完全透明', strict)
        return
    if rule.alpha and (not has_alpha or lo == 255):
        rep.add(rel, 'alpha', '没有透明背景', strict)

    data = a.tobytes()
    coverage = sum(1 for v in data if v >= 40) / (w * h)
    if coverage < rule.min_coverage:
        rep.add(rel, 'coverage', f'可见面积仅 {coverage:.1%}，图形几乎为空', strict)

    if rule.circle:
        k = max(2, w // 36)
        corners = [a.getpixel((x, y)) for x in (*range(k), *range(w - k, w))
                   for y in (*range(k), *range(h - k, h))]
        if max(corners) > 0:
            rep.add(rel, 'circle', '四角不透明，不是圆形透明 PNG', strict)
        cx, cy = w // 2, h // 2
        centre = [a.getpixel((x, y)) for x in range(cx - 4, cx + 4) for y in range(cy - 4, cy + 4)]
        if min(centre) < 250:
            rep.add(rel, 'circle', '圆心区域不是实心（底板缺失或损坏）', strict)

    if rule.mono_white:
        px = rgba.get_flattened_data() if hasattr(rgba, "get_flattened_data") else rgba.getdata()
        dark = sum(1 for r, g, b, al in px if al >= 128 and min(r, g, b) < 225)
        if dark:
            rep.add(rel, 'mono', f'{dark} 个可见像素不是白色；server_remote 需白色模板', strict)

    if rule.specks and w * h <= 160 * 160:
        n = stray_specks(data, w, h)
        if n > 2:
            rep.add(rel, 'specks', f'{n} 处孤立杂点（抠图残留 / 锯齿噪点）', strict)


def check_svg(path: Path, rel: str, rep: Report, strict: bool) -> None:
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        rep.add(rel, 'svg', f'SVG 无法解析：{exc}', strict)
        return
    if not root.tag.endswith('svg') or 'viewBox' not in root.attrib:
        rep.add(rel, 'svg', '缺少 <svg viewBox>，缩放不可控', strict)


def check_links(rep: Report, strict: bool) -> None:
    pat = re.compile(r'(?:\]\(|src="|`)\.?/?((?:icons|docs|rules|scripts)/[^)"`\s<>*]+)')
    for md in [ROOT / 'README.md', *sorted((ROOT / 'docs').glob('*.md'))]:
        for n, line in enumerate(md.read_text(encoding='utf-8').splitlines(), 1):
            for ref in pat.findall(line):
                if any(c in ref for c in '<>{}*') or ref.endswith('/'):
                    continue
                if not (ROOT / ref).exists():
                    rep.add(f'{md.relative_to(ROOT)}:{n}', 'link', f'引用的文件不存在：{ref}', strict)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--strict', action='store_true', help='known issues also fail')
    ap.add_argument('--json', type=Path, help='write a machine-readable report')
    args = ap.parse_args()

    rep = Report()
    lower = defaultdict(list)
    for path in sorted(ICONS.rglob('*')):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT).as_posix()
        lower[rel.lower()].append(rel)
        ext = path.suffix.lower()
        if ext in ('.png', '.jpg', '.jpeg'):
            rule = rule_for(rel)
            if rule:
                rep.stats['raster'] += 1
                check_raster(path, rel, rule, rep, args.strict)
        elif ext == '.svg':
            rep.stats['svg'] += 1
            check_svg(path, rel, rep, args.strict)
        elif ext == '.json':
            try:
                json.loads(path.read_text(encoding='utf-8'))
            except ValueError as exc:
                rep.add(rel, 'json', f'JSON 无效：{exc}', args.strict)
    for names in lower.values():
        if len(names) > 1:
            rep.add(names[0], 'case', f'仅大小写不同的重名文件：{names}', args.strict)
    for stale in KNOWN_ISSUES:
        if not (ROOT / stale).exists():
            rep.errors.append(f'{stale}: [known] KNOWN_ISSUES 中的文件已不存在，请删除该条目')
    check_links(rep, args.strict)

    print(f'检查 {rep.stats["raster"]} 个位图、{rep.stats["svg"]} 个 SVG')
    if rep.known:
        print(f'\n已登记的待办（{len(rep.known)}）：')
        for line in rep.known:
            print('  ·', line)
    if rep.errors:
        print(f'\n错误（{len(rep.errors)}）：')
        for line in rep.errors:
            print('  ✗', line)
    else:
        print('\n✓ 全部通过')
    if args.json:
        args.json.write_text(json.dumps({'errors': rep.errors, 'known': rep.known,
                                         'stats': rep.stats}, ensure_ascii=False, indent=2) + '\n',
                             encoding='utf-8')
    return 1 if rep.errors else 0


if __name__ == '__main__':
    sys.exit(main())
