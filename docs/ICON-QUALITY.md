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
