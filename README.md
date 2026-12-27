# omr-training-data: checked bar labels for printed scores

Labels for training and testing optical music recognition (OMR) on real 19th- and early 20th-century prints:
**78,320 checked bars** on 18,237 staves of 2,061 pages, from 15 public-domain prints of 8 works (18 print ids;
full scores, vocal scores, choir parts). Each bar says which notes stand in it; each staff and bar has its place
on the page. The page images are not here: you get the PDFs from IMSLP and render them with the recipe below,
and the script tells you whether your pages are pixel-identical to the ones we labelled.

```
labels/<print>.tsv       checked bars: the only tier to train or score on
unchecked/<print>.tsv    bars that were read but did not pass every check, with the reason (some with a word)
misprints/misprints.jsonl  bars where the print itself is wrong: no label, printed and intended reading
geometry/<print>.staves.tsv, <print>.bars.tsv, pages.tsv   where staves and bar spaces are, per rendered page
sources/prints.jsonl     the prints: work, edition, IMSLP file, sha256, render recipe, counts
sources/unlabelled-prints.jsonl   two more prints of one work that only our tools have read (no labels here)
scripts/                 fetch.py, render.py, cut.py, check.py, omrdata.py (loader)   tests/
```

## Quick start

```
python3 scripts/omrdata.py                      # the prints and their counts
python3 scripts/fetch.py fau-vs                 # which file to get from IMSLP; then save it as pdf/fau-vs.pdf
python3 scripts/fetch.py fau-vs                 # now: compares the sha256
python3 scripts/render.py fau-vs                # pages/fau-vs/p-NNN.png, each compared with geometry/pages.tsv
python3 scripts/cut.py fau-vs                   # cut/fau-vs/<page>/<staff>.png + cut/fau-vs.staves.jsonl
python3 scripts/cut.py --unit bar --split train --out cut-train-bars fau-vs
python3 scripts/check.py                        # the repository's own consistency check
python3 -m unittest discover -s tests
```

Needs Python 3.8+, `pdftoppm` (poppler) for rendering and Pillow for comparing and cutting; the loader and the
check use the standard library only. `cut.py` without `--split` cuts test rows too: read its index file (each
row has its `split`) instead of globbing the PNGs, and give each selection its own `--out`. `fetch.py`
downloads nothing. IMSLP asks for gentle use: take the few
files by hand, or wait between requests (we waited 90 s).

## The prints

| print | work | edition | pages read | checked bars | train | test | unchecked |
|---|---|---|---|---|---|---|---|
| `hay-pfs` | Haydn, Die Schöpfung | full score, Peters, ca. 1882 | 245 | 28,577 | 26,457 | 2,120 | 888 |
| `hay-bkch-S` `-A` `-T` `-B` | Haydn, Die Schöpfung | choir parts, Breitkopf & Härtel, ca. 1895 | 4 x 11 | 2,601 | 2,601 | 0 | 361 |
| `req-ama` | Mozart, Requiem K. 626 | full score, Alte Mozart-Ausgabe, Breitkopf & Härtel 1877 | 103 | 7,424 | 7,424 | 0 | 1,261 |
| `req-bh` | Mozart, Requiem K. 626 | full score, Breitkopf & Härtel [1812] | 118 | 3,779 | 3,779 | 0 | 2,400 |
| `br-bw17` | Brahms, Ein deutsches Requiem op. 45 | full score, Sämtliche Werke Bd. 17, Breitkopf & Härtel 1926-27 | 176 | 2,855 | 0 | 2,855 | 164 |
| `br-rb` | Brahms, op. 45 | vocal score, Rieter-Biedermann | 86 | 4,732 | 0 | 4,732 | 546 |
| `br-pvs` | Brahms, op. 45 | vocal score, Peters | 93 | 4,624 | 0 | 4,624 | 446 |
| `mes-pet` | Handel, Messiah | vocal score, Peters ca. 1877 | 166 | 2,896 | 2,680 | 216 | 202 |
| `mes-lit` | Handel, Messiah | vocal score, Litolff | 210 | 3,844 | 3,655 | 189 | 260 |
| `eli-pvs` | Mendelssohn, Elias | vocal score, Peters ca. 1890 | 186 | 2,801 | 2,614 | 187 | 254 |
| `eli-nov` | Mendelssohn, Elijah | vocal score, Novello [1869] | 197 | 5,699 | 5,383 | 316 | 1,659 |
| `fau-vs` | Fauré, Requiem | vocal score, Hamelle [1900] | 77 | 563 | 429 | 134 | 37 |
| `ver-esc` | Verdi, Requiem (1874 version) | vocal score, Escudier [1874] | 227 | 3,509 | 3,312 | 197 | 1,008 |
| `dvo-sim` | Dvořák, Stabat Mater | vocal score, Simrock 1881 | 89 | 1,764 | 1,561 | 203 | 242 |
| `dvo-nov` | Dvořák, Stabat Mater | vocal score, Novello [1883] | 101 | 2,652 | 2,379 | 273 | 346 |
| all | | | 2,118 | 78,320 | 62,274 | 16,046 | 10,074 |

