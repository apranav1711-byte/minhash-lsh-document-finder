import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT = Path(__file__).resolve().parents[1]
R = json.load(open(ROOT / "results.json")); SC = {x["n"]: x for x in R["scale"]}
BG, INK, YEL, TEAL, MUTE, CARD = (RGBColor.from_string(c) for c in ["FFF8E0", "161718", "FFD84D", "0E9F8E", "6B6650", "FFFCEE"])
F = "Segoe UI"; FB = "Segoe UI Semibold"
FIG = str(ROOT / "figs") + "/"
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BL = prs.slide_layouts[6]
TEAM = "Pranav Aggarwal (1RV25CS127)  |  Pavan Shenoy P (1RV25CS123)  |  Riya Mehta (1RV25CS148)"


def box(s, x, y, w, h, fill=CARD, line=INK, rad=0.08, lw=1.5):
    sh = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = rad
    if fill is None: sh.fill.background()
    else: sh.fill.solid(); sh.fill.fore_color.rgb = fill
    if line is None: sh.line.fill.background()
    else: sh.line.color.rgb = line; sh.line.width = Pt(lw)
    sh.shadow.inherit = False
    return sh


def text(s, x, y, w, h, t, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, italic=False, font=None):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    tf.vertical_anchor = anchor; tf.margin_left = tf.margin_right = Inches(0.05)
    lines = t if isinstance(t, list) else [t]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        r = p.add_run(); r.text = ln; r.font.size = Pt(size); r.font.bold = bold; r.font.italic = italic
        r.font.color.rgb = color; r.font.name = font or (FB if bold else F)
    return tb


def bullets(s, x, y, w, h, items, size=18, gap=8):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(gap)
        if isinstance(it, tuple):
            r = p.add_run(); r.text = "\u25cf  " + it[0]; r.font.bold = True; r.font.name = FB
            r2 = p.add_run(); r2.text = " " + it[1]; r2.font.name = F
            for rr in (r, r2): rr.font.size = Pt(size); rr.font.color.rgb = INK
        else:
            r = p.add_run(); r.text = "\u25cf  " + it; r.font.size = Pt(size); r.font.color.rgb = INK; r.font.name = F
    return tb


def slide(title, accent=None, notes=""):
    s = prs.slides.add_slide(BL); s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    text(s, 0.6, 0.35, 11.5, 0.9, title, 34, True)
    if accent:
        text(s, 0.6, 1.1, 11, 0.4, accent, 15, color=MUTE)
    text(s, 0.6, 7.05, 9, 0.3, "minhash + lsh near-duplicate finder  |  DSA EL project", 10, color=MUTE)
    n = len(prs.slides); text(s, 12.2, 7.05, 0.6, 0.3, str(n), 10, color=MUTE, align=PP_ALIGN.RIGHT)
    if notes: s.notes_slide.notes_text_frame.text = notes
    return s


def pill(s, x, y, w, t, fill=INK, col=BG, size=13):
    b = box(s, x, y, w, 0.42, fill, INK, 0.5); tf = b.text_frame; tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = t
    r.font.size = Pt(size); r.font.bold = True; r.font.color.rgb = col; r.font.name = FB; tf.vertical_anchor = MSO_ANCHOR.MIDDLE


def pic(s, name, x, y, w=None, h=None):
    return s.shapes.add_picture(FIG + name, Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)


# 1 title
s = prs.slides.add_slide(BL); s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
text(s, 0.8, 0.7, 6, 0.4, "\u273a minhash.lsh", 20, True)
text(s, 0.8, 1.9, 11.5, 2.2, ["finding the most", "similar documents."], 60, True)
text(s, 0.8, 4.35, 11.5, 0.8, "Near-duplicate detection using MinHash and Locality-Sensitive Hashing, written from scratch", 20, color=MUTE)
pill(s, 0.8, 5.35, 4.3, "Data Structures & Algorithms - EL Project", INK, BG, 13)
text(s, 0.8, 6.15, 12, 0.4, TEAM, 14)
text(s, 0.8, 6.55, 12, 0.4, "RV College of Engineering, Bengaluru  |  Department of CSE  |  2025-2026", 12, color=MUTE)
s.notes_slide.notes_text_frame.text = "Introduce the team and the one-line goal: find documents that are almost the same without comparing every pair."

