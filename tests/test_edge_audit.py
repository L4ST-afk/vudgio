"""edge_audit.js 的存在性、几何内核与「判据没被写死」。

三件事分开：
- 存在性：geometry-edges.md 让人跑 `scripts/edge_audit.js`，文件必须在盘、语法过；
- 内核：filletCut / canvasMisfit / widthDrift 是纯函数，Node 里 require 就能验；
- 变异闸：这三个函数一旦被改成恒 0／恒 false，上面那些断言必须红。
DOM 采集层（pxBox / contentUnion / audit）要在浏览器里跑，本文件不假装测过它。

⚠ 测试用例的坑：`filletCut` 对「内容与容器同宽同高」（flush）报 8.28，对「只退右边」也报 8.28——
因为左侧两个角点仍压在角区里。判据没错，是拿「只退一边」当反例的写法错。
要过，得四边都退（或居中小块）。
"""
import json
import os
import shutil
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "edge_audit.js")
NODE = shutil.which("node")


class TestEdgeAudit(unittest.TestCase):
    def test_script_exists_and_parses(self):
        self.assertTrue(os.path.exists(SCRIPT), "geometry-edges.md 教跑的 edge_audit.js 不在盘上")
        if not NODE:
            self.skipTest("没有 node，跳过语法检查")
        r = subprocess.run([NODE, "--check", SCRIPT], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, "语法不过：%s" % r.stderr.strip())

    def kernels(self):
        probe = r"""
const { filletCut, canvasMisfit, widthDrift, snapshot, diff, audit } = require(process.env.EDGE_AUDIT);
const box = { left: 0, top: 0, right: 100, bottom: 40 };
const out = {
  flush:  filletCut({ left: 0, top: 0, right: 100, bottom: 40 }, box, 20),
  inset:  filletCut({ left: 24, top: 10, right: 76, bottom: 30 }, box, 20),
  right:  filletCut({ left: 0, top: 10, right: 79, bottom: 30 }, box, 20),
  noRadius: filletCut({ left: 0, top: 0, right: 100, bottom: 40 }, box, 0),
  stretched: canvasMisfit(390, 200, 844, 200, 1),
  ok: canvasMisfit(844, 200, 844, 200, 1),
  dprOk: canvasMisfit(1560, 400, 780, 200, 2),
  drift: widthDrift(136, 140),
  same: widthDrift(136, 136),
  hasAudit: typeof audit === "function" && typeof snapshot === "function" && typeof diff === "function",
};
console.log(JSON.stringify(out));
"""
        r = subprocess.run([NODE, "-e", probe], capture_output=True, text=True, encoding="utf-8", timeout=60,
                           env={**os.environ, "EDGE_AUDIT": SCRIPT})
        self.assertEqual(r.returncode, 0, r.stderr.strip())
        return json.loads(r.stdout)

    def test_fillet_cut_kernel(self):
        d = self.kernels()
        self.assertGreater(d["flush"], 0, "内容顶到圆角必须报被削，报 0 等于判据失效")
        self.assertEqual(d["inset"], 0, "四边都退开的小块不该报")
        self.assertGreater(d["right"], 0, "只退右边时左侧角点仍压角，本就该报——这里钉住这个事实，免得有人拿它当反例")
        self.assertEqual(d["noRadius"], 0, "没有圆角就没有可削的角")

    def test_bitmap_misfit_kernel(self):
        d = self.kernels()
        self.assertTrue(d["stretched"]["stretched"], "位图 390 撑进 844 的盒子必须报拉伸")
        self.assertEqual(d["stretched"]["dw"], 454)
        self.assertFalse(d["ok"]["stretched"], "位图与盒子一致不该报")
        self.assertFalse(d["dprOk"]["stretched"], "dpr 2 的 780×200 盒子应当是 1560×400 位图")

    def test_width_drift_kernel(self):
        d = self.kernels()
        self.assertEqual(d["drift"], 4)
        self.assertEqual(d["same"], 0, "相同宽度差必须是 0，不是 0.01")
        self.assertTrue(d["hasAudit"], "浏览器侧 audit/snapshot/diff 都不在导出里")

    def test_judges_are_not_hardcoded(self):
        """变异闸：把三个内核改成恒 0/false，上面三条必须红。"""
        src = open(SCRIPT, encoding="utf-8").read()
        self.assertIn("Math.sqrt(", src, "圆的距离判定没了，filletCut 可能被写死")
        self.assertIn("d - r", src, "越界量（d - r）没了，判据可能被写死")
        self.assertIn("Math.abs(Number(bitmapW)", src, "位图差没了，canvasMisfit 可能被写死")
        with open(os.path.join(ROOT, "references", "geometry-edges.md"), encoding="utf-8") as fh:
            doc = fh.read()
        for judge in ("filletCut", "canvasMisfit", "widthDrift"):
            self.assertIn(judge, doc, "geometry-edges.md 里少了判据 %s 的原文" % judge)


if __name__ == "__main__":
    unittest.main()
