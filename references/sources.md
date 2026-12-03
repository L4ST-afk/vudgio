# 判据来源索引（Constraint & Criterion Source Catalog）

> 归属：约束满足闭环 · 第 1 步「采集约束」与第 2 步「定达成判据」的来源登记。
> 本索引登记本 skill 各判据的出处、取用边界与处理方式，供写「可机判的达成判据」时溯源；它不是设计灵感库，也不给界面定基调。

## 目录

- [核心机制与工程方案对照表](#核心机制与工程方案对照表)
- [最佳实践与维护规约](#最佳实践与维护规约)
- [方法来源：约束满足轴](#方法来源约束满足轴)
- [2026-11-14 新增判据来源](#2026-11-14-新增判据来源)
- [2026-11-14 第三波：两份私有工作法与单文件规格](#2026-11-14-第三波两份私有工作法与单文件规格)
- [2026-11-24 新增来源（软链，不内化）](#2026-11-24-新增来源软链不内化)
- [2026-11-25 动效工具指针（只登记入口，⛔ 内化用法）](#2026-11-25-动效工具指针只登记入口内化用法)
- [2026-11-28 UI Arc 组件 catalog](#2026-11-28-ui-arc-组件-catalog逐项遍历freepro-分级处理)
- [2026-11-30 Kubai Icons 图标库](#2026-11-30-kubai-icons-图标库补齐缺图标时的指针)

## 核心机制与工程方案对照表

| 规范 ID | 核心工程领域 | 可判约束与阈值 | 执行器与验收边界 |
|---|---|---|---|
| **ENG-01** | 阴影与祖先裁切 | 外扩安全距离 = offset + blur + spread；内层圆角、外层投影分层；透明窗口物理尺寸与祖先同步 | 阴影容器与 overflow: hidden / clip-path 祖先须保持足够边距；详见 [避坑指南](desktop-pitfalls.md) |
| **ENG-02** | 动效中间帧遮罩 | 文字升起动效与位移同步的渐变羽化遮罩（Gradient Mask），消除水平硬切线 | 仅限单向位移或渐隐出现；复杂三维形变需结合 SVG 遮罩 |
| **ENG-03** | `clip-path` 曲线 | `clip-path: inset(...)` 必须显式携带 `round` 参数，继承宿主圆角曲率 | 自动化 DOM 矩形检测无法验证圆角像素，需人工肉眼或截图复核 |
| **ENG-04** | 滚动槽位抖动 | 根滚动容器配置 `scrollbar-gutter: stable` 保留槽位，防弹窗打开时页面横跳 | 嵌套桌面面板按实际滚动归属容器配置，避免多层重复预留 |
| **ENG-05** | 输入框自适应增高 | 三层机制：`field-sizing: content` / ResizeObserver、外层弹性高度过渡、外层 `overflow: visible` | 设定明确 `max-height`，超出后转内部滚动；详见 [组件实现](components-motion.md) |
| **ENG-06** | 局部滚动条收敛 | 自适应输入框等微交互区域用 `scrollbar-width: none` 消除粗糙的灰色系统滚动条外观 | **严禁全局禁用**；必须完整保留鼠标滚轮、触控手势与键盘滚动语义 |
| **ENG-07** | CJK 伴生键守卫 | 记录 `compositionend` 时间戳；500ms 内到达的伴生 Enter 拦截并立即清空时间戳 | 确保中文拼音选词时不误发，同时不误吞后续正常连续击键 |
| **ENG-08** | 分栏拖拽与取消闭环 | 边缘（≤18% 或 ≥82%）折叠吸附；按 `Escape` 取消拖拽时，状态机显式重置并保留 `previousRatioRef` | 防止取消拖拽导致分割手柄 DOM 被卸载而引发界面死锁 |
| **ENG-09** | 纯 CSS 滚动渐变遮罩 | Chromium 115+ 用 CSS Houdini `@property` 与 `animation-timeline: scroll()` 在合成器线程驱动 | 达成 0.0% CPU 占用与 0ms 主线程阻塞（Zero-JS），替代频繁 JS 测距 |
| **ENG-10** | Broker-Replica 多窗口 | 主窗口为权威 Broker，独立弹出窗口为 Replica 订阅不可变状态流；工作区基线乐观锁仲裁 | 防多窗口并发写入或修改同一会话/文件时发生状态脏覆盖 |
| **ENG-11** | 视口智能跟随算法 | 基于 `distanceFromBottom` 动态判定：贴底时平滑跟随，向上翻阅时冻结自动滚动 | 防模型高速流式吐字时拽回正在阅读历史消息的用户 |
| **ENG-12** | RICH 任务控制权 | 可见（Visible）、可解释（Explainable）、可介入（Interruptible）、可收回（Revocable）、可追责（Accountable） | 明确授权影响范围；只读操作自动放行，破坏性操作显式呈现受影响对象 |
| **ENG-13** | 正交分层布局 | 主对话层、过程时间轴层、工具执行卡片层、独立产物工作台层（Artifacts）四层物理隔离 | 严禁将所有长代码、Diff、工具输出强行压在单一纵向消息气泡流中 |
| **ENG-14** | 自动化裁切审计 | 脚本 `scripts/clip_audit.js` 深度遍历检测所有投影与裁切祖先并计算物理交集 | 交付硬性门禁为 `cut === 0`；范围盲点：需指定目标组件的父容器为 root |

---

## 最佳实践与维护规约

1. **增量演化原则**：在具体项目中探出新桌面避坑方案时，按“触发症状 → 根因机制 → 最小解法 → 验证标准”提炼为通用模式并增补入本索引；
2. **保持解耦与通用性**：本 skill 沉淀通用交互物理、CSS 标准规范与现代桌面架构模式，避免依赖特定私有路径或私有工具链；
3. **真实运行时检验**：任何动效与阴影修复，须在对应桌面外壳（Electron / Tauri / 真实浏览器引擎）中，以真实缩放比（DPI）与真实输入设备作终验。

## 方法来源：约束满足轴

本 skill 的方法轴是「约束满足」：先列可机判约束，再写带命令／阈值的达成判据，再求满足解，最后逐条验证，三态结论为过／不过／证据不足。方向**不是必经步骤**，只是约束的一个可选解空间；评审不打审美分，只逐条验判据（`cmd` 绿 / `none` + 归因），⛔ 不给模糊分。

这条轴不是凭空落的，它从两处本地方法源合流而来，两处都在本表登记、可顺着查：

| 方法源 | 取用了什么 | 落在本 skill 哪里 | 边界 |
|---|---|---|---|
| **通用工作法（私有，不随包）** | 断言账、测量纪律、检查器工程（§2.272 判据要能被执行、§2.31 删除集对账、§2.55 断言钉不变式） | 第 2 步「定达成判据」的可机判形态；每条判据配执行器与读数；判据账 14 件测试 | 只取通用工作法，不取具体条目号与实测数字 |
| **协作评审法（私有，不随包）** | 三态结论（过／不过／证据不足）、达成判据前置、证据账 | 第 5 步「判据验收」的三态结论；「缺画面缺材料一律证据不足」 | 不取课型与教学法 |

「先定可判约束、再让实现朝它靠」这一取向，是上面两条合流后的本地推演；判据正文 2026-11-18／11-20 两轮整库重写，按行比对无任何外部来源的共有散文。本地来源逐条登记在上表与下方各节，⛔ 引用任何新来源须单成立条并写清许可与署名。

---

## 2026-11-14 新增判据来源

> 路径一栏写的是**归属**，不是可访问地址：`<skills 根>` 指本机技能库根目录，随宿主不同；开源分发时不带任何绝对路径。

| 来源 | 路径 | 取用 | 许可/处理 |
|---|---|---|---|
| Refactoring UI（约束与诊断层） | `<skills 根>/refactoring-ui` | Step 0 五样、三级解析、Twelve Laws 精选、Workflow B 顺序、Workflow D 表格与 sweep order、色阶/对比度算法 | 库内技能；只移植算法并标注出处 |
| impeccable（架构） | `<skills 根>/impeccable` | 四型、命令面、craft-floor、Subtract before add、PRODUCT/DESIGN 双产物 | 库内技能（Apache 2.0）；不搬 launcher / detector hook / live |
| apple-design（手感） | `<agents skills 根>/apple-design` | 可中断、速度交接、动量投影、1:1、橡皮筋、空间一致性、方向暗示 | 库内技能；去 iOS 专属材质与 haptics |
| emil-design-eng（动效） | `https://github.com/emilkowalski/skills` | 动画四问、三条缓动、时长表、组件手感、性能红线、Before/After/Why | MIT，Copyright 2026 Emil Kowalski；改写并署名 |
| design-taste-frontend（反 AI 腔） | `<skills 根>/design-taste-frontend` | 拒做清单、em-dash 判据（仅英文界面） | 库内技能；本卷只收判据 + 指针 |

---

## 2026-11-14 第三波：两份私有工作法与单文件规格

| 来源 | 路径 | 取用 | 边界 |
|---|---|---|---|
| 协作评审法（私有） | （本机，不随包） | 三态结论（过／不过／证据不足）、达成判据前置、证据账 | 不取课型与教学法 |
| 通用工作法（私有） | （本机，不随包） | 断言账、测量纪律、检查器工程、排版属性行为验证 | 派发档位在私有工作法里，不复制 |
| 私有评审档 | （本机，不随包） | 四段式中的「诚实缺口」与可证伪性 | 27 条是教学/人际/管理知识，只借格式，不借内容 |
| web-design-engineer | `<skills 根>/web-design-engineer` | 单文件 HTML/JSX 结构、内联资源、零构建边界 | 只抽一卷，原技能保留 |

---

## 2026-11-24 新增来源（软链，不内化）

| 来源 | 路径 | 取用 | 许可／处理 |
|---|---|---|---|
| Astryx（Meta 开源设计系统；Beta） | `https://github.com/meta/astryx`｜文档 `https://astryx.atmeta.com/docs/theme`｜沙盒 `https://astryx.atmeta.com/sandbox/pages/example-cards/` | ① 「主题＝一组 CSS 自定义属性覆盖，改一处全局生效，不 fork 不包裹组件源码」这一条机制，作「要多主题成体系」场合的指路；② 定制阶梯五级（原样用 → 调令牌 → `className` → 自己的 CSS → eject 拥有源码）作「改动越深责任越大」的边界说明 | MIT，Copyright Meta Platforms, Inc.；**只登记指针与机制，⛔ 不搬它的 token 值、七套主题的字体与组件源码**（字体再分发授权另算）；**⛔ 不内化版本号与安装命令**——版本以发行页为准（v0.7.11 之后已到 0.7.17，写死必腐）；与本库主机中立（不装 React／StyleX）的取向不同，故不进判据正文 |

**为什么只软链**：Astryx 的价值在「主题即令牌层」这一条工程取向，而非它的视觉产物；它的七套主题各配第三方字体（Figtree／Fraunces／DM Sans／Playwrite／Poppins／Crimson Text 等），照搬会把授权问题变成法律问题。本卷取机制、留指针，视觉仍自写。

---

## 2026-11-25 动效工具指针（只登记入口，⛔ 内化用法）

| 来源 | 路径 | 取用 | 许可／处理 |
|---|---|---|---|
| GSAP | `https://gsap.com/`｜`https://github.com/greensock/GSAP` | 本卷已在 [滚动叙事](scroll-narrative.md)「实现约束」把它当库方案（ScrollTrigger 的 scrub／once／pin、SplitText、Flip，与 Lenis 接同一时钟）；此处只补入口，⛔ 不新增用法 | 以官方授权页为准（免费范围随版本变动，⛔ 写死结论） |
| Lenis | `https://github.com/darkroomengineering/lenis` | 平滑滚动件；判据仍是「只改善手感、⛔ 算作动效」，后台／表单／长文档不开全局 | MIT |
| React Bits | `https://reactbits.dev/`｜`https://github.com/DavidHDev/react-bits` | **React 栈**的组件级动效片段参考源：会动的标签、背景、按钮可作取材，取回后按四问删减 | MIT ＋ Commons Clause：可用于自己的项目，⛔ 不得把组件库本身再分发或售卖；部分材质另引第三方（Paper Shaders Apache 2.0 等），逐件看 NOTICE |
| 21st.dev | `https://21st.dev/` | React／Tailwind 片段检索，作 React Bits 的替代源；同一套取材纪律 | 平台聚合，许可逐件核；⛔ 整页模板直用 |

**为什么只登记**：这条清单里前两件本卷早就有判据（GSAP 是合格 fallback、Lenis 只算手感），真正新增的只有「React 栈去哪找现成片段」这一个取材入口。⛔ 因为多了三个链接就放松「原生优先、一上手就上库」的禁令；⛔ 为用某段片段而给项目新增第二套动画运行时。

---

## 2026-11-28 UI Arc 组件 catalog（逐项遍历，free／Pro 分级处理）

> 本组为 [动效](motion.md)「UI Arc 差集与冲突裁决」与遍历账 `internal-reviews/UIARC-COMPONENT-TRAVERSAL.md` 的来源登记。每项来源单独立条，写明 free／Pro 的不同处理。Arc 参数只作来源证据，⛔ 不覆盖浮龟现有令牌；未本机实测的观感标「待真机复核」。

| 来源 | URL／路径 | 取用 | 许可／处理 |
|---|---|---|---|
| UI Arc 官方 catalog 索引（free） | `https://uiarc.dev/r/catalog.json`，generatedAt `2026-11-27T14:53:35.434Z` | 逐项读 122 个 free component 的 motion／accessibility／responsive／performance／whenToUse／whenNotToUse／aiNotes，作机制核验与差集证据 | 公开机器索引；free 项另可读公开 markdown。只取机制与理念，⛔ 不整段复制文案或源码 |
| UI Arc 官方 catalog 索引（Pro） | 同上，134 个 `tier=pro` 项 | **只读** catalog 公开说明字段，提炼机制理念（共享指示、尺寸 morph、rAF 清理、就地确认等） | Pro：⛔ 不重建源码、不绕 token／登录／访问控制、不复制或改写其源码；只登记理念与来源证据 |
| UI Arc 官方 motion skill | `https://uiarc.dev/r/skills/arc/motion.md` | spring.smooth／snappy／morph 的「报告状态零过冲、小生命感只给反馈」理念；stagger 总量 <0.4s；blur 仅短暂交叉淡化 | 公开说明；参数只作证据，与浮龟 <300ms／零过冲／glass blur ≤12px 冲突时按浮龟现值，逐项裁决见 motion.md |
| UI Arc 官方 accessibility skill | `https://uiarc.dev/r/skills/arc/accessibility.md` | 键盘焦点环统一、语义、状态 `role=status`／`aria-live`、reduced-motion、对比度边界 | 公开说明；与浮龟 interaction-feel 键盘路径一致，只作互证，不搬其组件实现 |
| UI Arc 官方 responsive skill | `https://uiarc.dev/r/skills/arc/responsive.md` | 390／768／1024／1440 断点、hover 仅增强、手势有按钮路径、输入框 16px 防 iOS 缩放 | 公开说明；只取可判边界，⛔ 不内化其断点令牌 |
| UI Arc 官方 composition skill | `https://uiarc.dev/r/skills/arc/composition.md` | 「⛔ 不 remount 动画元素、key 稳定、不在 render 内定义组件」→ 浮龟「保持挂载避免动画重启」判据 | 公开说明；只取工程约束，⛔ 不搬 React 实现 |
| UI Arc 组件公开 markdown 页 | `https://uiarc.dev/components/<id>/markdown`（逐项 URL 见遍历账） | 抽查 free 项（button、button-group、animated-counter、bottom-sheet、confirm-morph 等）交叉核对 catalog 字段 | free：可读公开 markdown 作机制核验；Pro：⛔ 不取 registry 源码（Pro 项无 registry URL），仅 catalog 公开字段 |

**取用纪律**：本组只把「机制＋可判边界＋来源证据」写进浮龟现有卷（motion.md／interaction-feel.md／components-motion.md），⛔ 不新建平行卷、⛔ 不把 React／Motion／shadcn 变成浮龟硬依赖、⛔ 不复制 Arc 整套令牌。采纳／不采纳计数与九类差集见 motion.md；逐项 256 行留账见遍历账。

---

## 2026-11-30 Kubai Icons 图标库（补齐缺图标时的指针）

> 本组为 [craft-floor.md](craft-floor.md)「三条不可协商」第 2 条与 [02 基础组件](02-primitive-components.md) 里图标相关条目的取材入口。**只补「缺图标去哪找」，⛔ 不放松「一个产品一套图标、⛔ 混库」。** 它**不是默认入口**：确认项目自有图形覆盖不了，才走到这一节。

| 来源 | URL／路径 | 取用 | 许可／处理 |
|---|---|---|---|
| Kubai Icons 图标库 | 库 `https://icons.kubai.design/`｜仓库 `https://github.com/kubai087/kubai-icons`｜许可 `https://icons.kubai.design/license/` | 在 brief 明确要图标、而项目自有图形不足以覆盖时（**必需前提，见下「取用纪律」第 1 条**），作**统一风格缺图标的补齐源**；四种形态（layered／two-tone／line／solid）任选**一套**贯穿全站 | **图标与四个包（`kubai-icons`／`-react`／`-vue`／`-static`）MIT**，可商用、可改、可再分发，须随源码保留版权声明；⛔ **网站本体 all rights reserved**（代码、文案、版式不得复制或再托管）；**skill 走单列的 Kubai Icons License（source-available）**，与本库无关，⛔ 不取 |
| 按 URL 取单枚（免装包） | `https://icons.kubai.design/api/icon/<名>.svg?color=<6位hex>&variant=color\|soft&badge=<semantic\|hex>&size=<16–2048>` | 单文件交付、无构建步骤、agent 直取时的首选入口；样式色一句 `color=` 就能跟产品强调色走 | 参数越界回 400（`size=8`、`color=zzz`、未知 `variant` 实测均 400），扩展名不可省（无 `.svg` 回 404），故 ⛔ 手拼 URL 后不回读 |
| 静态包与元数据 | jsDelivr `https://cdn.jsdelivr.net/npm/kubai-icons-static@0/svg/<名>.svg`；元数据 `.../@0/icons.json`（2026-11-30 实测 3,078 条，字段 `name`／`category`／`tags`／`since`） | 要 icon 名清单与分类、或要锁版本离线留档时走这里；`@0` 是浮动主版本，要长期可复现的地址写死精确版本 | 同上 MIT；**元数据 3,078 条 ≠ 站点自述 5,318 枚**（后者含四套风格变体），报数前先说明口径 |

**取用纪律（与「三条不可协商」第 2 条同一把尺）**：

1. **先查有没有自己的**：能用项目既有图形、字符或编号解决的，⛔ 引第三方库。混库是这条纪律的头号破口——同一屏里出现两种描边端点，比缺图更糟。
2. **取回的是文件，不是运行时**：`kubai-icons-react` 这类包会带进一套动画运行时；本库「原生优先、⛔ 一上手就上库」的取向不变，**默认取 SVG 单体（`api/icon/*.svg` 或 `svg/` 目录）**，要动画先问四问（见 [motion.md](motion.md)），过了才考虑装包。
3. **色值不照抄**：图标一律按产品令牌着色（`color=` 传令牌解析出的十六进制，或干脆自己改 `fill`），⛔ 用它的默认 `#5393FF` 当主题色；⛔ 因为它的四色调色板好看就改产品配色。
4. **画布有外扩留白**：文件 `viewBox` 是 `-2.5 -5.5 36 36`，为投影预留了边距，**要 24px 的视觉尺寸就把文件渲染成 28px**，否则看起来比同排图标小一号。
5. **只当图标用**：两色渐变、徽标变体都算**状态表达**，⛔ 当装饰铺满页面；一个界面里徽标只用于确实存在的状态（未读、告警），⛔ 为了热闹加。
6. **不许拿它当「有出处」的证据**：它的风格是它的判据，不是本库判据。引用时只写「图标取自 Kubai Icons（MIT）」，⛔ 把它写成设计决策的依据。

**为什么只给指针**：这个库的价值是「缺图标时有同一套描边语言可补」，而不是一套要内化的设计系统；它的四套风格本身与浮龟「一个产品一套图标语法」的判断无关——那是产品定的事。故登记入口与四条硬边界，视觉仍自写。

**未验**：本机未在真实项目里做过「按它补齐十个图标、与自绘图标同屏」的观感复核；上面第 4 条的外扩换算按官方静态文档所述与实测 `viewBox` 推算，⛔ 未在浏览器渲染比对。真给项目用了，把「同屏混排是否协调」一条实测记到这里。
