#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Cut staff strips or single bars out of the rendered pages, with their labels beside them.

    python3 scripts/cut.py [--pages DIR] [--out DIR] [--unit staff|bar] [--split train,test-np,...]
                           [--picked] [--pad-x S] [--pad-y S] [--only p-012,p-013] PRINT ...

The table a print is cut with is the one of its tier (sources/prints.jsonl, "tier"):
  checked  labels/<print>.tsv: the checked bars.
  bwv248   bwv248/<print>.tsv: staff rows labelled from the BWV 248 text; --unit staff only (these rows have no
           bar positions); a bar has its label where state = label and null where it is masked.
  tools    tools/<print>.tsv: tool readings without any check; a bar has a word only where status = accepted,
           and each bar carries its own clef, key and reader context (the staff's clef and key are those of
           its first accepted bar).
  pairs    pairs/<print>.tsv: bars that two editions were read the same; all rows have a word.
With --picked the table is picked/<print>.tsv instead: the bars of a tools or pairs print that were checked one by
one ("tier": "picked"); a bar has a word unless its state is open.
Every index line carries "tier", so that strips of different tiers are not mixed by accident.

--unit staff (default): one PNG per staff that has at least one labelled bar, OUT/<print>/<page>/<staff>.png,
and OUT/<print>.staves.jsonl with one line per strip: the box on the page, the staff's clef, key and split,
and its bars left to right, each with its label (null = this bar has no label: mask it, do not read it as a
rest) and, except in bwv248, x relative to the strip. In bwv248 every bar has its own split (bwv-recur is set
per bar), and the strip's split is "mixed" where its label bars differ.
--unit bar: one PNG per labelled bar, OUT/<print>/<page>/<staff>-bNN.png, and OUT/<print>.bars.tsv.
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
    ap.add_argument("--picked", action="store_true", help="use picked/<print>.tsv, the bars checked one by one")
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
        tier = table[pid]["tier"]
        if a.picked:
            if "picked" not in table[pid]:
                sys.exit("%s has no bars in picked/; prints with some: %s" % (pid, " ".join(omrdata.picked_prints())))
            tier = "picked"
        if tier == "bwv248" and a.unit == "bar":
            sys.exit("%s: the bwv248 rows are staff rows without bar positions; use --unit staff" % pid)
        staves, barx = omrdata.staves(pid), omrdata.bars(pid)
        if tier == "checked":
            cols, table_rows = omrdata.LABEL_COLS, omrdata.labels(pid)
        elif tier == "bwv248":
            cols, table_rows = omrdata.BWV_COLS, omrdata.bwv248(pid)
        elif tier == "picked":
            cols, table_rows = omrdata.PICK_COLS, omrdata.picked(pid)
        elif tier == "pairs":
            cols, table_rows = omrdata.PAIR_COLS, omrdata.pairs(pid)
        else:
            cols, table_rows = omrdata.TOOL_COLS, omrdata.tool_readings(pid)
        by_staff = collections.defaultdict(dict)       # staff -> its rows that carry a label
        every = collections.defaultdict(dict)          # staff -> all its rows (bwv248, tools: also unlabelled bars)
        for r in table_rows:
            if only and r["page"] not in only:
                continue
            sid = omrdata.staff_of(r["bar_id"])
            every[sid][r["bar_id"]] = r
            if splits and r["split"] not in splits:    # a bar of another split stays in the strip, without label
                continue
            if tier in ("checked", "pairs") or (tier == "picked" and r["state"] != "open") or (tier == "bwv248" and r["state"] == "label") or \
                    (tier == "tools" and r["status"] == "accepted"):
                by_staff[sid][r["bar_id"]] = r
        spaces = collections.defaultdict(list)
        for bid in (barx if tier != "bwv248" else [b for sid in by_staff for b in every[sid]]):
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
            index.write("file\tbox\ttier\t" + "\t".join(cols) + "\n")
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
                    line = {"file": rel, "tier": tier, "staff_id": sid, "box": box, "space": st["space"],
                            "lines": [st["y_top"] - box[1], st["y_bottom"] - box[1]],
                            "clef": first["clef"], "key": first["key"], "split": first["split"]}
                    blist = []
                    for bid in sorted(spaces[sid]):
                        r = rows.get(bid)
                        b = {"bar_id": bid, "word": r["word"] if r else None}
                        if tier != "bwv248":
                            b["x"] = [barx[bid][0] - box[0], barx[bid][1] - box[0]]
                        if tier == "checked":
                            b.update(len=r["len"] if r else None, time=r["time"] if r else None,
                                     state=r["state"] if r else None)
                        elif tier == "bwv248":
                            e = every[sid][bid]
                            b.update(number=int(e["number"]) if e["number"] else None, tokens=(r["tokens"] or None) if r else None,
                                     state=e["state"] if r or e["state"] == "masked" else "other split",
                                     split=e["split"])
                        elif tier in ("picked", "pairs"):
                            b.update({c: r[c] if r else None for c in ("len", "class", "clef", "key") + (("state",) if tier == "picked" else ())})
                        else:
                            e = every[sid].get(bid)
                            b.update(len=e["len"] if e else None, status=e["status"] if e else "none",
                                     reason=e["reason"] if e else "", conf=float(r["conf"]) if r and r["conf"] else None,
                                     clef=e["clef"] if e else "", key=e["key"] if e else "", ctx=e["ctx"] if e else "")
                        blist.append(b)
                    if tier == "checked":
                        line.update(change=first["change"], part=first["part"], transp=first["transp"])
                    elif tier == "bwv248":
                        own = sorted({r["split"] for r in rows.values()})   # bwv-recur is a property of the bar
                        line.update(part=first["part"], transp=first["transp"], movement=int(first["movement"]),
                                    time=first["time"], start=first["start"],
                                    split=own[0] if len(own) == 1 else "mixed")
                    else:
                        line.update(change=first["change"])
                    line["bars"] = blist
                    index.write(json.dumps(line, sort_keys=True) + "\n")
                    n += 1
                else:
                    for bid in sorted(rows):
                        box = omrdata.bar_box(st, barx[bid], pad_x, a.pad_y, im.size)
                        rel = os.path.join(pid, page, name + "-" + bid.rsplit("/", 1)[1] + ".png")
                        im.crop(box).save(os.path.join(a.out, rel))
                        index.write(rel + "\t" + ",".join(map(str, box)) + "\t" + tier + "\t"
                                    + "\t".join(rows[bid][c] for c in cols) + "\n")
                        n += 1
        index.close()
        print("%s: %d %s from %d pages" % (pid, n, "strips" if a.unit == "staff" else "bars", len(by_page)))


if __name__ == "__main__":
    main()
