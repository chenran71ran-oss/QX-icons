# 图标质量标准与校验

本仓库的每个图标都要过 `scripts/check-icons.py` 这道关。它在 **每次 push / PR**（`check-icons.yml`）和 **每周同步提交前**（`sync-icons.yml`）运行。只要出现一个错误，Workflow 就会失败，不会提交、也不会推送。

```bash
python -m pip install pillow pyoxipng cairosvg
```

```bash
python scripts/check-icons.py
```

```bash
python scripts/optimize-png.py
```

---

## 1. 各目录的硬性标准

| 目录 | 格式 | 尺寸 | 透明 | 形状 / 颜色 | 单文件上限 |
|---|---|---|---|---|---|
| `icons/qx/apps/` | PNG | 108×108 | 必须 | 圆形：四角全透明、圆心实心 | 32 KB |
| `icons/qx/subscriptions/` | PNG | 108×108 | 必须 | 圆形：同上 | 32 KB |
| `icons/qx/proxy/` | PNG | 144×144 | 必须 | 纯白模板（QX 会按界面颜色着色） | 16 KB |
| `icons/qx/utility/` | PNG | 108×108 | 必须 | — | 32 KB |
| `icons/qx/<主题>/`（glyph、solid、contrast、brand、compact、rounded、black、white、day-night、v14） | PNG | 108×108 或 144×144 | 必须 | — | 32 KB |
| `icons/clash/` | PNG | 512×512 | 必须 | — | 128 KB |
| `icons/apps/`（源图） | PNG / JPEG | 至少 512 | — | — | 192 KB |
| `icons/subscriptions/`、`icons/utility/`（源图） | PNG | 至少 256（建议 ≥432） | — | — | 192 KB |

## 2. 所有文件通用的检查

| 检查项 | 拦截的问题 |
|---|---|
| `decode` | 截断、CRC 错误、无法完整解码的文件。校验时关闭了 `LOAD_TRUNCATED_IMAGES` |
| `format` | 扩展名与实际编码不符，例如 `.png` 里其实是 JPEG |
| `size` / `square` / `min_side` | 尺寸不对、非正方形、源图分辨率太低导致派生图发糊 |
| `bytes` | 文件过大，拖慢 QX / Clash 加载 |
| `alpha` / `empty` / `coverage` | 缺少透明背景、完全透明、可见面积几乎为零 |
| `circle` | QX 策略图标没有裁成圆形，或圆形底板残缺 |
| `mono` | `server_remote` 模板图里有非白色像素 |
| `specks` | 抠图残留的孤立杂点（108 / 144 尺寸图标） |
| `svg` / `json` | SVG 无法解析或缺少 `viewBox`；元数据 JSON 无效 |
| `case` | 只有大小写不同的重名文件（在 macOS / Windows 上会冲突） |
| `link` | README 和 `docs/` 里引用的文件不存在 |
| `optimize-png.py --check` | PNG 还能无损压缩 2% 以上，说明没有经过压缩流程 |

## 3. 已登记的待办（KNOWN_ISSUES）

暂时无法修复的问题登记在 `scripts/check-icons.py` 的 `KNOWN_ISSUES` 中，每条都写明原因：

- 已登记的问题只会列出来，不会让 CI 失败；
- **没有登记的新问题一律算错误**；
- 文件修好后必须删除对应条目。条目指向的文件不存在时，检查也会报错；
- 用 `--strict` 运行时，已登记的问题同样算失败，适合做清零检查。

## 4. 新增或修改图标的流程

1. **优先使用矢量源。** SVG 放进 `icons/sources/`，再由脚本导出。不要直接提交来路不明的位图。
2. 位图源图至少 512px（订阅品牌图至少 432px）。不要把小图放大后提交。
3. 用脚本生成派生文件。`icons/qx/` 下的大多数文件会被 Workflow 覆盖，手工改动会在下次同步时丢失。
4. 本地运行 `python scripts/optimize-png.py` 和 `python scripts/check-icons.py`，两者都通过后再提交。
5. **图像内容有变化时，要换一个新的版本化文件名**（例如 `-circle-v3.png`）。QX 和 Clash Verge 按 URL 缓存图片，原地址更新后很久都不会刷新。
6. 在浅色和深色背景下各看一眼。生成对照图的方法见审计报告第 5 节。

## 5. 无损压缩说明

`scripts/optimize-png.py` 使用 oxipng（level 4），只去除不影响显示的元数据块：

