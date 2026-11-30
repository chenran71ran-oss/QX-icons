# 图标库审计报告（2026-11-29）

## 1. 现状

| 项目 | 数量 / 大小 |
|---|---|
| 位图（PNG / JPG） | 272 |
| SVG 源 | 29 |
| QX 策略组 App 图标（`icons/qx/apps/`） | 43，含 `-circle-v2/v3` 缓存别名 |
| QX 订阅图标 | 17 个圆形（`subscriptions/`）+ 7 个模板（`proxy/`） |
| QX 主题变体目录 | 10 个：glyph、solid、contrast、brand、compact、rounded、black、white、day-night、v14 |
| Clash 透明标志 | 26 个深色 + 8 个 `light/` |
| 仓库 `.git` 大小 | 约 6 MB，克隆不慢；慢的是运行时逐个拉取图标 |

逐张检查的方式：对每个文件做严格解码，核对格式、尺寸、透明度、四角和圆心，并在浅色 / 深色底上各渲染一遍对照图，人工过目。

## 2. 发现并已修复的问题

| 严重度 | 文件 | 问题 | 处理 |
|---|---|---|---|
| 严重 | `icons/subscriptions/Liangxin.png` | **PNG 已损坏**（IDAT 校验错误），从首次提交起就是坏的。Workflow 开了 `LOAD_TRUNCATED_IMAGES`，把错误掩盖了 | 用矢量重绘 `icons/sources/repaired/Liangxin.svg`，导出 432×432 源图 |
| 严重 | `icons/qx/subscriptions/Liangxin.png`、`Liangxin-circle-v2.png` | 由上面的坏图生成，QX 里显示为**几乎全白的空圆** | 重新生成；新增 **`Liangxin-circle-v3.png`**，绕过 QX 对旧地址的缓存 |
| 严重 | `icons/qx/apps/Emby-Reverse-circle.png` | 1254×1254、**640 KB**（其他图标约 10 KB）；边缘锯齿、有杂点、图形不居中 | 用 Simple Icons 的 Emby 矢量重绘，输出 108×108、约 4 KB |
| 中 | `icons/apps/Emby-Reverse.png` | 源图只有 52×53，且不是正方形 | 用同一矢量导出 512×512 |
| 中 | `icons/qx/utility/free.png` | 128×128，与其他策略图标的 108×108 规格不一致 | 缩放到 108×108 |
| 中 | Workflow | `LOAD_TRUNCATED_IMAGES = True` 会让坏图悄悄进库 | 改为 `False`，坏图会直接让任务失败 |
| 中 | Workflow | 生成图标后不做任何质量检查就提交 | 提交前加入 `check-icons.py`，不通过就不推送 |
| 低 | 全部 PNG | 未充分压缩 | oxipng 无损压缩：PNG 总量 **4.1 MB → 3.3 MB**，`icons/qx/` **2.17 MB → 1.21 MB（−44%）** |

压缩的验证结果：242 个文件体积变小但**像素完全一致**；只有上表中 6 个修复文件的图像有变化。

## 3. 已登记、暂未修复的问题

| 文件 | 问题 | 建议 |
|---|---|---|
| `icons/subscriptions/DMIT.png`、`RN-VPS.png`、`Yuetutu.png` | 源图只有 108×108，派生图上限就是 108 | 补一张 ≥432px 的官方或原始设计图 |
| `icons/subscriptions/Haita.png` | Workflow 每次运行都会用内嵌的 108×108 base64 快照覆盖它 | 补高清源图后，删除 Workflow 里的 base64 修复段 |
| `icons/qx/utility/WeChatPayCoupon.png` | 镜像的第三方原图是不透明方形，四周带白框 | 重绘透明版，或换成其他来源 |
| `icons/utility/Profile.png`、`WeChatPayCoupon.png` | 第三方原图分辨率低（108 / 144） | 找矢量或高清替代 |

这些问题都已写入 `scripts/check-icons.py` 的 `KNOWN_ISSUES`。

## 4. 加载速度

**问题：** QX / Clash 启动或刷新时会逐个拉取远程图标。`raw.githubusercontent.com` 在国内直连经常很慢或被阻断；如果改用 jsDelivr，`@main` 分支地址的缓存最长要 7 天才更新，所以 README 之前选了 raw。

**本次改进：**

1. **体积**：QX 图标体积平均减少 44%；Emby-Reverse 从 640 KB 降到 4 KB。
2. **CDN 自动刷新**：同步 Workflow 推送后，以及手动推送到 `main` 后（`check-icons.yml` 的 `purge-cdn` 任务），会自动对本次改动的文件调用 jsDelivr purge 接口。之后 CDN 通常几分钟内就能拿到新图，所以现在可以放心**优先用 jsDelivr**。
3. README 新增「加速地址」一节，列出 jsDelivr 及其备用节点，以及让 GitHub 走代理的分流写法。

**进一步建议（未实施，需要你决定）：**

