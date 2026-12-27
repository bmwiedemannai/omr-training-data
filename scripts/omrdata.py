#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read the tables of this repository: prints, labels, geometry, words.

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


def prints():
    """sources/prints.jsonl as {print id: entry}."""
    out = collections.OrderedDict()
    with open(path("sources", "prints.jsonl"), encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            out[e["print"]] = e
    return out


def unlabelled_prints():
    """sources/unlabelled-prints.jsonl: cleared prints of the same works without checked labels."""
    with open(path("sources", "unlabelled-prints.jsonl"), encoding="utf-8") as f:
        return collections.OrderedDict((e["print"], e) for e in map(json.loads, f))


def labels(print_id, tier="labels"):
    """The bars of one print: tier "labels" (checked) or "unchecked"."""
    return read_tsv(path(tier, print_id + ".tsv"))


def staves(print_id):
    """{staff_id: {page, x0, x1, y_top, y_bottom, space, mid_left, mid_right}} with numbers as float."""
    out = {}
    for r in read_tsv(path("geometry", print_id + ".staves.tsv")):
        out[r["staff_id"]] = {"page": r["page"], **{k: float(v) for k, v in r.items() if k not in ("staff_id", "page")}}
    return out


def bars(print_id):
    """{bar_id: (x0, x1)}: every bar space of the staves, labelled or not."""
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
    print("%-11s %7s %7s %7s %9s  %s" % ("print", "checked", "train", "test", "unchecked", "work"))
    for pid, e in prints().items():
        c = e["counts"]
        print("%-11s %7d %7d %7d %9d  %s, %s" % (pid, c["checked"], c["checked_train"], c["checked_test"],
                                                c["unchecked"], e["composer"], e["work"]))
        for k in ("checked", "checked_train", "checked_test", "unchecked"):
            tot[k] += c[k]
    print("%-11s %7d %7d %7d %9d" % ("all", tot["checked"], tot["checked_train"], tot["checked_test"], tot["unchecked"]))


if __name__ == "__main__":
    main()
