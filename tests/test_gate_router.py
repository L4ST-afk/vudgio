"""闸路由判据：有浏览器走渲染档，没有就走静态档并自报丢了什么。

跑法：python3 tests/test_gate_router.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import gate_router  # noqa: E402

GOOD = ROOT / "tests" / "fixtures" / "glass-good.html"


class GateRouter(unittest.TestCase):
    def test_self_test_has_teeth(self):
        r = subprocess.run(
            [sys.executable, str(SCRIPTS / "gate_router.py"), "--self-test"],
            capture_output=True, text=True, encoding='utf-8', timeout=120,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_probe_names_what_is_missing(self):
        state = gate_router.probe()
        self.assertIn("rendered", state)
        if state["rendered"]:
            self.assertIsNone(state["why"])
        else:
            # 降级不是错误，但必须留一行原因，⛔ 不许静默。
            self.assertTrue(state["why"])

    def test_static_fallback_reports_what_it_cannot_judge(self):
        original = gate_router.find_browser
        try:
            gate_router.find_browser = lambda: None
            report = gate_router.route(GOOD)
        finally:
            gate_router.find_browser = original
        self.assertFalse(report["rendered"])
        self.assertTrue(report["why"])
        # 判不了的东西要逐条列出，⛔ 不许让调用方以为量过了。
        self.assertTrue(report["lost"])
        self.assertTrue(any("横向溢出" in line for line in report["lost"]))

    def test_static_fallback_does_not_misattribute_sibling_findings(self):
        # motion_audit 只能扫目录；对单文件目标必须隔离跑，
        # 否则同目录的坏样本会被算到目标头上。
        original = gate_router.find_browser
        try:
            gate_router.find_browser = lambda: None
            report = gate_router.route(GOOD)
        finally:
            gate_router.find_browser = original
        motion = [c for c in report["checks"] if c["gate"] == "motion_audit.py"]
        self.assertEqual(len(motion), 1)
        self.assertEqual(motion[0]["code"], 0, motion[0]["summary"])

    def test_require_rendered_blocks_when_browser_absent(self):
        original = gate_router.find_browser
        try:
            gate_router.find_browser = lambda: None
            report = gate_router.route(GOOD, require_rendered=True)
        finally:
            gate_router.find_browser = original
        self.assertEqual(report["status"], "blocked")

    def test_json_report_is_serialisable(self):
        original = gate_router.find_browser
        try:
            gate_router.find_browser = lambda: None
            report = gate_router.route(GOOD)
        finally:
            gate_router.find_browser = original
        json.dumps(report, ensure_ascii=False)  # 不抛即合格

    def test_missing_target_exits_two(self):
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run(
                [sys.executable, str(SCRIPTS / "gate_router.py"), str(Path(td) / "nope.html")],
                capture_output=True, text=True, encoding='utf-8', timeout=120,
            )
            self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
