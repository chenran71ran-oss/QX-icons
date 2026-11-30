# 白天 / 黑夜通用图标（uni-v2）

每个 App 只有**一个文件**，浅色和深色界面都清晰可辨，不再需要分开的 `light` / `dark` 版本。QX 版和 Clash 版用同一份源图、同一个渲染函数生成，样式完全一致。

对照图：[`docs/preview/universal-v2.png`](preview/universal-v2.png)。**请先在 QX 和 Clash 里实测并逐个确认，再合并 PR。**

## v1 → v2：取消描边

v1 在对比度不够的地方加了描边。在 QX 深色卡片上实测时，ChatGPT、Muse 等图标的描边像一圈生硬的边框，效果不好。v2 改为：

- **彩色标志**（Claude、Gemini、Google、Muse、Emby、Instagram、Netflix、Reddit、Spotify、Telegram、YouTube）：保持官方颜色，**不加描边**。
- **单色标志**（ChatGPT、Grok、Manus、X、GitHub、Speedtest，以及 TikTok 的主体）：改用中性灰 `#767676`，**也不加描边**。它与白 `#FFFFFF`、浅灰 `#F2F2F7`、黑 `#000000`、深灰 `#2C2C2E` 的对比度分别为 4.5、4.1、4.6、3.1，都达到 WCAG 3:1。这和仓库原有 `day-night` 主题用的灰色相同。
- **底板版（可选）**：上面 7 个单色标志另有 `-uni-v2p.png`，是官方深色标志放在白色圆形底板上，类似 App 图标。标志占底板直径的 70%。请和灰色版一起实测，选一种。
- 官方 Logo 里本来是白色或黑色的镂空照样补上，例如 Telegram 的纸飞机、GitHub 的猫、YouTube 的三角、Spotify 的声波，这样 Logo 不会透出背景色。

## 地址

| 客户端 | 路径 | 规格 |
|---|---|---|
| Quantumult X | `icons/qx/universal/<Name>-uni-v2.png` | 108×108，8 倍超采样（864px 渲染后缩小） |
| Clash Verge / Mihomo | `icons/clash/universal/<Name>-uni-v2.png` | 512×512，4 倍超采样 |
| 底板版（7 个单色标志） | 同上目录，`<Name>-uni-v2p.png` | 同上 |

文件名都是新的，QX 和 Clash Verge 不会显示旧缓存。

## 来源

| 来源 | App |
|---|---|
| 官方矢量（SHA-256 锁定，见 `icons/sources/official-lock.json`） | ChatGPT、Claude、Gemini、Google、Grok、Manus、Muse、Emby、GitHub、Instagram、Netflix、Reddit、Speedtest、Spotify、Telegram、TikTok、X、YouTube |
| App Store 原图（没有矢量时的后备，裁成圆形） | Cue、GrokBot、全球网测（GlobalSpeed） |

## 自动校验

| 检查 | 脚本 | 标准 |
|---|---|---|
| 可辨识度 | `check-universal.py` | 每个图标的 QX 和 Clash 版本分别放在 4 种面板上测。≥ 90% 的边缘要有清晰分界：WCAG 对比度 ≥ 3:1，**或**色差 ΔE ≥ 25（例如 Spotify 绿在白底上亮度对比低，但颜色差别明显）。任一面板不达标就报错。底板版和 App Store 原图版检查的是圆盘里的内容，不检查圆盘外沿。App Store 原图自带柔和渐变，阈值为 60% |
| QX 与 Clash 一致 | `check-universal.py` | Clash 512 缩到 108 后与 QX 版比对，平均差 ≤ 3、p99 ≤ 48 |
| 文件齐全 | `check-universal.py` | 清单里每个图标两个文件都在，没有多余文件 |
| 与脚本一致 | CI | 重新生成后与仓库里的文件逐字节相同 |
| 官方造型 | `verify-official-icons.py` | 在 Clash 512 文件上检查，与官方矢量的吻合度 ≥ 0.90（分辨率够高，细线也能准确比对）。QX 108 文件必须与对应的 Clash 版一致，所以同样受这项约束 |
| 分辨率 / 体积 | `check-icons.py` | QX 108×108、≤ 32 KB；Clash 512×512、≤ 128 KB |

## QX 尺寸实测

测试图在 `icons/qx/size-test/`：ChatGPT、Telegram 各有 108 / 144 / 216 / 324 四种尺寸，文件名为 `-test2`，已是 v2 样式。如果 216 或 324 在手机上明显更清晰，就把 QX 版换成更大的尺寸；如果看不出区别，就保持 108（文件最小，加载最快）。

## 本地重新生成

```bash
python scripts/build-universal-icons.py
```

```bash
python scripts/optimize-png.py
```

```bash
python scripts/check-universal.py
```

```bash
python scripts/render-preview.py
```
