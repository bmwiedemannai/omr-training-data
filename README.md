# omr-training-data: bar labels for printed scores

Data for training and testing optical music recognition (OMR) on real prints from 1812 to 1960. Each bar says
which notes stand in it; each staff (and, except in one tier, each bar) has its place on the page. The
page images are not here: you get the PDFs from IMSLP and render them with the recipe below, and the script
tells you whether your pages are pixel-identical to the ones we labelled.

There are five tiers. They differ in how much a row can be trusted, and they are kept apart: own directory,
own file format, own `split` values. A print has one home tier: `checked`, `bwv248`, `tools` or `pairs`. The fifth,
`picked`, holds single bars that were checked one by one on prints whose home is `tools` or `pairs`; where a bar has a row
in `picked/` and one in `tools/`, the `picked/` row counts (same `bar_id`).

| tier | directory | what | rows | trust |
|---|---|---|---|---|
| **checked** | `labels/` | bars checked one by one (tools, blind reader, judge, further stages); 1,434 of them only as a class, by samples (`by` = `sample-checked`) | **80,069 bars**, 15 prints of 8 works (18 print ids) | the tier to score on; measured error rates per class below |
| **bwv248** | `bwv248/` | staves of Bach's Christmas Oratorio labelled from our checked text of the work, which was aligned to each print | **79,805 label bars**, 14 print ids (seven editions) | the text is checked, the single bar on the single print is not: see "BWV 248 from the text" |
| **tools** | `tools/` | what our tools read on 12 more prints, in one tool state | 128,357 accepted bars, 56,280 open | **not labels.** Nobody checked a bar. For pretraining, pseudo-labels, or as the first step of your own checking |
| **picked** | `picked/` | single bars on 7 prints of the tools tier and the 2 Beethoven prints, read blind by an LLM and, where it differed from the tools, decided by a judge | **8,813 bars** (5,451 train, 3,362 held out), 85 open | as `reader` and `reader+judge` in the checked tier, without its further stages. Not a random sample: see its section |
| **pairs** | `pairs/` | Beethoven's Ninth: bars the tools read the same in two editions, bar full | 20,120 bars, and 4,536 in a weaker class | not checked one by one. On checked samples 1 of 296, 1 of 341 and (weak class) 3 of 298 decided bars were wrong |

```
labels/<print>.tsv       checked bars
unchecked/<print>.tsv    bars of the checked prints that did not pass every check, with the reason (some with a word)
misprints/misprints.jsonl  bars where the print itself is wrong: no label, printed and intended reading
bwv248/<print>.tsv       BWV 248: one row per bar of a labelled staff, label or masked, with the printed tokens
tools/<print>.tsv        tool readings: one row per bar space, accepted / open / none
picked/<print>.tsv       single bars checked one by one, on prints of tools/ and pairs/
pairs/<print>.tsv        bars that two editions were read the same
geometry/<print>.staves.tsv, <print>.bars.tsv, pages.tsv   where staves and bar spaces are, per rendered page
sources/prints.jsonl     the prints of all tiers: tier, work, edition, IMSLP file, sha256, render recipe, counts
sources/held-out-passages.tsv  pages of the full scores and other vocal scores that hold the music of a test page
sources/clef-corrections.tsv   staves of the checked tier whose clef column was corrected, with the reason
scripts/                 fetch.py, render.py, cut.py, check.py, omrdata.py (loader)   tests/
```

## Quick start

```
python3 scripts/omrdata.py                      # the prints of all tiers and their counts
python3 scripts/fetch.py fau-vs                 # which file to get from IMSLP; then save it as pdf/fau-vs.pdf
python3 scripts/fetch.py fau-vs                 # now: compares the sha256
python3 scripts/render.py fau-vs                # pages/fau-vs/p-NNN.png, each compared with geometry/pages.tsv
python3 scripts/cut.py fau-vs                   # cut/fau-vs/<page>/<staff>.png + cut/fau-vs.staves.jsonl
python3 scripts/cut.py --unit bar --split train --out cut-train-bars fau-vs
python3 scripts/cut.py --out cut-bwv bwv-sib    # a bwv248 print: staff strips only, masked bars marked
python3 scripts/cut.py --out cut-tools req-nov  # a tools print: every index line says "tier": "tools"
python3 scripts/cut.py --picked --split picked-train --out cut-picked dvo-fs    # the bars of picked/
python3 scripts/check.py                        # the repository's own consistency check
python3 -m unittest discover -s tests
```

Needs Python 3.8+, `pdftoppm` (poppler) for rendering and Pillow for comparing and cutting; the loader and the
check use the standard library only. `cut.py` without `--split` cuts test rows too: read its index file (each
row has its `split`) instead of globbing the PNGs, and give each selection its own `--out`. `fetch.py`
downloads nothing. IMSLP asks for gentle use: take the few
files by hand, or wait between requests (we waited 90 s).

## The prints

### Checked tier (`labels/`, `unchecked/`)

| print | work | edition | pages read | checked bars | train | test | unchecked |
|---|---|---|---|---|---|---|---|
| `hay-pfs` | Haydn, Die Schöpfung | full score, Peters, ca. 1882 | 245 | 28,944 | 26,706 | 2,238 | 521 |
| `hay-bkch-S` `-A` `-T` `-B` | Haydn, Die Schöpfung | choir parts, Breitkopf & Härtel, ca. 1895 | 4 x 11 | 2,597 | 2,597 | 0 | 365 |
| `req-ama` | Mozart, Requiem K. 626 | full score, Alte Mozart-Ausgabe, Breitkopf & Härtel 1877 | 103 | 7,424 | 7,424 | 0 | 1,261 |
| `req-bh` | Mozart, Requiem K. 626 | full score, Breitkopf & Härtel [1812] | 118 | 5,194 | 5,194 | 0 | 985 |
| `br-bw17` | Brahms, Ein deutsches Requiem op. 45 | full score, Sämtliche Werke Bd. 17, Breitkopf & Härtel 1926-27 | 176 | 2,854 | 0 | 2,854 | 165 |
| `br-rb` | Brahms, op. 45 | vocal score, Rieter-Biedermann | 86 | 4,732 | 0 | 4,732 | 546 |
| `br-pvs` | Brahms, op. 45 | vocal score, Peters | 93 | 4,623 | 0 | 4,623 | 447 |
| `mes-pet` | Handel, Messiah | vocal score, Peters ca. 1877 | 166 | 2,895 | 2,679 | 216 | 203 |
| `mes-lit` | Handel, Messiah | vocal score, Litolff | 210 | 3,841 | 3,652 | 189 | 263 |
| `eli-pvs` | Mendelssohn, Elias | vocal score, Peters ca. 1890 | 186 | 2,798 | 2,611 | 187 | 257 |
| `eli-nov` | Mendelssohn, Elijah | vocal score, Novello [1869] | 197 | 5,691 | 5,375 | 316 | 1,667 |
| `fau-vs` | Fauré, Requiem | vocal score, Hamelle [1900] | 77 | 563 | 429 | 134 | 37 |
| `ver-esc` | Verdi, Requiem (1874 version) | vocal score, Escudier [1874] | 227 | 3,503 | 3,306 | 197 | 1,014 |
| `dvo-sim` | Dvořák, Stabat Mater | vocal score, Simrock 1881 | 89 | 1,760 | 1,557 | 203 | 246 |
| `dvo-nov` | Dvořák, Stabat Mater | vocal score, Novello [1883] | 101 | 2,651 | 2,378 | 273 | 347 |
| all | | | 2,118 | 80,069 | 63,907 | 16,162 | 8,325 |

"Pages read" are pages with at least one bar in `labels/` or `unchecked/` (2,118, on 19,560 staves); checked
bars are on 2,061 of them (18,235 staves).

### BWV 248 tier (`bwv248/`)

Johann Sebastian Bach, Weihnachts-Oratorium BWV 248, in seven editions (14 print ids: the
orchestral parts are one PDF each, and the Bach-Gesellschaft score is here in two scans, which are one
edition and not two witnesses).

| print | edition | pages | staves | bars | label | train | bench | recur | masked |
|---|---|---|---|---|---|---|---|---|---|
| `bwv-bga` | full score, Bach-Gesellschaft vol. 5.2, 1856 | 225 | 3,384 | 21,733 | 21,653 | 20,206 | 1,077 | 370 | 80 |
| `bwv-bga2` | the same edition and staves, scan of a reprint from the same plates | 225 | 3,389 | 21,747 | 21,664 | 20,214 | 1,080 | 370 | 83 |
| `bwv-bhp-fag` | bassoon part, Breitkopf & Härtel | 24 | 233 | 1,867 | 1,779 | 1,737 | 0 | 42 | 88 |
| `bwv-bhp-fl` | flute part, Breitkopf & Härtel | 13 | 64 | 405 | 351 | 348 | 0 | 3 | 54 |
| `bwv-bhp-timp` | timpani part, Breitkopf & Härtel | 3 | 11 | 82 | 56 | 55 | 0 | 1 | 26 |
| `bwv-bhp-vc` | cello part, Breitkopf & Härtel | 38 | 343 | 2,704 | 2,501 | 2,457 | 0 | 44 | 203 |
| `bwv-bhp-vl1` | violin I part, Breitkopf & Härtel | 27 | 219 | 1,537 | 1,341 | 1,317 | 0 | 24 | 196 |
| `bwv-bhp-vl2` | violin II part, Breitkopf & Härtel | 21 | 159 | 1,148 | 984 | 962 | 0 | 22 | 164 |
| `bwv-bhp-vla` | viola part, Breitkopf & Härtel | 18 | 140 | 1,086 | 918 | 908 | 0 | 10 | 168 |
| `bwv-bhvs` | vocal score, Breitkopf & Härtel (1876) | 134 | 718 | 3,607 | 3,173 | 3,071 | 0 | 102 | 434 |
| `bwv-chvs` | vocal score with French text, Choudens | 124 | 630 | 3,283 | 2,909 | 2,812 | 0 | 97 | 374 |
| `bwv-franz` | Sinfonia of Part II arranged by R. Franz, full score, Leuckart ca. 1882 | 16 | 93 | 365 | 268 | 262 | 0 | 6 | 97 |
| `bwv-nba` | full score, Neue Bach-Ausgabe II/6, Bärenreiter 1960 | 260 | 3,585 | 19,851 | 19,707 | 18,899 | 466 | 342 | 144 |
| `bwv-sib` | vocal score, Bote & Bock [1857] | 121 | 565 | 3,166 | 2,501 | 2,416 | 0 | 85 | 665 |
| all | | 1,249 | 13,533 | 82,581 | 79,805 | 75,664 | 2,623 | 1,518 | 2,776 |

