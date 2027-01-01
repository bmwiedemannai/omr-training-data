#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""python3 -m unittest discover -s tests      (standard library; the crop test is skipped without Pillow)"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import check  # noqa: E402
import omrdata  # noqa: E402


class Ties(unittest.TestCase):
    def test_tie_over_the_bar_line(self):
        self.assertEqual(check.open_ties("0:60/2 2:62/2~", "0:62/1 1:60/1"), [])
        self.assertEqual(check.open_ties("0:60/2 2:62/2~", "0:61/1 1:62/1"), [62])      # the sign of the tied note was lost
        self.assertEqual(check.open_ties("2:62/2~", "R"), [62])
        self.assertEqual(check.open_ties("2:60/2~ 2:64/2~", "0:60/1 0:65/1"), [64])

    def test_ties_inside_the_bar_do_not_count(self):
        self.assertEqual(check.open_ties("0:60/2~ 2:60/2", "0:62/4"), [])
        self.assertEqual(check.open_ties("0:60/3~ 0:48/4", "0:62/4"), [])      # ends before the bar does: not over the bar line
        self.assertEqual(check.open_ties("0:60/0.333333~", "0:60/1"), [])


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

    def _cut(self, pid, units, page=None, extra=()):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        row = next(r for r in omrdata.pages(pid) if page in (None, r["page"]))
        out = {}
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "pages", pid))
            w, h = int(row["width"]), int(row["height"])
            im = Image.new("L", (w, h), 255)
            im.putpixel((w // 2, h // 2), 0)
            im.save(omrdata.page_file(os.path.join(tmp, "pages"), pid, row["page"]))
            for unit in units:
                index = pid + (".staves.jsonl" if unit == "staff" else ".bars.tsv")
                dest = os.path.join(tmp, "cut-" + unit)
                r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "cut.py"), "--pages",
                                    os.path.join(tmp, "pages"), "--out", dest, "--unit", unit, "--only", row["page"]]
                                   + list(extra) + [pid],
                                   capture_output=True, text=True)
                if r.returncode:
                    out[unit] = r.stderr
                    continue
                with open(os.path.join(dest, index), encoding="utf-8") as f:
                    lines = f.read().splitlines()
                files = [f for _d, _s, fs in os.walk(os.path.join(dest, pid)) for f in fs]
                self.assertEqual(len(files), len(lines) - (unit == "bar"))
                self.assertGreater(len(files), 0)
                out[unit] = lines
        return out

    def test_cut(self):
        out = self._cut("fau-vs", ("staff", "bar"))
        self.assertEqual(json.loads(out["staff"][0])["tier"], "checked")
        self.assertEqual(out["bar"][0].split("\t")[2], "tier")


class ClefCorrections(unittest.TestCase):
    def test_corrected_staves_carry_the_corrected_clef(self):
        fixes = omrdata.clef_corrections()
        self.assertEqual(len(fixes), 143)
        f = fixes["dvo-nov/p-006/s00/t03"]
        self.assertEqual((f["tools_clef"], f["clef"]), ("C3", "F4"))
        rows = [r for r in omrdata.labels("dvo-nov") if omrdata.staff_of(r["bar_id"]) == f["staff_id"]]
        self.assertEqual(len(rows), int(f["bars_checked"]))
        self.assertEqual({r["clef"] for r in rows}, {"F4"})