# 2 problem
s = slide("the problem", "why comparing every pair does not scale",
          "Brute force compares every pair: n(n-1)/2. 1000 docs = 499,500 comparisons, 2000 docs = about 2 million. Each comparison works on whole sets of words.")
box(s, 0.6, 1.8, 6.0, 4.9)
text(s, 0.9, 2.0, 5.4, 0.5, "two similar sentences", 18, True)
bullets(s, 0.9, 2.6, 5.4, 2.0, ["\u201cData structures are important for efficient programming.\u201d",
                               "\u201cEfficient programming depends on good data structures.\u201d"], 16)
text(s, 0.9, 4.5, 5.4, 1.9, "Exact string match says: different.\nA human says: almost the same.\nWe need a similarity measure that is fast to compute for millions of pairs.", 16, color=MUTE)
box(s, 6.9, 1.8, 5.8, 4.9)
text(s, 7.2, 2.0, 5.2, 0.5, "brute force cost = n(n-1)/2", 18, True)
for i, (n, v) in enumerate([("100 docs", "4,950"), ("1,000 docs", "499,500"), ("2,000 docs", "1,999,000"), ("100,000 docs", "~5 billion")]):
    text(s, 7.2, 2.75 + i * 0.95, 2.6, 0.6, n, 18); text(s, 9.6, 2.65 + i * 0.95, 3.0, 0.7, v, 30, True, TEAL if i < 3 else RGBColor(0xD9, 0x53, 0x4F))
text(s, 7.2, 6.3, 5.3, 0.4, "growth is quadratic: double the documents, 4x the work", 13, color=MUTE)

# 3 idea / objectives
s = slide("our idea", "shrink first, compare later",
          "Three ideas: represent each doc as a set, compress the set into a small signature (MinHash), and bucket signatures so that only likely-similar documents are compared exactly (LSH).")
for i, (h, t) in enumerate([("1 \u00b7 fingerprint", "MinHash turns every document into h = 100 integers, whatever its length."),
                            ("2 \u00b7 bucket", "LSH puts signatures into hash tables so look-alikes collide."),
                            ("3 \u00b7 verify", "Exact Jaccard only on the few candidate pairs, then rank and label.")]):
    box(s, 0.6 + i * 4.15, 1.9, 3.95, 2.4); text(s, 0.85 + i * 4.15, 2.1, 3.5, 0.5, h, 22, True); text(s, 0.85 + i * 4.15, 2.8, 3.5, 1.4, t, 16, color=MUTE)
text(s, 0.6, 4.6, 6, 0.5, "objectives", 22, True)
bullets(s, 0.6, 5.15, 12.2, 1.9, ["Implement shingling, Jaccard, MinHash and LSH from scratch (no libraries)",
                                 "Animated dashboard for every stage  |  search mode  |  adjustable thresholds",
                                 "Benchmark brute force vs LSH (100-2,000 documents): comparisons, time, recall"], 16, 5)

# 4 pipeline
s = slide("the pipeline", "five stages, each cuts the work for the next",
          "Walk through the flow left to right. Every arrow reduces the data: text -> sets -> short signatures -> buckets -> few candidates.")
pic(s, "pipeline.png", 1.4, 1.65, w=10.5)
rows = [("clean + shingle", "lowercase, strip punctuation, k-word groups", "sets"),
        ("MinHash", "h hash functions, keep the minimum", "hash functions"),
        ("LSH banding", "b bands x r rows into hash tables", "hash tables"),
        ("candidates", "docs sharing a bucket in any band", "collisions"),
        ("exact Jaccard", "|A\u2229B| / |A\u222aB| on candidates, sort", "set ops, sorting")]
