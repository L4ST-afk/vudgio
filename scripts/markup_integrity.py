#!/usr/bin/env python3
"""改动完整性护栏：选择器集合比对。

## 为什么有这个脚本

改单文件 HTML/CSS（或单文件里的 `HTML` 常量）时，最省事的做法是批量替换。
批量替换最坏的一种失败**不报错、不白屏**：它把某条规则的**选择器和左花括号一起吃掉**，
页面照常渲染，只是那几条规则悄悄没了——看上去「样式有点不对」，回头翻 diff 半天找不到。

2026-12-01 实测过一次：四条 `#stage{position:fixed…}` 规则被整段吞掉，CSS 直接坏，
而 `node --check`／构建／单元测试全绿。

判据只有一条：**改动后消失的选择器必须为 0**。新增随便。

## 用法

    python3 scripts/markup_integrity.py --before /tmp/before.html --after page.html
    python3 scripts/markup_integrity.py --before … --after … --json

改之前先留一份：`git show HEAD:page.html > /tmp/before.html`

退出码：0 选择器一个没少／1 有消失（列出是哪几条）／2 用法错或路径读不到。

## 口径与盲点

- 抽的是**规则头**（`{` 之前的整段），做了空白归一；属性值里的 `{` 不会误伤（CSS 里没有这种写法）。
- `@media`／`@supports` 里的规则一并抽出（选择器相同即算在），`@keyframes` 内部整段跳过。
- 只比集合，不看顺序、不看声明体；合规则与拆分规则都会表现为「旧选择器仍在」——那是允许的。
- 内联样式、`style=""`、JS 里拼的 CSS 不在本脚本视野里。
"""
from __future__ import annotations

import argparse
import json
import re
import sys

COMMENT = re.compile(r"/\*.*?\*/", re.S)
AT_KEYFRAMES = ("@keyframes", "@-webkit-keyframes", "@-moz-keyframes")


def _skip_block(text: str, i: int) -> int:
    """i 指向 `{`，返回配对 `}` 之后的下标。"""
    depth = 0
    while i < len(text):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return i


def selectors(text: str) -> set[str]:
    """抽出全部规则头（选择器串）。"""
    text = COMMENT.sub("", text)
    out: set[str] = set()
    buf: list[str] = []
    stack: list[str] = []
    i = 0
    while i < len(text):
        c = text[i]
        if c == "{":
            head = re.sub(r"\s+", " ", "".join(buf)).strip()
            buf = []
            low = head.lower()
            if low.startswith(AT_KEYFRAMES):
                i = _skip_block(text, i)
                continue
            if head and not head.startswith("@"):
                out.add(head)
            stack.append(head)
        elif c == "}":
            buf = []
            if stack:
                stack.pop()
        elif c == ";" and not stack:
            buf = []
        else:
            buf.append(c)
        i += 1
    return out


def id_anchors(sel_set: set[str]) -> set[str]:
    """挑出带 #id 的选择器：批量替换吃规则时，它们最显眼。"""
    return {s for s in sel_set if re.search(r"#[\w-]+", s)}


def compare(before: str, after: str) -> dict:
    a, b = selectors(before), selectors(after)
    missing = sorted(a - b)
    added = sorted(b - a)
    return {
        "before": len(a),
        "after": len(b),
        "missing": missing,
        "added": added,
        "missing_ids": sorted(id_anchors(a) - id_anchors(b)),
    }


def _force_utf8() -> None:
    """Windows 控制台默认 GBK，`⛔`／`→` 编码失败会让 print 直接抛异常、stdout 变空。
    同 audit_palette.py／check_contrast.py 的口径：先换流编码，再谈输出内容。"""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    _force_utf8()
    ap = argparse.ArgumentParser(description="选择器集合比对：改动后不许少规则")
    ap.add_argument("--before", required=True, help="改动前文件（git show HEAD:path > /tmp/before.html）")
    ap.add_argument("--after", required=True, help="改动后文件")
    ap.add_argument("--json", action="store_true", help="机器读")
    args = ap.parse_args(argv)

    try:
        before = open(args.before, encoding="utf-8").read()
        after = open(args.after, encoding="utf-8").read()
    except OSError as exc:
        print(f"读不到文件：{exc}", file=sys.stderr)
        return 2

    r = compare(before, after)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(f"选择器 {r['before']} → {r['after']}；消失 {len(r['missing'])}，新增 {len(r['added'])}")
        for s in r["missing"][:40]:
            print(f"  ⛔ 消失：{s}")
        if len(r["missing"]) > 40:
            print(f"  …另有 {len(r['missing']) - 40} 条")
        if r["missing"]:
            print("⛔ 有规则被吃掉：逐条核对是「真的删了」还是「替换误伤」，误伤的补回去。")
    return 1 if r["missing"] else 0


if __name__ == "__main__":
    sys.exit(main())
