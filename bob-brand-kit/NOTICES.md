# Notices

## Fonts used in the artwork

All text in the SVG and PNG files is converted to outlines, so no font file is needed to show them. The two exceptions are the `*-template.svg` files, which keep live text so it can be edited. Install the two fonts before you edit them. The font files themselves are not included in this kit.

| Font | Used for | License | Copyright | Get it |
| --- | --- | --- | --- | --- |
| Manrope (Regular 400, Bold 700) | Wordmark, headlines, body | SIL Open Font License 1.1 | Copyright 2018 The Manrope Project Authors | https://github.com/googlefonts/manrope or https://fonts.google.com/specimen/Manrope |
| Noto Sans Mono (Regular 400) | Code, figures, receipts | SIL Open Font License 1.1 | Copyright 2010, 2012–2020 Google Inc.; 2015–2020 Google LLC | https://fonts.google.com/noto/specimen/Noto+Sans+Mono |

The SIL Open Font License 1.1 allows these fonts to be used in artwork of any kind, including commercial artwork. See https://openfontlicense.org.

## Artwork

The marks, the seal, the badges and the templates in this kit were drawn for Build on Blood (BoB). They are released under the license of the repository that holds this kit. Every build-on-blood repository listed MIT on 25 Dec 2026 (GitHub's license field).

**Marks (proposed, for the maintainers to confirm):** whatever license the files carry, the BoB name, the chevron mark (`< >` holding a diamond) and the Sealed in Blood seal and badge may not be used to suggest endorsement by BoB, or that a verification passed when it did not.

## Benchmark figures

The figures in `social/` and `announce/` are rounded from the medians in blood-bench, evidence class MEASURED (one decimal under 100 ms, else whole ms, half-up): `results/stream_validate_bench-x86_64-20261225.json` (61.467, 69.073, 704.287 and 4,501.620 ms), and for `bob-more-receipts` `results/token_scan_bench-x86_64-20261225.json` (33.059, 51.220, 1,124.425, 2,161.533 ms) and `results/checksum_bench-x86_64-20261225.json` (23.715, 23.428, 1,501.574 ms), in https://github.com/build-on-blood/blood-bench. They describe one workload on one machine (Intel Xeon, 8 logical CPUs, Linux 6.12, x86_64), include process startup, and are not a general language ranking.
