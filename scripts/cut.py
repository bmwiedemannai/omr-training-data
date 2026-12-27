#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Cut staff strips or single bars out of the rendered pages, with their labels beside them.

    python3 scripts/cut.py [--pages DIR] [--out DIR] [--unit staff|bar] [--split train,test-np,...]
                           [--pad-x S] [--pad-y S] [--only p-012,p-013] PRINT ...

--unit staff (default): one PNG per staff that has at least one checked bar, OUT/<print>/<page>/<staff>.png,
and OUT/<print>.staves.jsonl with one line per strip: the box on the page, the staff's clef, key and split,
and its bar spaces left to right, each with x relative to the strip and its checked label (null = this bar has
no checked label: mask it, do not read it as a rest).
--unit bar: one PNG per checked bar, OUT/<print>/<page>/<staff>-bNN.png, and OUT/<print>.bars.tsv.
The index file lists what this run cut; crops of an earlier run stay in OUT. Read the index, do not glob the
PNGs, and give each selection (unit, split) its own OUT.
Boxes: pad-x staff spaces left and right (default 1 for staves, 0 for bars), pad-y above the top line and
below the bottom line (default 4.5, the margin the labelling readers saw), rounded half up, clipped to the page. Plain crops, no resampling.
Needs Pillow. Deterministic: the same pages give the same files.
"""
import argparse
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omrdata  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pages", default="pages")
    ap.add_argument("--out", default="cut")
    ap.add_argument("--unit", choices=("staff", "bar"), default="staff")
    ap.add_argument("--split", default="", help="comma-separated splits to cut (default: all)")
    ap.add_argument("--pad-x", type=float, default=None)
    ap.add_argument("--pad-y", type=float, default=4.5)
    ap.add_argument("--only", default="", help="comma-separated page ids")
    ap.add_argument("prints", nargs="+")
    a = ap.parse_args()
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    pad_x = a.pad_x if a.pad_x is not None else (1.0 if a.unit == "staff" else 0.0)
    splits = set(filter(None, a.split.split(",")))
    only = set(filter(None, a.only.split(",")))
    table = omrdata.prints()
    for pid in a.prints:
        if pid not in table:
            sys.exit("unknown print %r; known: %s" % (pid, " ".join(table)))
        staves, barx = omrdata.staves(pid), omrdata.bars(pid)
        by_staff = collections.defaultdict(dict)
        for r in omrdata.labels(pid):
            if splits and r["split"] not in splits:
                continue
            if only and r["page"] not in only:
                continue
            by_staff[omrdata.staff_of(r["bar_id"])][r["bar_id"]] = r
        spaces = collections.defaultdict(list)
        for bid in barx:
            spaces[omrdata.staff_of(bid)].append(bid)
        by_page = collections.defaultdict(list)
        for sid in by_staff:
            by_page[staves[sid]["page"]].append(sid)
        missing = [p for p in sorted(by_page) if not os.path.exists(omrdata.page_file(a.pages, pid, p))]
        if missing:
            sys.exit("%s: %d of %d page images are missing in %s (first: %s); run scripts/render.py %s"
                     % (pid, len(missing), len(by_page), os.path.join(a.pages, pid), missing[0], pid))
        if not by_page:
            sys.exit("%s: nothing to cut for this --split / --only" % pid)
        os.makedirs(a.out, exist_ok=True)
        index = open(os.path.join(a.out, pid + (".staves.jsonl" if a.unit == "staff" else ".bars.tsv")), "w",
                     encoding="utf-8", newline="\n")
        if a.unit == "bar":
            index.write("file\tbox\t" + "\t".join(omrdata.LABEL_COLS) + "\n")
        n = 0
        for page in sorted(by_page):
            im = Image.open(omrdata.page_file(a.pages, pid, page)).convert("L")
            os.makedirs(os.path.join(a.out, pid, page), exist_ok=True)
            for sid in sorted(by_page[page]):
                st, rows = staves[sid], by_staff[sid]
                name = sid.split("/", 2)[2].replace("/", "-")
                if a.unit == "staff":
                    box = omrdata.strip_box(st, pad_x, a.pad_y, im.size)
                    rel = os.path.join(pid, page, name + ".png")
                    im.crop(box).save(os.path.join(a.out, rel))
                    first = next(iter(rows.values()))
                    index.write(json.dumps({
                        "file": rel, "staff_id": sid, "box": box, "space": st["space"],
                        "lines": [st["y_top"] - box[1], st["y_bottom"] - box[1]],
                        "clef": first["clef"], "key": first["key"], "change": first["change"],
                        "part": first["part"], "transp": first["transp"], "split": first["split"],
                        "bars": [{"bar_id": bid, "x": [barx[bid][0] - box[0], barx[bid][1] - box[0]],
                                  "len": rows[bid]["len"] if bid in rows else None,
                                  "time": rows[bid]["time"] if bid in rows else None,
                                  "state": rows[bid]["state"] if bid in rows else None,
                                  "word": rows[bid]["word"] if bid in rows else None}
                                 for bid in sorted(spaces[sid])]}, sort_keys=True) + "\n")
                    n += 1
                else:
                    for bid in sorted(rows):
                        box = omrdata.bar_box(st, barx[bid], pad_x, a.pad_y, im.size)
                        rel = os.path.join(pid, page, name + "-" + bid.rsplit("/", 1)[1] + ".png")
                        im.crop(box).save(os.path.join(a.out, rel))
                        index.write(rel + "\t" + ",".join(map(str, box)) + "\t"
                                    + "\t".join(rows[bid][c] for c in omrdata.LABEL_COLS) + "\n")
                        n += 1
        index.close()
        print("%s: %d %s from %d pages" % (pid, n, "strips" if a.unit == "staff" else "bars", len(by_page)))


if __name__ == "__main__":
    main()
