from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak,
                                Table, TableStyle, ListFlowable, ListItem, Preformatted)
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from reportlab.graphics.charts.lineplots import LinePlot

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "MinHash_LSH_Project_Report.pdf"
PRI = colors.HexColor("#3b3fb6"); ACC = colors.HexColor("#0e9f8e"); LIGHT = colors.HexColor("#eef0ff")
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], textColor=PRI, fontSize=18, spaceBefore=14, spaceAfter=8)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=ACC, fontSize=13, spaceBefore=10, spaceAfter=4)
B = ParagraphStyle("B", parent=ss["BodyText"], fontSize=10.5, leading=15, spaceAfter=6)
TT = ParagraphStyle("TT", parent=ss["Title"], textColor=PRI, fontSize=28, leading=34)
SUB = ParagraphStyle("SUB", parent=B, alignment=1, fontSize=13, textColor=colors.HexColor("#555555"))
CELL = ParagraphStyle("CELL", parent=B, fontSize=9.5, leading=12, spaceAfter=0)
CODE = ParagraphStyle("CODE", fontName="Courier", fontSize=8.8, leading=11,
                      backColor=colors.HexColor("#f4f4f8"), borderPadding=6, spaceAfter=8)


def p(t, s=B):
    return Paragraph(t, s)


def bl(items):
    return ListFlowable([ListItem(p(i), leftIndent=14) for i in items],
                        bulletType="bullet", start="\u2022", leftIndent=14)


def tbl(rows, widths):
    data = [[p(str(c), CELL) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c9c9d9")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f7fc")]),
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT)]))
    return t


def pipeline():
    steps = [["Documents"], ["Clean +", "shingles"], ["MinHash", "signatures"], ["LSH", "buckets"],
             ["Candidate", "pairs"], ["Exact", "Jaccard"], ["Ranked", "results"]]
    d = Drawing(480, 70)
    w, g = 58, 12
    for i, s in enumerate(steps):
        x = i * (w + g)
        d.add(Rect(x, 15, w, 40, rx=6, ry=6, fillColor=PRI if i % 2 == 0 else ACC, strokeColor=None))
        ys = [31] if len(s) == 1 else [40, 26]
        for line, y in zip(s, ys):
            d.add(String(x + w / 2, y, line, fontSize=8, fillColor=colors.white, textAnchor="middle"))
        if i < len(steps) - 1:
            d.add(Line(x + w + 1, 35, x + w + g - 1, 35, strokeColor=colors.grey, strokeWidth=1.5))
    return d


def scurve():
    d = Drawing(440, 210)
    lp = LinePlot()
    lp.x, lp.y, lp.width, lp.height = 45, 35, 370, 150
    xs = [i / 50 for i in range(51)]
    lp.data = [[(s, 1 - (1 - s ** 5) ** 20) for s in xs],
               [(s, 1 - (1 - s ** 10) ** 10) for s in xs],
               [(s, 1 - (1 - s ** 2) ** 50) for s in xs]]
    for i, c in enumerate([PRI, ACC, colors.HexColor("#d9534f")]):
        lp.lines[i].strokeColor = c
        lp.lines[i].strokeWidth = 2
    lp.xValueAxis.valueMin, lp.xValueAxis.valueMax, lp.xValueAxis.valueStep = 0, 1, 0.2
    lp.yValueAxis.valueMin, lp.yValueAxis.valueMax, lp.yValueAxis.valueStep = 0, 1, 0.2
    lp.xValueAxis.labelTextFormat = lp.yValueAxis.labelTextFormat = "%.1f"
    d.add(lp)
    d.add(String(230, 8, "True Jaccard similarity s", fontSize=9, textAnchor="middle"))
    d.add(String(60, 196, "Blue: b=20, r=5 (our demo)   Green: b=10, r=10   Red: b=50, r=2", fontSize=8))
    return d


S = []
# ---- Cover
S += [Spacer(1, 5 * cm), p("Visual Search Engine for<br/>Similar Documents", TT),
      p("Near-duplicate detection using MinHash and Locality-Sensitive Hashing (LSH), built from scratch", SUB),
      Spacer(1, 1.2 * cm), pipeline(), Spacer(1, 1.2 * cm),
      p("Data Structures and Algorithms (DSA) - Experiential Learning Project", SUB),
      p("Project Report / Design Document", SUB), PageBreak()]

