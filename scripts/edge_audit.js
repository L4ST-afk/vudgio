/* edge_audit.js · 几何边界审计（geometry-edges.md 的执行体）

量的是「容器边界」背叛「内容边界」的三件事。这三件在源码里都看不出来，
只有渲染过、量过盒子才成立：

  ① 圆角裁切削内容：容器 overflow:hidden / clip-path + 圆角 ⇒ 内容伸进圆角禁区就被削掉一角。
     判据 filletCut === 0。
  ② 位图被 CSS 拉伸：canvas 的 width/height（位图）与 clientWidth×dpr（盒子）不等 ⇒ 浏览器把
     旧位图拉满新盒子。判据 canvasMisfit 的 dw/dh 均 ≤1px。转屏后最常出现。
  ③ 定宽容器抖动：同一元素两次采样的宽度不一致（翻牌、数字滚动、状态胶囊）。
     判据 widthDrift === 0。

用法一（浏览器）：整段粘进 DevTools 控制台或 Runtime.evaluate / Playwright
`browser_evaluate`。末行默认执行一次无参审计，结果打到 console.table。
要传参就把末行改成 `edgeAudit({ root: '.screen' })`。

用法二（Node，只测内核）：
  const { filletCut, canvasMisfit, widthDrift } = require('./edge_audit.js');
  filletCut({ left:0, top:0, right:96, bottom:40 },      // 内容盒
            { left:0, top:0, right:100, bottom:40 },      // 容器 padding 盒
            20);                                          // 圆角半径

口径与盲点（⛔ 别当成「全查过」）：
- 圆角只认 px 值；`border-radius: 38%` 这类百分比角**跳过并报 skipped**，不猜；
- 内容取「含文字的元素的并集」，纯装饰层（渐变、纹理、遮罩）不算内容——它们被削是设计；
- 只查有裁切的祖先（overflow 非 visible 或 clip-path 非 none），没有裁切就不存在「削」；
- canvas 判据按 `min(devicePixelRatio, 实际)` 比对位图；DPR 变化的真机场景要在真机跑；
- 抖动要两次采样，本文件给 snapshot()/diff() 两个纯函数，采样时机由你决定
  （推荐：同一状态静置 300ms 采一次，动效中间帧再采一次）。
*/
(function (global) {
  "use strict";

  var EPS = 0.5;          // 亚像素取整容差；判据里的「0」都按 0.5px 折算
  var CANVAS_TOL = 1;     // 位图差 1px 以内算取整，不算拉伸

  // ── 内核一：内容伸进圆角禁区的最大像素量（0 = 干净） ─────────────────────
  // 只看四个角点：角点落进「以圆心为心、半径 r 的圆外」且仍在角区内 ⇒ 那个角被削。
  function filletCut(inner, box, radius, corners) {
    if (!inner || !box) return 0;
    var r = Math.min(Number(radius) || 0, (box.right - box.left) / 2, (box.bottom - box.top) / 2);
    if (!(r > EPS)) return 0;
    var use = corners || ["tl", "tr", "br", "bl"];
    var pts = {
      tl: [inner.left, inner.top], tr: [inner.right, inner.top],
      br: [inner.right, inner.bottom], bl: [inner.left, inner.bottom],
    };
    var centers = {
      tl: [box.left + r, box.top + r], tr: [box.right - r, box.top + r],
      br: [box.right - r, box.bottom - r], bl: [box.left + r, box.bottom - r],
    };
    var worst = 0;
    use.forEach(function (k) {
      var p = pts[k], c = centers[k];
      // 角区外（沿该角的两条直边覆盖的范围）不归这个角管
      var insideX = (k === "tl" || k === "bl") ? p[0] < c[0] : p[0] > c[0];
      var insideY = (k === "tl" || k === "tr") ? p[1] < c[1] : p[1] > c[1];
      if (!insideX || !insideY) return;
      var d = Math.sqrt((p[0] - c[0]) * (p[0] - c[0]) + (p[1] - c[1]) * (p[1] - c[1]));
      if (d > r + EPS) worst = Math.max(worst, d - r);
    });
    return Math.round(worst * 100) / 100;
  }

  // ── 内核二：位图与盒子错配 ────────────────────────────────────────────────
  function canvasMisfit(bitmapW, bitmapH, cssW, cssH, dpr) {
    var k = Number(dpr) > 0 ? Number(dpr) : 1;
    var dw = Math.abs(Number(bitmapW) - Math.round(Number(cssW) * k));
    var dh = Math.abs(Number(bitmapH) - Math.round(Number(cssH) * k));
    return { dw: dw, dh: dh, stretched: dw > CANVAS_TOL || dh > CANVAS_TOL };
  }

  // ── 内核三：定宽抖动 ──────────────────────────────────────────────────────
  function widthDrift(a, b) {
    if (!isFinite(a) || !isFinite(b)) return 0;
    return Math.round(Math.abs(Number(a) - Number(b)) * 100) / 100;
  }

  // ── 浏览器侧采集 ─────────────────────────────────────────────────────────
  function pxBox(el) {
    var r = el.getBoundingClientRect();
    var cs = global.getComputedStyle ? global.getComputedStyle(el) : null;
    var bt = cs ? parseFloat(cs.borderTopWidth) || 0 : 0;
    var br = cs ? parseFloat(cs.borderRightWidth) || 0 : 0;
    var bb = cs ? parseFloat(cs.borderBottomWidth) || 0 : 0;
    var bl = cs ? parseFloat(cs.borderLeftWidth) || 0 : 0;
    return { left: r.left + bl, top: r.top + bt, right: r.right - br, bottom: r.bottom - bb };
  }

  function radiusOf(cs) {
    var v = [cs.borderTopLeftRadius, cs.borderTopRightRadius, cs.borderBottomRightRadius, cs.borderBottomLeftRadius];
    var px = [], pct = false;
    v.forEach(function (s) {
      if (!s) { px.push(0); return; }
      var first = String(s).trim().split(/\s+/)[0];
      if (/%$/.test(first)) { pct = true; px.push(0); return; }
      px.push(parseFloat(first) || 0);
    });
    return { max: Math.max.apply(null, px), pct: pct, all: px };
  }

  // 内容 = 含自身文字的元素并集；纯装饰层不参与
  function contentUnion(el) {
    var nodes = el.querySelectorAll("*");
    var box = null;
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      var hasText = false;
      for (var c = n.firstChild; c; c = c.nextSibling) {
        if (c.nodeType === 3 && c.textContent && c.textContent.trim()) { hasText = true; break; }
      }
      if (!hasText) continue;
      var r = n.getBoundingClientRect();
      if (!r.width && !r.height) continue;
      box = box ? {
        left: Math.min(box.left, r.left), top: Math.min(box.top, r.top),
        right: Math.max(box.right, r.right), bottom: Math.max(box.bottom, r.bottom),
      } : { left: r.left, top: r.top, right: r.right, bottom: r.bottom };
    }
    return box;
  }

  function audit(opts) {
    opts = opts || {};
    var root = (global.document && global.document.querySelector(opts.root || "body")) || null;
    if (!root) return { error: "找不到 root：" + (opts.root || "body"), findings: [], skipped: [] };
    var dpr = global.devicePixelRatio || 1;
    var findings = [], skipped = [];

    // ① 圆角削内容
    var all = root.querySelectorAll("*");
    for (var i = 0; i < all.length; i++) {
      var el = all[i];
      var cs = global.getComputedStyle(el);
      var clips = cs.overflowX !== "visible" || cs.overflowY !== "visible" || (cs.clipPath && cs.clipPath !== "none");
      if (!clips) continue;
      var rad = radiusOf(cs);
      if (!(rad.max > EPS)) continue;
      if (rad.pct) {
        skipped.push({ kind: "fillet", el: describe(el), why: "百分比圆角不算（宽高变角就变扁，不能当 px 判）" });
        continue;
      }
      var inner = contentUnion(el);
      if (!inner) continue;
      var cut = filletCut(inner, pxBox(el), rad.max);
      if (cut > EPS) {
        findings.push({
          kind: "fillet", el: describe(el), cut: cut,
          why: "内容伸进圆角禁区 " + cut + "px，会被裁掉一角",
          fix: "内容外缘退到圆角内，或容器不留圆角裁切（圆角只做描边不做裁切）",
        });
      }
    }

    // ② canvas 位图对齐
    var canvases = root.querySelectorAll("canvas");
    for (var j = 0; j < canvases.length; j++) {
      var cv = canvases[j];
      var m = canvasMisfit(cv.width, cv.height, cv.clientWidth, cv.clientHeight, dpr);
      if (m.stretched) {
        findings.push({
          kind: "canvas", el: describe(cv), dw: m.dw, dh: m.dh,
          why: "位图 " + cv.width + "×" + cv.height + " 与盒子 " + cv.clientWidth + "×" + cv.clientHeight +
            "×dpr" + dpr + " 不合，浏览器会把旧位图拉满新盒子",
          fix: "resize/orientationchange 后按 clientWidth×dpr 重建位图，并在 rAF 里补一拍自愈",
        });
      }
    }

    return {
      dpr: dpr, findings: findings, skipped: skipped,
      summary: findings.length === 0 ? "通过（0 处几何越界）" : findings.length + " 处几何越界",
    };
  }

  function describe(el) {
    var s = el.tagName ? el.tagName.toLowerCase() : "?";
    if (el.id) s += "#" + el.id;
    var cls = el.className && typeof el.className === "string" ? el.className.trim().split(/\s+/).slice(0, 2) : [];
    if (cls.length) s += "." + cls.join(".");
    return s;
  }

  // ── 定宽抖动的两次采样 ───────────────────────────────────────────────────
  function snapshot(selector) {
    var out = {};
    var nodes = global.document.querySelectorAll(selector || "[data-edge-lock]");
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i];
      var key = n.id || (n.getAttribute && n.getAttribute("data-edge-lock")) || describe(n) + "@" + i;
      out[key] = Math.round(n.getBoundingClientRect().width * 100) / 100;
    }
    return out;
  }

  function diff(before, after) {
    var out = [];
    Object.keys(after || {}).forEach(function (k) {
      if (!(k in (before || {}))) return;
      var d = widthDrift(before[k], after[k]);
      if (d > EPS) out.push({ key: k, before: before[k], after: after[k], drift: d });
    });
    return out;
  }

  var api = {
    filletCut: filletCut, canvasMisfit: canvasMisfit, widthDrift: widthDrift,
    audit: audit, snapshot: snapshot, diff: diff,
  };
  global.edgeAudit = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document !== "undefined" && !global.__VUDGIO_EDGE_NOAUTO) {
    try { console.table(audit().findings); } catch (e) { /* 控制台不可用就算了 */ }
  }
})(typeof window !== "undefined" ? window : globalThis);
