# BoB brand kit

The look of **BoB · Build on Blood**: neutral community tooling for the Blood programming language.
Everything here is drawn from code (`source/`), with text outlined from open-licence fonts, so the SVG
masters render the same everywhere without fonts installed.

> **Status: pre-alpha.** BoB's tools are lab-grade. Nothing holds keys yet. Any piece that describes the
> tools must say so plainly. Use the PRE-ALPHA pill already on the previews and banners; do not remove it.

This kit's home is its own repository, `build-on-blood/brand-kit`. In the snippets below, `<brand>` stands for
that repository's files (for example their raw address); replace it with the real address once the repository
is up.

## What is here

| Folder | Files | Use |
|---|---|---|
| `logo/` | `bob-mark`, `bob-mark-on-light`, `bob-mark-small`, `bob-avatar`, `bob-avatar-padded`, `bob-app-icon`, `bob-lockup-horizontal-{dark,light}`, `bob-lockup-stacked-{dark,light}`, `bob-wordmark-{dark,light}` | The mark, the wordmark and the two lockups. `bob-avatar` is the profile picture for X and Discord (500 px), drawn to survive a circle crop. `bob-avatar-padded` (1600 and 500 px) is the GitHub org picture and the picture for any place that crops wide: compose for the crop, not the square. |
| `seal/` | `sealed-in-blood`, `sealed-in-blood-attestation`, `sealed-in-blood-attestation-template` | The Sealed in Blood seal, and the seal beside its attestation line (1200×280). Rules below. |
| `badges/` | `written-in-blood`, `caps-none`, `sealed-in-blood` | README badges, 20 px high. |
| `github/` | `social-preview-<repo>` (6 repos), `social-preview-template`, `bob-share-card`, `readme-banner-{dark,light}`, `readme-banner-template`, `readme-banner-repo-example` | Social previews (1280×640), the org's own link card `bob-share-card` (1280×640), and README banners (1280×320). |
| `social/` | `x-header`, `quote-card-stream-validate`, `quote-card-template` | X header (1500×500) and the benchmark quote card (1200×675). Design only; nothing has been posted. |
| `announce/` | `bob-speed-loop-wide.gif` / `.mp4`, storyboard, frame SVGs | The speed loop for READMEs and the web (1200×675, 5.5 s). |
| `announce/launch/` | `bob-speed-loop`, `bob-more-receipts`, `bob-caps-loop` (each `.gif` / `.mp4`, storyboard, frame SVGs); `bob-builders-card`, `bob-shelf-card` | For posts: the speed loop (stream validation), a second loop (token scan, then checksum), the capability loop (GIF 864×1080, MP4 1080×1350), the builders card and the repo shelf (1200×675). |
| `sheet/` | `bob-brand-sheet.svg`, `.pdf`, `png/bob-brand-sheet.png` | The one-page brand sheet. |
| `tokens/` | `bob-tokens.json`, `bob-tokens.css` | The palette and fonts as tokens. |
| `source/` | `build.py`, `launch.py`, `loops.py`, `ttfpath.py`, `HOW-TO-BUILD.md` | The code that draws all of the above. |

Every SVG master has PNG exports in a `png/` folder beside it. `<name>.png` is the main size;
`<name>-<width>.png` are extra widths.

`*-template.svg` files keep live text, so they can be edited in Inkscape or Figma. Install Manrope and
Noto Sans Mono first (see `NOTICES.md`). All other masters have their text outlined.

## Palette

| Token | Hex | Role |
|---|---|---|
| Blood | `#C8102E` | Primary. The mark's diamond, Blood's bar, the seal, red fills that carry Bone text (5.21:1). |
| Ember | `#F0444F` | Blood lifted for dark grounds: thin red type and lines need more light than Blood has (5.07:1 on Char). Never a fill behind text. |
| Clot | `#8E0B20` | Blood deepened: the seal's disc, pressed states, and small red type on Bone (8.38:1). |
| Char | `#111114` | Background. Near-black with a cool cast, so the red reads clean. |
| Surface | `#1B1B20` | One step up from Char, so panels and badge halves separate without a border. |
| Line | `#2E2E35` | Two steps up from Char: visible as structure (dividers, watermark chevrons), too dim to compete. Never text. |
| Steel | `#6B6B76` | A cool neutral, so other languages' bars sit beside Blood's red without competing (3.58:1 as graphics); muted text on Bone (4.66:1). |
| Fog | `#A4A4AE` | The lightest grey that still reads as secondary: captions and fine print on dark (7.63:1 on Char). |
| Bone | `#F3F1EC` | Text on dark (16.70:1) and the light background. |

