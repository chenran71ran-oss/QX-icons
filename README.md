# QX-icons

> 面向 **Quantumult X** 的自用图标仓库，同时兼容 Clash Verge / Mihomo 等支持远程图标 URL 的客户端。

[![Sync QX icons](https://github.com/chenran71ran-oss/QX-icons/actions/workflows/sync-icons.yml/badge.svg)](https://github.com/chenran71ran-oss/QX-icons/actions/workflows/sync-icons.yml)
[![Check icon quality](https://github.com/chenran71ran-oss/QX-icons/actions/workflows/check-icons.yml/badge.svg)](https://github.com/chenran71ran-oss/QX-icons/actions/workflows/check-icons.yml)

> **快速上手**：图标地址优先使用 jsDelivr（见[加速地址](#加速地址)），改动推送后会自动刷新 CDN。
> 所有图标都经过严格校验，标准见 [docs/ICON-QUALITY.md](docs/ICON-QUALITY.md)；最新审计见 [docs/icon-audit-2026-11-29.md](docs/icon-audit-2026-11-29.md)。
> 官方图标（App Store artwork、品牌矢量）由 `scripts/verify-official-icons.py` 核对：身份固定、逐像素比对派生图、锁定矢量源、比对造型。

## 推荐：白天 / 黑夜通用图标（uni-v2）

每个 App 一个文件，浅色和深色界面都清晰；QX 版和 Clash 版用同一份官方矢量生成，样式一致。详见 [docs/UNIVERSAL-ICONS.md](docs/UNIVERSAL-ICONS.md)，对照图见 [docs/preview/universal-v2.png](docs/preview/universal-v2.png)。

| 客户端 | 路径 |
|---|---|
| Quantumult X（108×108，8 倍超采样） | `icons/qx/universal/<Name>-uni-v2.png` |
| Clash（512×512） | `icons/clash/universal/<Name>-uni-v2.png` |

已覆盖：ChatGPT、Claude、Gemini、Google、Grok、Manus、Muse、Emby、GitHub、Instagram、Netflix、Reddit、Speedtest、Spotify、Telegram、TikTok、X、YouTube、Cue、GrokBot、GlobalSpeed。

本仓库的目标不是单纯收集图片，而是把不同来源的图标统一整理成 **Quantumult X 可直接引用的稳定格式**：

- App 图标：从 Apple App Store 官方 artwork 自动同步；
- QX 策略组：生成 108×108、RGBA、透明圆形 PNG；
- QX 节点资源 / 订阅：单独生成 144×144、单色透明模板 PNG；
- 国家 / 通用图标：镜像到本仓库，避免配置运行时依赖多个第三方地址；
- 自定义订阅品牌图标：良心云、海獭、月兔、DMIT、RackNerd、RackSmart（保留 RN-VPS 旧路径）；
- 质量门禁：每次提交和每周同步都会运行 `scripts/check-icons.py`，坏图、尺寸不对、过大或缺少透明背景的图标无法入库；
- 体积优化：全部 PNG 经过逐像素校验的无损压缩，QX 图标平均缩小 44%。

---

## 目录结构

```text
QX-icons/
├─ .github/workflows/
│  ├─ sync-icons.yml        # 每周同步 + 生成 + 压缩 + 质检 + 提交 + 刷新 CDN
│  └─ check-icons.yml       # 每次 push / PR 质检；推送到 main 后刷新 CDN
├─ docs/
│  ├─ ICON-QUALITY.md       # 图标质量标准与校验规则
│  └─ icon-audit-*.md       # 审计报告
├─ scripts/
│  ├─ check-icons.py        # 严格质检（CI 门禁）
│  ├─ optimize-png.py       # 无损压缩（逐像素校验）
│  ├─ purge-jsdelivr.sh     # 刷新 jsDelivr 缓存
│  └─ generate-*.py / sync-ai-icons.py / render-muse-icon.py
├─ icons/
│  ├─ apps/                 # App Store 原始 artwork（JPG / 512 PNG）
│  ├─ subscriptions/        # 自定义订阅品牌源图
│  ├─ utility/              # 国家 / 通用 / 功能图标源图
│  ├─ sources/              # 矢量源（SVG）与来源 / 许可证记录
│  ├─ clash/apps/           # Clash 透明标志 512×512（含 light 浅色版）
│  └─ qx/
│     ├─ apps/              # QX 策略组 App 图标：108×108 圆形透明 PNG
│     ├─ subscriptions/     # QX 策略组使用的订阅品牌彩色圆形 PNG
│     ├─ proxy/             # QX [server_remote] 专用单色模板 PNG
│     ├─ utility/           # QX 国家 / 通用图标：108×108 PNG
│     └─ glyph/ solid/ contrast/ brand/ compact/ rounded/
│        black/ white/ day-night/ v14/   # 透明 / 单色 / 深浅主题变体
├─ rules/                   # 测速分流规则
└─ README.md
```

### 目录用途

| 目录 | 用途 | 推荐场景 |
|---|---|---|
| `icons/apps/` | App Store 官方原始 artwork | Clash / 其他支持 JPG 的客户端 |
| `icons/qx/apps/` | 圆形透明 App 图标 | Quantumult X `[policy]` |
| `icons/qx/subscriptions/` | 彩色圆形订阅品牌图标 | QX 策略组中展示机场 / VPS 品牌 |
| `icons/qx/proxy/` | 单色透明模板图标 | Quantumult X `[server_remote]` |
| `icons/qx/utility/` | 国家、自动选择、全局、加密货币等 | QX 通用策略组 |

---

## Quantumult X 图标规则

Quantumult X 的 **策略组图标** 与 **节点资源 / 订阅图标** 不是同一种渲染方式。

### 1. 策略组 `[policy]`

建议使用：

- PNG；
- 108×108；
- RGBA；
- 圆形主体；
- 圆外透明。

示例：

```ini
static=ChatGPT, DMIT-美国-自动, RN｜联通优化, DIRECT, img-url=https://raw.githubusercontent.com/chenran71ran-oss/QX-icons/main/icons/qx/apps/ChatGPT-circle-v2.png
```

常用 App 图标：

新增 AI 图标（官方 App Store artwork，身份见 `icons/apps/ai-appstore-meta.json`）：

| App | QX 圆形 PNG（108px） | Clash PNG（512px） |
|---|---|---|
| Muse from Meta | [Muse-circle-v3.png](icons/qx/apps/Muse-circle-v3.png) | [Muse.png](icons/apps/Muse.png) |
| Manus | [Manus-circle-v2.png](icons/qx/apps/Manus-circle-v2.png) | [Manus.png](icons/apps/Manus.png) |
| Grok | [Grok-circle-v2.png](icons/qx/apps/Grok-circle-v2.png) | [Grok.png](icons/apps/Grok.png) |
| Cue by Manus | [Cue-circle-v2.png](icons/qx/apps/Cue-circle-v2.png) | [Cue.png](icons/apps/Cue.png) |
| Grok Bot | [GrokBot-circle-v2.png](icons/qx/apps/GrokBot-circle-v2.png) | [GrokBot.png](icons/apps/GrokBot.png) |

RAW 前缀：`https://raw.githubusercontent.com/chenran71ran-oss/QX-icons/main/`。
这批图标由 `scripts/sync-ai-icons.py` 随周任务刷新。Muse 展示版从官网 SVG 矢量源直接导出，去掉 App Store 玻璃边框和阴影，以新版 `circle-v3` 路径刷新 QX 缓存；保留旧别名。没有修改既有 ChatGPT、Claude 或其他图标。
分流域名调查见 [AI App / Bot 核对记录](docs/ai-routing-audit-2026-10-27.md)，不包含私人订阅或用户配置。

| App | 预览 | RAW |
|---|---:|---|
| ChatGPT | <img src="./icons/qx/apps/ChatGPT-circle-v2.png" width="42"> | `icons/qx/apps/ChatGPT-circle-v2.png` |
| Claude | <img src="./icons/qx/apps/Claude-circle-v2.png" width="42"> | `icons/qx/apps/Claude-circle-v2.png` |
| Gemini | <img src="./icons/qx/apps/Gemini-circle-v2.png" width="42"> | `icons/qx/apps/Gemini-circle-v2.png` |
| Google | <img src="./icons/qx/apps/Google-circle-v2.png" width="42"> | `icons/qx/apps/Google-circle-v2.png` |
| Emby | <img src="./icons/qx/apps/Emby-circle-v2.png" width="42"> | `icons/qx/apps/Emby-circle-v2.png` |
| Speedtest | <img src="./icons/qx/apps/Speedtest-circle-v2.png" width="42"> | `icons/qx/apps/Speedtest-circle-v2.png` |
| Spotify | <img src="./icons/qx/apps/Spotify-circle-v2.png" width="42"> | `icons/qx/apps/Spotify-circle-v2.png` |
| X | <img src="./icons/qx/apps/X-circle-v2.png" width="42"> | `icons/qx/apps/X-circle-v2.png` |
| Telegram | <img src="./icons/qx/apps/Telegram-circle-v2.png" width="42"> | `icons/qx/apps/Telegram-circle-v2.png` |
| Instagram | <img src="./icons/qx/apps/Instagram-circle-v2.png" width="42"> | `icons/qx/apps/Instagram-circle-v2.png` |
| Emby 反代 | <img src="./icons/qx/apps/Emby-Reverse-circle.png" width="42"> | `icons/qx/apps/Emby-Reverse-circle.png`（已用矢量重绘，108px） |

### Clash 透明标志

Clash 使用 `icons/clash/apps/<Name>-transparent-v1.png`：
- AI：Claude、Gemini、Muse、Manus、Grok、Google。
- App：Emby、Speedtest、Spotify、X、Telegram、Instagram、GitHub、TikTok、Reddit、Netflix。
- ChatGPT 推荐 `ChatGPT-transparent-v2.png`：已恢复浅白色，v1 同步修正。

全部为 512×512 RGBA PNG，无额外圆形底板、白色方块或 App Store 外框。
Spotify 等品牌标志本身的圆形轮廓仍是标志的一部分，内部留空为透明。
ChatGPT、Manus、Grok、GitHub、X、Speedtest 与 TikTok 默认适配深色面板；
浅色面板推荐使用 `icons/clash/apps/<Name>-light-v3.png`，覆盖 ChatGPT、Manus、Grok、GitHub、X、Speedtest、TikTok。
这些文件只有背景透明，标志主体为深色（TikTok 保留青红配色）。旧 `light/` 路径继续保留。
Clash Verge 按组名与文件名缓存图标；浅色与深色文件必须使用不同文件名，仅更换目录可能继续显示旧图。

Muse 使用官网 SVG；其余 AI 标志来自 [Lobe Icons](https://github.com/lobehub/lobe-icons)（MIT）；
App 标志来自 [Simple Icons](https://github.com/simple-icons/simple-icons)（CC0）和
[SVGL](https://github.com/pheralb/svgl)（MIT）。来源版本及许可证保存在
`icons/sources/clash-transparent/`；Instagram 的渐变仅绘制在标志轮廓内。
周任务从已保存的矢量源重建，QX 圆形版本不受影响。
加密货币等通用功能图标及服务器图标保持现有设计。

```yaml
icon: https://raw.githubusercontent.com/chenran71ran-oss/QX-icons/main/icons/clash/apps/ChatGPT-transparent-v2.png
```

### 2. 节点资源 / 订阅 `[server_remote]`

QX 的 PROXY / 节点资源区域会把图标按**模板 / mask**方式渲染，因此不适合直接放彩色 App 风格图标。

本仓库为这一场景单独维护：

```text
icons/qx/proxy/
├─ Liangxin.png
├─ Haita.png
├─ Yuetutu.png
├─ DMIT.png
└─ RN-VPS.png
```

这些文件为：

- 144×144 PNG；
- 白色图形；
- 透明背景；
- 由 QX 自动按界面颜色着色。

示例：

```ini
https://example.com/subscription, tag=DMIT, img-url=https://raw.githubusercontent.com/chenran71ran-oss/QX-icons/main/icons/qx/proxy/DMIT.png, update-interval=86400, enabled=true
```

### 当前订阅图标

> 良心云旧的彩色源图已损坏，策略组图标会显示成空白圆。现已用矢量重绘，**请改用 `icons/qx/subscriptions/Liangxin-circle-v3.png`**（新文件名可以绕过 QX 缓存）。

| 订阅 | QX 节点资源图标 | QX 策略组彩色图标 |
|---|---:|---:|
| 良心云 | <img src="./icons/qx/proxy/Liangxin.png" width="42"> | <img src="./icons/qx/subscriptions/Liangxin-circle-v3.png" width="42"> |
| 海獭 | <img src="./icons/qx/proxy/Haita.png" width="42"> |
| 月兔 | <img src="./icons/qx/proxy/Yuetutu.png" width="42"> |
| DMIT | <img src="./icons/qx/proxy/DMIT.png" width="42"> |
| RackNerd | <img src="./icons/qx/proxy/RackNerd.png" width="42"> |
| RackSmart | <img src="./icons/qx/proxy/RackSmart.png" width="42"> |

---

## 加速地址

| 优先级 | 地址前缀 | 说明 |
|---|---|---|
| ① 推荐 | `https://cdn.jsdelivr.net/gh/chenran71ran-oss/QX-icons@main/` | 全球 CDN，国内通常比 raw 快 |
| ② 备用 | `https://fastly.jsdelivr.net/gh/chenran71ran-oss/QX-icons@main/` | jsDelivr 的 Fastly 节点 |
| ③ 备用 | `https://gcore.jsdelivr.net/gh/chenran71ran-oss/QX-icons@main/` | jsDelivr 的 G-Core 节点 |
| ④ 源站 | `https://raw.githubusercontent.com/chenran71ran-oss/QX-icons/main/` | 实时更新，但国内直连常慢或失败，建议走代理 |

在前缀后面拼上文件路径即可，例如：

```text
https://cdn.jsdelivr.net/gh/chenran71ran-oss/QX-icons@main/icons/qx/apps/Gemini-circle-v2.png
```

**以前为什么用 raw：** jsDelivr 的 `@main` 地址有缓存，更新图标后最长要 7 天才生效。
**现在可以用 jsDelivr：** 每周同步和手动推送到 `main` 后，Workflow 会自动对改动的文件调用 jsDelivr purge 接口（`scripts/purge-jsdelivr.sh`），通常几分钟内就能拿到新图。

其他提速方式：

- 让拉取图标的请求走代理。在 QX `[filter_local]` 中加入：

  ```ini
  host-suffix, githubusercontent.com, PROXY
  host-suffix, jsdelivr.net, PROXY
  ```

  `PROXY` 换成你的策略名。如果你的节点直连 jsDelivr 更快，可以去掉第二行。
- 追求极致稳定时，可以使用 tag 或 commit 地址（例如 `@<commit-sha>`）。这种地址在 jsDelivr 上永久缓存，最快，但更新图标时需要改配置。
- 图标已全部无损压缩，QX 图标平均每个约 5–10 KB。
- 克隆仓库时只拉最新版本：

  ```bash
  git clone --depth 1 --filter=blob:none https://github.com/chenran71ran-oss/QX-icons.git
  ```

---

## Clash Verge / Mihomo

Clash / Mihomo 的策略组可以直接使用 `icon:`：

```yaml
proxy-groups:
  - name: ChatGPT
    type: select
    icon: https://raw.githubusercontent.com/chenran71ran-oss/QX-icons/main/icons/apps/ChatGPT.jpg
    proxies:
      - DIRECT
```

如果希望 Clash 与 QX 视觉一致，也可以直接使用：

```text
icons/qx/apps/ChatGPT-circle-v2.png
```

> `proxy-providers` 本身通常不使用与 QX `[server_remote]` 相同的订阅图标机制；本仓库的 `icons/qx/proxy/` 主要针对 Quantumult X。

---

## 自动同步

仓库通过：

```text
.github/workflows/sync-icons.yml
```

自动维护图标。

当前 Workflow 支持：

- 手动运行 `workflow_dispatch`；
- 每周一自动运行；
- 修改 Workflow 后自动运行；
- 生成后先无损压缩，再运行严格质检；**质检不通过就不提交**；
- 自动提交更新后的图标与元数据，并刷新 jsDelivr 缓存。

计划任务：

```text
17 3 * * 1
```

即每周一 **03:17 UTC** 执行。

### App Store 图标

以下 App 通过 Apple iTunes Lookup API 获取当前 artwork：

- ChatGPT
- Claude
- Gemini
- Google
- X
- Telegram
- Instagram
- Reddit
- GitHub
- TikTok
- Emby
- Speedtest
- Spotify
- Netflix

源图保存在：

```text
icons/apps/
```

同步元数据保存在：

```text
icons/apps/appstore-meta.json
```

随后 Workflow 会自动生成 QX 适配版本：

```text
icons/qx/apps/
```

### 国家 / 通用图标

国家、全局、自动选择、加密货币等通用图标会先镜像到本仓库，再生成 QX 版本，因此实际配置不必直接依赖多个第三方仓库。

---

## 自定义订阅图标的更新方式

如果要更换良心云、海獭、月兔、DMIT 或 RN-VPS 的品牌图：

1. 替换 `icons/subscriptions/` 下对应源图；
2. 手动运行 **Sync QX icons**；
3. Workflow 会重新生成：
   - `icons/qx/subscriptions/` 彩色圆形版本；
   - `icons/qx/proxy/` QX 节点资源模板版本。

> `icons/qx/` 下多数文件属于自动生成产物，不建议手工逐个修改，否则下一次 Workflow 运行时可能被覆盖。

---

### RackNerd / RackSmart

- `RackNerd` 策略组使用蓝色“双塔服务器”图案，与 RackSmart 的蓝色“服务器＋闪电”保持同系列风格；原 RN-VPS 旧路径与节点资源图标继续可用。
- `RackSmart` 暂用蓝色服务器与闪电图形，属于自定义占位图标，不是官方商标。
- `scripts/generate-vps-icons.py` 生成源图、108×108 圆形策略图标及 144×144 透明单色资源图标；自动同步会保留并重建这些文件。RackNerd 策略组推荐使用 `RackNerd-circle-v4.png`，用于绕过旧图片缓存。
- 配置使用 `icons/qx/proxy/RackNerd.png` / `RackSmart.png` 和 `icons/qx/subscriptions/RackNerd-circle-v2.png` / `RackSmart-circle-v2.png`；Clash 可引用 `icons/subscriptions/` 下同名 PNG。

## QX 图片缓存

Quantumult X 会缓存已加载的远程图标。

如果 GitHub 中的图片已经更新，但 QX 仍显示旧图：

1. 在 Quantumult X 中删除图片缓存；
2. 完全退出 Quantumult X；
3. 重新打开；
4. 必要时重新载入配置 / 更新资源。

对需要强制绕过旧缓存的策略图标，本仓库保留了类似：

```text
ChatGPT-circle-v2.png
Gemini-circle-v2.png
RN-VPS-circle-v2.png
```

这样的版本化文件名。

---

## 图标来源与说明

- App 图标：通过 Apple iTunes Lookup API 获取当前 App Store artwork；
- 国家 / 通用图标：部分来自或镜像自 [Oasisic-Icons](https://github.com/Hawaiine/Oasisic-Icons)；
- Profile / 部分辅助图标：来自 [Orz-3/mini](https://github.com/Orz-3/mini)、[FoKit/Scripts](https://github.com/FoKit/Scripts)；
- 良心云、海獭、月兔、DMIT、RN-VPS：本仓库自定义订阅图标。

本仓库仅用于个人配置、图标整理与客户端适配。各 App、品牌名称、商标及原始 artwork 的权利归其各自权利人所有。

---

## 维护建议

- QX 策略组优先使用 `icons/qx/apps/` 和 `icons/qx/utility/`；
- QX 节点资源订阅必须优先使用 `icons/qx/proxy/`；
- Clash 可直接使用 `icons/apps/` 原始 artwork；
- 修改源图后通过 Workflow 重新生成，不建议手工维护派生文件；
- 配置中优先使用固定、区分大小写的英文文件名；
- 提交前在本地运行 `python scripts/optimize-png.py && python scripts/check-icons.py`，规则见 [docs/ICON-QUALITY.md](docs/ICON-QUALITY.md)；
- 图像内容有变化时换一个新的版本化文件名（例如 `-v3`），否则 QX / Clash 可能一直显示旧图。

---

## Repository

https://github.com/chenran71ran-oss/QX-icons