### Tools tier (`tools/`)

| print | work | edition | pages | staves | bar spaces | accepted | open | none | split |
|---|---|---|---|---|---|---|---|---|---|
| `br-eul` | Brahms, Ein deutsches Requiem op. 45 | full score, Eulenburg ca. 1927 | 263 | 4,341 | 22,029 | 13,834 | 7,478 | 717 | `tools-held-out` |
| `dvo-fs` | Dvořák, Stabat Mater | full score, Simrock [1881] | 197 | 3,916 | 33,439 | 23,095 | 9,197 | 1,147 | `tools` |
| `eli-pfs` | Mendelssohn, Elias | full score, Peters ca. 1880 | 283 | 5,653 | 38,179 | 28,376 | 8,636 | 1,167 | `tools` |
| `fau-fs` | Fauré, Requiem | full score, Hamelle [1901] | 128 | 2,952 | 13,319 | 10,599 | 2,332 | 388 | `tools` |
| `hay-bk` | Haydn, Die Schöpfung | full score, Breitkopf & Härtel ca. 1895 | 229 | 4,383 | 31,103 | 25,767 | 4,707 | 629 | `tools-held-out` |
| `mes-nov` | Handel, Messiah | vocal score, Novello 1902 | 212 | 3,291 | 13,812 | 4,051 | 8,484 | 1,277 | `tools` |
| `req-nov` | Mozart, Requiem K. 626 | vocal score with organ, Novello ca. 1860 | 80 | 875 | 5,846 | 1,042 | 3,240 | 1,564 | `tools` |
| `req-pvs` | Mozart, Requiem K. 626 | vocal score, Peters [1870] | 75 | 1,305 | 4,932 | 2,971 | 1,871 | 90 | `tools` |
| `ver-ric` | Verdi, Requiem | vocal score, Ricordi [1875] | 230 | 2,586 | 10,468 | 6,148 | 4,018 | 302 | `tools` |
| `ver-sch` | Verdi, Requiem | vocal score, Schirmer 1895 | 210 | 2,491 | 10,450 | 6,637 | 3,531 | 282 | `tools` |
| `win-bh` | Schubert, Winterreise | voice and piano, Schubert's Werke XX/9, Breitkopf & Härtel 1895 | 76 | 1,032 | 4,651 | 3,040 | 1,451 | 160 | `tools` |
| `win-pet` | Schubert, Winterreise | voice and piano, Peters [1890] | 69 | 1,019 | 4,312 | 2,797 | 1,335 | 180 | `tools` |
| all | | | 2,052 | 33,844 | 192,540 | 128,357 | 56,280 | 7,903 | |

### Pairs tier (`pairs/`)

| print | work | edition | pages | staves | both accepted | one accepted | both open (weak) |
|---|---|---|---|---|---|---|---|
| `b9-bh` | Beethoven, Symphony No. 9, Op. 125 | full score, Beethovens Werke Serie 1 No. 9, Breitkopf & Härtel 1864 | 245 | 2,831 | 7,757 | 4,923 | 2,785 |
| `b9-lit` | Beethoven, Symphony No. 9, Op. 125 | full score, Litolff 1870 | 166 | 1,814 | 4,870 | 2,570 | 1,751 |
| all | | | 411 | 4,645 | 12,627 | 7,493 | 4,536 |

### Single checked bars (`picked/`)

| print | home tier | train | held out | open |
|---|---|---|---|---|
| `b9-bh` | pairs | 708 | 0 | 3 |
| `b9-lit` | pairs | 825 | 0 | 4 |
| `br-eul` | tools | 0 | 728 | 16 |
| `dvo-fs` | tools | 875 | 1,130 | 10 |
| `eli-pfs` | tools | 1,031 | 659 | 5 |
| `fau-fs` | tools | 535 | 298 | 10 |
| `mes-nov` | tools | 431 | 333 | 8 |
| `ver-ric` | tools | 544 | 100 | 12 |
| `ver-sch` | tools | 502 | 114 | 17 |
| all | | 5,451 | 3,362 | 85 |