# ---- 1 Intro
S += [p("1. Introduction and Problem Statement", H1),
      p("Large collections of text (class notes, assignments, news articles, source code) often contain documents "
        "that are <b>almost the same</b>: copied with small edits, reworded, or re-ordered. Finding them manually "
        "is impossible, and finding them automatically is expensive if done naively."),
      p("Consider two sentences:"),
      bl(["\"Data structures are important for efficient programming.\"",
          "\"Efficient programming depends on good data structures.\""]),
      p("They are not identical, yet a human sees them as very similar. Our system detects this kind of similarity "
        "<b>automatically and efficiently</b>, and shows how it works with a step-by-step animation."),
      p("1.1 Why brute force fails", H2),
      p("A naive approach compares every document with every other one. For n documents that is n(n-1)/2 "
        "comparisons, and each comparison works on whole sets of words. With 1,000 documents this is about 500,000 "
        "comparisons; with 100,000 documents it is about 5 billion. The cost grows quadratically, so it does not scale."),
      p("1.2 Our solution in one line", H2),
      p("Compress every document into a small fingerprint (<b>MinHash</b>), use hashing to bring likely-similar "
        "fingerprints into the same bucket (<b>LSH</b>), and run the expensive exact comparison "
        "<b>only on those candidates</b>."),
      p("1.3 Objectives", H2),
      bl(["Implement shingling, MinHash, LSH banding and exact Jaccard similarity from scratch (no ready-made libraries).",
          "Visualise every stage with animation so the algorithm is easy to understand.",
          "Show measurable proof that LSH needs far fewer comparisons than brute force.",
          "Let the user search for one document and see its closest matches.",
          "Classify pairs as near-duplicate, similar or not similar using adjustable thresholds."]),
      PageBreak()]

# ---- 2 Concepts
S += [p("2. Core Concepts", H1),
      p("2.1 Text cleaning and shingling", H2),
      p("First the text is normalised: converted to lowercase and stripped of punctuation. Then it is split into "
        "overlapping groups of k consecutive words called <b>shingles</b>. Each document becomes a <b>set</b> of "
        "shingles. Using k = 2:"),
      p("data structures are important for programming", CODE),
      p("becomes the set { data structures, structures are, are important, important for, for programming }. "
        "Shingles keep a little word-order information, so \"dog bites man\" and \"man bites dog\" are not treated "
        "as identical. A larger k is stricter; a smaller k is more forgiving."),
      p("2.2 Jaccard similarity", H2),
      p("Jaccard similarity measures the overlap of two sets A and B:"),
      p("J(A, B) = |A intersect B| / |A union B|  (shared shingles / total unique shingles)", CODE),
      p("It ranges from 0 (nothing in common) to 1 (identical sets). If two documents share 4 shingles and have 10 "
        "unique shingles together, J = 4/10 = 0.4."),
      p("<b>Worked example (2-word shingles):</b>"),
      tbl([["Document", "Shingle set"],
           ["A", "data structures, structures are, are important, important for, for efficient, efficient programming (6 shingles)"],
           ["B", "efficient programming, programming depends, depends on, on good, good data, data structures (6 shingles)"],
           ["Shared", "data structures, efficient programming (2)"],
           ["Jaccard", "2 / (6 + 6 - 2) = 2 / 10 = 0.20"]], [3 * cm, 13.5 * cm]),
      Spacer(1, 6),
      p("Reworded short sentences score modestly, while longer documents with light edits score much higher "
        "(0.8 and above). Exact Jaccard is accurate but costly to compute for every pair, which motivates the next steps."),
      p("2.3 MinHash: a compact fingerprint", H2),
      p("Instead of storing and comparing whole shingle sets, MinHash builds a <b>signature</b> of h integers "
        "(for example h = 100) per document."),
      bl(["Choose h hash functions of the form <b>h<sub>i</sub>(x) = (a<sub>i</sub>*x + b<sub>i</sub>) mod p</b>, "
          "with random a<sub>i</sub>, b<sub>i</sub> and a large prime p.",
          "Convert each shingle to an integer, then apply every hash function to it.",
          "For hash function i, the signature value is the <b>minimum</b> hash value over all shingles of the document."]),
      p("<b>Key property:</b> for any single hash function, the probability that two documents have the same "
        "minimum value equals their Jaccard similarity:"),
      p("P( minhash(A) = minhash(B) ) = J(A, B)", CODE),
      p("So the fraction of matching positions in two signatures is an unbiased <b>estimate</b> of the Jaccard "
        "similarity. Comparing 100 integers is far cheaper than comparing thousands of shingles, and the signature "
        "size does not depend on document length."),
      p("2.4 Locality-Sensitive Hashing (LSH) with banding", H2),
      p("MinHash makes each comparison cheap, but comparing all pairs is still O(n<super>2</super>). LSH removes "
        "the need to look at most pairs at all."),
      bl(["Split the h-value signature into <b>b bands</b> of <b>r rows</b> each (h = b * r). Example: 100 = 20 bands * 5 rows.",
          "For each band, hash the r values together into a bucket (a hash table keyed by band number and band content).",
          "If two documents land in the <b>same bucket in at least one band</b>, they become a <b>candidate pair</b>.",
          "Only candidate pairs are verified with exact Jaccard similarity."]),
      p("<b>The S-curve.</b> For two documents with true similarity s, the probability they become candidates is:"),
      p("P(candidate) = 1 - (1 - s^r)^b", CODE),
      p("This is a steep S-shaped curve: pairs above a threshold are almost always caught, and pairs well below it "
        "are almost always ignored. The approximate threshold is (1/b)^(1/r). For b = 20, r = 5 it is about 0.55."),
      scurve(), Spacer(1, 6),
      tbl([["True similarity s", "0.2", "0.3", "0.5", "0.6", "0.8", "0.9"],
           ["P(candidate), b=20, r=5", "0.6%", "4.8%", "47%", "80%", "99.96%", "~100%"]],
          [4.6 * cm] + [2 * cm] * 6),
      Spacer(1, 4),
      p("<b>Tuning trade-off:</b> more rows per band (larger r) makes the filter stricter (fewer false positives, "
        "more missed pairs); more bands (larger b) makes it more lenient (fewer misses, more false candidates). "
        "The user can change b and r in the app and watch the curve and results change."),
      PageBreak()]

