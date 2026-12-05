# 几何边界：内容、位图、定宽三件事

> 归属：约束满足闭环 · 第 2 步「定达成判据」。这一卷收的是**只有渲染过才量得出来**的判据——源码里看不出来，眼感也只能看出一半，所以必须由程序量。

## 目录

1. [母题：容器边界背叛内容边界](#一母题容器边界背叛内容边界)
2. [三条硬判据](#二三条硬判据)
3. [怎么跑](#三怎么跑)
4. [中间帧：动效类判据不能只看落定](#四中间帧动效类判据不能只看落定)
5. [盲点](#五盲点)
6. [验收与缺口](#六验收与缺口)

## 一、母题：容器边界背叛内容边界

三个反例都在 2026-12-01 同一个页面上出现，彼此无关，但错法同源：**容器的边界与内容的边界不是同一条线**，而所有检查都只看了其中一侧。

- **圆角削内容**：窄屏断点给一条胶囊条加了 `border-radius:0`，却没管另一个仍带 `999px` 圆角的兄弟容器，它的宽度恰好等于内容宽度，右缘与末项严丝合缝 —— 翻牌动画把牌推上去时，最后一张牌的右上角被削成一个弧形缺口。源码里两侧都「对」，渲染出来差 19px。
- **位图被拉伸**：手机上转了一次屏，`<canvas>` 的位图还是竖屏时的尺寸，CSS 盒子已经变成横屏宽 —— 浏览器把旧位图拉满新盒子，等于一张图被横向扯开。切回竖屏时又扯回来，观感是「背景动效变形了」。
- **定宽抖动**：翻牌过程中，承载船名的容器宽度跟着内容走，牌一翻就收窄，整条动画在抖。要的是「按全池最长船名定死」，代码里写的是 `max-content`。

三条的共同点：**判据必须带一个量出来的数**，不能是「看起来还好」。

## 二、三条硬判据

| 判据 | 内核 | 阈值 | 钉住什么 |
|---|---|---|---|
| 圆角不削内容 | `filletCut(inner, box, radius)` | **= 0**（≤0.5px 容差） | 内容盒的四个角点是否落进容器圆角禁区 |
| 位图不被拉伸 | `canvasMisfit(bw, bh, cssW, cssH, dpr)` | **dw ≤ 1 且 dh ≤ 1** | `canvas.width/height` 是否等于 `clientWidth×dpr` |
| 定宽不抖 | `widthDrift(a, b)` | **= 0**（≤0.5px 容差） | 同一元素两次采样的宽度差 |

三条都由 `scripts/edge_audit.js` 实现，浏览器侧可直接跑到 DevTools 控制台里；Node 里 `require` 只测内核，不假装测过 DOM 采集层。

判据原文照抄，改一个等号就算改判据：

```
filletCut === 0
canvasMisfit.dw ≤ 1 && canvasMisfit.dh ≤ 1
widthDrift === 0
```

## 三、怎么跑

**改完页面，先跑转屏序列**（这是唯一能复现 resize / orientationchange 时序问题的跑法）：

```bash
node scripts/take_shots.mjs page.html --rotate 390x844,844x390,390x844 --rotate-watch "#ui" --out shots
```

- 三段都在**同一个页面**上，只改 `Emulation.setDeviceMetricsOverride`，不重新导航。每个尺寸各开一次页面（`--size a,b,c`）是测不到转屏的，那等于连开三个新窗口。
- 首尾同尺寸是推荐写法：`390 → 844 → 390` 才测得到「转回来的那一次」，所以 `--rotate` 不去重。
- 每段出一张 PNG，几何快照落在 `shots/rotate.json`；`--rotate-watch` 指定的元素跨段宽度差 0 才算过。
- 有一处几何不一致就退出码 1，并在 stderr 指名是哪个元素、差多少。

**单点复核**：把 `scripts/edge_audit.js` 整段粘进 DevTools 控制台，末行自动跑一次无参审计，`console.table` 出发现项。要指定根节点改末行为 `edgeAudit({ root: '.screen' })`。

**只测内核**（改判据时先跑这个）：

```bash
node -e 'const {filletCut}=require("./scripts/edge_audit.js");
console.log(filletCut({left:0,top:0,right:100,bottom:40},{left:0,top:0,right:100,bottom:40},20))'
```

## 四、中间帧：动效类判据不能只看落定

`settleAnimations()` 一律「等动画停再截」，对**静态**判据是对的；对**动效**恰好相反——动画的中段才是出问题的位置（翻到一半牌宽变了、扫描线挣脱了、容器在中间帧被裁）。

判据：**动效类问题必须在帧序列上验，至少含 1/3、1/2、2/3 三个时刻**。

```bash
node scripts/take_shots.mjs page.html --frames 9 --out shots
```

`--frames` 已在：均匀取 2–120 帧并标时间，出 `motion-sequence.png`。这一条不需要新脚本，缺的一直是「动效要看中间帧」这个判据本身。取到帧之后，中间帧同样要过第一节那三条几何判据——静态图过了、中间帧没过，就是没过。

## 五、盲点

⛔ 别把这一卷当成「几何都查过了」。量不出来的还有：

- **CSS 背景图被拉伸**：`background-size` 写错时位图被拉，但 DOM 里没有 `canvas`、没有 `img`，量不到任何数。只能靠截图比对，或直接审 `background-size` 的语义。
- **百分比圆角**：`border-radius: 38%` 这类按宽高各自缩放，`filletCut` 直接跳过并记 skipped，不猜。
- **纯装饰层**：只把「含自身文字的元素」当内容。渐变、纹理、遮罩被圆角削掉，多数是设计意图，报了也是噪音。
- **真机 DPR**：`canvasMisfit` 按 `devicePixelRatio` 比，桌面仿真下 DPR 1／2 都能测，但真机的 fractional DPR（1.5、2.625）要在真机上跑。
- **只量了可见元素**：`display:none` 的元素盒子是 0，量出来的「一致」没有意义。

## 六、验收与缺口

- 判据有执行器、且接进 CI：`tests/test_edge_audit.py`（内核 + 变异闸）、`tests/test_take_shots.py` 里的两条 `--rotate` 用例。
- 变异闸钉的是「判据没被改成恒过」：`Math.sqrt(`、`d - r`、`Math.abs(Number(bitmapW)` 三处一旦消失，测试就红。
- 已知缺口：`--rotate` 只在 Chromium 的 `setDeviceMetricsOverride` 上验过；Safari/WebKit 的 `orientationchange` 节奏不同（常慢一拍），本卷的判据取的是**落定后**的状态，所以允许「晚一拍才修好」的实现通过——真要抓「修得晚」，得另外做时序判据，这一版没做。
