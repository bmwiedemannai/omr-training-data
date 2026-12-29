#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read the tables of this repository: prints, labels of all tiers, geometry, words.

Standard library only; `gray_sha256` and the crop helpers of cut.py need Pillow.
Run it as a script for a summary:   python3 scripts/omrdata.py
"""
import collections
import hashlib
import json
import math
import os
from fractions import Fraction

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL_COLS = ["bar_id", "print", "page", "system", "staff", "bar", "number", "part", "transp", "clef", "key",
              "time", "len", "change", "split", "state", "by", "word"]
SPLITS = ("train", "test-np", "test-op45", "test-ho")
# the two other tiers have their own tables and their own split values: they are not checked labels
BWV_COLS = ["bar_id", "print", "page", "staff", "bar", "number", "movement", "part", "transp", "clef", "key", "time",
            "start", "split", "state", "by", "word", "tokens", "why"]
BWV_READ = ("tools", "open-equal", "opus", "twin-tools", "twin-open-equal")   # "by" of bars read on the page: no tokens
BWV_SPLITS = ("bwv-train", "bwv-bench", "bwv-recur")
BWV_HELD_OUT_MOVEMENTS = (1, 5, 12, 23)                 # of BWV 248: no row of them is in bwv248/
BWV_BENCH_MOVEMENTS = (14, 21, 28, 46)
TOOL_COLS = ["bar_id", "print", "page", "system", "staff", "bar", "clef", "key", "ctx", "ctx_src", "len", "change", "split",
             "status", "reason", "conf", "word", "homr"]
TOOL_SPLITS = ("tools", "tools-held-out")
TOOL_HELD_OUT = ("br-eul", "hay-bk")                    # tool-only prints of held-out music
TIERS = ("checked", "bwv248", "tools", "pairs")         # the home tier of a print
# picked/: single bars checked one by one, on prints whose home tier is "tools" or "pairs"
PICK_COLS = ["bar_id", "print", "page", "system", "staff", "bar", "clef", "key", "reader_clef", "reader_key", "len", "change", "split",
             "state", "by", "class", "vote", "ties", "word", "why"]
PICK_SPLITS = ("picked-train", "picked-held-out")
# pairs/: places that two editions of a work were read the same
PAIR_COLS = ["bar_id", "print", "page", "system", "staff", "bar", "movement", "number", "part", "clef", "key", "len", "change",
             "split", "class", "vote", "ties", "word"]
PAIR_SPLITS = ("pairs", "pairs-weak")
HELD_OUT_WORK = ("br-bw17", "br-pvs", "br-rb")          # Brahms op. 45: every print of the work
HELD_OUT_NUMBERS = (8, 11, 22, 29)                      # of Die Schöpfung in hay-pfs


def path(*parts):
    return os.path.join(ROOT, *parts)


def read_tsv(name):
    """Rows of a tab-separated file with a header line, as dicts of strings."""
    with open(name, encoding="utf-8", newline="") as f:
        cols = f.readline().rstrip("\n").split("\t")
        for line in f:
            vals = line.rstrip("\n").split("\t")
            if len(vals) != len(cols):
                raise ValueError("%s: %d fields, header has %d: %r" % (name, len(vals), len(cols), line[:80]))
            yield dict(zip(cols, vals))


def prints(tier=None):
    """sources/prints.jsonl as {print id: entry}; with tier (one of TIERS) only that tier's."""
    out = collections.OrderedDict()
    with open(path("sources", "prints.jsonl"), encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            if tier in (None, e["tier"]):
                out[e["print"]] = e
    return out


def labels(print_id, tier="labels"):
    """The bars of one print of the checked tier: "labels" (checked) or "unchecked"."""
    if tier not in ("labels", "unchecked"):
        raise ValueError("labels() reads labels/ or unchecked/; the other tiers have bwv248(), tool_readings(), picked() and pairs()")
    return read_tsv(path(tier, print_id + ".tsv"))


def clef_corrections():
    """sources/clef-corrections.tsv: staves of the checked tier whose clef column was corrected (the tools misread
    the clef; two separate readers saw the printed one). staff_id -> row."""
    return {r["staff_id"]: r for r in read_tsv(path("sources", "clef-corrections.tsv"))}


def bwv248(print_id):
    """The bars of one BWV 248 print: staff rows labelled from the text (state label / masked). Not checked truth."""
    return read_tsv(path("bwv248", print_id + ".tsv"))


def tool_readings(print_id):
    """The bar spaces of one tool-only print (status accepted / open / none). Tool output, not checked truth."""
    return read_tsv(path("tools", print_id + ".tsv"))


def picked_prints():
    """The prints that have single checked bars in picked/."""
    return [pid for pid, e in prints().items() if "picked" in e]


def picked(print_id):
    """The bars of one print that were checked one by one (state tools_right / corrected, or open: no word). Where a bar is
    also in tool_readings(), this row counts: the ids are the same."""
    return read_tsv(path("picked", print_id + ".tsv"))


def pairs(print_id):
    """The bars of one print that the tools read the same in another edition of the work. Not checked one by one."""
    return read_tsv(path("pairs", print_id + ".tsv"))


def held_out_passages():
    """sources/held-out-passages.tsv: {(print, page): [test pages of the checked tier whose music the page may hold]}."""
    return {(r["print"], r["page"]): r["test_pages"].split() for r in read_tsv(path("sources", "held-out-passages.tsv"))}


def staves(print_id):
    """{staff_id: {page, x0, x1, y_top, y_bottom, space, mid_left, mid_right}} with numbers as float."""
    out = {}
    for r in read_tsv(path("geometry", print_id + ".staves.tsv")):
        out[r["staff_id"]] = {"page": r["page"], **{k: float(v) for k, v in r.items() if k not in ("staff_id", "page")}}
    return out


def bars(print_id):
    """{bar_id: (x0, x1)}: every bar space of the staves, labelled or not. The BWV 248 prints have none: {}."""
    if not os.path.exists(path("geometry", print_id + ".bars.tsv")):
        return {}
    return {r["bar_id"]: (float(r["x0"]), float(r["x1"])) for r in read_tsv(path("geometry", print_id + ".bars.tsv"))}


def pages(print_id=None):
    """Rows of geometry/pages.tsv (of one print)."""
    return [r for r in read_tsv(path("geometry", "pages.tsv")) if print_id in (None, r["print"])]


def staff_of(bar_id):
    return bar_id.rsplit("/", 1)[0]


def parse_word(word):
    """A bar's reading as [(onset, midi, duration, tied)], onset and duration in quarter notes (Fraction).

    "R" (no note in the bar) gives [].  Rests are not written: a gap before, between or after notes is rest
    up to the bar's length (column len).  Notes at one onset are a chord or two voices.  A trailing "~" is a
    tie to the next note of the same pitch.  Decimals are rounded to 6 digits in the files ("0.333333"), so
    they are read with denominators up to 96.
    """
    out = []
    if word.strip() in ("", "R"):
        return out
    for tok in word.split():
        tied = tok.endswith("~")
        onset, rest = tok.rstrip("~").split(":")
        midi, dur = rest.split("/")
        out.append((Fraction(float(onset)).limit_denominator(96), int(midi),
                    Fraction(float(dur)).limit_denominator(96), tied))
    return out


def word_end(word):
    """End of the last note in quarter notes, 0 for "R"."""
    return max((o + d for o, _m, d, _t in parse_word(word)), default=Fraction(0))


def rnd(v):
    """Round half up, the rule of every box in this repository."""
    return int(math.floor(v + 0.5))


def strip_box(staff, pad_x=1.0, pad_y=4.5, size=None):
    """Pixel box (left, top, right, bottom) of a staff strip: the staff with pad_x staff spaces at each end
    and pad_y above the top line and below the bottom line (4.5 is what the labelling readers saw), clipped to the page size (width, height)."""
    sp = staff["space"]
    box = [rnd(staff["x0"] - pad_x * sp), rnd(staff["y_top"] - pad_y * sp),
           rnd(staff["x1"] + pad_x * sp), rnd(staff["y_bottom"] + pad_y * sp)]
    return clip(box, size)


def bar_box(staff, x, pad_x=0.0, pad_y=4.5, size=None):
    """Pixel box of one bar space x = (x0, x1) on its staff."""
    sp = staff["space"]
    box = [rnd(x[0] - pad_x * sp), rnd(staff["y_top"] - pad_y * sp),
           rnd(x[1] + pad_x * sp), rnd(staff["y_bottom"] + pad_y * sp)]
    return clip(box, size)


def clip(box, size):
    if size:
        box = [max(0, box[0]), max(0, box[1]), min(size[0], box[2]), min(size[1], box[3])]
    return tuple(box)


def gray_sha256(image):
    """((width, height), sha256 of the page's 8-bit grey raster, rows top to bottom): the width, height and
    gray_sha256 columns of pages.tsv.  `image` is a file name or a Pillow image."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(image) if isinstance(image, (str, bytes, os.PathLike)) else image
    im = im.convert("L")
    return im.size, hashlib.sha256(im.tobytes()).hexdigest()


def page_file(pages_dir, print_id, page):
    return os.path.join(pages_dir, print_id, page + ".png")


def main():
    tot = collections.Counter()
    print("checked tier (labels/, unchecked/)")
    print("%-12s %8s %8s %8s %9s  %s" % ("print", "checked", "train", "test", "unchecked", "work"))
    for pid, e in prints("checked").items():
        c = e["counts"]
        print("%-12s %8d %8d %8d %9d  %s, %s" % (pid, c["checked"], c["checked_train"], c["checked_test"],
                                                 c["unchecked"], e["composer"], e["work"]))
        for k in ("checked", "checked_train", "checked_test", "unchecked"):
            tot[k] += c[k]
    print("%-12s %8d %8d %8d %9d" % ("all", tot["checked"], tot["checked_train"], tot["checked_test"], tot["unchecked"]))
    print("\nBWV 248 from the text (bwv248/): not checked bar by bar")
    print("%-12s %8s %8s %8s %8s %9s  %s" % ("print", "label", "train", "bench", "recur", "masked", "edition"))
    keys = ("label", "label_train", "label_bench", "label_recur", "masked")
    for pid, e in prints("bwv248").items():
        c = e["counts"]
        print("%-12s %8d %8d %8d %8d %9d  %s" % ((pid,) + tuple(c[k] for k in keys) + (e["edition"][:60],)))
        for k in keys:
            tot[k] += c[k]
    print("%-12s %8d %8d %8d %8d %9d" % (("all",) + tuple(tot[k] for k in keys)))
    print("\ntool readings only (tools/): no check at all")
    print("%-12s %8s %8s %8s  %s" % ("print", "accepted", "open", "none", "work"))
    for pid, e in prints("tools").items():
        c = e["counts"]
        print("%-12s %8d %8d %8d  %s, %s" % (pid, c["accepted"], c["open"], c["none"], e["composer"], e["work"]))
        for k in ("accepted", "open", "none"):
            tot[k] += c[k]
    print("%-12s %8d %8d %8d" % ("all", tot["accepted"], tot["open"], tot["none"]))
    print("\nsingle bars checked one by one (picked/), on prints of the tiers tools and pairs")
    print("%-12s %8s %8s %8s  %s" % ("print", "train", "held out", "open", "work"))
    tot = collections.Counter()
    for pid in picked_prints():
        e = prints()[pid]
        print("%-12s %8d %8d %8d  %s, %s" % (pid, e["picked"]["train"], e["picked"]["held_out"], e["picked"]["open"], e["composer"], e["work"]))
        tot.update(e["picked"])
    print("%-12s %8d %8d %8d" % ("all", tot["train"], tot["held_out"], tot["open"]))
    print("\ntwo editions read the same (pairs/): not checked bar by bar")
    print("%-12s %13s %12s %9s  %s" % ("print", "both accepted", "one accepted", "both open", "work"))
    tot = collections.Counter()
    for pid, e in prints("pairs").items():
        c = e["counts"]
        print("%-12s %13d %12d %9d  %s, %s" % (pid, c["both_accepted"], c["one_accepted"], c["both_open"], e["composer"], e["work"]))
        tot.update(c)
    print("%-12s %13d %12d %9d" % ("all", tot["both_accepted"], tot["one_accepted"], tot["both_open"]))


if __name__ == "__main__":
    main()
