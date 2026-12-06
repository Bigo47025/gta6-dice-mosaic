#!/usr/bin/env python3
"""Dice-mosaic blueprint generator.
Usage: python3 make_dice_mosaic.py [reference.png] [--cols 80 --rows 125]
Outputs (in ./out): preview PNG, blueprint PDF, grid CSV, counts.
Tone map (dark->light), 12 levels:  B1 B2 B3 B4 B5 B6 W6 W5 W4 W3 W2 W1
  B# = black die, # white pips showing; W# = white die, # black pips showing.
Saturated (logo) cells become coloured dice: BL blue, PU purple, PK pink, RD red, OR orange.
"""
import sys, csv, colorsys, argparse, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ap = argparse.ArgumentParser()
ap.add_argument("ref", nargs="?", default="data/reference_crop.png")
ap.add_argument("--cols", type=int, default=80)
ap.add_argument("--rows", type=int, default=125)
ap.add_argument("--mode", choices=["bw12", "black6"], default="bw12")
ap.add_argument("--tag", default="")
ap.add_argument("--no-color", action="store_true")
a = ap.parse_args()
COLS, ROWS = a.cols, a.rows
os.makedirs("out", exist_ok=True)
tag = a.tag or a.mode

img = Image.open(a.ref).convert("RGB")
# fit to grid aspect (centre-crop)
W, H = img.size
t = COLS / ROWS
if W / H > t:
    nw = int(H * t); img = img.crop(((W - nw) // 2, 0, (W - nw) // 2 + nw, H))
else:
    nh = int(W / t); img = img.crop((0, (H - nh) // 2, W, (H - nh) // 2 + nh))
big = img.resize((COLS * 4, ROWS * 4), Image.LANCZOS).filter(ImageFilter.GaussianBlur(2.2))
small = big.resize((COLS, ROWS), Image.BOX)
rgb = np.asarray(small).astype(float) / 255
g0 = np.asarray(small.convert("L")).astype(float) / 255
lo, hi = np.percentile(g0, 2), np.percentile(g0, 99.7)
gray = np.clip((g0 - lo) / (hi - lo), 0, 1) ** 1.0
# local contrast boost (unsharp) to bring out facial detail
bl = np.asarray(Image.fromarray((gray * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(6))).astype(float) / 255
gray = np.clip(gray + 0.35 * (gray - bl), 0, 1)
raw_lum = np.asarray(img.resize((COLS, ROWS), Image.BOX).convert("L")).astype(float) / 255

# colour detection (logo)
COLORS = {"BL": (0.62, "Blue"), "PU": (0.77, "Purple"), "PK": (0.90, "Pink"), "RD": (0.99, "Red"), "OR": (0.04, "Orange")}
cell_color = [[None] * COLS for _ in range(ROWS)]
if not a.no_color:
    for y in range(ROWS):
        for x in range(COLS):
            r, g, b = rgb[y, x]
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            if s > 0.45 and v > 0.35:
                best = min(COLORS, key=lambda k: min(abs(h - COLORS[k][0]), 1 - abs(h - COLORS[k][0])))
                cell_color[y][x] = best

# logo bounding box -> bright cells inside become white dice (outline)
logo_white = np.zeros((ROWS, COLS), bool)
ys = [y for y in range(ROWS) for x in range(COLS) if cell_color[y][x]]
xs = [x for y in range(ROWS) for x in range(COLS) if cell_color[y][x]]
if ys:
    y0, y1, x0, x1 = min(ys) - 2, max(ys) + 2, min(xs) - 2, max(xs) + 2
    for y in range(max(0, y0), min(ROWS, y1 + 1)):
        for x in range(max(0, x0), min(COLS, x1 + 1)):
            if not cell_color[y][x] and raw_lum[y, x] > 0.55:
                logo_white[y, x] = True
if a.mode == "bw12":
    LEVELS = ["B1", "B2", "B3", "B4", "B5", "B6", "W6", "W5", "W4", "W3", "W2", "W1"]
else:
    LEVELS = ["B1", "B2", "B3", "B4", "B5", "B6"]
n = len(LEVELS)
def _lum(code, S=16):
    P = {1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)], 4: [(0, 0), (2, 0), (0, 2), (2, 2)],
         5: [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)], 6: [(0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2)]}
    im = Image.new("L", (S, S), 28 if code[0] == "B" else 240); dd = ImageDraw.Draw(im)
    r = S / 11
    for px, py in P[int(code[1])]:
        cx = S * (0.26 + 0.24 * px); cy = S * (0.26 + 0.24 * py)
        dd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=235 if code[0] == "B" else 25)
    return np.asarray(im).mean() / 255
_L = np.array([_lum(k) for k in LEVELS])
_Ln = (_L - _L.min()) / (_L.max() - _L.min())
# blend linear tone with rank (histogram) tone so mid-tones use all 12 dice types
_rank = gray.ravel().argsort().argsort().reshape(gray.shape) / (gray.size - 1)
_t = 0.55 * _rank + 0.45 * gray
idx = np.abs(_t[..., None] - np.linspace(0, 1, n)[None, None, :]).argmin(-1)
grid = [[(cell_color[y][x] if cell_color[y][x] else (LEVELS[-1] if logo_white[y, x] else LEVELS[idx[y, x]])) for x in range(COLS)] for y in range(ROWS)]

# ---- CSV
with open(f"out/grid_{tag}.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["row\\col"] + [c + 1 for c in range(COLS)])
    for y in range(ROWS):
        w.writerow([y + 1] + grid[y])

# ---- counts
from collections import Counter
cnt = Counter(c for row in grid for c in row)
tot = sum(cnt.values())
black = sum(v for k, v in cnt.items() if k.startswith("B") and k[1:].isdigit())
white = sum(v for k, v in cnt.items() if k.startswith("W"))
colored = sum(v for k, v in cnt.items() if k in COLORS)
with open(f"out/counts_{tag}.txt", "w") as f:
    f.write(f"Grid {COLS}x{ROWS} = {tot} dice\n")
    for k in LEVELS + list(COLORS):
        f.write(f"{k}: {cnt.get(k, 0)}\n")
    f.write(f"BLACK total: {black}\nWHITE total: {white}\nCOLORED total: {colored}\n")
print(open(f"out/counts_{tag}.txt").read())

# ---- preview render
PIPS = {1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)], 4: [(0, 0), (2, 0), (0, 2), (2, 2)],
        5: [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)], 6: [(0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2)]}