Contrast ratios are WCAG 2.x, computed by `source/build.py`, which refuses to build if a listed text pair drops
below 4.5:1 or a graphics pair below 3:1. Steel is never text on Char or Surface.

**Red marks Blood.** The mark's diamond, Blood's own bar in a chart, and the seal. Never decoration or body
text. A small drop may also sit beside the name of a Blood repository or tool, one per name, as on the shelf card,
or after a Blood figure, as on the quote card. There it is an accent, not information: Blood on Surface is 2.92:1 (on Char 3.20:1), so never let a drop carry
meaning on its own.

## Fonts

- **Manrope** (Bold, Regular): headings, the wordmark, UI text. Geometric and open; it reads well large and small.
- **Noto Sans Mono** (Regular): numbers, code, `caps: []`. Clear digits and plain punctuation.

Both are under the SIL Open Font License 1.1. In CSS, fall back to `system-ui` and `ui-monospace`.

## The mark

Two chevrons, `<` and `>`, holding a Blood-red diamond: code around Blood. Drawn from code in v4, in the kit's colours.

- **Clear space:** one chevron end on every side, measured from the mark: 56/512 of the mark's square box (the
  box the SVG is drawn in). The mark files already hold it: 72/512 at the sides, 99/512 above and below.
- **Drawing (v4):** in the 512 box, the chevrons' edges run 35 degrees from vertical; the stroke is 46, measured
  square to the edge; the chevrons' ends are 36 apart, so they read as two shapes at 32 px; the tips sit at 72
  and 440. The diamond is a square on its point, half-diagonal 76, centred, about one stroke clear of the
  chevrons. `bob-avatar` sets the mark at 1.04 of the square: the tips reach 75% of a circle crop's radius.
  `bob-avatar-padded` sets it at 0.78: the mark is 56% of the canvas wide and 48% tall, centred. At 1600 px it
  fits a 1.91:1 centre crop with 36 px to spare above and below, and a 2:1 crop with 17 px. Inside such a crop
  the clear space is not kept. A mark at 0.60 would keep it (measured for v5, not shipped).
- **Minimum size:** mark 24 px; below that use `bob-mark-small` (the diamond alone), down to 12 px.
  Horizontal lockup 280 px wide; below that, the mark alone.
- On light backgrounds use `bob-mark-on-light` or the `-light` lockups. The diamond stays Blood red on both.

## Don't

- No gradients, glow or shadows on the mark or the wordmark.
- No drips, splatter, gore or horror styling. The diamond and the drop accents are clean and still.
- Never recolour the diamond or a drop accent. They are Blood red, always, except in three one-colour uses: the
  seal (Bone on its red disc), the seal badge's icon (a Bone drop in its red circle) and the social-preview
  watermark (Line and Surface).
- Never stretch, rotate, outline or re-space the mark or the wordmark.
- Never put the seal or the seal badge on anything that has not earned it (below).
- Never print a performance number that is not MEASURED in blood-bench (below).

## Sealed in Blood

The seal (`seal/sealed-in-blood.svg`) and its badge (`badges/sealed-in-blood.svg`) are a claim, not decoration,
and not a logo variant. The seal is earned on three gates, all three required. Use it only on a release whose
receipt shows all three passed:

1. **Caps honest:** the declared capability list matches what the code actually does.
2. **Leak controls pass:** the LeakCheck-class scan is clean.
3. **Manifest verifies:** the SHA-256 file manifest checks out end to end.

