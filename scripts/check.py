#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate the files of this repository against each other.

    python3 scripts/check.py

Checks: headers; rows sorted by id and no id twice (also not across labels/ and unchecked/); every label and
unchecked row has its bar space and staff in geometry/, every staff's page is in pages.tsv with size and hash;
boxes lie on the page; words parse; a checked word does not run past its bar length; the splits follow
the rules (held-out work, held-out numbers, gate pages); misprint bars carry no label; the counts in
sources/prints.jsonl are those of the files. The other tiers: a print has one home tier and has files
only there, and in picked/ if its home is tools or pairs; bwv248/ rows have a word and tokens exactly where state = label, no held-out movement, the bench
movements as split bench, and the word is what the tokens say; tools/ rows have a word exactly where status =
accepted, a reason exactly where it is open, and their own split values; picked/ rows have a word exactly where
state is not open, and are held out by the rule of sources/held-out-passages.tsv; pairs/ rows are never in picked/. Prints "check: ok" and exits 0, or
lists what is wrong.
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
          "judged:corrected", "judged:tools_right", "judged:second", "judged:third",
          "confirmed:jury", "confirmed:edition", "confirmed:clef", "confirmed:tie", "confirmed:print"}
CLEFS = {"G2", "F4", "C1", "C2", "C3", "C4", "G2-8", "F4-8"}


TIED_IN = {}
RECUR = {}              # bwv248: text bar (movement, part, number) -> {is it recur}, over all prints
COUNTS = {"checked": ("pages", "pages_checked", "staves", "staves_checked", "bar_spaces", "checked", "checked_train",
                      "checked_test", "unchecked"),
          "bwv248": ("pages", "staves", "bars", "label", "label_train", "label_bench", "label_recur", "masked"),
          "tools": ("pages", "staves", "bar_spaces", "accepted", "open", "none"),
          "pairs": ("pages", "staves", "bar_spaces", "both_accepted", "one_accepted", "both_open")}
PICK_CLASSES = ("a", "b", "c", "g", "h", "i", "j", "k", "l")
POS0 = {"G2": 30, "F4": 18, "C1": 28, "C3": 24, "C4": 22}       # diatonic number of the bottom line (C4 = 28)
SEMI = (0, 2, 4, 5, 7, 9, 11)
ACC = {"acc:#": 1, "acc:b": -1, "acc:n": 0, "acc:##": 2, "acc:bb": -2}
SHARPS = "FCGDAEB"


