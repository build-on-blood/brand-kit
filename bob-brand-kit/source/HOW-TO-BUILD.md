# How to rebuild the kit

Everything in this folder's parent is drawn by three scripts. `build.py` draws the logo, seal, badges, GitHub
images, social cards, tokens and the brand sheet. `launch.py` draws the two launch cards. `loops.py` draws the
animated loops. `ttfpath.py` turns font glyphs into SVG paths (it reads TrueType `glyf` fonts, with no other
library), so the masters need no fonts installed to render.

## Needs

- Python 3.10 or newer.
- The three font files, in one folder: `Manrope-Bold.ttf`, `Manrope-Regular.ttf`, `NotoSansMono-Regular.ttf`
  (static TTF instances; links in `../NOTICES.md`).
- For PNG and PDF exports: Inkscape 1.x.
- For the loops: Pillow (GIF) and ffmpeg with libx264 (MP4).

## Run

From this folder:

```sh
BOB_FONTS=/path/to/fonts python -B build.py svg      # SVG masters and tokens only
BOB_FONTS=/path/to/fonts python -B build.py all      # + PNG exports and the brand sheet PDF
BOB_FONTS=/path/to/fonts python -B launch.py all     # the builders and shelf cards (announce/launch)
BOB_FONTS=/path/to/fonts python -B loops.py all      # every loop: GIF, MP4, storyboard, frame SVGs
BOB_FONTS=/path/to/fonts python -B loops.py all bob-caps-loop             # one loop only
BOB_FONTS=/path/to/fonts python -B loops.py preview bob-speed-loop a.png  # eight frames on one sheet
```

`-B` stops Python writing a `__pycache__/` folder into `source/`. Those files record your folder path, so keep
them out of any upload (the kit's `.gitignore` covers git only).

Optional settings: `INKSCAPE` and `FFMPEG` (paths to those programs, if they are not on PATH), `BOB_KIT`
(where to write; defaults to this folder's parent), `BOB_ANNOUNCE` (where the loops go; defaults to
`announce/` in the kit), `BOB_TMP` (where loop frames are rendered: each run makes a new folder there; defaults
to the system temp directory).

## Change something

- Colours: the `C` table near the top of `build.py`. The build stops if a text pairing falls below WCAG 4.5:1
  (3:1 for graphics).
- Seal attestation line: `ATTEST` in `build.py` (tool name, date, gates). The build stops if the line is too
  long for the lockup.
- Numbers: `BENCH` in `build.py` (the quote card) and `RECEIPTS` in `loops.py` (the loops), copied from
  blood-bench receipts marked MEASURED: medians, input size, rounds and the number of runs. `loops.py` stops if
  the two disagree on the stream_validate medians. Every printed figure is derived from them; the condition and caveat words are written to match
  the receipts and blood-bench's README, so check them too when a receipt changes.
- Loop timing: one frame is 40 ms of benchmark time (25 fps, real time). `NFIN` is the hold after Python's run
  ends; each scene's length follows from Python's median.
- The capability loop's words come from blood-factory's `sidecars/mcp-firewall/README.md`; change them only
  with that source.
- MP4s get one row of Char at the bottom when the height is odd: H.264 needs an even height.
