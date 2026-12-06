<div align="center">

<a href="examples/preview_bw12.png"><img src="examples/preview_bw12.png" alt="GTA VI Dice Mosaic screenshot" width="360"></a>

# GTA VI Dice Mosaic

**Turns a reference image into a 10,000-die mosaic with a preview, counts and a 106-page build blueprint.**

<img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white">
<img alt="Pillow" src="https://img.shields.io/badge/Pillow-3776AB?style=for-the-badge">
<a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/License-MIT-3fb950?style=for-the-badge"></a>

</div>

Turn a reference image into a 10,000-die mosaic: a preview of every face, a cell-by-cell grid, dice counts, and a 106-page build blueprint.

This is a fan project. Grand Theft Auto and GTA VI art belong to [Rockstar Games](https://www.rockstargames.com/). The layout was inspired by a dice-art reel from [@diceideas](https://www.instagram.com/diceideas/) on Instagram.

**Prefer your browser?** Try [Dice Mosaic Studio](https://bigo47025.github.io/dice-mosaic-studio/) ([source](https://github.com/Bigo47025/dice-mosaic-studio)): upload any photo, pick a grid and die size, and get a live preview, counts, size, rough cost and a CSV, with no install.

## Screenshots

The script starts from a cropped still of the finished piece and maps each cell to a die face.

<div align="center">

![Side-by-side comparison of the reference crop and the 12-tone dice mosaic](examples/compare_bw12.png)

</div>

A second mode, `black6`, uses only black dice (plus the colored logo). It is closer in spirit to the original reel, which was built mostly from black dice with white pips.

<div align="center">

<img src="examples/preview_black6.png" alt="Black-only six-tone dice mosaic preview" width="420">

</div>

## How it works

1. The reference image is center-cropped to the grid aspect ratio, then downsampled to **80 columns by 125 rows**.
2. Tone is stretched and given a local contrast boost so faces hold up at die scale.
3. Each cell is mapped to a die:
   - **`bw12` (default)** — 12 tones, dark to light: black dice `B1`–`B6` (white pips), then white dice `W6`–`W1` (black pips).
   - **`black6`** — six black-die tones only, closer to the original piece.
4. Saturated cells in the VI logo become colored dice: blue (`BL`), purple (`PU`), pink (`PK`), red (`RD`), and orange (`OR`).
5. The run writes a preview PNG, a before/after compare PNG, a grid CSV, a count file, and — for `bw12` — a sectioned blueprint PDF.

The included reference (`data/reference_crop.png`) is a small crop from the reel, so it is meant for a first-pass blueprint, not a museum-grade source.

### Dice counts

**`bw12` design**, with about 3% spares for breakage and color matching:

| Die | Face codes | Count | With 3% spare |
| --- | --- | ---: | ---: |
| Black | B1–B6 | 6,480 | 6,675 |
| White | W1–W6 | 3,213 | 3,309 |
| Colored | BL, PU, PK, RD, OR | 307 | 316 |
| **Total** | | **10,000** | |

Face-by-face for `bw12`:

| Code | Count | Code | Count | Code | Count |
| --- | ---: | --- | ---: | --- | ---: |
| B1 | 661 | B2 | 964 | B3 | 1,117 |
| B4 | 1,291 | B5 | 1,280 | B6 | 1,167 |
| W6 | 1,091 | W5 | 979 | W4 | 654 |
| W3 | 255 | W2 | 34 | W1 | 200 |
| BL | 111 | PU | 3 | PK | 92 |
| RD | 46 | OR | 55 | | |

`black6` uses the same 307 colored dice and 9,693 black dice (no white).

### Build sizes

The mosaic is 80 × 125 dice. Add about 1/16 in of gap per die if you space them.

| Die size | Width × height |
| --- | --- |
| 12 mm | 37.8 × 59.1 in (96 × 150 cm) |
| 16 mm | 50.4 × 78.7 in (128 × 200 cm) |

### Estimated cost (as of Dec 2026)

Prices move, and shipping and tax are extra. These are ballpark figures checked in early December 2026, not a quote.

| Option | Approach | Dice (est.) | Board, glue, frame (est.) |
| --- | --- | --- | --- |
| A. Budget 12 mm | Factory black/white dice (color must be requested) plus a couple of 12 mm colored packs | $420–$620 | ~$152 |
| B. Value 16 mm, U.S. | Mixed U.S. retail packs (or all from one shop, closer to $1,253) | ~$993 | ~$246 |
| C. Nicer 12 mm, U.S. | Chessex-style 12 mm through a U.S. retailer | ~$2,682 | ~$152 |

Treat the table as a planning range, not a quote.

## Tech

- Python
- Pillow

## Run locally

```sh
git clone https://github.com/Bigo47025/gta6-dice-mosaic.git
cd gta6-dice-mosaic
```

### Usage

```bash
python3 -m pip install -r requirements.txt
python3 make_dice_mosaic.py data/reference_crop.png
python3 make_dice_mosaic.py data/reference_crop.png --mode black6
```

Optional flags: `--cols`, `--rows`, `--tag`, and `--no-color`.

Outputs land in `out/` (git-ignored). The sample outputs committed to this repo are in [`examples/`](examples/):

| File | What you get |
| --- | --- |
| `preview_bw12.png` / `preview_black6.png` | Full mosaic preview |
| `compare_bw12.png` / `compare_black6.png` | Reference beside the mosaic |
| `grid_bw12.csv` / `grid_black6.csv` | One cell per die, for the build |
| `counts_bw12.txt` / `counts_black6.txt` | Face-by-face totals |
| `blueprint_bw12.pdf` | 106 pages: info, section map, and 104 sheets of 10 × 10 |

## Project structure

```text
gta6-dice-mosaic/
├── data/  # data files the app reads
│   └── reference_crop.png
├── docs/
│   └── social-preview.png  # 1280×640 link preview image
├── examples/  (9 files)
├── LICENSE  # MIT
├── make_dice_mosaic.py
├── README.md
└── requirements.txt
```

## Credits and sources

### License and credits

Code and original project files are under the [MIT License](LICENSE).

- Inspiration: a dice-art reel by [@diceideas](https://www.instagram.com/diceideas/) on Instagram.
- Grand Theft Auto, GTA VI, and the key art of Jason and Lucia are the property of Rockstar Games. This repository is an unofficial fan project and is not affiliated with or endorsed by Rockstar Games.

## License

Released under the [MIT License](LICENSE).