class OtherTiers(unittest.TestCase):
    """bwv248/ and tools/ are not checked labels: own tables, own split values, never in labels/."""

    def test_labels_reads_the_checked_tier_only(self):
        with self.assertRaises(ValueError):
            omrdata.labels("req-nov", "tools")

    def test_a_print_has_one_home_tier(self):
        table = omrdata.prints()
        self.assertEqual(set(e["tier"] for e in table.values()), set(omrdata.TIERS))
        for pid, e in table.items():
            have = {d for d in ("labels", "unchecked", "bwv248", "tools", "pairs")
                    if os.path.exists(omrdata.path(d, pid + ".tsv"))}
            self.assertEqual(have, {"checked": {"labels", "unchecked"}, "bwv248": {"bwv248"}, "tools": {"tools"}, "pairs": {"pairs"}}[e["tier"]], pid)
            self.assertEqual("picked" in e, os.path.exists(omrdata.path("picked", pid + ".tsv")))
            if "picked" in e:                             # single bars, on prints that have no checked tier
                self.assertIn(e["tier"], ("tools", "pairs"))

    def test_split_values_do_not_overlap(self):
        every = omrdata.SPLITS + omrdata.BWV_SPLITS + omrdata.TOOL_SPLITS + omrdata.PICK_SPLITS + omrdata.PAIR_SPLITS
        self.assertEqual(len(every), len(set(every)))
        for pid in omrdata.prints("bwv248"):
            self.assertLessEqual({r["split"] for r in omrdata.bwv248(pid)}, set(omrdata.BWV_SPLITS))
        for pid in omrdata.prints("tools"):
            want = "tools-held-out" if pid in omrdata.TOOL_HELD_OUT else "tools"
            self.assertEqual({r["split"] for r in omrdata.tool_readings(pid)}, {want})

    def test_bwv248_rows(self):
        r = next(omrdata.bwv248("bwv-sib"))
        self.assertEqual(r["bar_id"], "bwv-sib/p-015/t03/b01")
        self.assertEqual((r["movement"], r["part"], r["clef"], r["key"], r["transp"], r["state"]),
                         ("2", "T", "G2", "2", "-12", "label"))
        self.assertEqual(r["tokens"].split()[:4], ["p6", "d8", "p6", "d16"])
        for pid in omrdata.prints("bwv248"):
            for r in omrdata.bwv248(pid):
                self.assertNotIn(int(r["movement"]), omrdata.BWV_HELD_OUT_MOVEMENTS)
                self.assertEqual(bool(r["word"]), r["state"] == "label")

    def test_bwv248_read_bars(self):
        """the bars read on the page: two scans only, a word and no tokens, never a held-out movement, one split per text bar"""
        split = {}
        for pid in omrdata.prints("bwv248"):
            n = 0
            for r in omrdata.bwv248(pid):
                if r["state"] == "label":
                    split.setdefault((r["movement"], r["part"], r["number"]), set()).add(r["split"] == "bwv-recur")
                    self.assertEqual(not r["tokens"], r["by"] in omrdata.BWV_READ, r["bar_id"])
                    n += r["by"] in omrdata.BWV_READ
                    if int(r["movement"]) in omrdata.BWV_BENCH_MOVEMENTS:
                        self.assertNotEqual(r["split"], "bwv-train")
            self.assertEqual(n > 0, pid in ("bwv-bga", "bwv-bga2"), pid)
        self.assertEqual({len(v) for v in split.values()}, {1})

    def test_picked_rows(self):
        held = omrdata.held_out_passages()
        n = {"tools": 0, "pairs": 0}
        for pid in omrdata.picked_prints():
            tier = omrdata.prints()[pid]["tier"]
            tools = {r["bar_id"]: r for r in omrdata.tool_readings(pid)} if tier == "tools" else None
            for r in omrdata.picked(pid):
                self.assertEqual(bool(r["word"]), r["state"] != "open")
                self.assertEqual(r["split"] == "picked-held-out", pid == "br-eul" or (pid, r["page"]) in held, r["bar_id"])
                if tools is not None:
                    self.assertIn(r["bar_id"], tools)
                n[tier] += 1
        self.assertTrue(all(n.values()))

    def test_every_test_page_is_held_out_in_the_other_editions(self):
        held = omrdata.held_out_passages()
        other = {"dvo": ("dvo-fs",), "eli": ("eli-pfs",), "fau": ("fau-fs",), "mes": ("mes-nov",), "ver": ("ver-ric", "ver-sch")}
        tests = [r["print"] + "/" + r["page"] for r in omrdata.pages() if r["gate"] == "np" and not r["print"].startswith("br-")]
        self.assertEqual(len(tests), 80)
        for t in tests:
            for pid in other[t.split("-")[0]]:
                self.assertTrue(any(p == pid and t in v for (p, _page), v in held.items()), (t, pid))

    def test_pairs_rows(self):
        for pid in omrdata.prints("pairs"):
            checked = {r["bar_id"] for r in omrdata.picked(pid)}
            for r in omrdata.pairs(pid):
                self.assertNotIn(r["bar_id"], checked)
                self.assertTrue(r["word"])
                self.assertEqual(r["split"] == "pairs-weak", r["class"] == "both-open")

    def test_cut_picked_and_pairs(self):
        r0 = next(r for r in omrdata.picked("mes-nov") if r["state"] == "corrected")
        out = self._cut_like("mes-nov", ("staff", "bar"), r0["page"], ("--picked",))
        lines = [json.loads(l) for l in out["staff"]]
        self.assertEqual({l["tier"] for l in lines}, {"picked"})
        self.assertIn(r0["word"], [b["word"] for l in lines for b in l["bars"] if b["bar_id"] == r0["bar_id"]])
        line = json.loads(self._cut_like("b9-lit", ("staff",), next(omrdata.pairs("b9-lit"))["page"])["staff"][0])
        self.assertEqual((line["tier"], line["bars"][0].keys() >= {"x", "word", "class"}), ("pairs", True))

    def test_tool_rows(self):
        n = 0
        for r in omrdata.tool_readings("req-nov"):
            self.assertEqual(bool(r["word"]), r["status"] == "accepted")
            self.assertEqual(bool(r["reason"]), r["status"] == "open")
            n += r["status"] == "accepted"
        self.assertGreater(n, 0)

    def test_tokens_give_the_word(self):
        import check
        words = check.staff_words("G2", 2, ["p6 d8 p6 d16 p6 d16 p8 d8 p4 d8 p9 d8 p9 d8 r d16 p5 d16 p5 d16 p6 d16",
                                            None, "acc:n p3 d4 . p3 d8 ~ p3 d2 ^", "g acc:# p2 d8 p3 d2 r d2"])
        self.assertEqual(words[0], ("0:74/0.5 0.5:74/0.25 0.75:74/0.25 1:78/0.5 1.5:71/0.5 2:79/0.5 2.5:79/0.5 "
                                    "3.25:73/0.25 3.5:73/0.25 3.75:74/0.25", False))
        self.assertIsNone(words[1])
        self.assertEqual(words[2], ("0:69/1.5 1.5:69/0.5~ 2:69/2", True))     # the natural holds to the end of the bar
        self.assertEqual(words[3], ("0:69/2", False))                         # a grace note takes no time

    def test_cut_bwv248_and_tools(self):
        out = self._cut_like("bwv-sib", ("staff", "bar"))
        line = json.loads(out["staff"][0])
        self.assertEqual(line["tier"], "bwv248")
        self.assertNotIn("x", line["bars"][0])
        self.assertIn("staff rows", out["bar"])                # --unit bar is refused: no bar positions
        # a masked bar without a text bar has no number; bwv-recur is a property of the bar, not of the strip
        r0 = next(r for pid in omrdata.prints("bwv248") for r in omrdata.bwv248(pid) if not r["number"])
        out = self._cut_like(r0["print"], ("staff",), r0["page"])
        bars = [b for l in out["staff"] for b in json.loads(l)["bars"]]
        self.assertIn(None, [b["number"] for b in bars])
        r0 = next(r for r in omrdata.bwv248("bwv-nba") if r["split"] == "bwv-recur")
        lines = [json.loads(l) for l in self._cut_like("bwv-nba", ("staff",), r0["page"])["staff"]]
        bar = next(b for l in lines for b in l["bars"] if b["bar_id"] == r0["bar_id"])
        self.assertEqual((bar["split"], bar["word"]), ("bwv-recur", r0["word"]))
        lines = [json.loads(l) for l in self._cut_like("bwv-nba", ("staff",), r0["page"], ("--split", "bwv-train"))["staff"]]
        bar = next(b for l in lines for b in l["bars"] if b["bar_id"] == r0["bar_id"])
        self.assertEqual((bar["state"], bar["word"], bar["tokens"]), ("other split", None, None))
        self.assertEqual({l["split"] for l in lines}, {"bwv-train"})
        page = next(r["page"] for r in omrdata.tool_readings("req-nov") if r["status"] == "accepted")
        out = self._cut_like("req-nov", ("staff", "bar"), page)
        line = json.loads(out["staff"][0])
        self.assertEqual(line["tier"], "tools")
        self.assertTrue(all((b["word"] is None) == (b["status"] != "accepted") for b in line["bars"]))

    _cut_like = Repository._cut


if __name__ == "__main__":
    unittest.main()