# ---- 3 Pipeline
S += [p("3. System Pipeline", H1),
      tbl([["Stage", "Input", "Process", "Output", "DSA concepts"],
           ["1. Preprocess", "Raw text", "Lowercase, strip punctuation, tokenize, build k-word shingles", "Shingle set per document", "Strings, hash sets"],
           ["2. MinHash", "Shingle sets", "Apply h hash functions to each shingle; keep minimum per function", "h-integer signature per document", "Hash functions, modular arithmetic"],
           ["3. LSH banding", "Signatures", "Split into b bands of r rows; hash each band to a bucket", "Buckets of document ids", "Hash tables, dictionaries"],
           ["4. Candidates", "Buckets", "Every pair sharing a bucket in any band is a candidate (de-duplicated)", "Candidate pair list", "Sets, pair generation"],
           ["5. Verification", "Candidate pairs", "Exact Jaccard on shingle sets; compare to thresholds", "Scored, labelled pairs", "Set operations"],
           ["6. Ranking", "Scored pairs", "Sort by similarity, descending", "Ranked match list", "Sorting"]],
          [2.4 * cm, 2.3 * cm, 5.2 * cm, 3.2 * cm, 3.4 * cm]),
      Spacer(1, 8),
      p("3.1 Similarity labels", H2),
      tbl([["Jaccard score", "Label", "Meaning"],
           ["80% or more", "Near duplicate", "Essentially the same content with minor edits"],
           ["50% to 80%", "Similar", "Substantial overlap; likely related or partly copied"],
           ["Below 50%", "Not similar", "Different documents"]], [3.5 * cm, 4 * cm, 9 * cm]),
      Spacer(1, 4),
      p("The thresholds are adjustable with sliders in the interface."),
      p("3.2 Complexity analysis", H2),
      tbl([["Approach", "Time complexity", "Notes"],
           ["Brute force (exact)", "O(n<super>2</super> * s)", "n documents, s shingles per document; every pair compared on full sets"],
           ["MinHash computation", "O(n * s * h)", "Done once per document; h = number of hash functions"],
           ["Brute force on signatures", "O(n<super>2</super> * h)", "Cheaper than exact but still quadratic"],
           ["LSH bucketing", "O(n * h)", "Each signature is hashed band by band"],
           ["Verification", "O(c * s)", "c = number of candidate pairs, usually much smaller than n(n-1)/2"]],
          [4.2 * cm, 4 * cm, 8.3 * cm]),
      PageBreak()]

