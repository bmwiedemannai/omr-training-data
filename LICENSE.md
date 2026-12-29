# Licences

| what | licence | text |
|---|---|---|
| the data: `labels/`, `unchecked/`, `misprints/`, `bwv248/`, `tools/`, `picked/`, `pairs/`, `geometry/`, `sources/`, and the documentation | Creative Commons Attribution 4.0 International (SPDX `CC-BY-4.0`) | `LICENSES/CC-BY-4.0.txt` |
| the code: `scripts/`, `tests/` | MIT (SPDX `MIT`) | `LICENSES/MIT.txt` |

The music and the prints it was read from are in the public domain; this repository holds no page image and
no part of a scan. The labels are our transcription of those prints (which notes stand in which bar), the
rows of `bwv248/` are our own edition text of the work placed on each print (in the two Bach-Gesellschaft scans also
bars transcribed from the print), the rows of `tools/` and `pairs/` are the
output of our programs, and the geometry is where our tools found the staves and bar lines on our renders of
the scans. Where such tables
are protected at all, the licence above applies; attribute them as "omr-training-data contributors" with a link to
the repository.

The scans themselves come from IMSLP and the libraries that made them. Check a file's status on its IMSLP
page for your own country before you use it: "public domain" was read from IMSLP as noted per print in
`sources/prints.jsonl`, and it is not legal advice. One print is much younger than the others: `bwv-nba`
is a scholarly edition of 1960 (the music is Bach's); read its `copyright` note there.