def staff_words(clef, key, bars):
    """The words of a staff's bars from their printed tokens (see README, bwv248): positions on the staff, the
    key signature, accidentals that hold to the end of the bar, ties that carry a pitch into the next bar.
    bars: token strings in order, None for a masked bar. Returns per bar (word, after_masked) or None;
    after_masked: the bar follows a masked bar, whose ties into it are not known here."""
    alt0 = {l: 0 for l in "CDEFGAB"}
    for l in (SHARPS[:key] if key > 0 else SHARPS[::-1][:-key]):
        alt0[l] = 1 if key > 0 else -1
    out, tied, after = [], {}, False
    for toks in bars:
        if toks is None:
            out.append(None)
            tied, after = {}, True
            continue
        alt, on, notes, carry = {}, Fraction(0), [], tied
        tied = {}
        toks = toks.split()
        heads, acc, grace, i = [], None, False, 0
        while i < len(toks):
            t = toks[i]
            if t in ACC:
                acc = ACC[t]
            elif t == "g":                             # a grace note: no time in the bar, its sign holds
                grace = True
            elif t == "r":
                heads = []
            elif t[0] == "p" and t[1:].lstrip("-").isdigit():
                d = POS0[clef] + int(t[1:])
                if acc is not None:
                    alt[d] = acc
                elif d in carry and not notes_at(notes, d):
                    alt[d] = carry[d]                  # a note tied over the barline keeps its pitch
                heads.append(d)
                acc = None
            elif t[0] == "d" and t[1:].isdigit():
                v = int(t[1:])
                dur = Fraction(4, v) if v else Fraction(8)
                tie = False
                while i + 1 < len(toks) and (toks[i + 1] in MODS or toks[i + 1][:2] in ("a:", "dy")):
                    i += 1
                    dur *= MODS.get(toks[i], 1)
                    tie = tie or toks[i] == "~"
                if not grace:
                    for d in heads:
                        a_ = alt.get(d, alt0["CDEFGAB"[d % 7]])
                        notes.append((on, 12 * (d // 7 + 1) + SEMI[d % 7] + a_, dur, tie, d))
                        tied.pop(d, None)              # a tie inside the bar ends here
                        if tie:
                            tied[d] = a_
                    on += dur
                heads, grace = [], False
            i += 1
        word = " ".join("%s:%d/%s%s" % (num(o), m, num(d_), "~" if t_ else "")
                        for o, m, d_, t_, _d in sorted(notes)) or "R"
        out.append((word, after))
        after = False
    return out


MODS = {".": Fraction(3, 2), "..": Fraction(7, 4), "...": Fraction(15, 8), "t3": Fraction(2, 3), "~": 1, "^": 1}


def notes_at(notes, d):
    return any(n[4] == d for n in notes)


def num(x):
    return "%.6g" % float(x)


def check_bwv(pid, staves, err, count):
    rows = list(omrdata.bwv248(pid))
    if rows and list(rows[0]) != omrdata.BWV_COLS:
        err("bwv248/%s.tsv: header %s" % (pid, list(rows[0])))
        return
    prev = ""
    by_staff = collections.defaultdict(list)
    for r in rows:
        bid = r["bar_id"]
        if bid <= prev:
            err("bwv248/%s.tsv: %s is not after %s" % (pid, bid, prev))
        prev = bid
        sid = omrdata.staff_of(bid)
        by_staff[sid].append(r)
        st = staves.get(sid)
        if st is None or st["page"] != r["page"] or r["print"] != pid or sid not in ("%s/%s/%s%02d" % (pid, r["page"], c, int(r["staff"])) for c in "tuv"):
            err("%s: print, page or staff do not fit the id" % bid)
        if not bid.endswith("/b%02d" % int(r["bar"])):
            err("%s: bar number does not fit the id" % bid)
        if not r["movement"].isdigit() or not (r["number"].isdigit() or r["number"] == ""):
            err("%s: movement %r or number %r" % (bid, r["movement"], r["number"]))
            continue
        mv = int(r["movement"])
        if mv in omrdata.BWV_HELD_OUT_MOVEMENTS:
            err("%s: a row of held-out movement %d" % (bid, mv))
        if r["split"] not in omrdata.BWV_SPLITS or (mv in omrdata.BWV_BENCH_MOVEMENTS) != (r["split"] == "bwv-bench") \
                and r["split"] != "bwv-recur":
            err("%s: split %r in movement %d" % (bid, r["split"], mv))
        if r["state"] == "label":
            if not r["number"]:
                err("%s: a label without the number of its text bar" % bid)
            RECUR.setdefault((r["movement"], r["part"], r["number"]), set()).add(r["split"] == "bwv-recur")
        if r["state"] not in ("label", "masked"):
            err("%s: state %r" % (bid, r["state"]))
        lab = r["state"] == "label"
        if lab != bool(r["word"]) or (lab and r["by"] not in omrdata.BWV_READ) != bool(r["tokens"]) or lab != bool(r["by"]) or lab == bool(r["why"]):
            err("%s: word, tokens, by and why do not fit state %s" % (bid, r["state"]))
        if r["clef"] not in POS0 or not re.fullmatch(r"-?[0-7]", r["key"]):
            err("%s: clef %r or key %r" % (bid, r["clef"], r["key"]))
        if r["by"] in omrdata.BWV_READ and pid not in ("bwv-bga", "bwv-bga2"):
            err("%s: by %s belongs to the two Bach-Gesellschaft scans" % (bid, r["by"]))
        count["bars"] += 1
        if lab:
            count["label"] += 1
            count["label_" + r["split"][4:]] += 1
        else:
            count["masked"] += 1
    for sid, rs in by_staff.items():
        if [int(r["bar"]) for r in rs] != list(range(1, len(rs) + 1)):
            err("%s: bars are not numbered 1..n" % sid)
        nums = [int(r["number"]) - i for i, r in enumerate(rs) if r["number"]]
        if pid in ("bwv-bga", "bwv-bga2") and len(set(nums)) > 1:
            err("%s: the text bars do not run on: %s" % (sid, [r["number"] for r in rs]))
        try:
            words = staff_words(rs[0]["clef"], int(rs[0]["key"]), [r["tokens"] or None for r in rs])
        except Exception as ex:
            err("%s: tokens do not parse (%s)" % (sid, ex))
            continue
        for r, w in zip(rs, words):
            if w is None:
                continue
            got, want = sorted(omrdata.parse_word(w[0])), sorted(omrdata.parse_word(r["word"]))
            if got == want:
                continue
            diff = {(a[1], b[1]) for a, b in zip(got, want) if a[1] != b[1]}
            if w[1] and [(o, d, t) for o, _m, d, t in got] == [(o, d, t) for o, _m, d, t in want] \
                    and len(diff) == 1 and all(abs(a - b) <= 2 for a, b in diff):   # one staff position, one sign
                count["tied_in"] += 1                  # a pitch tied over from the masked bar before: the word has it
                continue
            count["word_differs"] += 1
            if count["word_differs"] <= 5:
                err("%s: word %r, the tokens give %r" % (r["bar_id"], r["word"], w[0]))
    count.pop("word_differs", None)
    TIED_IN[pid] = count.pop("tied_in", 0)
    for sid in staves:
        if sid not in by_staff:
            err("%s: staff without a row" % sid)


def check_tools(pid, staves, barx, err, count):
    rows = list(omrdata.tool_readings(pid))
    if rows and list(rows[0]) != omrdata.TOOL_COLS:
        err("tools/%s.tsv: header %s" % (pid, list(rows[0])))
        return
    prev = ""
    want_split = "tools-held-out" if pid in omrdata.TOOL_HELD_OUT else "tools"
    for r in rows:
        bid = r["bar_id"]
        if bid <= prev:
            err("tools/%s.tsv: %s is not after %s" % (pid, bid, prev))
        prev = bid
        st = staves.get(omrdata.staff_of(bid))
        if st is None or st["page"] != r["page"] or r["print"] != pid or bid not in barx:
            err("%s: print, page, staff or bar space do not fit the id" % bid)
        if not bid.endswith("/b%02d" % int(r["bar"])):
            err("%s: bar number does not fit the id" % bid)
        if r["split"] != want_split:
            err("%s: split %r, a tool-only print has %s" % (bid, r["split"], want_split))
        if r["status"] not in ("accepted", "open", "none"):
            err("%s: status %r" % (bid, r["status"]))
            continue
        acc = r["status"] == "accepted"
        if acc != bool(r["word"]) or acc != bool(r["conf"]) or (r["status"] == "open") != bool(r["reason"]) \
                or (r["homr"] and r["status"] != "open"):
            err("%s: word, conf, reason or homr do not fit status %s" % (bid, r["status"]))
        if r["ctx"] and not re.fullmatch(r"(G2|F4|C[1-5])(-8)?/-?[0-7]", r["ctx"]) or bool(r["ctx"]) != bool(r["ctx_src"]) \
                or r["ctx_src"] not in ("", "homr", "own", "carried"):
            err("%s: ctx %r, ctx_src %r" % (bid, r["ctx"], r["ctx_src"]))
        if acc and not (re.fullmatch(r"(G[12]|F[345]|C[1-5])(-8)?", r["clef"]) and re.fullmatch(r"-?[0-7]", r["key"])
                        and 0 < float(r["conf"]) <= 1 and r["len"] != "?"):
            err("%s: an accepted bar with clef %r, key %r, conf %r, len %r" % (bid, r["clef"], r["key"], r["conf"], r["len"]))
        if r["len"] != "?" and not re.fullmatch(r"\d+(/\d+)?", r["len"]):
            err("%s: len %r" % (bid, r["len"]))
        if acc and r["len"] != "?" and any(o >= Fraction(r["len"]) for o, _m, _d, _t in omrdata.parse_word(r["word"])):
            err("%s: a note of the word starts after the bar's len %s" % (bid, r["len"]))
        for w in (r["word"], r["homr"]):
            try:
                notes = omrdata.parse_word(w)
            except Exception as ex:
                err("%s: word %r does not parse (%s)" % (bid, w, ex))
                continue
            if any(not (0 <= m <= 127 and d > 0 and o >= 0) for o, m, d, _t in notes):
                err("%s: note out of range in %r" % (bid, w))
        count[r["status"]] += 1
    if len(rows) != len(barx):
        err("%s: %d rows, %d bar spaces" % (pid, len(rows), len(barx)))


def check_rows(d, pid, rows, cols, staves, barx, err):
    """what the rows of picked/ and pairs/ have in common; yields the good ones with their notes"""
    if rows and list(rows[0]) != cols:
        err("%s/%s.tsv: header %s" % (d, pid, list(rows[0])))
        return
    prev = ""
    for r in rows:
        bid = r["bar_id"]
        if bid <= prev:
            err("%s/%s.tsv: %s is not after %s" % (d, pid, bid, prev))
        prev = bid
        if bid != "%s/%s/s%02d/t%02d/b%02d" % (pid, r["page"], int(r["system"]), int(r["staff"]), int(r["bar"])) or r["print"] != pid \
                or bid not in barx or omrdata.staff_of(bid) not in staves:
            err("%s: print, page, staff or bar space do not fit the id" % bid)
        if not (re.fullmatch(r"(G[12]|F[345]|C[1-5])(-8)?", r["clef"]) and re.fullmatch(r"-?[0-7]", r["key"])):
            err("%s: clef %r or key %r" % (bid, r["clef"], r["key"]))
        if r["change"] not in ("0", "1") or r["vote"] not in ("accepted", "open"):
            err("%s: change %r, vote %r" % (bid, r["change"], r["vote"]))
        try:
            notes = omrdata.parse_word(r["word"])
        except Exception as ex:
            err("%s: word %r does not parse (%s)" % (bid, r["word"], ex))
            continue
        if any(not (0 <= m <= 127 and x > 0 and o >= 0) for o, m, x, _t in notes):
            err("%s: note out of range in %r" % (bid, r["word"]))
        if r["len"] != "?" and omrdata.word_end(r["word"]) > Fraction(r["len"]):
            err("%s: word ends at %s, bar length %s" % (bid, omrdata.word_end(r["word"]), r["len"]))
        yield r


def check_picked(pid, e, staves, barx, held, err):
    count, ids = collections.Counter(train=0, held_out=0, open=0), set()
    for r in check_rows("picked", pid, list(omrdata.picked(pid)), omrdata.PICK_COLS, staves, barx, err):
        bid, is_open = r["bar_id"], r["state"] == "open"
        ids.add(bid)
        if r["state"] not in ("tools_right", "corrected", "open") or r["by"] not in (("",) if is_open else ("reader", "reader+judge", "triplet check", "tie check")) \
                or (r["state"] == "corrected" and r["by"] == "reader") or (r["state"] != "corrected" and r["by"] in ("triplet check", "tie check")):
            err("%s: state %r, by %r" % (bid, r["state"], r["by"]))
        if is_open == bool(r["word"]) or is_open != bool(r["why"]) or (r["state"] == "tools_right") != (r["ties"] in ("same", "differ")):
            err("%s: word, why or ties do not fit state %s" % (bid, r["state"]))
        if r["class"] not in PICK_CLASSES:
            err("%s: class %r" % (bid, r["class"]))
        want = "picked-held-out" if pid in omrdata.TOOL_HELD_OUT or (pid, r["page"]) in held else "picked-train"
        if r["split"] != want:
            err("%s: split %s, the rule gives %s" % (bid, r["split"], want))
        count["open" if is_open else r["split"][7:].replace("-", "_")] += 1
    if dict(count) != e.get("picked"):
        err("%s: picked counts %s, prints.jsonl has %s" % (pid, dict(count), e.get("picked")))
    return ids


def check_pairs(pid, staves, barx, picked, err, count):
    used = {omrdata.staff_of(b) for b in picked}
    count.update(both_accepted=0, one_accepted=0, both_open=0)
    for r in check_rows("pairs", pid, list(omrdata.pairs(pid)), omrdata.PAIR_COLS, staves, barx, err):
        bid = r["bar_id"]
        used.add(omrdata.staff_of(bid))
        if bid in picked:
            err("%s: in pairs/ and in picked/" % bid)
        if not r["word"] or not r["movement"] or not r["number"] or not r["part"] or r["ties"] not in ("same", "differ"):
            err("%s: a field is empty" % bid)
        if r["class"] not in ("both-accepted", "one-accepted", "both-open") or (r["class"] == "both-open") != (r["split"] == "pairs-weak") \
                or r["split"] not in omrdata.PAIR_SPLITS:
            err("%s: class %r, split %r" % (bid, r["class"], r["split"]))
        count[r["class"].replace("-", "_")] += 1
    if used != set(staves):
        err("%s: a staff without a row" % pid)


def open_ties(word, following):
    """pitches tied over the bar line (~ on a note that lasts to the end of the word) that `following`, the word of the
    next bar on the same staff, does not start with"""
    notes = omrdata.parse_word(word)
    end = max((o + d for o, _m, d, _t in notes), default=0)
    start = {m for o, m, _d, _t in omrdata.parse_word(following) if o == 0}
    return sorted({m for o, m, d, t in notes if t and o + d == end and m not in start})


def broken_ties():
    """[(tier, bar_id, pitches)] over all tiers: ties whose next word does not go on with the pitch. Old cases are known, so they
    are reported, not counted as errors. Of a bar with rows in two tiers the checked one counts; the last bar of a line is left out."""
    words = {}
    for tier in ("tools", "pairs", "picked", "bwv248", "unchecked", "labels"):
        folder = omrdata.path(tier)
        for name in sorted(os.listdir(folder)):
            for r in omrdata.read_tsv(os.path.join(folder, name)):
                if r["word"]:
                    words[r["bar_id"]] = (tier, r["word"])
    out = []
    for bid in sorted(words):
        tier, word = words[bid]
        staff, bar = bid.rsplit("/b", 1)
        following = words.get("%s/b%02d" % (staff, int(bar) + 1))
        if "~" in word and following:
            pitches = open_ties(word, following[1])
            if pitches:
                out.append((tier, bid, pitches))
    return out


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
    tier_dirs = {"checked": ("labels", "unchecked"), "bwv248": ("bwv248",), "tools": ("tools",), "pairs": ("pairs",)}
    for tier, dirs in tier_dirs.items():
        for d in dirs:
            have = sorted(f[:-4] for f in os.listdir(omrdata.path(d)) if f.endswith(".tsv"))
            if have != [p for p, e in table.items() if e["tier"] == tier]:
                err("%s/: files %s do not match the prints of tier %s" % (d, have, tier))
    have = sorted(f[:-4] for f in os.listdir(omrdata.path("picked")) if f.endswith(".tsv"))
    if have != omrdata.picked_prints() or any(table[p]["tier"] not in ("tools", "pairs") for p in have):
        err("picked/: files %s do not match the prints" % have)
    passages = omrdata.held_out_passages()
    for (pid, page), tests in passages.items():
        if pid not in table or not re.fullmatch(r"p-\d+", page) or not tests:
            err("held-out-passages.tsv: %s %s" % (pid, page))
        for t in tests:
            if page_of.get(tuple(t.split("/")), {}).get("gate") != "np":
                err("held-out-passages.tsv: %s is not a test page" % t)
    npicked = collections.Counter()
    for pid, e in table.items():
        if e["tier"] not in omrdata.TIERS:
            err("%s: tier %r" % (pid, e["tier"]))
        if os.path.exists(omrdata.path("geometry", pid + ".bars.tsv")) == (e["tier"] == "bwv248"):
            err("%s: geometry bar file does not fit tier %s" % (pid, e["tier"]))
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
                lo, hi = (3.0, 12.0) if e["tier"] in ("tools", "pairs") else (3.5, 8.0)    # tool staves are not looked at
                if not lo * st["space"] <= st["y_bottom"] - st["y_top"] <= hi * st["space"]:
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
        if e["tier"] == "bwv248":
            check_bwv(pid, staves, err, count)
        elif e["tier"] == "tools":
            check_tools(pid, staves, barx, err, count)
        ids = check_picked(pid, e, staves, barx, passages, err) if "picked" in e else set()
        npicked.update(e.get("picked", {}))
        if e["tier"] == "pairs":
            check_pairs(pid, staves, barx, ids, err, count)
        for tier in ("labels", "unchecked") if e["tier"] == "checked" else ():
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
        if e["tier"] == "bwv248":
            seen = {r["bar_id"] for r in omrdata.bwv248(pid) if r["why"].startswith("misprint")}   # masked, with this reason
        elif e["tier"] != "checked" and "picked" in e:          # masked in picked/, with this reason
            seen = {r["bar_id"] for r in omrdata.picked(pid) if r["why"].startswith("misprint") and not r["word"]}
        for m in mis:
            if m["print"] == pid and m["bar_id"] not in seen:
                err("%s: misprint bar is in no table" % m["bar_id"])
        count["pages"] = len(used_pages)
        count["staves"] = len(staves)
        if e["tier"] == "checked":
            count["pages_checked"] = len(checked_pages)
            count["staves_checked"] = len(checked_staves)
        if e["tier"] != "bwv248":
            count["bar_spaces"] = len(barx)
        if set(e["counts"]) != set(COUNTS[e["tier"]]):
            err("%s: counts %s" % (pid, sorted(e["counts"])))
        for k, v in e["counts"].items():
            if count[k] != v:
                err("%s: sources/prints.jsonl says %s = %d, the files have %d" % (pid, k, v, count[k]))
            total[e["tier"], k] += count[k]
        if not re.fullmatch(r"[0-9a-f]{64}", e["pdf_sha256"]):
            err("%s: pdf_sha256" % pid)
    for m in mis:
        if m["print"] not in table:
            err("misprint of an unknown print: %s" % m["bar_id"])
    if os.path.exists(omrdata.path("sources", "unlabelled-prints.jsonl")):
        err("sources/unlabelled-prints.jsonl is from an older version: the tool-only prints are in tools/ now")
    # the clef corrections: every listed staff exists, is of the checked tier, and all its bars carry the clef
    fixes = omrdata.clef_corrections()
    if list(fixes) != sorted(fixes):
        err("sources/clef-corrections.tsv is not sorted")
    seen_fix = collections.Counter()
    for pid in sorted({f["print"] for f in fixes.values()}):
        if table.get(pid, {}).get("tier") != "checked":
            err("clef-corrections.tsv: %s is not a print of the checked tier" % pid)
            continue
        for tier in ("labels", "unchecked"):
            for r in omrdata.labels(pid, tier):
                f = fixes.get(omrdata.staff_of(r["bar_id"]))
                if f:
                    seen_fix[(f["staff_id"], tier)] += 1
                    if r["clef"] != f["clef"]:
                        err("%s: clef %s, the correction says %s" % (r["bar_id"], r["clef"], f["clef"]))
    for sid, f in fixes.items():
        if f["tools_clef"] == f["clef"] or f["print"] != sid.split("/")[0] or f["page"] != sid.split("/")[1] or \
                (seen_fix[(sid, "labels")], seen_fix[(sid, "unchecked")]) != (int(f["bars_checked"]), int(f["bars_unchecked"])) \
                or seen_fix[(sid, "labels")] + seen_fix[(sid, "unchecked")] == 0:
            err("clef-corrections.tsv: %s does not match the rows of its staff" % sid)
    t = {k: v for (tier, k), v in total.items() if tier == "checked"}
    print("checked tier: prints %d, pages %d (with checked bars %d), staves %d (%d), bar spaces %d" % (
        len(omrdata.prints("checked")), t["pages"], t["pages_checked"], t["staves"], t["staves_checked"], t["bar_spaces"]))
    print("  checked %d (train %d, test %d), unchecked %d, misprints %d" % (
        t["checked"], t["checked_train"], t["checked_test"], t["unchecked"], len(mis)))
    print("  clef corrected on %d staves (%d checked, %d unchecked bars)" % (
        len(fixes), sum(int(f["bars_checked"]) for f in fixes.values()),
        sum(int(f["bars_unchecked"]) for f in fixes.values())))
    for k, v in sorted(RECUR.items()):
        if len(v) == 2:
            err("bwv248: text bar %s/%s/%s is bwv-recur in one print and not in another" % k)
    t = collections.Counter({k: v for (tier, k), v in total.items() if tier == "bwv248"})
    print("bwv248 tier: prints %d, pages %d, staves %d, bars %d: label %d (train %d, bench %d, recur %d), masked %d" % (
        len(omrdata.prints("bwv248")), t["pages"], t["staves"], t["bars"], t["label"], t["label_train"],
        t["label_bench"], t["label_recur"], t["masked"]))
    print("  %d label bars follow a masked bar and carry a pitch tied over from it that their tokens do not show"
          % sum(TIED_IN.values()))
    t = collections.Counter({k: v for (tier, k), v in total.items() if tier == "tools"})
    print("tools tier: prints %d, pages %d, staves %d, bar spaces %d: accepted %d, open %d, none %d" % (
        len(omrdata.prints("tools")), t["pages"], t["staves"], t["bar_spaces"], t["accepted"], t["open"], t["none"]))
    print("picked: prints %d, labels %d (train %d, held out %d), open %d" % (
        len(omrdata.picked_prints()), npicked["train"] + npicked["held_out"], npicked["train"], npicked["held_out"], npicked["open"]))
    t = collections.Counter({k: v for (tier, k), v in total.items() if tier == "pairs"})
    print("pairs tier: prints %d, pages %d, staves %d: both accepted %d, one accepted %d, both open %d (weak)" % (
        len(omrdata.prints("pairs")), t["pages"], t["staves"], t["both_accepted"], t["one_accepted"], t["both_open"]))
    ties = broken_ties()
    print("ties over a bar line that the next bar does not continue: %d (reported, no error)" % len(ties))
    for tier, bid, pitches in ties[:40]:
        print("  %s %s: %s" % (tier, bid, " ".join(map(str, pitches))))
    if errors:
        more = errors[-1] == "... more"
        print("\n".join(errors))
        print("check: FAILED, %d problem(s)%s" % (len(errors) - more, " or more" if more else ""))
        return 1
    print("check: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