CRGB = {"BL": (40, 90, 220), "PU": (130, 60, 190), "PK": (225, 50, 150), "RD": (225, 40, 60), "OR": (250, 120, 30)}
def draw_die(d, x0, y0, S, code):
    if code in CRGB:
        body, pip, face = CRGB[code], (255, 255, 255), 1
    elif code[0] == "B":
        body, pip, face = (22, 22, 24), (245, 245, 245), int(code[1])
    else:
        body, pip, face = (245, 245, 240), (20, 20, 20), int(code[1])
    d.rounded_rectangle([x0, y0, x0 + S - 1, y0 + S - 1], radius=max(1, S // 6), fill=body, outline=(70, 70, 70) if code[0] != "W" else (150, 150, 150))
    r = max(1, S // 11)
    for px, py in PIPS[face]:
        cx = x0 + S * (0.26 + 0.24 * px); cy = y0 + S * (0.26 + 0.24 * py)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pip)
S = 14
pv = Image.new("RGB", (COLS * S, ROWS * S), (60, 40, 20))
d = ImageDraw.Draw(pv)
for y in range(ROWS):
    for x in range(COLS):
        draw_die(d, x * S, y * S, S, grid[y][x])
pv.save(f"out/preview_{tag}.png")
# side-by-side with reference
ref_small = img.resize((pv.width // 2, pv.height // 2))
sb = Image.new("RGB", (pv.width // 2 * 2, pv.height // 2), "white")
sb.paste(ref_small, (0, 0)); sb.paste(pv.resize((pv.width // 2, pv.height // 2), Image.LANCZOS), (pv.width // 2, 0))
sb.save(f"out/compare_{tag}.png")

if a.mode != "bw12":
    sys.exit()

# ---- PDF blueprint
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
BS = 10
bx, by = (COLS + BS - 1) // BS, (ROWS + BS - 1) // BS
c = canvas.Canvas(f"out/blueprint_{tag}.pdf", pagesize=letter)
PW, PH = letter
c.setFont("Helvetica-Bold", 20); c.drawString(40, PH - 50, "GTA VI dice mosaic - build blueprint")
c.setFont("Helvetica", 10)
lines = [f"Grid: {COLS} wide x {ROWS} tall = {tot:,} dice. Sections of {BS}x{BS} dice: {bx} across x {by} down = {bx*by} sections.",
         "Section number = row-of-sections (A..) + column-of-sections (1..), e.g. C5 = 3rd band down, 5th section across.",
         "Work top-left to bottom-right. Cell text: B#=black die with # white pips up; W#=white die with # black pips up;",
         "BL/PU/PK/RD/OR = coloured die (blue/purple/pink/red/orange; any face up) for the VI logo.",
         "Tone order dark->light: B1 B2 B3 B4 B5 B6 W6 W5 W4 W3 W2 W1.  Orient every die so pips are upright/consistent."]
yy = PH - 75
for l in lines: c.drawString(40, yy, l); yy -= 14
# legend + counts
yy -= 10; c.setFont("Helvetica-Bold", 12); c.drawString(40, yy, "Legend & counts"); yy -= 8
sz = 24
for i, k in enumerate(LEVELS + list(COLORS)):
    col, row = i % 6, i // 6
    x0 = 40 + col * 90; y0 = yy - 30 - row * 60
    cv = c
    code = k
    if code in CRGB: cv.setFillColorRGB(*[v / 255 for v in CRGB[code]])
    elif code[0] == "B": cv.setFillColorRGB(.09, .09, .1)
    else: cv.setFillColorRGB(.97, .97, .95)
    cv.setStrokeColorRGB(.4, .4, .4); cv.roundRect(x0, y0, sz, sz, 3, fill=1, stroke=1)
    face = 1 if code in CRGB else int(code[1])
    pipc = (0, 0, 0) if code[0] == "W" else (1, 1, 1)
    cv.setFillColorRGB(*pipc)
    for px, py in PIPS[face]:
        cv.circle(x0 + sz * (0.25 + 0.25 * px), y0 + sz * (0.75 - 0.25 * py), 1.8, fill=1, stroke=0)
    cv.setFillColorRGB(0, 0, 0); cv.setFont("Helvetica-Bold", 9); cv.drawString(x0 + sz + 5, y0 + 14, k)
    cv.setFont("Helvetica", 9); cv.drawString(x0 + sz + 5, y0 + 3, f"{cnt.get(k,0):,}")
yy -= 30 + 3 * 60
c.setFont("Helvetica-Bold", 11)
c.drawString(40, yy, f"Totals:  black dice {black:,}   white dice {white:,}   coloured dice {colored:,}   all {tot:,}")
yy -= 18
c.setFont("Helvetica", 9)
c.drawString(40, yy, "Buy ~3% spares of each colour (chipped/misprinted dice). Finished size: see README / report (12mm: 37.8 x 59.1 in; 16mm: 50.4 x 78.7 in).")
c.showPage()
c.setFont('Helvetica-Bold', 14); c.drawString(40, PH - 40, 'Section map (find your section letter+number here)')
yy = PH - 50
mw = 420; cellw = mw / bx; cellh = cellw * 1.0
top = yy - 10
# draw thumbnail of preview with section grid
thumb = pv.resize((int(mw), int(mw * ROWS / COLS)))
thumb.save("out/_thumb.png")
c.drawImage("out/_thumb.png", 40, top - thumb.height, thumb.width, thumb.height)
for i in range(bx + 1):
    c.setStrokeColorRGB(1, .2, .2); c.setLineWidth(.4); c.line(40 + i * mw / bx, top, 40 + i * mw / bx, top - thumb.height)
for j in range(by + 1):
    yy2 = top - min(j * BS, ROWS) * thumb.height / ROWS
    c.line(40, yy2, 40 + mw, yy2)
c.setFont("Helvetica-Bold", 8)
for j in range(by):
    for i in range(bx):
        c.setFillColorRGB(1, 1, .3)
        c.drawString(40 + i * mw / bx + 1.5, top - j * BS * thumb.height / ROWS - 7, f"{chr(65+j)}{i+1}")
c.showPage()

cs = 46   # cell size pts
ox = (PW - cs * BS) / 2
for j in range(by):
    for i in range(bx):
        c.setFont("Helvetica-Bold", 16)
        name = f"{chr(65+j)}{i+1}"
        c.drawString(ox, PH - 45, f"Section {name}")
        c.setFont("Helvetica", 9)
        x_lo, y_lo = i * BS + 1, j * BS + 1
        c.drawString(ox, PH - 60, f"Dice columns {x_lo}-{min((i+1)*BS,COLS)}, rows {y_lo}-{min((j+1)*BS,ROWS)}   (page {j*bx+i+1} of {bx*by})")
        # mini-map
        mmx, mmy, mmw = PW - ox - 60, PH - 38, 60
        mmh = mmw * ROWS / COLS
        c.setStrokeColorRGB(.3, .3, .3); c.setLineWidth(.5); c.rect(mmx, mmy - mmh, mmw, mmh)
        c.setFillColorRGB(1, .2, .2)
        c.rect(mmx + i * BS * mmw / COLS, mmy - min((j + 1) * BS, ROWS) * mmh / ROWS, BS * mmw / COLS, (min((j+1)*BS,ROWS) - j*BS) * mmh / ROWS, fill=1, stroke=0)
        gy0 = PH - 90
        for yy_ in range(BS):
            gy = j * BS + yy_
            if gy >= ROWS: break
            for xx_ in range(BS):
                gx = i * BS + xx_
                if gx >= COLS: break
                code = grid[gy][gx]
                x0 = ox + xx_ * cs; y0 = gy0 - (yy_ + 1) * cs
                if code in CRGB: c.setFillColorRGB(*[v / 255 for v in CRGB[code]])
                elif code[0] == "B": c.setFillColorRGB(.12, .12, .13)
                else: c.setFillColorRGB(.97, .97, .95)
                c.setStrokeColorRGB(.55, .55, .55); c.setLineWidth(.5)
                c.rect(x0, y0, cs, cs, fill=1, stroke=1)
                face = 1 if code in CRGB else int(code[1])
                c.setFillColorRGB(*((0, 0, 0) if code[0] == "W" else (1, 1, 1)))
                for px, py in PIPS[face]:
                    c.circle(x0 + cs * (0.22 + 0.28 * px), y0 + cs * (0.86 - 0.2 * py), 2.4, fill=1, stroke=0)
                # label (small, corner)
                c.setFont("Helvetica-Bold", 9)
                c.setFillColorRGB(*((.85, .85, .85) if code[0] != "W" else (.25, .25, .25)))
                c.drawCentredString(x0 + cs / 2, y0 + 3, code)
        # axis labels
        c.setFont("Helvetica", 7); c.setFillColorRGB(0, 0, 0)
        for xx_ in range(BS):
            if i * BS + xx_ < COLS: c.drawCentredString(ox + xx_ * cs + cs / 2, gy0 + 3, str(i * BS + xx_ + 1))
        for yy_ in range(BS):
            if j * BS + yy_ < ROWS: c.drawRightString(ox - 3, gy0 - yy_ * cs - cs / 2, str(j * BS + yy_ + 1))
        # section counts
        sc = Counter(grid[gy][gx] for gy in range(j*BS, min((j+1)*BS, ROWS)) for gx in range(i*BS, min((i+1)*BS, COLS)))
        c.setFont("Helvetica", 8)
        c.drawString(ox, 40, "This section: " + "  ".join(f"{k}x{v}" for k, v in sorted(sc.items())))
        c.showPage()
c.save()
print("pdf pages", bx * by + 1)