- 打 Git tag（例如 `v2026.11`），配置里使用 `@v2026.11`。tag 地址在 jsDelivr 上永久缓存，速度最快也最稳定，但更新图标时需要改配置里的版本号。
- QX 里加一条 `host-suffix, githubusercontent.com, PROXY`（以及 `jsdelivr.net`，视节点情况而定），确保拉图标走代理。
- 如果要克隆仓库，使用 `git clone --depth 1 --filter=blob:none`，只下载最新版本。

## 5. 其他建议

1. **消除重复文件。** `icons/qx/apps/X.png` 和 `X-circle-v2.png` 这类别名有 40 多组，内容完全相同。它们是为兼容旧配置保留的，**不建议删除**；新配置只用最新的版本号文件即可。
2. **统一主题目录。** 目前 10 个主题目录覆盖的 App 各不相同（例如 `white/` 只有 6 个）。建议先确定 2–3 套主力风格（例如 glyph + solid + 圆形彩色），其余目录冻结不再扩充，在 README 里标注「推荐 / 旧版」。
3. **主题图标要有矢量源和生成脚本。** glyph / solid / contrast 等目录目前没有对应的生成脚本，靠手工维护。建议补齐 SVG 和导出脚本，让 Workflow 能重建、check 能复核。
4. **生成目录页。** 可以用 GitHub Pages 生成一个浅色 / 深色对照的图标目录，点击即可复制地址，比 README 表格更直观。
5. **清点 `Blacklist.png` 等通用图标。** 它是黑色描边，在深色主题下几乎看不见；建议补一份浅色变体。

### 生成对照图

在仓库根目录运行，生成的 `contact-sheet.png` 只用于本地查看，不要提交：

```bash
python - <<'EOF'
from pathlib import Path
from PIL import Image
files = sorted(Path('icons/qx/apps').glob('*.png'))
sheet = Image.new('RGB', (len(files) * 240, 120))
for i, f in enumerate(files):
    im = Image.open(f).convert('RGBA')
    for k, bg in enumerate([(245, 245, 245), (28, 28, 30)]):
        tile = Image.new('RGBA', (120, 120), bg + (255,))
        tile.alpha_composite(im.resize((108, 108)), (6, 6))
        sheet.paste(tile.convert('RGB'), ((2 * i + k) * 120, 0))
sheet.save('contact-sheet.png')
EOF
```

---

## 6. 补充：官方图标核对（2026-11-30）

新增 `scripts/verify-official-icons.py`，规则见 [ICON-QUALITY.md 第 6 节](ICON-QUALITY.md)。

### 结论

| 范围 | 结果 |
|---|---|
| App Store 身份（20 个 App） | ✅ trackId 与开发者全部正确 |
| QX 圆形 App 图标（`icons/qx/apps/`，含 Muse 官方 SVG 版） | ✅ 与官方原图逐像素一致，没有手改 |
| Clash 透明标志（34 个） | ✅ 与固定版本的官方矢量渲染一致 |
| 官方矢量源（17 个） | ✅ 已写入 SHA-256 锁定 |
| 主题变体（81 个） | ✅ 全部与官方造型一致（吻合度 ≥ 0.90）；其中 2 个已修复（glyph 版 Spotify、Telegram），10 个 Grok 已按官方矢量重绘 |
| 上游镜像 | ⚠️ 4 个通用图标 404，已修复 |

### 已修复

- **glyph 版 Spotify / Telegram 是手绘的近似图形**，不是官方造型（吻合度 0.73 / 0.87，修复后 0.94 / 0.97）：Spotify 的三条弧线粗细相同，官方是渐细的；Telegram 的纸飞机折线也不同。现由 `scripts/generate-official-glyphs.py` 直接截取 Simple Icons 官方路径里的镂空部分渲染。Spotify 颜色同步更新为当前品牌绿 `#1ED760`。
- **Oasisic 上游把 `General/` 改名为 `System/`**，所以 Auto、Blacklist、Global-1、Global-2 每周都下载失败，本地一直停在旧副本。我比对过，本地文件与上游新路径的文件逐字节相同。现已更新 URL。`Global01.png` 已从上游删除，`Global-2.png` 保留最后一份副本。

### Grok 主题变体：已按官方矢量重绘

按你的决定，10 个主题目录（glyph、solid、white、black、day-night、v14、contrast、brand、compact、rounded）里的 Grok 都由 `scripts/generate-grok-variants.py` 从官方矢量直接绘制。各主题的颜色、尺寸、描边和底板，与同目录的 X、GitHub 等图标保持一致。

**更正：** 我前一版报告说旧 Grok「吻合度 0.61–0.86，不是官方造型」，这个结论是错的，问题出在校验算法上：

- 旧算法按外接框对齐图形。Grok 的斜线尖端极细，缩到 108px 后会淡出，外接框因此变小，比例被算错；
- 新算法改为：在图标自身的尺寸和像素网格上重新渲染官方矢量，再做亚像素对齐和尺寸微调；
- 按新算法，旧 Grok 的吻合度为 0.93–0.96，属于「接近官方但略有描摹偏差」，并非错误造型；
- 重绘后为 0.96–0.995。描边和底板样式的上限本来就低一些，contrast 版为 0.92。

重绘仍然带来了改进：边缘更锐利，各主题造型统一，每周同步可以自动重建。
