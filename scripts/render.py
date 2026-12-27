#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Render the labelled pages of a print from its PDF, as we did: pdftoppm (poppler), grey, at the print's dpi.

    python3 scripts/render.py [--pdf DIR] [--pages DIR] [--only p-012,p-013] [--no-verify] [--jobs N] PRINT ...

Writes DIR/<print>/<page>.png (default DIR = pages) for the pages listed in geometry/pages.tsv; a page whose
file exists is not rendered again. Unless --no-verify is given (or Pillow is missing), each page's size and
grey pixels are compared with pages.tsv: "same" means the boxes of geometry/ cut exactly what our readers saw.
A page that differs keeps its file and is reported; exit status 1 then.
"""
import argparse
import concurrent.futures
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omrdata  # noqa: E402


def render(pdf, dpi, pdf_page, out_png):
    stem = out_png[:-4] + ".tmp"
    subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-singlefile", "-f", str(pdf_page),
                    "-l", str(pdf_page), pdf, stem], check=True)
    os.replace(stem + ".png", out_png)


def one(job):
    pdf, dpi, row, out_png, verify = job
    if not os.path.exists(out_png):
        render(pdf, dpi, int(row["pdf_page"]), out_png)
    if not verify:
        return row, "rendered"
    (w, h), digest = omrdata.gray_sha256(out_png)
    if digest == row["gray_sha256"]:
        return row, "same"
    if (str(w), str(h)) != (row["width"], row["height"]):
        return row, "SIZE %dx%d, expected %sx%s" % (w, h, row["width"], row["height"])
    return row, "PIXELS differ (size is right)"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", default="pdf")
    ap.add_argument("--pages", default="pages")
    ap.add_argument("--only", default="", help="comma-separated page ids")
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("prints", nargs="+")
    a = ap.parse_args()
    verify = not a.no_verify
    if verify:
        try:
            import PIL  # noqa: F401
        except ImportError:
            print("Pillow is not installed: pages are rendered but not compared", file=sys.stderr)
            verify = False
    table = omrdata.prints()
    only = set(filter(None, a.only.split(",")))
    jobs = []
    for pid in a.prints:
        if pid not in table:
            sys.exit("unknown print %r; known: %s" % (pid, " ".join(table)))
        e = table[pid]
        pdf = os.path.join(a.pdf, pid + ".pdf")
        if not os.path.exists(pdf):
            sys.exit("%s is missing; see scripts/fetch.py" % pdf)
        os.makedirs(os.path.join(a.pages, pid), exist_ok=True)
        for row in omrdata.pages(pid):
            if only and row["page"] not in only:
                continue
            assert row["page"] == e["render"]["page_id"] % int(row["pdf_page"])
            jobs.append((pdf, e["render"]["dpi"], row, omrdata.page_file(a.pages, pid, row["page"]), verify))
    if not jobs:
        sys.exit("no page to render: --only names no page of geometry/pages.tsv for these prints")
    count = {}
    with concurrent.futures.ThreadPoolExecutor(max(1, a.jobs)) as pool:
        for row, result in pool.map(one, jobs):
            count[result.split(" ")[0]] = count.get(result.split(" ")[0], 0) + 1
            if result not in ("same", "rendered"):
                print("%s %s: %s" % (row["print"], row["page"], result))
    print("pages:", ", ".join("%s %d" % kv for kv in sorted(count.items())) or "none")
    return 1 if set(count) - {"same", "rendered"} else 0


if __name__ == "__main__":
    sys.exit(main())