`sources/prints.jsonl` has for each print of any tier: `tier`, composer, work, edition, year, kind, the IMSLP
file name (`imslp_file`, as on the work's IMSLP page), `imslp_id` (the IMSLP number where we have it),
`imslp_work_page` or the work's `pmlp` number, `pdf_sha256`, `pdf_bytes`, `pdf_pages`, the render recipe, what
the scan is like, where its public-domain status was read, what is held out, and its counts. Several works are
here in two or more prints: the same music in another engraving (useful against memorising the notes of one
layout, and a reason to split by work, see below), also across tiers: see Splits. `imslp_id_how` says where
an IMSLP number comes from when it is not part of the file name.

## The label (checked tier)

This section and the next two describe `labels/` and `unchecked/`. The other tiers use the same `word` and have
their own sections.

One row per bar in `labels/<print>.tsv` (tab-separated, header line, UTF-8, sorted by `bar_id`):

```
bar_id                      print    page   system staff bar number part transp clef key time len change split state        by            word
eli-nov/p-009/s00/t00/b02   eli-nov  p-009  0      0     2                      F4   -1       4   0      train corrected    reader+judge  1:50/1 2:53/1 3:57/1
hay-pfs/p-001/y1/t01/b01    hay-pfs  p-001  1      1     1   1      fl          G2   -3  2/2  4   0      train agree                      0:72/4 0:84/4
hay-pfs/p-001/y1/t01/b02    hay-pfs  p-001  1      1     2   1      fl          G2   -3  2/2  4   0      train agree                      R
```

- `bar_id` = print / page / system / staff / bar space. `bar` counts the spaces between the system's bar lines
  from 1, so a bar missing from `labels/` is a gap you can see. System and staff numbers are ordinal names:
  from 0 in the order our layout tool found them (`sNN/tNN`), for `hay-pfs` from 1 in the printed order
  (`yN/tNN`, from a checked skeleton of the score; two staves there are `t09a` / `t06a` and share the `staff`
  number of their neighbour). Use them as ids, not as arithmetic: only `bar_id` is unique.
- `word`: the notes of the bar as `onset:pitch/duration`, separated by spaces, sorted by onset.
  Onset and duration are in quarter notes from the start of the bar (decimal, 6 significant digits: a triplet
  eighth is `0.333333`, its second onset `2.33333`; read them as fractions with denominators up to 96, as
  `omrdata.parse_word` does). Pitch is the MIDI
  number (60 = middle C) of the note as notated: clef, key signature and the accidentals in force applied; no
  transposition for transposing instruments (`transp` names the crook in `hay-pfs`). `~` after a note: tied to
  the next note of that pitch. Several notes at one onset: a chord or two voices on the staff. One head with two
  stems of different lengths (two parts, or two texts that need different rhythms) is two notes: the pitch
  stands twice at that onset, once per duration (`1.5:72/0.5 1.5:72/1`). With equal lengths it should stand
  once, but some readers wrote it twice. 633 bars carry one pitch twice at one onset, 102 of them with the same
  duration. Either way it is one head on the page. See "Known limits" for bars where the second note may be missing.
  `R`: no note in the bar.
- **Not in the word:** rests (a gap is a rest; that is why `len` is there), enharmonic spelling, voices, stems,
  beams, slurs, articulation, dynamics, text, grace notes, trills and tremolo strokes (a note has the value of
  its printed head, stem and flags).
- `len`: the bar's length in quarter notes (`3`, `7/2`). In `hay-pfs` from the skeleton's metre; elsewhere the
  commonest fill of the bar across the system's staves, so a pickup or a bar at a metre change has its own
  value. `time` (`2/2`) is known for `hay-pfs` only.
- `clef` (`G2`, `F4`, `C1`, `C3`, `C4`, …) and `key` (fifths: sharps +, flats −) are those **at the start of
  the staff**. `change` = 1: a clef or key change inside the staff was seen, so they may not hold for later
  bars (our own training left such staves out). Outside `hay-pfs` the clef is the layout tool's and the key is
  the blind reader's where the tool agrees; in `hay-pfs` both come from the checked skeleton. `G2-8` / `F4-8`
  (165 bars) is the tool's claim of an octave clef and is not checked: the pitches in those words are
  those of the plain clef.
  **The clef column is our tools' reading, except where a correction layer applies.** There is one so far,
  `sources/clef-corrections.tsv`: on 143 staves of the two Novello vocal scores (`dvo-nov` 126, `eli-nov` 17;
  509 checked and 82 unchecked bars) the tools read the old English F clef as an alto clef (`C3`). Two
  separate readers looked at the print (one at 67 of the staff starts, one blind at all 143, with controls)
  and both saw an F clef on the fourth line, so the column says `F4` there. The words were right as they
  stood, since they are the readers'; only the column changed.
- `number` (movement) and `part` (`fl ob cl fag cfag cor clno timp trb trb3 vl1 vl2 vla vc cb vc+cb cemb
  S A T B solo-S …`, soloists by name) are known for `hay-pfs` only; `transp` is in German usage (`in b` =
  in B flat, `in c g` = timpani in C and G, `as printed`).
- `split`: see below. `state`, `by`: how the bar was checked, next section.

`python3 scripts/cut.py` writes the staff strips with their bars as JSON lines, with `"word": null` for a bar
space that has no checked label. Mask those bars; do not read them as rests.

## How the labels were made, and what the checks are worth

The readings come from tools, were compared with a blind reading by an LLM (Claude Opus), and disagreements went
up a ladder. Unmarked control staves with an independent truth (from three other sets that are not in this
repository) ran through the same queues; their numbers are the error rates below.

1. **Tools.** Our [homr fork](https://github.com/bmwiedemannai/homr) and four readers of
   [inkmap-omr](https://github.com/bmwiedemannai/inkmap-omr) read every staff; a vote accepts a bar or leaves it open.
   The vote alone was wrong on 424 of 50,481 accepted bars that were later settled (0.84 %); without `req-bh`
   231 of 48,958 (0.47 %). Per print between 0.08 % (`dvo-sim`) and 2.5 % (`dvo-nov`), `req-bh` 12.7 % (the
   print does not repeat clef and key on every system).
2. **Blind reader.** One agent transcribes each numbered bar of a staff from the image (the staff with 4.5
   staff spaces above and below, and the start of its system for clef and key) without seeing any tool
   reading. Equal to the tools' word: state `tools_right`, by `reader` (43,249 bars) — in `hay-pfs` `agree`
   (23,822) and `agree_regrouped` (1,121: the tool's notes regrouped by position equal the reader's word).
   Whole octaves apart counts as equal; the label is the reader's word, so its octave is the reader's alone.
   Controls: 4,816 such bars, 4,548 equal the truth, 258 equal it up to whole octaves, 10 differ (0.2 %).
3. **Judge.** Where the reader differs from the tools, a second agent (not blind) sees the candidate words
   under letters, without knowing whose they are, and decides from the image. The reader's word is a label
   only if the judge picks it with confidence ≥ 0.7: state `corrected`, by `reader+judge` (5,509;
   `judged:corrected` 1,026 in `hay-pfs`). Controls: 167 such bars, 158 equal the truth, 5 up to octaves, 4
   differ (2.4 %). Three kinds of error were shared by reader and judge: a key sign taken from an accidental
   on the first note, a breve rest read as a breve note, a damaged natural read as a sharp.
4. **Stage 3**, for bars still disputed or open, bars with a key question, and every correction of a bar the
   vote had accepted: a common-error check, three blind readers with zoom, the system starts and the same bar
   in other prints, then a jury (`by` = `stage3 high` / `medium` / `jury`; `judged:third`, `fix:third`,
   `judged:second` in `hay-pfs`). On controls 95 of 96 and 24 of 25 decided rows equal the truth. The three
   blind readers wrote identical notes on 85 % of the rows: they are one witness, not three. Stage 3 withdrew
   13 of 89 corrections of accepted bars and decided 139 of 189 reader-against-judge disputes for the tools.
5. **Another print by code.** The same bar in another edition, aligned by code (coverage 31 %): it supports
   1,292 of 1,428 corrections that have a witness and stands against 27; it found five wrong corrections that
   reader, judge and stage 3 shared. Bars it contradicts are `contradicted` in `unchecked/`.
6. **Edition check.** Another 89 corrections, those that one jury agent had decided on a split of the three
   readers, were read against other editions, with a third edition where two differ: 64 confirmed, 16 the
   tools were right, 5 misprints, 4 unsettled (outside `hay-pfs` these carry `by` = `stage3 jury +edition`
   and `edition check`).
7. **`hay-pfs` only:** the readings were mapped onto a checked skeleton of the score (441 systems, parts, clef,
   key, metre), every bar without a tools' word was read a second time (`agree_readers`: two blind readings
   agree, 2,236), and the engraving made from the labels was proofread against the print twice; 786 bars a
   proofreader flagged were put in `unchecked/` (421 are there now), as were 80 fixes (58 are) that no independent reader confirmed. The score was then
   compared with the Breitkopf full score: what two readers of the print confirmed is corrected (`confirmed:edition`, 5) or
   listed as a misprint.

What this means for a user: most labels (`tools_right`, `agree`: 87 %) rest on the tools and one blind reading
agreeing; that pair was wrong on 0.2 % of control bars. `corrected` labels (9 %) are where the tools were wrong
and are the valuable ones for training, with a higher error rate (2.4 % on controls for corrections that only
reader and judge saw). `agree_readers` (3 %) rests on two readers of the same model and no tool. An error that tools and reader share, or that all agents share, is not caught except where
another print was compared. Nobody proofread every label by eye.

The octave is the weakest part of a label: comparisons count readings that are whole octaves apart as
equal, and 258 of the 4,816 agreeing control bars (5.4 %) equal their truth only after such a shift. We have
not established how much of that is the readers and how much the control truth's octave convention; if the
octave matters to you, check it against the clef.

All values of `state` / `by` in `labels/`:

| state | by | bars | meaning |
|---|---|---|---|
| `tools_right` | `reader` | 43,249 | blind reader = tools |
| `tools_right` | `reader+judge`, `stage3 high` / `medium` / `jury`, `edition check` | 319 | reader and tools differed; judge, stage 3 or the edition check decided for the tools' word |
| `corrected` | `reader+judge` | 5,492 | the judge confirmed the reader's word against the tools |
| `corrected` | `stage3 high` / `medium`, `stage3 jury +edition` | 127 | stage 3 (and the edition check) settled a word that differs from the tools |
| `agree`, `agree_regrouped` | | 24,939 | `hay-pfs`: blind reader = tools (or = the tools' notes regrouped by position) |
| `agree_readers` | | 2,236 | `hay-pfs`: two blind readers agree, no tool word |
| `judged:corrected`, `judged:tools_right` | | 1,077 | `hay-pfs`: judge or stage 3 decided for the reader's / the tools' word |
| `judged:second`, `judged:third`, `fix:third` | | 282 | `hay-pfs`: settled by the second or third blind reading |
| `corrected`, `tools_right` | `tie check` | 340 | a tie over the bar line read again on the print: the tie was missing (most of them, 2 Jan 2027), or the tied note did not fit its continuation (see "Known limits"); 36 of them `corrected` |
| `agree` and others | `blind check` | 382 | `hay-pfs`: read again bar by bar on the print by a reader who did not see the label; every difference looked at twice, see "Known limits" |
| several | `sample-checked` | 1,434 | not each read by a second person: a class of bars that samples of it let into this tier, see below |
| `corrected`, `tools_right` | `triplet check` | 40 | groups of three or six printed without a figure had been written at full value, so the bar was 1.5 times too long; the lines looked at twice, mostly not blind, two bars only once (`br-bw17` `p-182/s00/t16/b02`, `p-052/s00/t16/b02`); 37 of them `corrected` |
| `corrected`, `tools_right` | `print check` | 7 | another single error (a pitch, a dotted rhythm, the lower voice of a resting bar), read on the print by two readers, the second blind; 4 of them `corrected` |
| `corrected`, `tools_right` | `clef check` | 36 | a clef change inside the line before the bar had been missed and the notes were read in the clef of the line start (or the other way round); read again on the print by two readers, the second blind (see "Known limits"); 18 of them `corrected` |
| `corrected` | `key check` | 6 | the same for the key signature: the notes had been read with a key that does not hold at the bar; read again on the print by two readers, the second blind. 20 more in `unchecked/`. Not the same as `reader+judge+keycheck`, see below |
| `corrected`, `tools_right` | `stem jury` | 75 | a note on a head with two stems, or another reading, settled by two blind readings and a jury (two bars: by two checks with another edition); 3 of them are the tools' word |
| `confirmed:jury` | | 19 | `hay-pfs`: a missing note of a head with two stems added; two or three blind readings and a jury |
| `confirmed:edition` | | 5 | `hay-pfs`: a tie that had been read as a slur (one bar in `unchecked/`: a slur that had been read as a tie); found by comparison with another edition, confirmed by two readers of the print |

In `unchecked/` the same values occur, and also `none`, `open`, `open:third`, `key_open` (reader and tools
differ on the key and the key check did not settle it), `contradicted`, `bar_mark`, `misprint`,
`judged:misprint`, `unread`, `confirmed:clef` (`hay-pfs`: the same as `clef check`, 16 bars, each also flagged by a proofreader), `confirmed:tie` and `confirmed:print` (`hay-pfs`: the same as `tie check` and `print check`, 16 and 3 bars, 11 of them in `labels/`), and `by` = `reader+judge+keycheck` (a correction for which the key of the whole
staff was read once more in December 2026, from the start of the line only). That check is the weaker one: where the print leaves out clef and key it took them from the start of the
line on the page before, also if the key changes later in that line. 19 words of `req-bh` `p-087` were wrong for this reason; they now carry `by` = `key check`
(1 Jan 2027: the bar itself read again by two readers, with the last key printed for the part).

### What is not in the checked tier

`unchecked/<print>.tsv` has the same columns plus `why`; `word` is filled where a reading exists, and `clef`,
`key` or `len` is `?` where it is not known. `why` can hold a staff reason and a bar reason joined by `; `
(991 rows), so the counts below add up to more than the 8,325 rows.

| why contains | bars | with a word |
|---|---|---|
| `staff: key not settled` (reader and tool differ on the key, or the reader's key varies on the staff) | 2,239 | 1,481 |
| `odd neighbour: next to a bar space with no or two readings` (such corrections matched the truth 7 of 13 times) | 3,505 | 1,801 |
| `state none` (the bar does not map one to one onto a tool bar, or has no clef: no comparison) | 2,327 | 0 |
| `flagged by a proofreader` (`hay-pfs`) | 421 | 421 |
| `state key_open` | 265 | 0 |
| `under review: may lack a note of a head with two stems` (see "Known limits") | 11 | 0 |
| `state open`, `state open:third` (checks did not settle it) | 172 | 1 |
| `staff: system without a bar length` | 164 | 0 |
| `fix not independently confirmed` (`hay-pfs`) | 58 | 58 |
| `state contradicted` (another print reads otherwise) | 44 | 0 |
| `state bar_mark` (the bar mark does not sit on a printed bar) | 16 | 0 |
| `misprint: no label, see misprints/misprints.jsonl` | 93 | 0 |
| `not a bar: a strip of the facing page` | 1 | 0 |
| `under review: a dot at the start of the bar prolongs the last note of the bar before, the label lacked that note` | 1 | 0 |

A bar space with no row in either file was not read: outside `hay-pfs` a staff was cut into pieces of at
most six bars, and in the first pass only pieces with an open or disputed bar went to the readers (most of
`br-bw17`, and the piano staves of the vocal scores, were never read). A staff with no read bar at all is not
in `geometry/`. 105,420 bar spaces are in `geometry/`, 88,394 have a row.

**Misprints.** Where the print itself is wrong (a missing dot, a wrong rest, filled heads for half notes), a
reader should output what is printed and an edition what is meant; one label cannot be both. These 106 bars
(93 of the checked tier, three of `picked/`, two of `bwv-nba`, four of the Bach-Gesellschaft score in both of its scans) have no label, and `misprints/misprints.jsonl` gives the printed and the intended reading with the witnesses.
Its notes name other prints by our short ids: `hay-bk` = Schöpfung, Breitkopf & Härtel full score ca. 1895;
`hay-pvs` = Peters vocal score; `fe1800` = first edition, Vienna 1800; `bkp-fl` = Breitkopf flute part;
`br-eul` = Brahms op. 45, Eulenburg score. "homr's word" is the tools' reading, "jury's word" the stage 3 reading. `printed` and `intended` are words as
above; `intended_notes` is used where the intended bar cannot be written as such a word and is in the
readers' own notation (`onset:pitch name/duration` with fractions, `0:E4/1/2` = E4 eighth at the start),
with a remark. The entries of the checked tier are the checkers' notes, unedited.

## Splits: what not to train on

Column `split` of every row of the checked tier. The other tiers have their own values, so that a filter on
`split` cannot mix tiers: `bwv248/` has `bwv-train` / `bwv-bench` / `bwv-recur` (explained in its section),
`tools/` has `tools` / `tools-held-out` (below).

| split | bars | rule |
|---|---|---|
| `train` | 63,907 | everything else |
| `test-op45` | 12,209 | **Brahms op. 45 is held out as a whole work**: all three prints (`br-bw17`, `br-rb`, `br-pvs`). A sequence model that saw another edition of the same music would have seen the notes. |
| `test-ho` | 2,118 | numbers 8, 11, 22 and 29 of Die Schöpfung in `hay-pfs` (solo numbers: the choir parts `hay-bkch-*` do not contain them). 18 pages of them are the pages we score a reader change on, set "ho" (`gate` = `ho` in `geometry/pages.tsv`); 4 of those pages also carry staves of a neighbouring number, which are `train`. |
| `test-np` | 1,715 | 10 pages of each of the eight later prints (`mes-*`, `eli-*`, `fau-vs`, `ver-esc`, `dvo-*`): our second scoring set "np" (`gate` = `np`; it also has 10 pages of each Brahms print, which are `test-op45`). |

We score on everything that is not `train`. If you publish numbers against these labels, do not train on any
`test-*` row, and say so. Note that `test-np` pages are held out by page, not by work: the rest of the same
print and the other print of the same work are in `train`, so `test-np` measures a known print, `test-op45` a new
work. The Mozart Requiem and the choir parts have no test rows.
`unchecked/` rows carry the split of their staff.

Tiers `picked` and `pairs`: `picked-train` / `picked-held-out`, `pairs` / `pairs-weak`. **Other editions of a test page.** The
six prints of `picked/` that share a work with a `test-np` print (`dvo-fs`, `eli-pfs`, `fau-fs`, `mes-nov`, `ver-ric`,
`ver-sch`) were lined up with it page by page, by the rhythm and the intervals of their bars (octave, clef and transposition do not
matter). `picked-held-out` is every bar on a page that the line-up gives to a test page or on the page before or after it;
where the line-up is weak, on all pages between the nearest sure ones; and, wherever it stands in the print, on a
page that shares much with the test page or has a bar of eight or more notes in common with it (repeats, numbers
printed in another place). `sources/held-out-passages.tsv` lists these pages with their test pages: 98 of `dvo-fs`, 99 of `eli-pfs`, 42 of `fau-fs`, 72 of `mes-nov`, 43 of `ver-ric`, 45 of `ver-sch`. A rhythm of a few notes can
still occur on both sides. All of `br-eul` is `picked-held-out` (Brahms op. 45). The `tools/` rows of the listed
pages keep the split `tools`: leave these pages out there too if you test on `test-np`. The checked tier itself is less strict: there the other
print of the same work is in `train` (above). Beethoven's Ninth has no test part.

Across tiers: a print of the tools tier has the split `tools-held-out` where it holds music of a checked-tier
test split, and `tools` otherwise. Brahms op. 45 is also in the tools tier (`br-eul`): do not train on it if you test on `test-op45`. A second full score of Die Schöpfung is in the tools tier (`hay-bk`), and it contains the numbers of `test-ho`: do not train on it if you test on `test-ho`. Both have the split `tools-held-out`. Four movements of BWV 248 (1, 5, 12, 23) are our
held-out movements and are in no file here; treat any staff of them that you label yourself as test.

## BWV 248 from the text

`bwv248/<print>.tsv` holds staves of seven editions of the Christmas Oratorio. Their labels were not read
from the page bar by bar, except the bars described under "Bars read on the page" below. They are
**our checked text of the work, placed on each print**:

1. **The text.** We made an edition of BWV 248 from the Neue Bach-Ausgabe print (`bwv-nba`), with the
   Bach-Gesellschaft score as the cross-check: every part of all 64 movements, checked against the prints and
   engraved. It is the reading of the NBA.
2. **Registration.** Every staff of a print was read by the tools and aligned to the text: which movement,
   which part, which transposition (whole octaves only), and for each bar which bar of the text. Per bar the
   registration says whether the tools' reading matches the text bar, differs the way a reading error does,
   or differs otherwise; the last kind gets no label (`why` = `registration: differ` / `unmapped`).
3. **The label.** A reader model decodes the staff strip while the notes of every placed bar are forced to the
   text's. What a text cannot tell (how rests are split, which accidentals are printed, how a note is split
   into printed heads) comes from that decoding. Bars the decoder cannot write (chords, two voices on a
   staff) get no label from it; in the parts and vocal scores the same holds for pickups and other bars that do not
   fill the metre (the three full scores `bwv-nba`, `bwv-bga`, `bwv-bga2` have labels for them).
4. **Print rules.** A text is not a print: other editions tie, spell rests, place fermatas and split note values
   differently, and the decoding of step 3 got exactly these things wrong. Rules correct the label with
   evidence the decoder did not use, the text's ties and a symbol detector: a tie of the text stands in the
   NBA as it is and in another edition only where an arc is detected; signs on tied-over notes and courtesy
   signs only where a sign is detected; rests as the rest glyphs show them; fermatas of other editions only
   where one is detected; tied heads split where an arc is detected. Where a rule cannot decide, the bar is
   masked.
   `by` names the rules that changed a label (`text+tie_text`, `text+rest_form`, …); `text` alone: the text's
   bar as it is; `text+checked`: one of 99 bars where a reading that was checked on its own (a blind reader and two
   judges) replaced the label.
5. **Reader screen.** Every label bar was read by four of our readers. Where two readers of different kinds
   agreed with each other and not with the label, the bar was masked, except where the difference was only a
   tie the readers did not read (the label's ties are the text's).

### Bars read on the page: the Bach-Gesellschaft score

The orchestral, continuo and solo staves of `bwv-bga` and `bwv-bga2` (staff ids `vNN`), and some bars of their vocal
staves that were masked before, are labels of another kind: 31,160 bars, 25,981 of them with notes. Here the
**page** was read and the text was only the comparison, so the word is what this edition prints, also where it differs from the NBA.
These rows have a `word` and **no `tokens`**, because nobody recorded signs, beams, rests or fermatas: train them by the word, or
leave them out where you need tokens. The class is in `by`:

| by | how the bar was decided | measured error | bars, `bwv-bga` | bars, `bwv-bga2` |
|---|---|---|---|---|
| `tools` | the vote of our readers accepted the bar, and it equals the checked text | 0 of 645 random bars wrong (95 % upper limit 0.6 %) | 13,770 | 13,607 |
| `open-equal` | the vote left the bar open; the word of homr alone equals the text | 0 of 133 random bars wrong (upper limit 2.7 %) | 916 | 994 |
| `opus` | read blind by an LLM and confirmed by a tool, the text or a judge; two judges where it differs from the text | none of its own; the readers had 344 of 344 control bars right | 726 | 759 |
| `twin-tools` | the same bar is `tools` in the other scan of the same plate | not measured | 163 | 175 |
| `twin-open-equal` | the same bar is `open-equal` in the other scan of the same plate | not measured | 28 | 22 |

- **Both scans are one edition from the same plates.** A bar in both is one print seen twice, not two witnesses and not two
  independent samples: do not put one scan into training and the other into a test, and do not count their agreement.
- The random samples were drawn as whole staves, so the limits, which count single bars, are a little too tight. A label class can still hide errors that all
  tools make alike: one such bar was found (No. 62 continuo, bar 146, small organ notes) and corrected, and every bar of the staves
  with such small notes was then read. `tools` and `open-equal` labels equal our text, so an error that text and tools share stays unseen.
- `clef` and `key` of a `vNN` staff are the tools' reading, set to the majority of the part's staves in the movement; `start` is made from
  them. A clef change inside a staff is not marked: the word has the right pitches, the positions after the change are not those of `clef`.
- Masked bars of these staves: `why` = `not read: …`.

### What we measured for the labels from the text

(The numbers are over all our label sets of this kind, 69,594 bars, of which the label bars from the text here are a part.)

- Before the print rules, 3 of 50 random label bars were wrong (6 %; 95 % interval 2.1-16.2 %), and a reading
  of all bars by five readers put the share at about 5 %: mostly ties over the bar line that the label lacked.
  That is the state the rules repaired, not the state published here.
- After the rules, a fresh blind sample: 0 of 48 decided bars wrong (95 % interval 0-7.4 %). All 208 bars of
  these sets that were checked on their own carry the checked reading (in 99 label bars here it
  replaced the label; in the others the label already had it). On the 22,050 label bars that can be compared with our
  engraved score, the label has the score's number of ties in all of them.
- The reader screen found 1,094 of 69,594 bars (1.6 %) with two readers of different kinds against the label:
  594 tie cases stayed, 441 were masked (281 of them are in the files here, `why` = `screen: …`), the
  others were checked bars or already masked. How many of the remaining labels are wrong was **not measured** on a large sample: the
  interval above is what we know.
- Text and registration have an independent control: where at least two other editions read a bar as the
  tools read it on the NBA print, that reading equals the text in 29,260 of 29,269 bars (99.97 %).
- An error of the text is in every print's label of that bar. The label says what the NBA reads: where an
  older edition prints another note (an edition variant), the bar is masked if the registration or the reader
  screen saw the difference, and otherwise it carries the NBA's notes: such a label is wrong for that print.

One row per bar of a staff the label builder placed (tab-separated, sorted by `bar_id`; 2
staves have only masked bars left):

```
bar_id                 print    page   staff bar number movement part transp clef key time start              split state  by    word                              tokens                   why
bwv-sib/p-015/t03/b01  bwv-sib  p-015  3     1   3      2        T    -12    G2   2   4/4  clef:treble key:2  bwv-train label  text  0:74/0.5 0.5:74/0.25 0.75:74/0.25 …  p6 d8 p6 d16 p6 d16 p8 …
bwv-sib/p-016/t12/b01  bwv-sib  p-016  12    1   9      3        A    0      G2   2   4/4  clef:treble key:2  bwv-train masked                                                                    registration: differ
```

- `bar_id` = print / page / staff / bar. Staff `tNN` is the NN-th staff strip our strip step found on the page
  (from 0, labelled or not, so the numbers have gaps); `uNN` is a vocal staff that was labelled from a cut-out
  of the page and found again on it (numbered down the page from 1); `vNN` is a staff of the Bach-Gesellschaft score read on
  the page (numbered down the page from 1, the `uNN` staves not counted). `bar` counts the bars of the staff from 1
  in the order of the label; **bars have no x position** (see geometry): the unit of this tier is the staff.
- `movement`, `part` (`S A T B`, `E` Evangelist, `Vl1 Vl2 Va Bc Fl1 Ob1 Oba1 Obc1 Tr1 Cor1 Timp`, `VlS` solo
  violin, …; `Oba1/Vl1`, `Bc/Org`: two parts share the staff with the same notes; `A+T`: a combined name the
  registration gave to some vocal-score staves), `number`: the number of the text bar in the movement, counted
  from 1 with a pickup as bar 1 (not the printed bar number where the movement starts with a pickup); empty on
  the few masked bars that have no text bar.
- `clef`, `key` as in the checked tier, at the start of the staff. `time`: the metre **at the start of the
  movement**, from the text (`3/8`). A change of metre inside a movement is not tracked (movement 7 has
  4/4 bars under `time` = `3/4`), and pickups and short closing bars of the full scores are labelled as they
  are: take a bar's length from its tokens, not from `time`. `start`: what stands at the start of the staff,
  as tokens (`time:3/8` only where a signature is printed). Its time token is the decoder's reading and is
  not checked: on 132 of the 680 staves that have one it is not `time` (often
  `2/2` for a printed C).
- `transp`: semitones from the notated to the sounding pitch as the text has it (`-12`: a tenor in treble
  clef; `12` on a few alto staves that vocal scores print in bass clef). The `word` is the notated pitch, as
  everywhere in this repository.
- `state`: `label` or `masked`. A masked bar has no word and no tokens, and `why` says which step dropped it:
  `no text bar for this bar`, `registration: differ`, `no target (…)`, a rule that could not decide
  (`tie_text: …`, `rest_form: …`, `heads_print: …`, `ferm_print: …`, `reg_rest: …`), `override: checked:
  unclear` (the separate check of the bar ended without a reading) or `screen: <kind>: readers … agree with
  each other, not with the label`. **Mask these bars in training; do not read them as empty.** 2,776 of
  82,581 bars are masked.
- `word`: the notes, in the same form as in `labels/`. Grace notes are not in the word.
- `tokens`: the bar as printed, the label our own readers train on. One note is `[g] [acc:X] pP dD [.] [t3] [~]
  [^] [marks]`: `pP` the staff position (`p0` bottom line, `p1` the space above it, `p-2` the first ledger
  line below), `acc:#` / `acc:b` / `acc:n` an accidental printed before the note, `dD` the value (`d4` quarter,
  `d16` sixteenth, `d1` whole, `d0` breve), `.` / `..` dots, `t3` a triplet member, `~` tied to the next note,
  `^` a fermata, `g` a grace note, `r dD` a rest, `pA + pB dD` a chord, `a:st` / `a:tr` staccato and trill,
  `dyn:p` / `dyn:f` / `dyn:pp` a dynamic. Rests are in the tokens, unlike in the word. Marks (staccato, trill,
  dynamics, graces): on the orchestral staves of `bwv-nba` they are the text's, and a bar whose marks could
  not be placed is masked; elsewhere they are what the decoding read and are not checked. Train notes, rests,
  ties and fermatas from every print, marks only from those staves. The token language is that of [inkmap-omr](https://github.com/bmwiedemannai/inkmap-omr)
  (`reader_tokens.py`). `scripts/check.py` has a second, independent reading of the tokens and tests that
  every label's tokens give its word (4 bars after a masked bar carry a pitch tied in from it that
  the tokens cannot show).
- `split`: `bwv-train`; `bwv-bench` (2,623 label bars): movements 14, 21, 28 and 46, on which we
  compare reader versions, so keep them out of training if you compare with our numbers. They have rows in
  the three full scores only (all staves); the label sets of the parts and vocal scores left these movements out.
  `bwv-recur` (1,518): the notes of this text bar also occur in one of the held-out movements 1, 5, 12
  and 23; keep it out of training if you test on those movements. The flag is set per bar, so a staff can
  hold bars of two splits (`cut.py` gives every bar its split). Our label sets carry the flag for the full
  scores only; we set it here on the same text bar (movement, part, number) of the other prints too
  (284 bars, which our own training used). The bars read on the page were tested more widely (against every part of the
  held-out movements, not only the same kind of part), which set the flag on 308 more bars of other prints that were
  `bwv-train` before 29 Dec 2026.
  **The held-out movements themselves are not here at all**: no staff of them is in any file, and anything you
  take from them is test.

Labels by `by`:

| by | label bars | meaning |
|---|---|---|
| `text` | 46,030 | the text's bar as decoded, no rule changed it |
| `text+tie_text` | 2,237 | a tie set or removed by the text's ties and the detected arcs |
| `text+checked` | 99 | the reading checked by eye replaces the label |
| `text+ferm_print` | 99 | a fermata set or dropped by what is detected |
| `text+tie_acc` | 90 | a sign on a note that continues a tie dropped where none is printed |
| `text+rest_form` | 60 | rests split and ordered as the rest glyphs show them |
| `text+heads_print` | 46 | a note split into the printed tied heads |
| `text+acc_print` | 20 | a courtesy sign the decoding lacked or had too many, by the detected signs |
| `text+pickup_rest` | 4 | rests of a pickup bar |
| the five classes of `bwv-bga` and `bwv-bga2` | 31,160 | read on the page, see above; no tokens |

40 bars carry two rules (as `text+rest_form+tie_text`) and are counted under both.

What a user should take from this: on the NBA print the label is the text of that very print, so we expect
it to be the most reliable part of this tier, but we have no measurement for it alone. On the other editions
the label is a translation, and its weak points are the ones the rules handle: ties, rest forms, fermatas,
signs on tied notes. `masked` is frequent there by design. In the Bach-Gesellschaft score the bars read on the page are the safer part.
Staves were chosen by the registration, so easy staves (one voice, no chords) dominate: the number of label
bars with a chord is one, and the piano staves of the vocal scores are not labelled.

## Tool readings

`tools/<print>.tsv` is what our tools output for 12 prints that nobody has checked: one row per
bar space, with the vote's verdict. **These are not labels**: no row of this tier was checked by a person
or an LLM. It is here because the prints are public domain, the reading is expensive to make, and a
reading with a verdict of measured quality is useful for pretraining, for pseudo-labels with your own filter, and as
the first step of a checking ladder like ours.

Since then 7,280 bars on seven of these prints were checked one by one: their labels are in `picked/`, the rows here are left as the
tools gave them. 43 rows with `status` = `accepted` have other notes than the checked label: use `picked/` where it has the bar.

One tool state, read on 27 Dec 2026, the same for every row:

- layout and first reading: our [homr fork](https://github.com/bmwiedemannai/homr), branch `ours`, commit
  7e185f1, on CPU, with `--write-layout --octave-clefs --repair-tuplets --output-barline-checks --line-starts`,
  and a second pass for pages whose first system needs clef and key from the page before;
- four readers of [inkmap-omr](https://github.com/bmwiedemannai/inkmap-omr) (map readers M13 and v4, head
  reader r3s1, graph reader r4c0; in the reasons below they are `m9`, `v4`, `head`, `graph`) on the same staves;
- the vote `r6c+tie+fill+hrange+lfit+tieg+dots2` with `--checked-clef confirmed`: homr's bar is **accepted**
  where at least two of the four readers read the same notes and no veto fires (ties, bar fill, ledger lines,
  head count, pitch range, dots); otherwise the bar is **open**.

```
bar_id                    print   page   system  staff  bar  clef  key  ctx    ctx_src  len  change  split           status    reason                              conf    word                               homr
br-eul/p-009/s00/t10/b06  br-eul  p-009  0       10     6    C3    -1   C3/-1  homr     4    0       tools-held-out  open      need_2_of:m9_differs,v4_differs,h…                                             0:65/1 1:64/1 2:62/1 3:64/1
br-eul/p-009/s00/t10/b05  br-eul  p-009  0       10     5    C3    -1   C3/-1  homr     4    0       tools-held-out  accepted                                      0.6307  0:65/1.5 1.5:67/0.5 2:69/1 3:67/1
```

- `bar_id`, `system`, `staff`, `bar`, `change`: as in the checked tier (bar spaces between the bar lines the
  layout found). `len`: the bar's length in quarter notes, taken from the accepted bars of the same bar space
  on the system's other staves (the longest fill), else the commonest such length of the system, `?` where
  the system has no accepted bar. There is no metre: `len` is all the time context there is. homr gives a bar of rest the
  length of its own idea of the metre, which differs from staff to staff (4, 3 or 2 quarters), so one resting staff could make
  the `len` of a 3/4 bar 4. On 27 stretches of pages of five prints (`br-eul`, `dvo-fs`, `eli-pfs`, `fau-fs`, `hay-bk`) we read the metre on
  the print and corrected it (16,737 rows on 161 pages); elsewhere up to 272 bar places on 115 pages can still be too long.
- `status`:
  - `accepted`: the vote accepts homr's bar. `word` is that bar; `conf` is the lowest confidence among the
    readers the verdict rests on. It is each reader's own number on its own scale (accepted bars range from
    0.0001 to 0.9999), the vote has its own thresholds per reader, and we have not
    measured how the error rate depends on it: do not read it as a probability.
  - `open`: a bar is there and the vote does not accept it. `reason` says why (below); `homr` is homr's
    unconfirmed reading of the bar. Do not use `homr` as a label. Where two tool bars fell into one bar space
    (`two_bars_in_space`) the row has no reading, clef or key at all.
  - `none`: the layout has this bar space and the tools have no bar in it (homr read nothing there, or the
    staff was not read at all). No word, no reading.
- `clef`, `key`: homr's reading, for this bar (not only the staff start); `word` and `homr` are homr's
  pitches as it gave them. Nobody checked a clef in this tier, and this tool state is known to misread the
  old English F clef of Novello prints as a C clef (corrected on 143 staves of the checked tier, see there):
  staves with a C clef in this tier (two of them looked at): `br-eul` 278 `C3`, 147 `C4`; `dvo-fs` 379 `C3`, 23 `C4`; `eli-pfs` 598 `C3`, 1 `C1`, 1 `C4`; `fau-fs` 255 `C3`, 71 `C4`; `hay-bk` 484 `C3`, 139 `C4`; `mes-nov` 337 `C3`, 5 `C3-8`, 2 `C4`; `req-nov` 13 `C3`, 6 `C4`, 1 `C1`; `ver-ric` 382 `C4`, 2 `C3`, 1 `C1`; `ver-sch` 2 `C4`. Some are real: full scores print violas, trombones and old-style voice parts in C clefs, and the one `C4` staff of `ver-ric` we looked at (`p-065/s01/t02`) has a printed tenor clef. In the Novello vocal scores they are suspect.
  The word is not computed from this column. On the one such staff we looked at (`mes-nov/p-020/s02/t03`: an
  old English F clef in the print, `C3` in the column, `F4` in `ctx`) homr's words have the printed pitches.
  So a wrong clef here need not mean a wrong word, but staff positions computed from pitch and `clef` are
  wrong on such a staff.
  `G2-8` / `F4-8`: homr claims an octave clef, and here its word is an octave below the plain clef's reading
  (unlike in the checked tier); the claim is not checked (63 accepted bars). Rare values such
  as `F3` (an F clef on the third line) are homr's claims too.
- `ctx`: the clef and key the readers read the bar with, and `ctx_src` where they have it from: `homr`
  (homr's clef, which the readers' own look at the clef confirmed), `own` (the readers' own reading of clef
  and key; not confirmed), `carried` (carried on from an earlier system). Where the clef of `ctx` is not
  `clef`, the two tools disagree on the clef (651 accepted bars with notes). In
  286 of them the readers' reading under their own clef has the same pitches as homr's
  word, so `clef` is the odd one out (the Novello case above; 221 of them in `mes-nov`). In the other
  365 the readers agree with homr on the staff positions only and would give other
  pitches: the word then stands or falls with homr's clef (we looked at two such staves of `req-nov`, and
  homr's clef was the printed one). In 168 more bars the key differs. Drop all of these if you
  want to be strict. `ctx` is empty where no reader output exists for the bar.
- `reason` of an open bar, by its first word (a bar can carry several, joined by `;`):

| reason | bars | meaning |
|---|---|---|
| `need_2_of` | 36,304 | fewer than two of the four readers read homr's notes. The rest of the reason gives each reader: `agrees`, `differs`, `open` (below its confidence threshold), `missing` (no reading), `ctx_unconfirmed` (it agrees, but in a clef or key that nothing confirms) |
| `two_bars_in_space` | 6,083 | two tool bars fell into one bar space (a bar line the layout missed); the row carries no reading |
| `tie` | 5,779 | veto: the readers named after the colon have homr's notes but other ties |
| `not_read` | 2,635 | the readers gave no output for the bar |
| `fill_bad` | 2,181 | veto: the bar-fill check fails (the notes do not add up to the bar's length) |
| `ledger` | 1,848 | veto: the ledger-line check on homr's notes fails (ledger lines seen in the image do not fit them) |
| `clef at system start in doubt` | 768 | the reading of the line does not stand on the clef the line prints: no bar of the line is accepted |
| `heads` | 268 | veto: the head check fails (the note heads seen in the image do not fit the reading) |
| `no clef/key at system start` | 200 | the line prints no clef and none could be carried on from the line before: no bar of the line is accepted |
| `dots2` | 130 | veto: an augmentation dot seen in the image is missing in homr's bar, or the other way round |
| `homr_fill` | 84 | veto: homr's bar and the readers named differ in the bar's length |

**What "accepted" is worth.** We measure every change of the tools on seven sets with an independent truth.
With exactly this tool state the vote accepts 6,464 right and 9 wrong bars there: **0.14 % of accepted bars
are wrong**.

| scoring set | accepted right | accepted wrong |
|---|---|---|
| voices of the held-out movements of BWV 248 | 1,114 | 0 |
| a mixed bench of 26 small jobs (songs, exercises, computer-engraved pages, photos, two movements of BWV 248) | 203 | 0 |
| a vocal score under copyright (not published) | 1,104 | 2 |
| photos of a song book (not published), two halves | 351 + 330 | 2 + 2 |
| `ho`: pages of `hay-pfs` (`test-ho`) | 1,359 | 0 |
| `np`: the three Brahms prints (`test-op45`; no model saw the work) | 988 | 3 |
| `np`: test pages of the other prints | 1,015 | 0 |
| all | 6,464 | 9 |

Read this number with care:

- It is measured on the sets the vote was developed on. The honest figure for a print the tools have never
  seen is the Brahms row (3 of 991, 0.3 %) or worse.
- An earlier form of the vote, on the 18 print ids of the checked tier, was wrong on 424 of 50,481
  accepted bars that the ladder later settled (0.84 %), between 0.08 % and 2.5 % per print and 12.7 % on
  `req-bh`, whose staves do not repeat clef and key. Prints of that kind are in this tier too.
- "Accepted" covers the easy bars: 67 % of the bar spaces here (18 to 83 % per print),
  and 36 % of the accepted bars are empty bars (`R`; 69 % in `fau-fs`). The open bars are the
  ones a reader most needs to learn, and they have no label here.
- Octave: the scoring counts a word that is whole octaves from the truth as right.

`split` is `tools` for 10 prints and `tools-held-out` for `br-eul` and `hay-bk` (see Splits). The
value is never `train`: this tier is not training truth, and the name keeps it from being mixed into
`labels/` by a filter on `split`.

## Single checked bars

`picked/<print>.tsv`, 28 and 29 Dec 2026. Stretches of a staff were read blind from the image by an LLM reader (Claude Opus),
as in step 2 of the ladder, with more context (clef and key of an earlier line where the line prints none, the bar before). Where
the reader's notes differ from homr's, and on one in ten of the open bars where they agree, a judge chose between the
readings without knowing whose they are (step 3). No stage 3, no comparison with another print.

```
bar_id                    print   page   system  staff  bar  clef  key  reader_clef  reader_key  len  change  split         state        by            class  vote      ties    word                   why
dvo-fs/p-003/s00/t01/b02  dvo-fs  p-003  0       1      2    G2    2    G2           2           6    0       picked-train  tools_right  reader        a      accepted  differ  0:66/6~
dvo-fs/p-004/s00/t01/b09  dvo-fs  p-004  0       1      9    G2    2    G2           2           6    0       picked-train  corrected    reader+judge  a      open              0:71/6~ 0:78/4 4:77/2
dvo-fs/p-004/s00/t03/b10  dvo-fs  p-004  0       3      10   C4    2    C4           2           6    0       picked-train  open                       c      open                                     print doubtful: the upper voice has five of six quarters
```

- `bar_id`, `system`, `staff`, `bar`, `word`: as in the checked tier; the bar spaces are those of `tools/` and `geometry/`.
- `state`, `by`: `tools_right` / `reader` (7,264 bars): the reader's notes are homr's; `tools_right` / `reader+judge`
  (253): the same, and the judge agreed; `corrected` / `reader+judge` (1,282): the judge picked the reader's other word
  with confidence 0.7 or more. The word is always the reader's. `open` (85): no word, `why` says the reason.
- `class`: **why the bar was read. The classes are not a random sample, except `c`.** A class belongs to the stretch, so easy
  neighbours of the bar in question carry it too.

| class | labels | corrected | the stretch was picked because |
|---|---|---|---|
| `a` | 4,108 | 948 | it has open bars with something to learn from: two voices, a change of clef, C clefs, tuplets, long bars, breves, ties over the bar line; in full scores also any open bar |
| `b` | 1,511 | 100 | a bar was accepted although a reader with a word of its own differs |
| `c` | 1,430 | 92 | **random**: staves in the order of a hash, until 120 accepted bars with notes per print were reached |
| `l` | 231 | 35 | homr's bar is longer or shorter than the system's other bars there |
| `g` | 219 | 42 | Beethoven: accepted in both prints, but with different notes (both prints' staves) |
| `h` | 58 | 9 | Beethoven: accepted in one print, two other editions agree on another reading |
| `i` | 408 | 32 | Beethoven: open in both prints, with the same notes |
| `j` | 316 | 16 | Beethoven: accepted in one print, open in the other, with the same notes |
| `k` | 532 | 22 | Beethoven: a second, fresh sample by hash of staves with bars as in `i` and `j` that are full |

  `a` and `b` were picked because they are hard: do not take their share of corrections for an error rate of the tools. In
  `c`, 6 of 850 accepted bars with notes were wrong (0.7 %; on staves whose bars go one to one with the layout, which leaves out
  11 to 42 % of such bars on the six prints where we counted, and those may be worse).
- `vote`: what the vote of the tools said when the bar was picked (28 Dec; `tools/` has the state of 27 Dec, so the two can differ).
- `clef`, `key`: homr's, for this bar. `reader_clef`, `reader_key`: what the reader saw at the start of its stretch; a change of clef inside the stretch is not in them.
- `ties`: `same` or `differ`, whether the reader and homr have the same ties, for `tools_right` bars. **Ties were not part of any comparison**:
  they are the reader's alone, and 714 of 7,517 agreeing bars differ in them. A curve that leaves the last
  bar of a stretch could often not be told from a slur.
- `len`: as in `tools/` (Beethoven: the commonest length of the bar on the system's staves); `?` where unknown or where the word is longer.

What it is worth: unmarked control staves with an independent truth ran through the same queues. Of 559 control bars where
reader and tools agree, 518 equal the truth, 40 equal it up to whole octaves, 1 differs (0.2 %); all 71 confirmed
corrections equal the truth. The 40 bars an octave apart all stand on tenor staves in the treble clef: there the control truth has the
sounding pitch and the reader's word the pitch as written. So on such staves the words of this tier are an octave above the sound. Known limits:

- Reader and judge are the same model and can share an error; so can reader and tools.
- An octave clef, or the treble clef with a C clef sign that Italian vocal scores print for the tenor, was to be given in the
  sounding octave. No reader reported one in these prints (`reader_clef` never says `G2-8`): the tenors of `ver-ric` stand in the tenor clef.
  Notes under an `8va` line are given in the sounding octave.
- Tremolo strokes are not in the word: a note has the value of its printed head. Tremolos between two notes keep both printed values, so
  their sum can be longer than the bar's part they fill.
- Sextuplets printed as one dotted note with strokes and a figure 6 are an exception to "as printed": the word has the sounding length (a dotted
  half with a 6 is `/2`, not `/3`), so that the bar fills. We know it from the readers' remarks on 13 label bars of
  `b9-bh`, `b9-lit`, `br-eul`, `dvo-fs` and `ver-ric`; the rows have no mark for it.
- Seven bars where the print looks wrong or does not say where a note stands are `open`; nobody has compared them with another edition.

## Two editions read the same

`pairs/<print>.tsv`: Beethoven's Ninth in the full scores of Breitkopf & Härtel (1864, `b9-bh`) and Litolff (1870, `b9-lit`). Tools
read both, the bars were lined up by movement, bar and instrument, and a place is here if

- both prints were read with the same notes (ties not compared; two players on one staff in one print are compared with the two
  staves of the other together), at a place the line-up is sure of;
- homr's bar is as long as most staves' bars there (at least 60 % of four or more staves), in both prints;
- the bars of the staff go one to one with the bar spaces of the layout.

Bars without a note in both prints are not included. The word is homr's for this print. Nobody looked at these bars, except at samples:

| class | split | bars | checked sample: right | wrong | undecided |
|---|---|---|---|---|---|
| `both-accepted` | `pairs` | 12,627 | 295 | 1 | 0 |
| `one-accepted` | `pairs` | 7,493 | 340 | 1 | 1 |
| `both-open` | `pairs-weak` | 4,536 | 295 | 3 | 4 |

`both-accepted` / `one-accepted` / `both-open`: in how many of the two prints the vote accepted the bar. `both-open` is the weaker class and has its own
split. The samples are the bars of these classes that were read for `picked/`. The bars of `both-accepted` came along with other bars of their staves
and are not a drawn sample. A bar that is in `picked/` is not here, and a place that a check found wrong or left open in one print
is left out in both. An error that both prints' readings share is what these numbers measure; a misprint that both editions
share is not found.

- `movement`, `number` (of the bar; the da capo of II counted on, first endings as `387.v1`), `part`: from the line-up; the same three values name the
  place in both prints. A part is an instrument, not a staff: where a print gives the two flutes a staff each, both rows say `Fl`. `vote`: of this print's bar.
- `ties`: `same` or `differ`, whether the two prints' readings have the same ties. Drop `differ` bars if you train on ties.
- `clef`, `key`: homr's for this bar, not checked by themselves.

## Page images and geometry

No image is in this repository. For a print, `sources/prints.jsonl` names the PDF; `scripts/render.py` runs

```
pdftoppm -r DPI -gray -png -singlefile -f N -l N pdf/<print>.pdf pages/<print>/<page>
```

with the print's `render.dpi` (96 to 820: each scan at about its own resolution), page id = `render.page_id`
% the PDF page number (no offset). `geometry/pages.tsv` lists every page that was read with `pdf_page`,
`width`, `height`, `gate` (`np` / `ho`: a page of a scoring set, see Splits) and `gray_sha256`, the sha256 of the page's 8-bit grey raster (rows top to bottom, `omrdata.gray_sha256`).
`render.py` compares them and reports `same` or what differs. Tried on a second machine from a fresh clone
and the PDFs alone (poppler 26.12.0): 70 pages of 10 prints of the checked tier, all pixel-identical to the
pages we labelled, and the 663 staff strips and 3,188 bar crops cut from them identical to crops of our own
pages; and for the two other tiers 67 pages of 17 prints (five of the BWV 248 tier and all twelve of the tools tier), pixel-identical, with their 708 staff strips and 2,694 bar crops identical. Seven pages of the two Beethoven prints, rendered again from the PDFs on our own machine, are identical too. Another
poppler version may resample a scan differently — then the sizes and boxes still fit, but check a few
crops by eye.

- `geometry/<print>.staves.tsv`: `staff_id`, `page`, `x0`, `x1` (left and right end of the staff lines),
  `y_top`, `y_bottom` (the highest point of the top line and the lowest of the bottom line over the staff's
  width: on a skewed or bent staff more than four spaces apart), `space` (staff space in px), `mid_left`,
  `mid_right` (y of the middle line at `x0` and `x1` by a straight-line fit: the staff's slope, if you want
  to straighten strips).
- `geometry/<print>.bars.tsv`: `bar_id`, `x0`, `x1`: every bar space of those staves, labelled or not
  (in `hay-pfs` only the bar spaces that have a row; there neighbouring bar spaces can overlap or leave a
  gap of a few pixels, elsewhere they touch).
- All values are pixels of the rendered page, origin top left. They are the staves and bar lines our layout
  tool (homr) found, in `hay-pfs` after the skeleton check; you do not need to run it. Every row of `labels/`
  and `unchecked/` has its bar space and staff here (`check.py` tests this): all 2,118 pages that were read
  have geometry.
- `pairs` prints: staves and bar spaces as above, for the staves that have a row in `pairs/` or `picked/`.
- `tools` prints: staves and bar spaces as above, for every staff the layout found on the 2,052 pages
  that have a reading.
- `bwv248` prints have `staves.tsv` only, and their staves are **level boxes**: the label builder stored the
  staff's ends and the height of its centre line, so `y_top` / `y_bottom` are two staff spaces above and
  below that centre and `mid_left` = `mid_right`. On a skewed scan the ends of a staff can sit up to about one
  staff space off the box (seen on `bwv-franz`); the default padding of `cut.py` covers it. There is no
  `bars.tsv`: the label has the bars in order, not their x positions, and `cut.py --unit bar` refuses these
  prints. If you need bar boxes, find the bar lines in the strip and count.

`scripts/cut.py` cuts plain crops (no resampling): a staff strip is the staff with 1 staff space left and
right and 4.5 above and below — the margin the labelling readers saw; notes on many ledger lines can reach
further, raise `--pad-y` if you need them. Our own readers do not train on these crops but on strips that a
neural detector straightens and scales to 8 px per staff space; those are not reproduced here (see
[inkmap-omr](https://github.com/bmwiedemannai/inkmap-omr), `reader_real strips`).

## Synthetic staves

Our training mixes these real staves with engraved ones. They can be made by anyone, so only the recipe is
here: inkmap-omr's `reader_data gen` renders random staves with LilyPond 2.24 and labels them exactly. Our
last set is 1,200 pages, all with `--marks-dyn --flags 0.3 --rep-runs 0.5 --baroque-trills 0.3 --ferm-place
--words 0.15`, and in addition 700 of them with `--dots 0.6 --old19 0.1`, 300 with `--dots 0.6 --wide 0.5` and
200 with `--dots 0.3 --wide 0.4 --breve 0.6 --breve-alt 0.6` (1,076 pages passed the staff count check: 8,608
staves, 42,003 bars). `--dots` and `--breve-alt` are on a development branch that is not published yet; the
other options are in the public repository. Double and triple dots and breves are rare in the real labels
(`train` has 223 bars with a double-dotted value, 11 with a triple-dotted one, 19 with a breve): take those
classes from synthetic pages.

## Known limits

- The words are note content only (see "Not in the word"); they are not a full transcription and cannot be
  turned into MusicXML without loss. No rests means a reader trained on them must learn rests from `len` and
  the gaps, or you add them: a rule our own label builder needed ("the label fills its bar").
- Clef and key are per staff start; staves with `change` = 1 need care. Octave-clef claims are unchecked.
  The clef is the layout tool's and was not checked by itself, apart from the 143 corrected staves (see the
  `clef` column): counted before that correction, about 150 checked bars with `change` = 0 had notes far
  outside what their clef holds on the staff (a wrong clef, a cue in another clef, or a word in the wrong
  octave; we have not looked at them). Filter by pitch range before you turn pitch and clef into staff
  positions.
- Seen by one reader during the clef check, confirmed by nobody yet and therefore **not applied**: on staves
  with `change` = 1 the column sometimes holds the clef after the change and not the clef at the start of the
  line (six `eli-nov` staves where a G clef starts the line and an F clef follows, one `dvo-nov` piano staff,
  one bassoon staff of `br-bw17`); three `eli-nov` staves labelled `F4` with `change` = 1 show a G clef and no
  change, with words that fit the G clef (`p-084/s01/t00`, `p-084/s01/t01`, `p-146/s00/t02`); one `br-pvs`
  staff labelled `C4` shows a G clef (`p-95/s02/t02`). In all of these the words fit the clef that is in force
  at the notes.
- Heads with two stems of different lengths: our first instructions told the readers to write a shared head once, so
  a label could lose one of the two notes. The bars where a reader's remark mentions a second stem or a second text
  were read again blind and decided by a jury: 98 labels are corrected (`confirmed:jury`, `stem jury`), 11 bars stay
  open (`under review` in `unchecked/`, no word). Bars without such a remark were not searched.
- `by` = `tie check` (28 Dec 2026): a program looked for notes tied over a bar line whose continuation has
  another pitch; every hit was read again blind on the image. An accidental holds over the bar line for the tied
  note: labels that had dropped it are corrected, and slurs taken for ties lost their `~`. On 1 Jan 2027 a comparison with other editions and with the current tools found 26 more
  (7 in `unchecked/`). `scripts/check.py` now lists every tie over a bar line that the next bar does not continue: 3 are left, all in rows that nobody has read a second
  time (at least two of them are slurs). It looks inside a line only, and a missing `~` is not found by it.
- Missing ties over a bar line (2 Jan 2027): our blind readers saw each line in parts that end at a bar line, often could not tell there whether a curve was a tie or a slur, and then wrote
  no tie. Ties were not compared when reader and tools agreed. We compared the ties that the recogniser [homr](https://github.com/liebharc/homr) writes with all labels, and searched the
  readers' remarks for curves. Every hit was read again blind on the print, with 155 control bars (tie or no tie: 155 as the label; in two the reader named the tied note one step off).
  299 bars got the missing `~` (3 of them in `picked/`, 4 in `hay-pfs`, 7 that had been `sample-checked`), and in two bars a sign that holds over the tie was added.
  **45 bars at a line end stay as they are**, without a tie, though a curve leaves the last note: the next line did not show clearly where it ends.
  How many are left: in random samples of the bars that were not hits, 0 of 150 inside a line or without a curve in sight, and 1 of 50 at line ends where a program saw something like a curve
  (about 2,070 such line ends). An arc to a repeated note with a staccato dot is not written as a tie.
- `by` = `sample-checked` (1 Jan 2027): 1,434 bars of `req-bh` with notes that stood in `unchecked/` because their staff had no settled key. **They were NOT each read by a
  second person.** Clef and key were settled from the line starts of all pages, and only bars read with that clef and key moved; the columns `clef` and `key` have the
  settled values. Samples read on the print: a first one had 0 wrong of 60 (rests may be among them), a blind one 0 wrong of 70; the upper limit of the error rate (95 %,
  one-sided) is about 2.3 %. Leave the class out (`by`) if you need bars read one by one.
  Rests, bars next to a doubtful bar space and bars without a known clef, key or length did not move.
- `by` = `blind check` (2 Jan 2027): 385 bars of `hay-pfs` that a proofreader had flagged or whose fix was not confirmed, where the current tools accept the same word. All
  388 such bars were read again on the print, without the label in view: 374 were right, 11 wrong (9 lacked a tie into the next bar, 2 the second note of a head with two
  stems), 2 are misprints and 1 is open. The wrong ones were looked at a second time and corrected; 3 of these have an empty `by` and the state `confirmed:tie`. Of 40 control bars
  none was contradicted. Only one control had a tie into the next bar, so the controls say little about ties.
- `state` = `fix:third` (`hay-pfs`): until 2 Jan 2027 our export wrote the word from before the fix. 50 labels lacked a tie and 3 a second stem, all 53 looked at on the
  print; 15 words in `unchecked/` (not looked at again) follow the fix too.
- `by` = `triplet check` (1 Jan 2027): 40 labels, 11 bars of `picked/` and one of `unchecked/` had triplets or sextuplets without a printed figure at full value, and `len`
  followed them. Found by comparing the end of the bar with the other staves, so a bar where every staff is too long is missed, and so is one with a single wrong group. In `br-bw17`
  `p-052/s00/t16` `b03` and `b04` (dotted notes with a stroke, in a bar of 4) are open and unchanged. 18 bars of `hay-pfs` had lengths scaled twice (0.222222) by an error of ours.
- Misprints of a sign: in old prints a sign may be meant to hold over from the bar before. 13 bars are listed as misprints for this (intended reading: likely); see `note` there.
- `by` = `clef check` (1 Jan 2027): labels in which every note of the bar was off by the same number of steps, because a clef change
  inside the line was missed. Found by comparing the tools' readings with the labels
  and by searching lines for a clef change that the label does not follow; not every line with `change` = 1 was searched.
- `by` = `key check` (1 Jan 2027): words read with a key signature that does not hold at the bar (two staves on `req-bh` `p-035`, one on `p-083`, seven on `p-087`).
  The column `key` is not changed: it stays `?` on `p-083` and `p-087` and 0 on the two staves of `p-035` (`s01/t04`, `s01/t05`), where no
  key is printed but the 2 flats of the page before hold. Do not derive printed accidentals from word and `key` there.
- `len` outside `hay-pfs` is derived, not read: a bar of rest that homr took for 4 quarters makes it too long on up to 126 bar places with labels
  (not corrected), a few systems have odd values (`19/4`, `23/2`), and 272 bars (counted on 27 Dec)
  hold a note that sounds past the next onset (two voices, or a misread value).
- `req-bh`: most labels are corrections and 985 bars are unchecked; the print carries clef and key from
  earlier systems. `eli-nov`, `dvo-nov`: augmentation dots far from the heads were often missed by the tools;
  a dot that tools and reader both missed is still wrong in the label.
- Coverage is not uniform: staves were picked for reading where the tools disagreed (first pass) and then
  whole prints or whole vocal lines (second pass). Bars the tools agreed on are over-represented among
  `tools_right`; easy staves of `br-bw17` are missing.
- Bar spaces follow the bar lines the layout tool found. A missed or extra bar line shifts the numbering of
  that system; bars next to such faults are kept out of `labels/` (`odd neighbour`, `bar_mark`), but the fault
  can remain in the geometry of unlabelled bars.
- Three staves of `req-bh` start 42 px left of the page edge in the layout; the cutter clips them.
- Photos, handwriting and computer engraving are not in this set: all pages are library scans of engraved
  prints from 1812 to 1960.
- `bwv248/`: labels from a text, see its section; one work only, so a sequence model can learn the music
  instead of the reading. `tools/`: no check at all.

## What is not here, and why

- Page images, crops, PDFs: size, and so that every file's status stays with its source (IMSLP).
- The control sets that measured the checks and the tools (the held-out movements of BWV 248, a vocal score
  and photos of a song book; the last two are under copyright): they are our scoring truth and stay
  unpublished.
- Prints we read but whose public-domain status we have not confirmed, among them further prints of works
  that are here.
- Of our BWV 248 label sets: the rows on a second scan of the NBA that we registered onto the first one
  (photographs of a library copy: no render recipe reproduces our pages), the rows of one print whose
  public-domain status we have not confirmed, and eight staves that are placeholders for a resting voice.
  The held-out movements 1, 5, 12 and 23 are in none of the sets.
- The readers' transcripts and the queue images: only the resulting labels.
- Models. The readers are in [inkmap-omr](https://github.com/bmwiedemannai/inkmap-omr), the engraved
  Schöpfung made from `hay-pfs` in [schoepfung](https://github.com/bmwiedemannai/schoepfung).

## Version

Export of 2 Jan 2027, second version: 299 missing ties over a bar line added (`tie check`, `confirmed:tie`), two pitches corrected, one bar of `hay-pfs` moved from `unchecked/` to `labels/`.
Export of 2 Jan 2027: 64 labels of `hay-pfs` corrected (59 ties, 5 notes of heads with two stems), two more misprint bars, one bar back in `unchecked/`; the other bars that moved on 1 Jan are
read one by one now (`blind check`).
Export of 1 Jan 2027, fourth version: 1,831 bars moved from `unchecked/` to `labels/` (`req-bh` 1,443, `hay-pfs` 388; `by` = `sample-checked`, two `tie check`), see "Known limits".
Export of 1 Jan 2027, third version: 84 labels, 11 words of `unchecked/` and 11 of `picked/` corrected (`tie check`, `print check`, `triplet check`, `confirmed:tie`, `confirmed:print`, and 18 bars of `hay-pfs` scaled twice).
38 more misprint bars, among them two lines with a misprinted clef (`hay-pfs` `p-122`, `req-bh` `p-096`); two bars of `req-bh` lost their label. `len` of the other staves follows.
Export of 1 Jan 2027, second version: 30 labels and 43 words of `unchecked/` corrected: 47 by `clef check` (10 of them in `hay-pfs`, state `confirmed:clef`), 26 by the new `key check`.
Five more misprint bars (`req-bh`: a flat missing from the key signature); all five had a label.
Export of 1 Jan 2027, first version: 12 labels and 7 words of `unchecked/` corrected (`by` = `clef check`; in `hay-pfs` state `confirmed:clef`). Ten more misprint bars (`eli-nov` 6, `ver-esc` 3, `dvo-nov` 1); all ten had a label. The `len` of nine other rows of
`eli-nov` had come from such a bar and is right now. `len` of 16,737 rows of `tools/` and 850 rows of `picked/` follows the printed metre (see the column `len` of `tools/`).
Export of 29 Dec 2026, fourth version: the bars of the Bach-Gesellschaft score read on the page (`bwv-bga`, `bwv-bga2`: staves `vNN`, and
364 masked bars of the vocal staves filled). 11 words of these two prints corrected (read again on the page). The column
`number` (on some rows also `bar`) was wrong on 797 rows of the `uNN` staves of `bwv-bga`, `bwv-bga2` and `bwv-nba` (Nos. 13, 21 B, 24, 26 T, 27 B and staves inside
long rests): it ignored bars that the edition of the text inserts or deletes, or a resting bar was counted twice or not at all; 74 rows
without a printed bar are gone, and `bar` of the rows behind them moved. Eight new misprint rows (four places, two scans).
Export of 29 Dec 2026, third version: one word in `unchecked/hay-pfs.tsv` corrected (`p-049/y1/t05/b04`, a slur, not a tie).
Export of 29 Dec 2026, second version: `hay-pfs` compared with the Breitkopf full score, every difference that counts read twice on the print.
22 more misprint bars (9 of them had a label), 5 labels corrected (ties read as slurs, one of them a natural for a flat), and the staves
`p-049/y3/t01` and `p-113/y2/t04` are horns (`cor`), not clarinets and trumpets; their words stay.
Export of 29 Dec 2026, first version: new tiers `picked/` and `pairs/`, the two Beethoven prints, `sources/held-out-passages.tsv`. No row of `labels/`,
`unchecked/`, `misprints/`, `bwv248/` or `tools/` changed; some counts in this file had not followed the correction of 28 Dec and are set right.
Export of 28 Dec 2026, second version: 98 labels corrected against 27 Dec (heads with two stems, see "Known limits";
the first version of the day had 17 of them and withheld 219 bars), 13 more misprints. Before it,
27 Dec 2026, second version (the first had the checked tier only, and `C3` on the 143 staves of the
clef correction). The files under `labels/`, `unchecked/`, `misprints/`, `bwv248/`, `tools/`, `picked/`, `pairs/`, `geometry/` and
`sources/` are generated from our working data and are not edited by hand; a correction changes the source and all of them
are written again, so compare versions by `bar_id`.

## Licence

Data and documentation: CC BY 4.0. Code in `scripts/` and `tests/`: MIT. The music and the prints are in the public domain;
the labels are our transcription. See `LICENSE.md`.