for i, (a, b_, c) in enumerate(rows):
    y = 4.15 + i * 0.55
    text(s, 0.7, y, 2.6, 0.5, a, 16, True); text(s, 3.3, y, 6.0, 0.5, b_, 16); text(s, 9.5, y, 3.2, 0.5, c, 14, color=TEAL, italic=True)

# 5 shingles + jaccard
s = slide("shingles and jaccard", "a document becomes a set; similarity is overlap",
          "Shingles keep some word order. Worked example: the two sentences share 2 of 10 unique shingles, so J = 0.2. We hand-verified this in test T5.")
box(s, 0.6, 1.8, 6.1, 2.4)
text(s, 0.85, 1.95, 5.6, 0.4, "2-word shingles", 18, True)
text(s, 0.85, 2.45, 5.6, 1.6, "data structures are important for programming", 14, color=MUTE)
for i, c in enumerate(["data structures", "structures are", "are important", "important for", "for programming"]):
    pill(s, 0.85 + (i % 3) * 1.95, 3.0 + (i // 3) * 0.55, 1.85, c, YEL, INK, 11)
box(s, 6.95, 1.8, 5.8, 2.4)
text(s, 7.2, 1.95, 5.3, 0.4, "Jaccard similarity", 18, True)
text(s, 7.2, 2.5, 5.3, 0.7, "J(A,B) = |A \u2229 B| / |A \u222a B|", 26, True, TEAL)
text(s, 7.2, 3.3, 5.3, 0.8, "0 = nothing shared, 1 = identical sets", 16, color=MUTE)
box(s, 0.6, 4.45, 12.15, 2.3)
text(s, 0.85, 4.55, 11.6, 0.4, "worked example", 18, True)
text(s, 0.85, 5.05, 11.6, 1.6, ["A: data structures, structures are, are important, important for, for efficient, efficient programming (6)",
                                "B: efficient programming, programming depends, depends on, on good, good data, data structures (6)",
                                "shared = {data structures, efficient programming} = 2      J = 2 / (6 + 6 - 2) = 0.20"], 14)

# 6 minhash
s = slide("minhash", "a short fingerprint whose matches estimate similarity",
          "Key property: P(min of h over A equals min over B) = J(A,B), because the minimum of the union is equally likely to be any element of A union B and they agree only if it is in the intersection. Standard error is sqrt(J(1-J)/h).")
box(s, 0.6, 1.8, 6.4, 4.9)
text(s, 0.85, 1.95, 5.9, 0.4, "how a signature is built", 18, True)
bullets(s, 0.85, 2.5, 5.9, 4.0, ["hash every shingle to an integer (FNV-1a)", "h_i(x) = (a_i \u00b7 x + b_i) mod p,  p = 2\u00b3\u00b9 - 1",
                                "for each i keep the minimum over all shingles", "signature = h minima, size independent of document length"], 16, 10)
box(s, 7.25, 1.8, 5.5, 2.5, fill=INK)
text(s, 7.5, 1.95, 5.0, 0.4, "key property", 16, True, YEL)
text(s, 7.5, 2.5, 5.0, 0.9, "P( minhash(A) = minhash(B) ) = J(A, B)", 22, True, BG)
text(s, 7.5, 3.5, 5.0, 0.7, "fraction of equal entries = estimate of J", 15, color=BG)
box(s, 7.25, 4.5, 5.5, 2.2)
text(s, 7.5, 4.6, 5.0, 0.4, "estimate error shrinks with h", 16, True)
rows = [(x["h"], x["mae"]) for x in R["error"]]
text(s, 7.5, 5.1, 5.0, 1.5, "   ".join(f"h={h}: {m:.3f}" for h, m in rows[:3]) + "\n" + "   ".join(f"h={h}: {m:.3f}" for h, m in rows[3:]) + "\nmean absolute error vs exact Jaccard", 14, color=MUTE)

# 7 LSH
s = slide("lsh banding", "matching bands share a bucket", "Split the 100-entry signature into b=20 bands of r=5 rows. P(candidate) = 1-(1-s^r)^b. Threshold is about (1/b)^(1/r) = 0.55. Larger r = stricter, larger b = more lenient.")
bullets(s, 0.6, 1.8, 5.6, 3.6, ["split h-entry signature into b bands of r rows", "each band \u2192 key in a hash table (Map)", "same bucket in any band \u2192 candidate pair",
                               "P(candidate) = 1 \u2212 (1 \u2212 s^r)^b", "threshold \u2248 (1/b)^(1/r)"], 17, 10)
box(s, 0.6, 5.2, 5.6, 1.5, fill=INK)
text(s, 0.85, 5.3, 5.1, 1.3, ["b = 20, r = 5  \u2192  threshold \u2248 0.55", "s = 0.8: caught 99.96%   |   s = 0.2: only 0.6%"], 15, color=BG)
pic(s, "scurve.png", 6.5, 1.8, w=6.2)

# 8 DSA concepts
s = slide("dsa concepts used", "what from the syllabus is inside this project", "Map each concept to where it is used so you can answer 'where is the data structure' in the viva.")
items = [("hashing", "universal hash family (a\u00b7x+b) mod p, FNV-1a, safe modular multiply"), ("hash tables", "one Map per LSH band, chaining of colliding documents"),
         ("sets", "shingle sets, O(1) membership, intersection and union"), ("sorting", "rank candidate pairs and search results by similarity"),
         ("probability", "min-wise property, 1-(1-s^r)^b, estimator error"), ("complexity", "O(n\u00b2s) brute force vs O(nsh + cs) for MinHash+LSH")]
for i, (a, b_) in enumerate(items):
    x, y = 0.6 + (i % 3) * 4.15, 1.8 + (i // 3) * 2.5
    box(s, x, y, 3.95, 2.3); text(s, x + 0.2, y + 0.15, 3.5, 0.5, a, 22, True, TEAL); text(s, x + 0.2, y + 0.8, 3.55, 1.4, b_, 15)
text(s, 0.6, 6.7, 12, 0.4, "Complexity: brute force O(n\u00b2\u00b7s)   |   MinHash O(n\u00b7s\u00b7h)   |   LSH bucketing O(n\u00b7h)   |   verify O(c\u00b7s)", 14, True)

# 9 dashboard
s = slide("the dashboard", "every stage animated: step through or autoplay", "Live demo: open index.html. Click next step through the 7 stages, then move the bands slider and watch the S-curve and candidates change.")
pic(s, "shot_minhash.png", 0.6, 1.7, w=6.3)
pic(s, "shot_candidates.png", 7.1, 1.7, h=4.8)
text(s, 0.6, 5.5, 6.3, 1.4, ["shingle chips \u2192 MinHash table \u2192 colour-coded bands", "buckets \u2192 candidate graph \u2192 exact scores and labels",
                            "sliders: k, h, b, thresholds  |  search mode"], 15, color=MUTE)

# 10 results scaling
s = slide("results: brute force vs lsh", "synthetic documents, k=2, h=100, b=20, r=5", "Break-even is a few hundred documents. At 2000 docs LSH is about 9.7x faster and checks 0.014 percent of the pairs.")
pic(s, "comparisons.png", 0.9, 1.6, w=5.3); pic(s, "time.png", 7.1, 1.6, w=5.3)
rows = [("docs", "brute pairs", "LSH cand.", "speed-up", "recall \u226580%")] + [(str(n), f"{SC[n]['total']:,}", str(SC[n]['candidates']), f"{SC[n]['speedup']:.1f}x", f"{SC[n]['recall80']*100:.0f}%") for n in (500, 1000, 2000)]
for ri, row in enumerate(rows):
    for ci, v in enumerate(row):
        text(s, 0.9 + ci * 2.4, 5.3 + ri * 0.42, 2.3, 0.4, v, 14, ri == 0 or ci == 3, TEAL if (ci == 3 and ri) else INK)
text(s, 0.9, 7.0 - 0.02, 11, 0.3, "", 10)

# 11 params
s = slide("tuning b and r", "the recall / precision trade-off (500 docs, h=100)", "b=20,r=5 catches all 80 percent pairs. b=25,r=4 catches 98 percent of 50 percent pairs but with more false candidates. b=10,r=10 is too strict.")
pic(s, "params.png", 0.6, 1.7, w=6.4)
rows = [("b", "r", "candidates", "precision", "recall \u226550%")] + [(str(x["b"]), str(x["r"]), str(x["candidates"]), f"{x['precision50']*100:.0f}%", f"{x['recall50']*100:.0f}%") for x in R["params"]]
for ri, row in enumerate(rows):
    for ci, v in enumerate(row):
        text(s, 7.3 + ci * 1.1, 1.9 + ri * 0.5, 1.1, 0.45, v, 14, ri == 0)
bullets(s, 7.3, 5.0, 5.5, 2.0, ["larger r \u2192 stricter, fewer false candidates", "larger b \u2192 more lenient, fewer misses", "choose by the similarity you must catch"], 15, 6)

# 12 testing
s = slide("testing and validation", "14 automated tests, all passing", "Run node tests.js. T14 compares 400 simulated trials with the formula: 0.810 vs 0.802.")
tests = [("identical docs", "J = 1, signatures equal"), ("disjoint docs", "J = 0"), ("hand example", "J = 2/10 = 0.20  \u2713"), ("empty / short docs", "no crash"),
         ("MinHash estimate", "0.345 vs exact 0.339 (h=400)"), ("near-duplicate pair", "J=0.84 \u2192 candidate"), ("unrelated doc", "not a candidate"), ("S-curve at s=0.6", "simulated 0.810 vs theory 0.802")]
for i, (a, b_) in enumerate(tests):
    x, y = 0.6 + (i % 2) * 6.15, 1.8 + (i // 2) * 1.2
    box(s, x, y, 6.0, 1.0); text(s, x + 0.2, y + 0.1, 5.6, 0.4, a, 16, True); text(s, x + 0.2, y + 0.5, 5.6, 0.4, b_, 14, color=MUTE)
text(s, 0.6, 6.65, 12, 0.4, "node tests.js  \u2192  14 passed, 0 failed", 15, True, TEAL)

# 13 conclusion
s = slide("conclusion and future work", None, "Summarise: same answer for similar pairs, a tiny fraction of the work. Mention limitations honestly: lexical similarity only, probabilistic, synthetic benchmark.")
box(s, 0.6, 1.5, 6.0, 5.3); text(s, 0.85, 1.65, 5.5, 0.5, "what we showed", 20, True)
bullets(s, 0.85, 2.3, 5.5, 4.4, [f"{SC[2000]['candidates']} candidate pairs instead of {SC[2000]['total']:,} (2,000 docs)", f"{SC[2000]['speedup']:.1f}x faster, gap grows with n", "100% of \u226580% similar pairs found",
                                "estimate error falls as 1/\u221ah", "S-curve theory matches simulation"], 16, 8)
box(s, 6.9, 1.5, 5.85, 5.3); text(s, 7.15, 1.65, 5.3, 0.5, "future enhancements", 20, True)
bullets(s, 7.15, 2.3, 5.3, 4.4, ["character shingles, weighted MinHash", "semantic embeddings + random-hyperplane LSH", "PDF / Word upload, incremental index", "auto-pick b, r from a target threshold", "real-world dataset benchmark"], 16, 8)

# 14 thanks
s = prs.slides.add_slide(BL); s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
text(s, 0.8, 2.3, 11.5, 1.6, "thank you.", 80, True)
text(s, 0.8, 4.2, 11.5, 0.6, "questions?", 30, color=MUTE)
text(s, 0.8, 5.6, 12, 0.4, TEAM, 14)
text(s, 0.8, 6.0, 12, 0.4, "Demo: index.html   |   Benchmark: node benchmark.js   |   Tests: node tests.js", 12, color=MUTE)

prs.save(ROOT / "Project_Presentation.pptx"); print("slides", len(prs.slides))
