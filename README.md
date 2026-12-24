# year-in-print

**One number a day becomes a 12-page book in Adobe InDesign.** Write down rainfall, kilometres or anything else once a day. Bring a year of those numbers, your text and a set of colours, and you get a designed A4 report. The text, styles, colours and charts stay editable in InDesign.

| `examples/rain`: a rain station, in Indonesian |
|---|
| ![All pages of the rain book](docs/rain.png) |
| **`examples/running`: a running log, in English** |
| ![All pages of the running book](docs/running.png) |

Both books come from the same script. Only the data, text, colours and picture pattern differ. The institutions and the data are fictional.

## What the data draws

- **Cover:** one line per active day, hung from the top edge. A gap of a week or more gets a label.
- **Months:** twelve bars. The six quietest months take the accent colour.
- **Every day:** one circle per day across a full spread. The more there was, the bigger the circle.
- **Three kinds of day:** counts for low, middle and high days, split at two thresholds you choose.
- **Pictures:** rain on water (`ripple`) or map lines (`contour`), drawn by code in your colours. You can use your own photos instead.

## Requirements

- macOS with Adobe InDesign. Built and tested with InDesign 2027 only.
- Python 3.10 or newer.
- Optional: `brew install poppler` for preview images and extra PDF checks.

## Usage

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python build.py examples/rain
```

The book lands in `examples/rain/out/`: `report.indd`, `report.idml`, `report.pdf` and a `preview/` folder.

### Make your own

Copy an example folder and change three files:

| File | What goes in |
|---|---|
| `data.csv` | Columns `date,value`, one row for every day of one calendar year. Write `0` only when the value really was 0. |
| `content.json` | All text, the language for months and numbers (`en` or `id`), the two thresholds and the picture pattern. |
| `theme.json` | Nine colours. White text sits on `primary` and `accent`, so keep both fairly dark. |

See the numbers before you write the text:

```bash
.venv/bin/python build.py examples/rain --facts
```

Every name in that list works in `content.json`. `"{top6}"` becomes `89`, so the text follows the data when the data changes. Words you type yourself, such as month names in a sentence, do not.

To use photos, put any of `opener.jpg`, `contents.jpg`, `low.jpg`, `mid.jpg` and `high.jpg` in an `images/` folder beside `data.csv`.

## What it checks

- Missing days, repeated dates, negative values, unknown `{words}` and invalid colours stop the build before InDesign opens.
- Text that does not fit, missing fonts and pictures under 150 ppi are reported as `FAIL`, each with its cause.
- If you edited `report.indd` by hand, the next build keeps your version as `report-edited-<time>.indd`.
- If `report.indd` is open, the build stops and leaves it alone.

```bash
.venv/bin/python -m unittest discover -s tests
```

## Limits

- One layout: 12 pages, A4 portrait, one year of daily values.
- Colours are RGB. The document has a 3 mm bleed, but the exported PDF is for screens. For print, convert the colours and export from InDesign with your printer's settings.
- The checks cannot judge taste. Look at every page before you share it.

## Use it with an AI agent

`SKILL.md` tells a coding agent such as Claude Code how to go from a CSV to a checked book.

## Licence

Code: MIT. Fonts: Bodoni Moda and Schibsted Grotesk, SIL Open Font License, with licence texts in `kit/fonts/`.