- **不改变色彩类型**：RGBA 仍是 RGBA，避免个别客户端的兼容问题；
- **不改透明像素的 RGB**（未启用 `optimize_alpha`），避免缩放时出现色边；
- 写入前逐像素对比，结果和原图不一致就跳过该文件；
- 输出是确定的：同样的输入每次得到相同的字节，所以每周同步不会产生无意义的提交。

---

## 6. 官方图标校验（`scripts/verify-official-icons.py`）

`check-icons.py` 只检查图片规格。这个脚本检查的是**内容是否真的是官方图标、有没有被改动**。它在每次 push / PR 时运行，也会在每周同步提交前运行；同步时加 `--online`，会连接 Apple 和上游仓库实时核对。

| 检查 | 方法 | 能拦住的问题 |
|---|---|---|
| 身份 | 20 个 App 的 `trackId` 和开发者名写死在脚本里，与 App Store 元数据逐个比对 | ID 写错，或抓到了同名的山寨 App |
| 派生 | 按同步时的同一套算法，用官方原图重新生成 QX 圆形图标和 Clash 透明标志，再逐像素比对（平均差 ≤ 2，p99 ≤ 32） | 手改过、调过颜色、文件放错、没跟上同步 |
| 锁定 | 17 个官方矢量源的 SHA-256 记在 `icons/sources/official-lock.json` | 矢量源被悄悄改动 |
| 造型 | 主题变体（glyph / solid / contrast 等）和通用图标与官方矢量做 IoU 比对（≥ 0.90）。官方矢量按图标自身的尺寸和像素网格重新渲染，亚像素对齐。允许线宽 −2 至 +4px，因为通用图标的描边约为 3px。会分层剥离描边与底板，再逐层判断是否「更像别的品牌」，例如 Spotify 和 Telegram 都是圆形，要靠内部图案区分 | 手绘近似、变形、拿别的品牌充数 |
| 上游镜像 | 读取同步时记录的 `utility_errors` | 上游改了路径（404），本地一直停在旧副本 |
| 在线 · Apple | 实时查询 App Store，核对开发者，并比对本地 artwork 与当前官方图标 | App 下架或转手；官方已换新图标 |
| 在线 · 上游 | 下载固定 commit 的 SVG，与锁定的 SHA-256 比对 | 来源记录与实际文件不符 |

### 怎么用

```bash
python scripts/verify-official-icons.py
```

```bash
python scripts/verify-official-icons.py --online
```

更新官方矢量源时，先核对来源 URL 和许可证，再重新生成锁文件：

```bash
python scripts/verify-official-icons.py --update-lock
```

暂时不修的偏差登记在脚本的 `KNOWN` 中，每条都写明原因，规则和 `check-icons.py` 的 `KNOWN_ISSUES` 相同。

我用 11 种改动做过测试，全部被拦下：

- 把 X 图标换成 Telegram；
- 把 Claude 的饱和度调高 60%；
- 把 glyph 版 GitHub 换成 X；
- 把 solid 版 TikTok 换成 Netflix；
- 把 black 版 Speedtest 换成 Manus；
- 恢复手绘的旧 Spotify、Telegram glyph（吻合度 0.73 / 0.87）；
- 把通用图标里的 Telegram 改名为 Spotify，QX 和 Clash 两个版本都测（吻合度 0.87）；
- 把 Instagram 的 trackId 改动 1；
- 在 X.svg 末尾加一行注释。

一个准确的官方渲染应得 0.96–0.995（带描边或底板的主题约 0.92）；手绘近似通常在 0.9 以下。

---

## 7. 白天 / 黑夜通用图标（`scripts/check-universal.py`）

规则和地址见 [UNIVERSAL-ICONS.md](UNIVERSAL-ICONS.md)。每个通用图标的 QX 版和 Clash 版都要分别放在 4 种面板上检查：白 `#FFFFFF`、浅灰 `#F2F2F7`、黑 `#000000`、深灰 `#2C2C2E`。

- **可辨识度：** 至少 90% 的边缘，在几个像素内要有清晰分界：WCAG 对比度 ≥ 3:1，或色差 ΔE76 ≥ 25。任一面板不达标就报错。底板版和 App Store 原图版检查圆盘里的内容；App Store 原图自带柔和渐变，阈值为 60%。
- **一致性：** Clash 512 缩到 108 后与 QX 版比对，平均差 ≤ 3、p99 ≤ 48。
- **可复现：** CI 会重新生成一遍，结果必须与仓库里的文件逐字节相同。