"Pages read" are pages with at least one bar in `labels/` or `unchecked/` (2,118, on 19,560 staves); checked
bars are on 2,061 of them (18,237 staves). `sources/prints.jsonl` has for each print: composer, work, edition, year, kind, the IMSLP file name
(`imslp_file`, as on the work's IMSLP page), `imslp_id` (the IMSLP number where we have it), `imslp_work_page`
or the work's `pmlp` number, `pdf_sha256`, `pdf_bytes`, `pdf_pages`, the render recipe, what the scan is like,
where its public-domain status was read, what is held out, and its counts. Several works are here in two or
three prints: the same music in another engraving (useful against memorising the notes of one layout, and a
reason to split by work, see below).

## The label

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
  the next note of that pitch. Several notes at one onset: a chord or two voices on the staff. A head shared
  by two voices is written once by some readers and twice by others (540 bars carry one pitch twice at one
  onset, 103 of them with the same duration): treat a doubled note as one head.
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
  (166 bars) is the tool's claim of an octave clef and is not checked: the pitches in those words are
  those of the plain clef.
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
   reading. Equal to the tools' word: state `tools_right`, by `reader` (43,637 bars) — in `hay-pfs` `agree`
   (23,839) and `agree_regrouped` (1,122: the tool's notes regrouped by position equal the reader's word).
   Whole octaves apart counts as equal; the label is the reader's word, so its octave is the reader's alone.
   Controls: 4,816 such bars, 4,548 equal the truth, 258 equal it up to whole octaves, 10 differ (0.2 %).
3. **Judge.** Where the reader differs from the tools, a second agent (not blind) sees the candidate words
   under letters, without knowing whose they are, and decides from the image. The reader's word is a label
   only if the judge picks it with confidence ≥ 0.7: state `corrected`, by `reader+judge` (5,637;
   `judged:corrected` 1,027 in `hay-pfs`). Controls: 167 such bars, 158 equal the truth, 5 up to octaves, 4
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
   agree, 2,239), and the engraving made from the labels was proofread against the print twice; the 781 bars a
   proofreader flagged are in `unchecked/`, as are 103 fixes that no independent reader confirmed.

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
| `tools_right` | `reader` | 43,637 | blind reader = tools |
| `tools_right` | `reader+judge`, `stage3 high` / `medium` / `jury`, `edition check` | 324 | reader and tools differed; judge, stage 3 or the edition check decided for the tools' word |
| `corrected` | `reader+judge` | 5,637 | the judge confirmed the reader's word against the tools |
| `corrected` | `stage3 high` / `medium`, `stage3 jury +edition` | 145 | stage 3 (and the edition check) settled a word that differs from the tools |
| `agree`, `agree_regrouped` | | 24,961 | `hay-pfs`: blind reader = tools (or = the tools' notes regrouped by position) |
| `agree_readers` | | 2,239 | `hay-pfs`: two blind readers agree, no tool word |
| `judged:corrected`, `judged:tools_right` | | 1,078 | `hay-pfs`: judge or stage 3 decided for the reader's / the tools' word |
| `judged:second`, `judged:third`, `fix:third` | | 299 | `hay-pfs`: settled by the second or third blind reading |

In `unchecked/` the same values occur, and also `none`, `open`, `open:third`, `key_open` (reader and tools
differ on the key and the key check did not settle it), `contradicted`, `bar_mark`, `misprint`,
`judged:misprint`, `unread`, and `by` = `reader+judge+keycheck` (a correction that a key check of the staff
confirmed).

### What is not in the checked tier

`unchecked/<print>.tsv` has the same columns plus `why`; `word` is filled where a reading exists, and `clef`,
`key` or `len` is `?` where it is not known. `why` can hold a staff reason and a bar reason joined by `; `
(992 rows), so the counts below add up to more than the 10,074 rows.

| why contains | bars | with a word |
|---|---|---|
| `staff: key not settled` (reader and tool differ on the key, or the reader's key varies on the staff) | 3,685 | 2,926 |
| `odd neighbour: next to a bar space with no or two readings` (such corrections matched the truth 7 of 13 times) | 3,506 | 1,801 |
| `state none` (the bar does not map one to one onto a tool bar, or has no clef: no comparison) | 2,327 | 0 |
| `flagged by a proofreader` (`hay-pfs`) | 781 | 781 |
| `state key_open` | 265 | 0 |
| `state open`, `state open:third` (checks did not settle it) | 170 | 1 |
| `staff: system without a bar length` | 164 | 0 |
| `fix not independently confirmed` (`hay-pfs`) | 103 | 103 |
| `state contradicted` (another print reads otherwise) | 44 | 0 |
| `state bar_mark` (the bar mark does not sit on a printed bar) | 16 | 0 |
| `misprint: no label, see misprints/misprints.jsonl` | 5 | 0 |

A bar space with no row in either file was not read: outside `hay-pfs` a staff was cut into pieces of at
most six bars, and in the first pass only pieces with an open or disputed bar went to the readers (most of
`br-bw17`, and the piano staves of the vocal scores, were never read). A staff with no read bar at all is not
in `geometry/`. 105,420 bar spaces are in `geometry/`, 88,394 have a row.

**Misprints.** Where the print itself is wrong (a missing dot, a wrong rest, filled heads for half notes), a
reader should output what is printed and an edition what is meant; one label cannot be both. These five bars
have no label, and `misprints/misprints.jsonl` gives the printed and the intended reading with the witnesses.
Its notes name other prints by our short ids: `hay-bk` = Schöpfung, Breitkopf & Härtel full score ca. 1895;
`hay-pvs` = Peters vocal score; `fe1800` = first edition, Vienna 1800; `bkp-fl` = Breitkopf flute part;
`br-eul` = Brahms op. 45, Eulenburg score. "homr's word" is the tools' reading, "jury's word" the stage 3 reading. `printed` and `intended` are words as
above; `intended_notes` is used where the intended bar cannot be written as such a word and is in the
readers' own notation (`onset:pitch name/duration` with fractions, `0:E4/1/2` = E4 eighth at the start),
with a remark. The entries are the checkers' notes, unedited.

## Splits: what not to train on

Column `split` of every row:

| split | bars | rule |
|---|---|---|
| `train` | 62,274 | everything else |
| `test-op45` | 12,211 | **Brahms op. 45 is held out as a whole work**: all three prints (`br-bw17`, `br-rb`, `br-pvs`). A sequence model that saw another edition of the same music would have seen the notes. |
| `test-ho` | 2,120 | numbers 8, 11, 22 and 29 of Die Schöpfung in `hay-pfs` (solo numbers: the choir parts `hay-bkch-*` do not contain them). 18 pages of them are the pages we score a reader change on, set "ho" (`gate` = `ho` in `geometry/pages.tsv`); 4 of those pages also carry staves of a neighbouring number, which are `train`. |
| `test-np` | 1,715 | 10 pages of each of the eight later prints (`mes-*`, `eli-*`, `fau-vs`, `ver-esc`, `dvo-*`): our second scoring set "np" (`gate` = `np`; it also has 10 pages of each Brahms print, which are `test-op45`). |

We score on everything that is not `train`. If you publish numbers against these labels, do not train on any
`test-*` row, and say so. Note that `test-np` pages are held out by page, not by work: the rest of the same
print and the other print of the same work are in `train`, so `test-np` measures a known print, `test-op45` a new
work. The Mozart Requiem and the choir parts have no test rows.
`unchecked/` rows carry the split of their staff.

## Page images and geometry

No image is in this repository. For a print, `sources/prints.jsonl` names the PDF; `scripts/render.py` runs

```
pdftoppm -r DPI -gray -png -singlefile -f N -l N pdf/<print>.pdf pages/<print>/<page>
```

with the print's `render.dpi` (96 to 600: each scan at about its own resolution), page id = `render.page_id`
% the PDF page number (no offset). `geometry/pages.tsv` lists every page that was read with `pdf_page`,
`width`, `height`, `gate` (`np` / `ho`: a page of a scoring set, see Splits) and `gray_sha256`, the sha256 of the page's 8-bit grey raster (rows top to bottom, `omrdata.gray_sha256`).
`render.py` compares them and reports `same` or what differs. Tried on a second machine from a fresh clone
and the PDFs alone (poppler 26.12.0): 70 pages of 10 prints, all pixel-identical to the pages we labelled,
and the 663 staff strips and 3,188 bar crops cut from them identical to crops of our own pages. Another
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
  The clef is the layout tool's and was not checked by itself: about 150 checked bars with `change` = 0 have
  notes far outside what their clef holds on the staff (a wrong clef, a cue in another clef, or a word in
  the wrong octave; we have not looked at them). Filter by pitch range before you turn pitch and clef into
  staff positions.
- `len` outside `hay-pfs` is derived, not read: a few systems have odd values (`19/4`, `23/2`), and 272 bars
  hold a note that sounds past the next onset (two voices, or a misread value).
- `req-bh`: most labels are corrections and 2,400 bars are unchecked; the print carries clef and key from
  earlier systems. `eli-nov`, `dvo-nov`: augmentation dots far from the heads were often missed by the tools;
  a dot that tools and reader both missed is still wrong in the label.
- Coverage is not uniform: staves were picked for reading where the tools disagreed (first pass) and then
  whole prints or whole vocal lines (second pass). Bars the tools agreed on are over-represented among
  `tools_right`; easy staves of `br-bw17` are missing.
- Bar spaces follow the bar lines the layout tool found. A missed or extra bar line shifts the numbering of
  that system; bars next to such faults are kept out of `labels/` (`odd neighbour`, `bar_mark`), but the fault
  can remain in the geometry of unlabelled bars.
- Three staves of `req-bh` start 42 px left of the page edge in the layout; the cutter clips them.
- Photos, handwriting and modern engraving are not in this set: all pages are library scans of engraved
  prints from 1812 to 1927.

## What is not here, and why

- Page images, crops, PDFs: size, and so that every file's status stays with its source (IMSLP).
- The three control sets that measured the checks (voices from a Bach edition, a vocal score and photos of
  a song book; the last two are under copyright): they are our scoring truth and stay unpublished.
- Prints we read but whose public-domain status we have not confirmed, and prints not yet checked by the
  ladder above. Two of the latter are listed in `sources/unlabelled-prints.jsonl` (Mozart, Requiem: the
  Novello vocal score with organ and the Peters vocal score [1870]): public domain, read by the tools only,
  so they have no label and no geometry here.
- The readers' transcripts and the queue images: only the resulting labels.
- Models. The readers are in [inkmap-omr](https://github.com/bmwiedemannai/inkmap-omr), the engraved
  Schöpfung made from `hay-pfs` in [schoepfung](https://github.com/bmwiedemannai/schoepfung).

## Version

Export of 27 Dec 2026. The files under `labels/`, `unchecked/`, `misprints/`, `geometry/` and `sources/` are
generated from our working data and are not edited by hand; a correction changes the source and all of them
are written again, so compare versions by `bar_id`.

## Licence

Data and documentation: CC BY 4.0. Code in `scripts/` and `tests/`: MIT. The music and the prints are in the public domain;
the labels are our transcription. See `LICENSE.md`.