# ---- 4 Animation
S += [p("4. Animated Visualisation (the demo)", H1),
      p("Each algorithm stage is animated so the audience sees <i>why</i> it works, not just the final answer. "
        "The user can step forward manually or autoplay, and change the speed."),
      tbl([["Step", "What the screen shows"],
           ["1. Input", "Each document appears as a card with its title and text."],
           ["2. Shingling", "Word shingles pop out of each card as small chips, forming that document's set."],
           ["3. MinHash", "A signature table fills one column at a time, one hash function per column; the minimum shingle hash is highlighted."],
           ["4. Banding", "Signature rows are grouped into colour-coded bands (for example 20 bands of 5 rows)."],
           ["5. Buckets", "For each band, documents whose band content matches fly into the same bucket and share its colour."],
           ["6. Candidates", "Lines are drawn between documents that share at least one bucket."],
           ["7. Final score", "Each line shows its exact Jaccard score and a label: near duplicate, similar or not similar."]],
          [3 * cm, 13.5 * cm]),
      Spacer(1, 8),
      p("4.1 Interface features", H2),
      bl(["<b>Input:</b> paste or upload 5 to 50 text documents, or load built-in sample sets.",
          "<b>Controls:</b> shingle size k, number of hash functions h, number of bands b (r = h / b), and similarity thresholds.",
          "<b>Search mode:</b> select one document and list its top-k closest matches, found through LSH buckets.",
          "<b>Comparison dashboard:</b> brute-force comparisons versus LSH candidate comparisons, time taken by each, "
          "and the percentage of truly similar pairs that LSH found (recall).",
          "<b>S-curve chart:</b> live plot of the candidate probability for the chosen b and r.",
          "<b>Estimated vs exact:</b> optional view comparing MinHash-estimated similarity with exact Jaccard."]),
      p("4.2 Brute force versus LSH: what we will report", H2),
      tbl([["Metric", "Brute force", "LSH"],
           ["Pairs compared", "n(n-1)/2 (for n = 50: 1,225)", "Only candidate pairs (typically a small fraction)"],
           ["Time", "Grows quadratically with n", "Grows roughly linearly with n"],
           ["Accuracy", "Exact (100%)", "Approximate; recall depends on b and r"],
           ["Best for", "Very small collections", "Large collections"]], [3.5 * cm, 6.5 * cm, 6.5 * cm]),
      PageBreak()]

# ---- 5 Implementation
S += [p("5. Implementation Plan", H1),
      p("5.1 Technology", H2),
      p("The application runs entirely in the browser (HTML, CSS and JavaScript, optionally React with Vite), so no "
        "server is needed and the demo works offline. All algorithms are written by hand; animations use CSS, SVG or Canvas."),
      p("5.2 Suggested modules", H2),
      tbl([["Module", "Responsibility"],
           ["preprocess", "Cleaning text and generating k-word shingles"],
           ["minhash", "Hash function family generation and signature computation"],
           ["lsh", "Banding, bucket hash tables, candidate pair extraction"],
           ["jaccard", "Exact similarity on sets"],
           ["bruteforce", "Baseline all-pairs comparison for benchmarking"],
           ["search", "Top-k similar documents for a query document"],
           ["benchmark", "Counting comparisons, timing, recall computation"],
           ["ui / animation", "Cards, chips, signature table, buckets, lines, controls, charts"]], [4 * cm, 12.5 * cm]),
      p("5.3 Pseudocode", H2),
      Preformatted("""shingles(doc, k):
    words = clean(doc).split()
    return { join(words[i : i+k]) for i in 0 .. len(words)-k }

signature(shingleSet, hashFns):
    sig = []
    for (a, b) in hashFns:
        sig.append( min( (a*toInt(s) + b) mod P for s in shingleSet ) )
    return sig

lsh_candidates(signatures, bands, rows):
    candidates = set()
    for band in 0 .. bands-1:
        buckets = {}
        for doc, sig in signatures:
            key = hash( tuple(sig[band*rows : (band+1)*rows]) )
            buckets[key].append(doc)
        for group in buckets.values():
            add every pair in group to candidates
    return candidates

jaccard(A, B): return len(A & B) / len(A | B)

pipeline: shingle -> signature -> lsh_candidates -> jaccard on candidates -> sort""", CODE),
      p("5.4 Work plan", H2),
      tbl([["Phase", "Work", "Done when"],
           ["1", "Core algorithms without UI: shingling, MinHash, LSH, Jaccard, brute force", "Works on the example sentences and a small dataset"],
           ["2", "Benchmark: comparison counts, timing, recall", "Reproducible numbers for several dataset sizes"],
           ["3", "UI skeleton: input, controls, results table", "Can paste docs and get ranked pairs"],
           ["4", "Animations, one stage at a time in pipeline order", "Full step-through demo works"],
           ["5", "Search mode and comparison dashboard", "Query returns top-k; charts show speedup"],
           ["6", "Report, testing, viva preparation", "Report finished; demo rehearsed"]],
          [1.8 * cm, 8.2 * cm, 6.5 * cm]),
      PageBreak()]

