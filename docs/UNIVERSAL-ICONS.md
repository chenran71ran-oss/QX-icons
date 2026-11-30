# 白天 / 黑夜通用图标（uni-v1）

每个 App 只有**一个文件**，在浅色和深色界面里都清晰可辨，不再需要分开的 `light` / `dark` 版本。QX 版和 Clash 版用同一份源图、同一个渲染函数生成，样式完全一致。

对照图：[`docs/preview/universal-v1.png`](preview/universal-v1.png)。**请先逐个确认对照图，再合并 PR。**

## 地址

| 客户端 | 路径 | 规格 |
|---|---|---|
| Quantumult X | `icons/qx/universal/<Name>-uni-v1.png` | 108×108，8 倍超采样（864px 渲染后缩小） |
| Clash Verge / Mihomo | `icons/clash/universal/<Name>-uni-v1.png` | 512×512，4 倍超采样（2048px 渲染后缩小） |

```ini
static=ChatGPT, ..., img-url=https://cdn.jsdelivr.net/gh/chenran71ran-oss/QX-icons@main/icons/qx/universal/ChatGPT-uni-v1.png
```

```yaml
icon: https://cdn.jsdelivr.net/gh/chenran71ran-oss/QX-icons@main/icons/clash/universal/ChatGPT-uni-v1.png
```

文件名都是新的（`-uni-v1`），QX 和 Clash Verge 不会显示旧缓存。以后样式有变化时会升级为 `-uni-v2`，旧文件保留。

## 覆盖的 App 与来源

| 来源 | App |
|---|---|
| 官方矢量（SHA-256 锁定，见 `icons/sources/official-lock.json`） | ChatGPT、Claude、Gemini、Google、Grok、Manus、Muse、Emby、GitHub、Instagram、Netflix、Reddit、Speedtest、Spotify、Telegram、TikTok、X、YouTube |
| App Store 原图（没有矢量时的后备，裁成圆形） | Cue、GrokBot、全球网测（GlobalSpeed） |

YouTube 的矢量取自 Simple Icons，用的是与其他图标相同的固定 commit。

## 一个文件兼顾白天和黑夜的规则

由 `scripts/build-universal-icons.py` 实现：

1. **官方颜色不变。**
2. **补上官方 Logo 里的白色或黑色镂空。** 例如 Telegram 的纸飞机、GitHub 的猫、YouTube 的播放三角、Reddit 的脸、Emby 的三角、Spotify 的声波。这样 Logo 不会「透出」面板底色。
3. **只在对比度不够的地方加描边。** 判断依据：在 4 种面板（白 `#FFFFFF`、浅灰 `#F2F2F7`、黑 `#000000`、深灰 `#2C2C2E`）上能否达到 WCAG 3:1。
   - **颜色太深、在深色面板上看不清**（ChatGPT、X、GitHub、Grok、Manus、Speedtest 等单色标志）：加浅色描边 `#F5F7FA`，即「深色标志 + 浅色描边」。
   - **颜色太浅、在浅色面板上看不清**（Telegram 蓝、Spotify 绿、Claude 橙、Emby 绿、Gemini / Google / Instagram 的渐变）：加同色相的中间调描边。它的亮度刚好在 4 种面板上都能达到 3:1。
   - **两种情况都有**（例如 TikTok 的黑色主体加青色描边层）：也用中间调描边。这是对你需求的一处调整：浅色描边在白色面板上看不见，青色部分会达不到 3:1，所以 TikTok 的外描边是深青色，不是浅色。
   - 每个独立的形状统一使用一种描边，不会沿着渐变一段一段地变色。
4. 描边宽度为画布的 3%（QX 约 3px，Clash 约 15px），两种尺寸比例相同。

## 自动校验

| 检查 | 脚本 | 标准 |
|---|---|---|
| 对比度 | `check-universal.py` | 每个图标（QX 和 Clash 两个版本）分别放在 4 种面板上，≥ 90% 的边缘在 3px 以内能找到 ≥ 3:1 的分界。任一面板不达标就报错 |
| QX 与 Clash 一致 | `check-universal.py` | Clash 512 缩到 108 后与 QX 版比对，平均差 ≤ 3、p99 ≤ 48 |
| 文件齐全 | `check-universal.py` | 清单里每个 App 两个文件都在，没有多余文件 |
| 与脚本一致 | CI | 重新生成后与仓库里的文件逐字节相同 |
| 官方造型 | `verify-official-icons.py` | 与官方矢量的吻合度 ≥ 0.90（允许描边让轮廓加粗最多 4px） |
| 分辨率 / 体积 | `check-icons.py` | QX 108×108、≤ 32 KB；Clash 512×512、≤ 128 KB |

当前结果：21 个 App × 2 个客户端 × 4 种面板，全部通过。

## QX 能否用更大的图？需要你在手机上实测

我没法在这里运行 Quantumult X，只能把测试图准备好，由你在 iPhone 上对比。测试图放在 `icons/qx/size-test/`，同一个图标各有 4 种尺寸：

```text
icons/qx/size-test/ChatGPT-108-test1.png
icons/qx/size-test/ChatGPT-144-test1.png
icons/qx/size-test/ChatGPT-216-test1.png
icons/qx/size-test/ChatGPT-324-test1.png
（Telegram 同样有 4 个）
```

测试方法：

1. 建 4 个临时策略组，每个使用一种尺寸；
2. 分别在浅色和深色模式下截图；
3. 放大截图，对比清晰度和边缘。

如果 216 或 324 明显更清晰，我再把 QX 版整体换成更大的尺寸，以 `-uni-v2` 发布。如果看不出区别，就保持 108（文件最小，加载最快）。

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
