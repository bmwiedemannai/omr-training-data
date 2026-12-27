#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate the files of this repository against each other.

    python3 scripts/check.py

Checks: headers; rows sorted by id and no id twice (also not across labels/ and unchecked/); every label and
unchecked row has its bar space and staff in geometry/, every staff's page is in pages.tsv with size and hash;
boxes lie on the page; words parse; a checked word does not run past its bar length; the splits follow
the rules (held-out work, held-out numbers, gate pages); misprint bars carry no label; the counts in
sources/prints.jsonl are those of the files. Prints "check: ok" and exits 0, or lists what is wrong.
"""
import collections
import json
import os
import re
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omrdata  # noqa: E402

STATES = {"tools_right", "corrected",                                   # prints read from the queue
          "agree", "agree_readers", "agree_regrouped", "fix:third",     # hay-pfs (skeleton)
          "judged:corrected", "judged:tools_right", "judged:second", "judged:third"}
CLEFS = {"G2", "F4", "C1", "C2", "C3", "C4", "G2-8", "F4-8"}


def main():
    errors = []

    def err(msg):
        if len(errors) < 50:
            errors.append(msg)
        elif len(errors) == 50:
            errors.append("... more")

    table = omrdata.prints()
    if list(table) != sorted(table):
        err("sources/prints.jsonl is not sorted")
    page_rows = omrdata.pages()
    if [(r["print"], r["page"]) for r in page_rows] != sorted((r["print"], r["page"]) for r in page_rows):
        err("geometry/pages.tsv is not sorted")
    page_of = {(r["print"], r["page"]): r for r in page_rows}
    if len(page_of) != len(page_rows):
        err("geometry/pages.tsv has a page twice")
    for r in page_rows:
        if not (r["width"].isdigit() and r["height"].isdigit() and re.fullmatch(r"[0-9a-f]{64}", r["gray_sha256"])):
            err("pages.tsv %s %s: size or hash missing" % (r["print"], r["page"]))
        if r["gate"] not in ("", "np", "ho"):
            err("pages.tsv %s %s: gate %r" % (r["print"], r["page"], r["gate"]))
        if r["print"] in table and r["page"] != table[r["print"]]["render"]["page_id"] % int(r["pdf_page"]):
            err("pages.tsv %s %s: page id does not fit pdf_page" % (r["print"], r["page"]))
    for d in ("labels", "unchecked"):
        have = sorted(f[:-4] for f in os.listdir(omrdata.path(d)) if f.endswith(".tsv"))
        if have != list(table):
            err("%s/: files %s do not match the prints" % (d, have))
    total = collections.Counter()
    mis = []
    with open(omrdata.path("misprints", "misprints.jsonl"), encoding="utf-8") as f:
        for line in f:
            mis.append(json.loads(line))
    mis_ids = {m["bar_id"] for m in mis}
    if [m["bar_id"] for m in mis] != sorted(mis_ids):
        err("misprints.jsonl is not sorted or has a bar twice")
    for pid, e in table.items():
        staves, barx = omrdata.staves(pid), omrdata.bars(pid)
        for name, ids in (("staves", list(staves)), ("bars", list(barx))):
            if ids != sorted(ids):
                err("geometry/%s.%s.tsv is not sorted" % (pid, name))
        for sid, st in staves.items():
            pg = page_of.get((pid, st["page"]))
            if not sid.startswith(pid + "/" + st["page"] + "/"):
                err("%s: staff id does not fit its page" % sid)
            if pg is None:
                err("%s: page %s is not in pages.tsv" % (sid, st["page"]))
            elif pg["width"].isdigit():
                w, h = int(pg["width"]), int(pg["height"])
                m = 2 * st["space"]                    # a staff line may start a little off the page; boxes are clipped
                if not (-m <= st["x0"] < st["x1"] <= w + m and 0 <= st["y_top"] < st["y_bottom"] <= h and st["space"] > 0):
                    err("%s: staff box is not on the page" % sid)
                if not (st["y_top"] <= st["mid_left"] <= st["y_bottom"] and st["y_top"] <= st["mid_right"] <= st["y_bottom"]):
                    err("%s: middle line is not between the top and the bottom line" % sid)
                if not 3.5 * st["space"] <= st["y_bottom"] - st["y_top"] <= 8 * st["space"]:
                    err("%s: staff height %g does not fit its space %g" % (sid, st["y_bottom"] - st["y_top"], st["space"]))
        used_pages = {st["page"] for st in staves.values()}
        if used_pages != {r["page"] for r in page_rows if r["print"] == pid}:
            err("%s: pages.tsv and the staves name different pages" % pid)
        for bid, (x0, x1) in barx.items():
            st = staves.get(omrdata.staff_of(bid))
            if st is None:
                err("%s: bar space without a staff" % bid)
            elif not (st["x0"] - 2 * st["space"] <= x0 < x1 <= st["x1"] + 2 * st["space"]):
                err("%s: bar space %g..%g is not on its staff" % (bid, x0, x1))
        seen = set()
        checked_pages, checked_staves = set(), set()
        count = collections.Counter()
        for tier in ("labels", "unchecked"):
            prev = ""
            rows = list(omrdata.labels(pid, tier))
            want = omrdata.LABEL_COLS + (["why"] if tier == "unchecked" else [])
            if rows and list(rows[0]) != want:
                err("%s/%s.tsv: header %s" % (tier, pid, list(rows[0])))
                continue
            for r in rows:
                bid = r["bar_id"]
                if bid <= prev:
                    err("%s/%s.tsv: %s is not after %s" % (tier, pid, bid, prev))
                prev = bid
                if bid in seen:
                    err("%s: in labels/ and in unchecked/" % bid)
                seen.add(bid)
                if bid not in barx:
                    err("%s: no bar space in geometry/" % bid)
                st = staves.get(omrdata.staff_of(bid))
                if st is None or st["page"] != r["page"] or r["print"] != pid:
                    err("%s: print, page or staff do not fit the id" % bid)
                if not bid.endswith("/b%02d" % int(r["bar"])):
                    err("%s: bar number does not fit the id" % bid)
                if r["split"] not in omrdata.SPLITS:
                    err("%s: split %r" % (bid, r["split"]))
                held = pid in omrdata.HELD_OUT_WORK
                gate = page_of.get((pid, r["page"]), {}).get("gate")
                if pid == "hay-pfs":
                    want_split = "test-ho" if int(r["number"]) in omrdata.HELD_OUT_NUMBERS else "train"
                    if gate == "np":
                        err("%s: gate np on hay-pfs" % bid)
                else:
                    want_split = "test-op45" if held else "test-np" if gate == "np" else "train"
                    if gate == "ho":
                        err("%s: gate ho outside hay-pfs" % bid)
                if r["split"] != want_split:
                    err("%s: split %s, the rules give %s" % (bid, r["split"], want_split))
                try:
                    notes = omrdata.parse_word(r["word"])
                except Exception as ex:
                    err("%s: word %r does not parse (%s)" % (bid, r["word"], ex))
                    continue
                if any(not (0 <= m <= 127 and d > 0 and o >= 0) for o, m, d, _t in notes):
                    err("%s: note out of range in %r" % (bid, r["word"]))
                if tier == "labels":
                    count["checked"] += 1
                    checked_pages.add(r["page"])
                    checked_staves.add(omrdata.staff_of(bid))
                    count["checked_train" if r["split"] == "train" else "checked_test"] += 1
                    if r["state"] not in STATES:
                        err("%s: state %r in the checked tier" % (bid, r["state"]))
                    if not r["word"]:
                        err("%s: checked bar without a word" % bid)
                    if bid in mis_ids:
                        err("%s: a misprint bar has a label" % bid)
                    if r["clef"] not in CLEFS:
                        err("%s: clef %r" % (bid, r["clef"]))
                    if not re.fullmatch(r"-?[0-7]", r["key"]):
                        err("%s: key %r" % (bid, r["key"]))
                    if r["len"] == "?" or omrdata.word_end(r["word"]) > Fraction(r["len"]):
                        err("%s: word ends at %s, bar length %s" % (bid, omrdata.word_end(r["word"]), r["len"]))
                else:
                    count["unchecked"] += 1
                    if not r["why"]:
                        err("%s: unchecked row without a reason" % bid)
                    if bid in mis_ids and (r["word"] or not r["why"].startswith("misprint")):
                        err("%s: misprint bar with a word" % bid)
        for m in mis:
            if m["print"] == pid and m["bar_id"] not in seen:
                err("%s: misprint bar is in no table" % m["bar_id"])
        count["pages"] = len(used_pages)
        count["pages_checked"] = len(checked_pages)
        count["staves"] = len(staves)
        count["staves_checked"] = len(checked_staves)
        count["bar_spaces"] = len(barx)
        for k, v in e["counts"].items():
            if count[k] != v:
                err("%s: sources/prints.jsonl says %s = %d, the files have %d" % (pid, k, v, count[k]))
            total[k] += count[k]
        if not re.fullmatch(r"[0-9a-f]{64}", e["pdf_sha256"]):
            err("%s: pdf_sha256" % pid)
    for m in mis:
        if m["print"] not in table:
            err("misprint of an unknown print: %s" % m["bar_id"])
    un = omrdata.unlabelled_prints()
    if list(un) != sorted(un):
        err("sources/unlabelled-prints.jsonl is not sorted")
    for pid, e in un.items():
        if pid in table:
            err("%s: in prints.jsonl and in unlabelled-prints.jsonl" % pid)
        if not re.fullmatch(r"[0-9a-f]{64}", e["pdf_sha256"]):
            err("%s: pdf_sha256" % pid)
        if os.path.exists(omrdata.path("labels", pid + ".tsv")) or os.path.exists(omrdata.path("geometry", pid + ".bars.tsv")):
            err("%s: an unlabelled print has label or geometry files" % pid)
    print("prints %d, pages %d (with checked bars %d), staves %d (%d), bar spaces %d" % (
        len(table), total["pages"], total["pages_checked"], total["staves"], total["staves_checked"], total["bar_spaces"]))
    print("checked %d (train %d, test %d), unchecked %d, misprints %d" % (
        total["checked"], total["checked_train"], total["checked_test"], total["unchecked"], len(mis)))
    if errors:
        more = errors[-1] == "... more"
        print("\n".join(errors))
        print("check: FAILED, %d problem(s)%s" % (len(errors) - more, " or more" if more else ""))
        return 1
    print("check: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
