#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Which PDF to get for each print, and whether the files you have are the right ones.

    python3 scripts/fetch.py [--pdf DIR] [PRINT ...]

This script does not download anything. IMSLP asks for gentle use: fetch the few files you need by hand from
the work's page (or with a tool that waits between requests; we waited 90 s), and save each as
DIR/<print>.pdf (default DIR = pdf). The script then compares the sha256 with sources/prints.jsonl.
Exit status 0 when every named print's file is present and right.
"""
import argparse
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import omrdata  # noqa: E402


def sha256(name):
    h = hashlib.sha256()
    with open(name, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pdf", default="pdf", help="directory with <print>.pdf (default: pdf)")
    ap.add_argument("prints", nargs="*", help="print ids (default: all)")
    a = ap.parse_args()
    table = omrdata.prints()
    bad = 0
    for pid in a.prints or list(table):
        if pid not in table:
            sys.exit("unknown print %r; known: %s" % (pid, " ".join(table)))
        e = table[pid]
        name = os.path.join(a.pdf, pid + ".pdf")
        if not os.path.exists(name):
            bad += 1
            print("%s: MISSING %s" % (pid, name))
            print("    %s, %s" % (e["composer"], e["work"]))
            print("    %s, %s" % (e["edition"], e["year"]))
            where = "IMSLP file %s" % e["imslp_file"]
            if e["imslp_id"]:
                where += " (IMSLP #%d)" % e["imslp_id"]
            print("    " + where)
            if e["imslp_work_page"]:
                print("    work page: https://imslp.org/wiki/" + e["imslp_work_page"])
            elif e["pmlp"]:
                print("    work page: search imslp.org for the work (its file names carry PMLP%05d)" % e["pmlp"])
            print("    %d pages, %d bytes, sha256 %s" % (e["pdf_pages"], e["pdf_bytes"], e["pdf_sha256"]))
            continue
        size = os.path.getsize(name)
        digest = sha256(name)
        if digest == e["pdf_sha256"]:
            print("%s: ok %s" % (pid, name))
        else:
            bad += 1
            print("%s: WRONG FILE %s: %d bytes, sha256 %s; expected %d bytes, %s"
                  % (pid, name, size, digest, e["pdf_bytes"], e["pdf_sha256"]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