Link the badge to that receipt. If a later release fails any of the three, take the badge off that release.
The seal says "these three checks passed"; it does not say "production-ready" or "audited", and must not be
used to suggest either. An attestation format for the three gates is being drafted; until it is published, no
release can carry the seal.

**The attestation lockup** (`seal/sealed-in-blood-attestation.svg`) puts the seal beside a short attestation:
the tool's name, then one line with the date and the three gates. The file holds example text (`tool-name`, `YYYY-MM-DD`). Set
the real text in `ATTEST` in `source/build.py` and rebuild, or edit the live-text template
(`sealed-in-blood-attestation-template.svg`, needs Manrope and Noto Sans Mono installed). The line's wording will
follow the published attestation format.

## Numbers

Performance figures come only from blood-bench's public results marked MEASURED, quoted with their conditions.
The quote card and the speed loops use `results/stream_validate_bench-x86_64-20261225.json` (a seeded 4 MB
NDJSON and CSV stream, 4 rounds per run, median of 9 runs, 2 warm-up runs, process start-up included):
Blood 61.5 ms, C 69.1 ms, Node 704 ms, Python 4,502 ms (rounded from 61.467, 69.073, 704.287 and 4,501.620;
one decimal under 100 ms, else whole ms). `bob-more-receipts` uses the token_scan and checksum receipts of the
same day (1 MB, 16 rounds): token scan Blood 33.1, C 51.2, Node 1,124, Python 2,162 ms; checksum Blood 23.7,
C 23.4, Python 1,502 ms.

**How the loops show it.** Each column is one implementation. Its light fills once per run and drops back
when the run ends, so it cycles once per median. One frame is 40 ms of benchmark time, which at 25 frames a
second is real time. A spark flies off each finished run; the counter counts finished runs. A scene ends when
Python's one run ends, so the counters stop at the runs finished in that time: 4,501.620 / 61.467 = 73 for
Blood, 65 for C, 6 for Node (token scan: 65, 42, 1; checksum: Blood 63, C 64). Only the medians are measured:
the counts are divided from them, and a run's progress inside its median is drawn as even.

Say with them what blood-bench says: one workload on one machine, and not a general ranking of languages.
For stream validation and token scan it also says the C is a straightforward port and not hand-tuned; it does
not say that for checksum, so neither does the kit (`c_port` in `RECEIPTS`). When a newer receipt replaces this one, rebuild the
quote card from `BENCH` in `source/build.py` and the loops from `RECEIPTS` in `source/loops.py` (it checks the
two agree). Every printed figure is derived from them. The condition and caveat words (runs, input, rounds,
identical outputs, process start, the hardware line on the quote card) are written to match the receipts and
blood-bench's README: check them too when a receipt changes.

## Using it on GitHub

**Org picture:** use `logo/png/bob-avatar-padded.png` (1600 px). X builds the link card for the org's GitHub
page from the org picture and crops it wide (seen on X, 29 Dec 2026), and the full-bleed
`bob-avatar` lost its chevron tips there. A site that shares the org can carry `github/png/bob-share-card.png`
as its page image.

**Social preview:** repo Settings → General → Social preview → upload `github/png/social-preview-<repo>.png`.
For a new repo, copy `github/social-preview-template.svg`, change the name and description, and export at 1280×640.

**README banner**, switching with the reader's theme:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="<brand>/github/png/readme-banner-dark.png">
  <img alt="BoB · Build on Blood" src="<brand>/github/png/readme-banner-light.png" width="100%">
</picture>
```

**Badges:**

```markdown
![written in Blood](<brand>/badges/written-in-blood.svg)
![caps: none](<brand>/badges/caps-none.svg)
[![Sealed in Blood](<brand>/badges/sealed-in-blood.svg)](<link to the release's receipt>)
```

`caps-none` is the style for a capability badge, and it is a claim too: link it to the tool's manifest. For a
tool with capabilities, make one with the same style and its real list; `source/build.py` has `badge()`.

## Licences

Artwork: under the licence of the repo it is placed in (all build-on-blood repos are MIT today). The marks
note and the font notices are in `NOTICES.md`.
