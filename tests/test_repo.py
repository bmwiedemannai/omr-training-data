#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""python3 -m unittest discover -s tests      (standard library; the crop test is skipped without Pillow)"""
import os
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import omrdata  # noqa: E402


class Words(unittest.TestCase):
    def test_rest_bar(self):
        self.assertEqual(omrdata.parse_word("R"), [])
        self.assertEqual(omrdata.word_end("R"), 0)

    def test_notes_ties_chords(self):
        w = omrdata.parse_word("0:62/1.5 1.5:62/0.5 2:60/2~ 2:72/2~")
        self.assertEqual(w[0], (F(0), 62, F(3, 2), False))
        self.assertEqual(w[2], (F(2), 60, F(2), True))
        self.assertEqual(w[3][:2], (F(2), 72))
        self.assertEqual(omrdata.word_end("0:62/1.5 1.5:62/0.5 2:60/2~ 2:72/2~"), 4)

    def test_triplets_are_exact(self):
        w = omrdata.parse_word("2:43/0.333333 2.33333:47/0.333333 2.66667:50/0.333333")
        self.assertEqual([n[0] for n in w], [F(2), F(7, 3), F(8, 3)])
        self.assertEqual(w[0][2], F(1, 3))


class Boxes(unittest.TestCase):
    ST = {"page": "p-001", "x0": 100.0, "x1": 900.0, "y_top": 200.5, "y_bottom": 280.5, "space": 20.0}

    def test_strip_box(self):
        self.assertEqual(omrdata.strip_box(self.ST), (80, 111, 920, 371))
        self.assertEqual(omrdata.strip_box(self.ST, size=(910, 350)), (80, 111, 910, 350))

    def test_bar_box(self):
        self.assertEqual(omrdata.bar_box(self.ST, (300.0, 450.0)), (300, 111, 450, 371))
        self.assertEqual(omrdata.rnd(2.5), 3)
        self.assertEqual(omrdata.rnd(3.5), 4)


class Repository(unittest.TestCase):
    def test_check_script(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "check.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:])
        self.assertIn("check: ok", r.stdout)

    def test_held_out_work_is_never_training(self):
        for pid in omrdata.HELD_OUT_WORK:
            self.assertEqual({r["split"] for r in omrdata.labels(pid)}, {"test-op45"})

    def test_first_label(self):
        r = next(omrdata.labels("eli-nov"))
        self.assertEqual(r["bar_id"], "eli-nov/p-009/s00/t00/b01")
        self.assertEqual((r["clef"], r["key"], r["word"], r["state"]), ("F4", "-1", "R", "tools_right"))

    def test_cut(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        pid = "fau-vs"
        row = omrdata.pages(pid)[0]
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "pages", pid))
            w, h = int(row["width"]), int(row["height"])
            im = Image.new("L", (w, h), 255)
            im.putpixel((w // 2, h // 2), 0)
            im.save(omrdata.page_file(os.path.join(tmp, "pages"), pid, row["page"]))
            for unit, index in (("staff", pid + ".staves.jsonl"), ("bar", pid + ".bars.tsv")):
                out = os.path.join(tmp, "cut-" + unit)
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "cut.py"), "--pages",
                                os.path.join(tmp, "pages"), "--out", out, "--unit", unit, "--only", row["page"], pid],
                               check=True, capture_output=True)
                with open(os.path.join(out, index), encoding="utf-8") as f:
                    lines = f.read().splitlines()
                files = [f for _d, _s, fs in os.walk(os.path.join(out, pid)) for f in fs]
                self.assertEqual(len(files), len(lines) - (unit == "bar"))
                self.assertGreater(len(files), 0)


if __name__ == "__main__":
    unittest.main()
