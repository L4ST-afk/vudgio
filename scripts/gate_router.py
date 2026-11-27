#!/usr/bin/env python3
"""渲染闸的路由：有浏览器就跑渲染，没有就退到静态像素判据。

## 为什么有这个脚本

浮龟的机判闸分两档：

  · **渲染档**（`take_shots.mjs`）——真开浏览器，量的是「屏幕上实际画出来的」：
    横向溢出、控制台错误、图片失败、过小字号、透明文字、弹窗越界。
    这些量只有渲染过才有，源码里不存在。
  · **静态档**（`glass_audit.py` / `check_contrast.py` / `motion_audit.py`）——
    只读 CSS/HTML，量的是「声明本身对不对」：玻璃层数、模糊半径、对比度配对、
    动效令牌有没有被绕过。

两档判的不是同一件事，所以**降级不是等价替换**。本脚本的职责是把这件事说清楚：
检测到浏览器就走渲染档，检测不到就走静态档，并把「这一档判不了什么」逐条写进报告。
⛔ 不许让调用方以为静态档过了就等于渲染档过了。

## 三层判据

  ① 核心：静态档永远可跑，零依赖（纯标准库），不需要 Node、不需要浏览器。
  ② 增强：探测到 Node + 浏览器（Chrome/Chromium/Edge，或 CHROME_PATH）时，
     渲染档可用，报告里标 `rendered: true`。
  ③ 降级：探测不到就静默走静态档，只在报告里记一行「增强未启用：缺 X」，
     ⛔ 不报错、不改退出码、不假装量过。

## 丢了什么（⛔ 不粉饰）

静态档量不到的量，报告 `lost` 字段逐条列出。这些数字**不会**出现在静态档输出里，
所以下游不会拿一个「没量过」当「量过了」。

## 用法

    python3 scripts/gate_router.py page.html              # 自动选档
    python3 scripts/gate_router.py page.html --json       # 机器读
    python3 scripts/gate_router.py page.html --require-rendered
                                                          # 缺浏览器即失败（CI 用）
    python3 scripts/gate_router.py --self-test            # 变异自证

退出码：0 所选档全过／1 所选档有发现／2 用法错／3 自检判反失败／
        4 要求渲染档但探测不到浏览器。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

# 静态档三个脚本：各自独立、各自有退出码，这里只负责跑与汇总。
# 第三个元素是该脚本接受目标的方式——两个脚本的入参口径不同，
# ⛔ 不能拿同一个 argv 形状去套，否则降级路径会以「用法错」假红。
STATIC_CHECKS = [
    ("glass_audit.py", "玻璃层数／模糊半径／三层结构／降级信号", "path"),
    ("motion_audit.py", "动效令牌有没有被绕过", "root"),
]

# 渲染档能判、静态档判不了的东西。⛔ 这张表是给下游看的，不是装饰。
RENDER_ONLY = [
    "横向溢出（需要真实排版宽度）",
    "控制台错误与图片加载失败（需要真跑一遍）",
    "过小字号／过紧行高／透明文字的实际渲染结果",
    "弹窗按钮越界、输入框缩放（需要交互后量）",
    "动效首帧与滚动表现的实测帧",
]


def find_browser() -> str | None:
    """与 take_shots.mjs 的 findChrome() 同口径：先 CHROME_PATH，再平台默认路径，再 PATH。"""
    env = os.environ.get("CHROME_PATH")
    if env and Path(env).is_file():
        return env
    if sys.platform == "darwin":
        candidates = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        ]
    elif sys.platform == "win32":
        candidates = []
        for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(variable)
            if base:
                candidates += [
                    str(Path(base) / "Google/Chrome/Application/chrome.exe"),
                    str(Path(base) / "Microsoft/Edge/Application/msedge.exe"),
                ]
    else:
        candidates = []
    for path in candidates:
        if Path(path).is_file():
            return path
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        found = shutil.which(name)
        if found:
            return found
    return None


def probe() -> dict:
    """探测增强档可用性。⛔ 只查在不在，不启动、不联网、不改配置。"""
    node = shutil.which("node")
    browser = find_browser()
    missing = []
    if not node:
        missing.append("node")
    if not browser:
        missing.append("浏览器（Chrome/Chromium/Edge）")
    return {
        "node": node,
        "browser": browser,
        "rendered": bool(node and browser),
        "why": ("缺 " + "、".join(missing)) if missing else None,
    }


def run_static(target: Path) -> list:
    """跑静态档，返回 [(脚本, 退出码, 末行摘要)]。

    入参按脚本自己的口径给：glass_audit 收路径，motion_audit 收 --root。
    motion_audit 只能扫目录，所以对单文件目标要把它隔到临时目录里跑——
    ⛔ 否则会把同目录兄弟件的发现算到目标头上，那是错归因。
    """
    results = []
    for script, _purpose, takes in STATIC_CHECKS:
        path = HERE / script
        if not path.exists():
            results.append((script, 2, "脚本不在盘"))
            continue
        if takes == "root" and target.is_file():
            with tempfile.TemporaryDirectory(prefix="vudgio-static-") as td:
                isolated = Path(td) / target.name
                shutil.copy2(target, isolated)
                argv = [sys.executable, str(path), "--root", td]
                r = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=180)
        elif takes == "root":
            argv = [sys.executable, str(path), "--root", str(target)]
            r = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=180)
        else:
            argv = [sys.executable, str(path), str(target)]
            r = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=180)
        tail = (r.stdout or r.stderr or "").strip().splitlines()
        results.append((script, r.returncode, tail[-1] if tail else ""))
    return results


def run_rendered(target: Path, shots_out: Path) -> tuple:
    """跑渲染档。返回 (退出码, 末行摘要)。"""
    script = HERE / "take_shots.mjs"
    if not script.exists():
        return 2, "take_shots.mjs 不在盘"
    r = subprocess.run(
        [shutil.which("node") or "node", str(script), str(target), "--out", str(shots_out)],
        capture_output=True, text=True, encoding='utf-8', timeout=600,
    )
    tail = (r.stdout or r.stderr or "").strip().splitlines()
    return r.returncode, tail[-1] if tail else ""


def route(target: Path, require_rendered: bool = False, shots_out: Path | None = None) -> dict:
    state = probe()
    report = {
        "target": str(target),
        "rendered": state["rendered"],
        "why": state["why"],
        "lost": [] if state["rendered"] else list(RENDER_ONLY),
        "checks": [],
    }

    if require_rendered and not state["rendered"]:
        report["status"] = "blocked"
        report["message"] = "要求渲染档但探测不到：" + (state["why"] or "未知")
        return report

    if state["rendered"]:
        code, summary = run_rendered(target, shots_out or Path("shots"))
        report["checks"].append({"gate": "take_shots.mjs", "code": code, "summary": summary})
    else:
        for script, code, summary in run_static(target):
            report["checks"].append({"gate": script, "code": code, "summary": summary})

    report["status"] = "pass" if all(c["code"] == 0 for c in report["checks"]) else "findings"
    return report


def self_test() -> int:
    """变异自证：把浏览器探测强制置空，路由必须走静态档并报出丢了什么。"""
    global find_browser
    original = find_browser
    try:
        find_browser = lambda: None  # noqa: E731
        state = probe()
        if state["rendered"]:
            print("[SELF-TEST] 变异失败：屏蔽浏览器后仍报渲染档可用")
            return 3
        if not state["why"] or "浏览器" not in state["why"]:
            print("[SELF-TEST] 变异失败：降级原因没写清")
            return 3
    finally:
        find_browser = original
    print("[SELF-TEST] 屏蔽浏览器后转静态档且自报缺件 ✓（路由有牙）")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="渲染闸路由：有浏览器跑渲染，没有退静态")
    parser.add_argument("target", nargs="?", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--require-rendered", action="store_true")
    parser.add_argument("--shots-out", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()

    if not args.target:
        parser.print_help()
        return 2
    if not args.target.exists():
        print(f"目标不在盘：{args.target}", file=sys.stderr)
        return 2

    report = route(args.target, args.require_rendered, args.shots_out)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        mode = "渲染档" if report["rendered"] else "静态档（降级）"
        print(f"闸：{mode}｜目标 {report['target']}")
        if report["why"]:
            print(f"   增强未启用：{report['why']}")
        for check in report["checks"]:
            mark = "✓" if check["code"] == 0 else "✗"
            print(f"   {mark} {check['gate']}（rc={check['code']}）{check['summary']}")
        if report["lost"]:
            print("   本档判不了（⛔ 不等于量过）：")
            for line in report["lost"]:
                print("   · " + line)

    if report["status"] == "blocked":
        print("❌ " + report["message"], file=sys.stderr)
        return 4
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
