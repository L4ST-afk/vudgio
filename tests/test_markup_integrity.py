"""markup_integrity.py：批量替换吃掉规则的护栏。

为什么要有它：改单文件页面时最省事的做法是整段 replace，而 replace 最坏的失败是
「连选择器和左花括号一起吃进去」——页面照常渲染，只是那几条规则悄悄没了。
2026-12-01 实测过一次：四条 `#stage{position:fixed…}` 被整段吞掉，构建和单元测试全绿。

本文件测三件：
- 抽取口径：@media 里的规则算数，@keyframes 里的 0%/100% 不算；
- 判据：消失的选择器非空就当错（CLI 退出码 1），一个没少就是 0；
- 参数错给不懂的人看得懂的话（退出码 2，不是崩栈）。
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "markup_integrity.py")


def load_module():
    spec = importlib.util.spec_from_file_location("markup_integrity", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@unittest.skipUnless(os.path.exists(SCRIPT), "markup_integrity.py 不在盘上")
class TestMarkupIntegrity(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_media_rules_count_and_keyframes_do_not(self):
        css = """
        #a { color: red }
        @media (max-width: 600px) { #b { color: blue } .c { color: green } }
        @keyframes pulse { 0% { opacity: 0 } 100% { opacity: 1 } }
        .d > .e, .f { margin: 0 }
        """
        found = self.mod.selectors(css)
        self.assertIn("#a", found)
        self.assertIn("#b", found, "@media 里的规则也是规则，被吃掉一样坏")
        self.assertIn(".c", found)
        self.assertIn(".d > .e, .f", found, "多选择器规则头要整段保留")
        self.assertNotIn("0%", found, "关键帧的停点不是选择器")
        self.assertNotIn("100%", found)

    def test_missing_selector_is_the_only_judge(self):
        before = "#stage{position:fixed}#panel{color:red}.leaf{x:1}"
        after = "#panel{color:red}.leaf{y:2}.new{z:3}"
        r = self.mod.compare(before, after)
        self.assertEqual(r["missing"], ["#stage"], "少一条就是少一条")
        self.assertEqual(r["added"], [".new"], "新增不算问题")
        self.assertEqual(r["missing_ids"], ["#stage"], "带 #id 的丢失要单独拎出来")
        self.assertFalse(self.mod.compare(before, before)["missing"], "原样比对应为空")

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory(prefix="vudgio-markup-") as temp:
            before = os.path.join(temp, "before.css")
            after = os.path.join(temp, "after.css")
            with open(before, "w", encoding="utf-8") as fh:
                fh.write("#stage{position:fixed}\n#ui{display:grid}\n")
            with open(after, "w", encoding="utf-8") as fh:
                fh.write("#ui{display:grid}\n")
            r = subprocess.run([sys.executable, SCRIPT, "--before", before, "--after", after],
                               capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual(r.returncode, 1, "少了一条规则必须非 0")
            self.assertIn("#stage", r.stdout, "要指名道姓地报是哪一条没了")

            with open(after, "w", encoding="utf-8") as fh:
                fh.write("#stage{position:fixed}\n#ui{display:grid}\n#extra{x:1}\n")
            r = subprocess.run([sys.executable, SCRIPT, "--before", before, "--after", after, "--json"],
                               capture_output=True, text=True, encoding="utf-8", timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(json.loads(r.stdout)["missing"], [])

    def test_unreadable_input_is_a_usage_error_not_a_traceback(self):
        r = subprocess.run([sys.executable, SCRIPT, "--before", "/nonexistent/a.css", "--after", "/nonexistent/b.css"],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 2, "读不到文件是用法错，不该甩栈")
        self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
