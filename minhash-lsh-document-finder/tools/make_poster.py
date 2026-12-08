import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = Path(__file__).resolve().parents[1]
R = json.load(open(ROOT / "results.json")); SC = {x["n"]: x for x in R["scale"]}
BG, INK, YEL, TEAL, MUTE, CARD = (RGBColor.from_string(c) for c in ["FFF8E0", "161718", "FFD84D", "0E9F8E", "6B6650", "FFFCEE"])
F, FB = "Segoe UI", "Segoe UI Semibold"; FIG = str(ROOT / "figs") + "/"
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(11.69), Inches(16.54)
s = prs.slides.add_slide(prs.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb = BG


def box(x, y, w, h, fill=CARD, line=INK, rad=0.05, lw=2):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)); sh.adjustments[0] = rad
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None: sh.line.fill.background()
    else: sh.line.color.rgb = line; sh.line.width = Pt(lw)
    sh.shadow.inherit = False


def text(x, y, w, h, t, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT, italic=False, gap=4):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    for i, ln in enumerate(t if isinstance(t, list) else [t]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align; p.space_after = Pt(gap)
        r = p.add_run(); r.text = ln; r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
        r.font.color.rgb = color; r.font.name = FB if bold else F


def head(x, y, t, w=3.4):
    text(x, y, w, 0.5, t, 22, True)


def pic(name, x, y, w=None, h=None):
    s.shapes.add_picture(FIG + name, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)


# header
box(0, 0, 11.69, 2.75, INK, None, 0)
text(0.5, 0.2, 4, 0.4, "✺ minhash.lsh", 16, True, YEL)
text(0.5, 0.6, 10.7, 1.2, ["finding the most similar documents,", "without comparing every pair."], 36, True, BG, gap=0)
text(0.5, 1.82, 10.7, 0.4, "Near-duplicate detection with MinHash and Locality-Sensitive Hashing, written from scratch", 14, color=YEL)
text(0.5, 2.15, 10.9, 0.4, "Pranav Aggarwal (1RV25CS127)  ·  Pavan Shenoy P (1RV25CS123)  ·  Riya Mehta (1RV25CS148)", 14, True, BG)
text(0.5, 2.4, 10.9, 0.3, "Dept. of CSE, RV College of Engineering, Bengaluru  ·  Data Structures & Algorithms EL  ·  2025-26", 10.5, color=YEL)

# problem + approach
box(0.4, 2.95, 5.4, 2.0); text(0.6, 3.0, 5.0, 0.5, "the problem", 20, True)
text(0.6, 3.5, 5.0, 1.5, ["Brute force compares every pair: n(n-1)/2.", "1,000 docs = 499,500 comparisons; 2,000 docs = 1,999,000.", "Quadratic growth: it cannot scale."], 13.5, gap=3)
box(5.9, 2.95, 5.4, 2.0, INK); text(6.1, 3.0, 5.0, 0.5, "our approach", 20, True, YEL)
text(6.1, 3.5, 5.0, 1.5, ["1. shrink each document to a MinHash fingerprint", "2. LSH buckets bring look-alikes together", "3. exact Jaccard only on the few candidates"], 13.5, color=BG, gap=3)

# pipeline
pic("pipeline.png", 0.9, 5.1, w=9.9)

# concept cards
cards = [("1 · shingles + jaccard", ["Split text into overlapping k-word groups: each document is a set.", "J(A,B) = |A∩B| / |A∪B|", "Two reworded sentences share 2 of 10 shingles: J = 0.20."]),
         ("2 · minhash", ["h_i(x) = (a·x + b) mod p", "Keep the minimum over all shingles, for each of h = 100 functions.", "P(match) = J(A,B): equal entries estimate similarity."]),
         ("3 · lsh banding", ["Cut the signature into b bands of r rows; hash each band into a bucket.", "Shared bucket = candidate pair.", "P(candidate) = 1 − (1 − s^r)^b"])]
for i, (h_, t) in enumerate(cards):
    x = 0.4 + i * 3.65; box(x, 7.15, 3.55, 2.55); text(x + 0.15, 7.22, 3.3, 0.5, h_, 16, True, TEAL); text(x + 0.15, 7.72, 3.3, 2.0, t, 12.5, gap=5)

# results charts
text(0.4, 9.85, 10, 0.5, "results: 100 to 2,000 synthetic documents (k=2, h=100, b=20, r=5)", 18, True)
for i, (n, cap) in enumerate([("comparisons.png", "exact comparisons (log scale)"), ("time.png", "running time (ms)"), ("params.png", "b / r trade-off (500 docs)")]):
    x = 0.4 + i * 3.65; box(x, 10.4, 3.55, 2.5); pic(n, x + 0.05, 10.45, w=3.45)
    text(x + 0.1, 12.5, 3.4, 0.4, cap, 10, color=MUTE, align=PP_ALIGN.CENTER)
rows = [("docs", "brute pairs", "LSH cand.", "saved", "speed-up", "recall ≥80%")] + [(f"{n:,}", f"{SC[n]['total']:,}", str(SC[n]['candidates']), f"{SC[n]['saved']*100:.2f}%", f"{SC[n]['speedup']:.1f}x", f"{SC[n]['recall80']*100:.0f}%") for n in (500, 1000, 2000)]
box(0.4, 13.0, 10.9, 1.45)
for ri, row in enumerate(rows):
    for ci, v in enumerate(row):
        text(0.55 + ci * 1.8, 13.05 + ri * 0.33, 1.8, 0.35, v, 12, ri == 0 or ci == 4, TEAL if (ci == 4 and ri) else INK)

# dashboard + conclusion
box(0.4, 14.55, 4.3, 1.8); pic("shot_candidates.png", 0.45, 14.6, h=1.7)
text(2.7, 14.7, 1.95, 1.6, ["animated dashboard", "shingles → signatures → bands → buckets → graph"], 10.5, color=MUTE)
box(4.8, 14.55, 6.5, 1.8, INK)
text(5.0, 14.6, 6.1, 0.4, "conclusion", 16, True, YEL)
text(5.0, 15.0, 6.1, 1.4, [f"{SC[2000]['candidates']} candidate pairs instead of {SC[2000]['total']:,}; {SC[2000]['speedup']:.1f}x faster at 2,000 docs.",
                           "Finds 100% of pairs with similarity ≥ 80%; 14/14 tests pass.", "b and r tune the recall / precision trade-off."], 11, color=BG, gap=2)

prs.save(ROOT / "Project_Poster_A3.pptx")
print("poster ok")