# ---- 6+ Testing etc
S += [p("6. Testing and Evaluation", H1),
      bl(["<b>Correctness:</b> identical documents give Jaccard 1.0 and equal signatures; disjoint documents give 0.",
          "<b>Estimation accuracy:</b> MinHash-estimated similarity approaches exact Jaccard as h grows (error roughly 1 / sqrt(h)).",
          "<b>Recall and precision:</b> compare LSH candidates against the brute-force ground truth at the chosen threshold.",
          "<b>Speed:</b> time brute force versus LSH on generated collections (50, 200, 500, 1,000 documents).",
          "<b>Parameter study:</b> vary k, h, b, r and report how recall, false positives and runtime change.",
          "<b>Edge cases:</b> empty documents, documents shorter than k words, very long documents, repeated words."]),
      p("6.1 Dataset ideas", H2),
      bl(["Hand-written sample sets: original paragraphs plus lightly edited, reworded and unrelated variants.",
          "Student-style notes or assignments with copied and modified sections.",
          "Synthetic data: take a base text and apply random word edits at known rates so the true similarity is controlled."]),
      p("7. Applications", H1),
      bl(["Plagiarism and duplicate assignment detection.",
          "Removing duplicate web pages or news articles in search engines.",
          "Detecting near-duplicate code files or repeated questions in forums.",
          "Recommendation and clustering of similar content.",
          "Deduplicating training data for machine learning."]),
      p("8. Limitations and Future Work", H1),
      bl(["LSH is probabilistic: some similar pairs can be missed, and some dissimilar pairs become candidates (removed by the exact check).",
          "Word shingles do not understand meaning; a paraphrase with different words scores low.",
          "Possible extensions: character shingles, weighted MinHash, semantic embeddings with other LSH families, "
          "and support for PDF or DOCX upload."]),
      p("9. Conclusion", H1),
      p("This project combines hashing, sets, probability and algorithm analysis into a single practical system. It "
        "solves a real problem, finding similar documents without comparing all pairs, and its animated demo makes "
        "MinHash and LSH easy to understand. The brute-force versus LSH comparison gives clear, measurable evidence "
        "of the efficiency gain."),
      p("Glossary", H1),
      tbl([["Term", "Meaning"],
           ["Shingle", "A group of k consecutive words (or characters) from a document"],
           ["Jaccard similarity", "Size of the intersection divided by size of the union of two sets"],
           ["MinHash", "Technique that compresses a set into a signature whose matches estimate Jaccard similarity"],
           ["Signature", "The list of h minimum hash values representing a document"],
           ["LSH", "Locality-Sensitive Hashing: hashing that makes similar items likely to collide"],
           ["Band / row", "A band is a group of r consecutive signature values; there are b bands"],
           ["Bucket", "A hash table slot that collects documents with the same band hash"],
           ["Candidate pair", "Two documents sharing a bucket in at least one band"],
           ["Recall", "Fraction of truly similar pairs that the method finds"]], [4 * cm, 12.5 * cm])]


def foot(c, d):
    c.saveState()
    c.setFont("Helvetica", 8)
    c.setFillColor(colors.grey)
    c.drawString(2 * cm, 1.2 * cm, "MinHash + LSH Near-Duplicate Document Finder - DSA EL Project")
    c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, "Page %d" % d.page)
    c.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm,
                        bottomMargin=2 * cm, title="Visual Search Engine for Similar Documents (MinHash + LSH)")
doc.build(S, onLaterPages=foot)
print("ok")
