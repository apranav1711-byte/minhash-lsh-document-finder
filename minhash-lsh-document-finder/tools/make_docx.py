import json
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parents[1]
R = json.load(open(ROOT / "results.json"))
TITLE = "Visual Near-Duplicate Document Finder using MinHash and Locality-Sensitive Hashing"
MEMBERS = [("Pranav Aggarwal", "1RV25CS127"), ("Pavan Shenoy P", "1RV25CS123"), ("Riya Mehta", "1RV25CS148")]
GUIDE, HOD = "____________________", "Dr. Shanta Rangaswamy"
COURSE = "Data Structures and Algorithms"

d = Document()
sec = d.sections[0]
sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
for a in ("left_margin", "right_margin"): setattr(sec, a, Inches(1.1))
sec.top_margin = sec.bottom_margin = Inches(1)
st = d.styles["Normal"]; st.font.name = "Times New Roman"; st.font.size = Pt(12)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.line_spacing = 1.3; st.paragraph_format.space_after = Pt(6)


def run(p, t, b=False, i=False, size=None, hl=False, font=None):
    r = p.add_run(t); r.bold = b; r.italic = i
    if size: r.font.size = Pt(size)
    if font: r.font.name = font; r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if hl: r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return r


def para(t="", b=False, i=False, align=None, size=None, hl=False, after=None, before=None, indent=None):
    p = d.add_paragraph(); run(p, t, b, i, size, hl)
    p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.JUSTIFY
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if before is not None: p.paragraph_format.space_before = Pt(before)
    if indent: p.paragraph_format.left_indent = Inches(indent)
    return p


def mixed(parts, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = d.add_paragraph(); p.alignment = align
    for t, bold in parts: run(p, t, b=bold)
    return p


def center(t, size=12, b=False, after=6, hl=False, i=False):
    return para(t, b=b, align=WD_ALIGN_PARAGRAPH.CENTER, size=size, after=after, hl=hl, i=i)


def chapter(t):
    d.add_page_break(); p = para(t, b=True, size=16, align=WD_ALIGN_PARAGRAPH.LEFT, after=10)
    p.paragraph_format.keep_with_next = True
    return p


def h(t):
    p = para(t, b=True, size=13, align=WD_ALIGN_PARAGRAPH.LEFT, before=10, after=4); p.paragraph_format.keep_with_next = True


def bullets(items):
    for it in items:
        p = d.add_paragraph(style="List Bullet"); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if isinstance(it, tuple): run(p, it[0], b=True); run(p, it[1])
        else: run(p, it)
        p.paragraph_format.space_after = Pt(3)


def code(txt):
    for ln in txt.strip("\n").split("\n"):
        p = d.add_paragraph(); p.paragraph_format.line_spacing = 1.0; p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.left_indent = Inches(0.2); run(p, ln if ln else " ", size=8.5, font="Consolas")
        pPr = p._p.get_or_add_pPr(); sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), "F2F2F2"); pPr.append(sh)
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), color); tcPr.append(sh)


def table(rows, widths=None, size=10):
    t = d.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for ri, row in enumerate(rows):
        for ci, v in enumerate(row):
            c = t.cell(ri, ci); c.text = ""; p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0; run(p, str(v), b=(ri == 0), size=size)
            if ri == 0: shade(c, "D9D9D9")
            if widths: c.width = Inches(widths[ci])
    d.add_paragraph().paragraph_format.space_after = Pt(2)


def fig(path, cap, w=5.2):
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Inches(w))
    center(cap, size=10.5, i=True, after=10)


# ---------------- COVER ----------------
center("", after=30)
center("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", 14, True, 14)
center(TITLE.upper(), 16, True, 14)
center(COURSE, 12, True, 4, hl=True)
center("Experiential Learning (Lab)", 12, True, 4)
center("REPORT", 14, True, 22)
center("Submitted by", 12, False, 6)
t = d.add_table(rows=len(MEMBERS) + 1, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
for ci, v in enumerate(["NAME", "USN"]):
    c = t.cell(0, ci); c.text = ""; run(c.paragraphs[0], v, b=True)
for ri, (n, u) in enumerate(MEMBERS, 1):
    for ci, v in enumerate([n, u]):
        c = t.cell(ri, ci); c.text = ""; run(c.paragraphs[0], v)
center("", after=16)
center("Under the guidance of", 12, False, 4)
center("Prof. " + GUIDE.strip("[]"), 12, True, 2, hl=True)
center("Assistant Professor", 12, False, 24)
center("Bachelor of Engineering", 12, True, 2)
center("in", 12, False, 2)
center("Department of Computer Science and Engineering", 12, True, 14)
center("2025-2026", 12, True, 0)

# ---------------- CERTIFICATE ----------------
d.add_page_break()
center("CERTIFICATE", 16, True, 14)
names = f"{MEMBERS[0][0]} ({MEMBERS[0][1]}), {MEMBERS[1][0]} ({MEMBERS[1][1]}) and {MEMBERS[2][0]} ({MEMBERS[2][1]})"
para(f"Certified that the project work titled \u201c{TITLE}\u201d is carried out by {names} who are bonafide students of "
     "RV College of Engineering, Bengaluru, in partial fulfilment for the award of degree of Bachelor of Engineering in Computer "
     "Science and Engineering of the Visvesvaraya Technological University, Belagavi during the academic year 2025-2026. It is "
     "certified that all corrections/suggestions indicated for the Internal Assessment have been incorporated in the report "
     "deposited in the departmental library. The report has been approved as it satisfies the academic requirements in respect "
     "of experiential learning work prescribed by the institution for the said degree.")
center("", after=30)
t = d.add_table(rows=2, cols=2)
for ci, (a, b_) in enumerate([("Signature of Guide", "Prof. " + GUIDE.strip("[]")), ("Signature of Head of the Department", HOD)]):
    c = t.cell(0, ci); c.text = ""; run(c.paragraphs[0], a, b=True)
    c = t.cell(1, ci); c.text = ""; run(c.paragraphs[0], b_, hl=(ci == 0))
center("", after=20)
para("External Viva", b=True, align=WD_ALIGN_PARAGRAPH.LEFT)
table([["", "Name of Examiners", "Signature with Date"], ["1", "", ""], ["2", "", ""]], [0.5, 3, 2.5])

# ---------------- DECLARATION ----------------
d.add_page_break()
center("DECLARATION", 16, True, 14)
para(f"We, {MEMBERS[0][0]}, {MEMBERS[1][0]} and {MEMBERS[2][0]}, students of second semester B.E., department of CSE, RV College "
     f"of Engineering, Bengaluru, hereby declare that Experiential Learning (Lab) titled \u201c{TITLE}\u201d has been carried out "
     "by us and submitted in partial fulfilment for the award of degree of Bachelor of Engineering in Computer Science and "
     "Engineering during the academic year 2025-26.")
para("We also declare that any Intellectual Property Rights generated out of this project carried out at RVCE will be the "
     "property of RV College of Engineering, Bengaluru, and we will be one of the authors of the same.")
para("Place: Bengaluru", align=WD_ALIGN_PARAGRAPH.LEFT, before=18, after=0)
p = para("Date: 08-12-2026", align=WD_ALIGN_PARAGRAPH.LEFT)
table([["", "Name", "Signature"]] + [[str(i), f"{n.upper()} ({u})", ""] for i, (n, u) in enumerate(MEMBERS, 1)], [0.5, 3.5, 2])

# ---------------- TOC ----------------
d.add_page_break()
center("TABLE OF CONTENTS", 16, True, 14)
for ln in ["Abstract", "Chapter 1: Introduction", "Chapter 2: System Design and Methodology", "Chapter 3: Implementation",
           "Chapter 4: Testing, Results and Discussion", "Chapter 5: Conclusion and Future Enhancements", "References"]:
    para(ln, align=WD_ALIGN_PARAGRAPH.LEFT, after=10, size=13)

# ---------------- ABSTRACT ----------------
d.add_page_break()
center("ABSTRACT", 16, True, 12)
sc = {x["n"]: x for x in R["scale"]}
para("Finding documents that are \u201calmost the same\u201d, such as copied assignments, lightly edited notes or duplicate news "
     "articles, is a common need, but the obvious method of comparing every document with every other document needs "
     "n(n-1)/2 comparisons and does not scale. This project implements a near-duplicate document finder that avoids most of "
     "these comparisons using two hashing techniques from the Data Structures and Algorithms syllabus: MinHash and "
     "Locality-Sensitive Hashing (LSH).")
para("Each document is cleaned and converted into a set of overlapping k-word shingles. MinHash compresses every set into a "
     "short integer signature using a family of universal hash functions h(x) = (a\u00b7x + b) mod p, so that the probability "
     "that two signature entries agree equals the Jaccard similarity of the documents. LSH then splits each signature into b "
     "bands of r rows and stores each band in a hash table; documents that share a bucket in at least one band become candidate "
     "pairs, with probability 1 - (1 - s^r)^b. Only these candidates are verified with the exact Jaccard similarity, ranked, and "
     "labelled as near duplicate, similar or not similar using adjustable thresholds.")
para("All algorithms were written from scratch in JavaScript without external libraries, and a browser-based dashboard animates "
     "every stage: shingles, the MinHash signature table, colour-coded bands, buckets, candidate graph and final scores. On a "
     f"synthetic benchmark of {sc[2000]['n']} documents the system examined {sc[2000]['candidates']} candidate pairs instead of "
     f"{sc[2000]['total']:,} (a reduction of {sc[2000]['saved']*100:.2f}%), ran {sc[2000]['speedup']:.1f} times faster than brute "
     f"force, and found {sc[2000]['recall80']*100:.0f}% of the pairs with similarity of 80% or more. The report also studies how "
     "the choice of b, r and the number of hash functions trades recall against false candidates.")
p = para("", align=WD_ALIGN_PARAGRAPH.LEFT); run(p, "Keywords: ", b=True)
run(p, "MinHash, Locality-Sensitive Hashing, Jaccard similarity, shingling, hash tables, near-duplicate detection.")

# ---------------- CHAPTER 1 ----------------
chapter("Chapter 1: INTRODUCTION")
h("1.1 Introduction")
para("Large collections of text, such as class notes, student assignments, news articles, forum questions and source code, "
     "frequently contain documents that are almost identical: copied with small edits, re-ordered or lightly reworded. Detecting "
     "such near-duplicates is needed for plagiarism checking, removing redundant pages from a search index, cleaning datasets and "
     "grouping related content. Consider the two sentences \u201cData structures are important for efficient programming\u201d and "
     "\u201cEfficient programming depends on good data structures\u201d. They are not identical, yet they clearly talk about the same "
     "thing, so an exact string comparison is useless for this task.")
para("This project builds a Visual Near-Duplicate Document Finder. It converts every document into a set of word groups, "
     "compresses each set into a small MinHash signature, uses Locality-Sensitive Hashing to bring likely-similar signatures into "
     "the same hash-table bucket, and finally verifies only those candidate pairs with the exact Jaccard similarity. The system is "
     "implemented from scratch in JavaScript, runs entirely in a web browser, and animates each stage so that the working of the "
     "algorithms can be seen rather than only read about.")
h("1.2 Problem Statement")
para("A direct solution compares every pair of documents. For n documents this is n(n-1)/2 comparisons, and each comparison "
     "works on two complete sets of shingles. A collection of 1,000 documents needs 499,500 comparisons, 2,000 documents need "
     "1,999,000, and the growth is quadratic. The challenge addressed by this project is to find the pairs whose similarity is above a "
     "chosen threshold without examining every pair, and to do so with a controllable trade-off between speed and the number of "
     "similar pairs that are missed.")
h("1.3 Objectives")
bullets(["Implement text cleaning and k-word shingling that turns each document into a set.",
         "Implement the exact Jaccard similarity of two sets and a brute-force all-pairs baseline.",
         "Implement MinHash signatures from scratch using a family of universal hash functions (a\u00b7x + b) mod p.",
         "Implement LSH banding with hash-table buckets to generate candidate pairs, and derive the candidate probability 1 - (1 - s^r)^b.",
         "Classify verified pairs as near duplicate, similar or not similar using adjustable thresholds, and rank them.",
         "Provide a search mode that returns the closest matches of a chosen document.",
         "Build an animated web dashboard that visualises every stage of the pipeline and the S-curve.",
         "Benchmark brute force against MinHash + LSH for 100 to 2,000 documents and report comparisons, time and recall."])
h("1.4 Scope of the Project")
para("Included functionalities:", b=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
bullets(["Documents entered by pasting text (one document per paragraph block) or loaded from the built-in sample set",
         "User-controllable shingle size k, number of hash functions h, number of bands b (rows r = h / b) and similarity thresholds",
         "Step-by-step animation of input, shingles, MinHash table, bands, buckets, candidate graph and scores, with autoplay",
         "Estimated (MinHash) versus exact (Jaccard) similarity for every candidate pair",
         "Live S-curve chart and a brute force versus LSH comparison dashboard with recall",
         "Search mode listing the closest matches of one selected document",
         "A terminal benchmark (benchmark.js) and an automated test file (tests.js)"])
para("Limitations:", b=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
bullets(["Similarity is lexical: shingles compare words, so a paraphrase that uses different words scores low.",
         "LSH is probabilistic: pairs whose similarity lies near the threshold can be missed, and some dissimilar pairs are produced as candidates (these are removed by the exact check).",
         "The demo animates 5 to 50 documents; larger collections are covered only by the terminal benchmark.",
         "Only plain text is accepted; PDF and Word files must be converted to text first.",
         "Benchmarks use synthetic documents with controlled edits, not a real-world corpus."])
h("1.5 Significance of the Project")
para("The project connects several core topics of Data Structures and Algorithms in one practical application: hash functions and "
     "universal hashing, hash tables with chaining, sets and set operations, sorting, probability and algorithm complexity "
     "analysis. It also shows an important idea used in industry: when an exact method is too expensive, a cheap probabilistic "
     "filter can remove most of the work while a small exact check preserves correctness of the final answer. The same MinHash and "
     "LSH technique is used in web search engines to remove duplicate pages and in large-scale data cleaning.")

# ---------------- CHAPTER 2 ----------------
chapter("Chapter 2: System Design and Methodology")
h("2.1 Requirement Analysis")
para("Inputs:", b=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
bullets(["A set of text documents (5 to 50 in the dashboard) separated by blank lines",
         "Shingle size k (1 to 4), number of hash functions h (10 to 100), number of bands b",
         "Two similarity thresholds (default: 80% for near duplicate, 50% for similar)",
         "For search mode: the document selected as the query"])
para("Outputs:", b=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
bullets(["The shingle set and MinHash signature of every document",
         "Buckets in which two or more documents collide, per band",
         "Candidate pairs with MinHash-estimated and exact Jaccard similarity and a label",
         "Number of brute-force comparisons, LSH comparisons, comparisons saved and recall",
         "The ranked list of matches for a query document"])
para("Functional requirements:", b=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
bullets(["The system must ignore case and punctuation when forming shingles.",
         "Identical documents must give similarity 1 and different documents with no common shingle must give 0.",
         "The number of bands must divide the number of hash functions; the interface snaps to a valid value.",
         "Every candidate pair must be verified with the exact Jaccard similarity before being labelled.",
         "The system must run in a browser without a server or internet connection."])
h("2.2 Solution Design")
para("The solution is a five-stage pipeline (Figure 2.1). Each stage reduces the amount of work for the next one.")
fig("D:/el/dsa/figs/pipeline.png", "Figure 2.1: Processing pipeline of the near-duplicate finder", 6.0)
mixed([("Stage 1 - Cleaning and shingling. ", True), ("The text is converted to lower case, punctuation is replaced by spaces and the text "
       "is split into words. Every run of k consecutive words forms a shingle, and the document becomes the set of its shingles. "
       "For example, with k = 2 the text \u201cdata structures are important for programming\u201d gives {data structures, structures are, "
       "are important, important for, for programming}. Shingles keep some word order, so \u201cdog bites man\u201d and \u201cman bites dog\u201d differ.", False)])
mixed([("Stage 2 - Jaccard similarity. ", True), ("For sets A and B, J(A, B) = |A \u2229 B| / |A \u222a B|. It is 0 for sets with no common "
       "element and 1 for identical sets. Worked example: the sentences \u201cData structures are important for efficient programming\u201d "
       "(6 shingles) and \u201cEfficient programming depends on good data structures\u201d (6 shingles) share 2 shingles (data structures, "
       "efficient programming), so J = 2 / (6 + 6 - 2) = 0.20. Computing J exactly for all pairs is what makes brute force expensive.", False)])
mixed([("Stage 3 - MinHash. ", True), ("A signature of h integers is built for each document. Each position i uses a hash function "
       "h_i(x) = (a_i\u00b7x + b_i) mod p, where p = 2^31 - 1 is prime and a_i, b_i are random. Every shingle is first converted to an "
       "integer with the FNV-1a hash, then h_i is applied to all shingles and the minimum value is stored as signature entry i. "
       "For two sets A and B, the probability that the minimum of h_i over A equals the minimum over B is exactly J(A, B), because "
       "the minimum of A \u222a B is equally likely to be any element of the union and the two minima agree only when that element lies in "
       "A \u2229 B. Therefore the fraction of equal entries of two signatures is an unbiased estimate of J(A, B) with standard error "
       "about sqrt(J(1 - J) / h).", False)])
mixed([("Stage 4 - LSH banding. ", True), ("The signature of h entries is divided into b bands of r rows (h = b\u00b7r). For each band "
       "the r values are combined into a key and the document is inserted in a hash table keyed by (band number, key). Two documents "
       "that fall into the same bucket in at least one band become a candidate pair. If two documents have Jaccard similarity s, "
       "one band matches with probability s^r, so the pair becomes a candidate with probability P(s) = 1 - (1 - s^r)^b. This is an "
       "S-shaped curve (Figure 2.2) whose steep part lies near the threshold t \u2248 (1/b)^(1/r). With h = 100, b = 20 and r = 5 the "
       "threshold is about 0.55: pairs at 0.8 are candidates with probability 0.9996 while pairs at 0.2 are candidates with "
       "probability only 0.6%.", False)])
fig("D:/el/dsa/figs/scurve.png", "Figure 2.2: Candidate probability 1 - (1 - s^r)^b for different (b, r)", 4.6)
mixed([("Stage 5 - Verification and ranking. ", True), ("Only candidate pairs are compared exactly. They are sorted by Jaccard "
       "similarity in descending order and labelled: similarity \u2265 80% is a near duplicate, 50% to 80% is similar, and below 50% "
       "is not similar. The two thresholds are adjustable.", False)])
h("2.3 Choice of Parameters")
para("Increasing r makes the filter stricter: fewer false candidates but more missed pairs. Increasing b has the opposite effect. "
     "Increasing h (with b and r scaled) makes the S-curve steeper and the MinHash estimate more accurate, at the cost of larger "
     "signatures and more hashing time. The dashboard exposes all three parameters so that this trade-off can be observed directly.")
h("2.4 Data Structures Used")
table([["Data structure", "Where it is used", "Reason"],
       ["Set (JavaScript Set)", "Shingle set of each document; unique shingles", "O(1) average membership test makes intersection fast"],
       ["Array of integers", "MinHash signature of each document", "Fixed length h, index access by hash function"],
       ["Hash table (Map) with chaining of document ids", "LSH buckets, one table per band", "Key = band content, value = list of documents in the bucket"],
       ["Set of pair strings", "Candidate pairs", "Removes duplicates when a pair collides in several bands"],
       ["Array sorted by similarity", "Ranked results and top-k search", "Descending order of Jaccard similarity"]],
      [1.7, 2.3, 2.3])
h("2.5 Complexity Analysis")
para("Let n be the number of documents, s the number of shingles per document, h the number of hash functions, b the number of bands, "
     "r the number of rows per band and c the number of candidate pairs.")
table([["Step", "Time complexity", "Remark"],
       ["Shingling", "O(n\u00b7L)", "L = words per document"],
       ["Brute force (exact Jaccard on all pairs)", "O(n\u00b2\u00b7s)", "n(n-1)/2 set intersections"],
       ["MinHash signatures", "O(n\u00b7s\u00b7h)", "done once per document, linear in n"],
       ["LSH banding", "O(n\u00b7h)", "each signature entry is hashed once; b tables of size O(n)"],
       ["Candidate generation", "O(c)", "pairs inside buckets"],
       ["Verification", "O(c\u00b7s)", "c is much smaller than n(n-1)/2 for a suitable (b, r)"],
       ["Total for the proposed method", "O(n\u00b7s\u00b7h + c\u00b7s)", "roughly linear in n when c grows slowly"]], [2.6, 1.5, 2.2])
para("Space: each signature uses h integers, so the signatures need O(n\u00b7h) memory, independent of document length, and the "
     "bucket tables need O(n\u00b7b).")

# ---------------- CHAPTER 3 ----------------
chapter("Chapter 3: Implementation")
h("3.1 Development Environment")
para("The project is written in plain HTML, CSS and JavaScript (ES2020) with no external libraries for the algorithms. The "
     "dashboard is a single file, index.html, that runs by opening it in any modern browser. The terminal tools benchmark.js and "
     "tests.js run with Node.js (v24) using the same algorithm code, kept in core.js. Charts for this report were drawn with "
     "Python and Matplotlib from the benchmark results. The interface fonts (Manrope and Instrument Serif) are loaded from Google "
     "Fonts when internet is available and fall back to system fonts otherwise.")
h("3.2 Program Description")
para("The files of the project are listed below.")
table([["File", "Purpose"],
       ["index.html", "Dashboard: input, controls, 7-step animation, S-curve, brute force vs LSH statistics, search mode"],
       ["core.js", "The algorithms: clean, shingles, fnv, makeHashes, minhash, lsh, jaccard, est"],
       ["benchmark.js", "Terminal benchmark: scaling, parameter study, estimation error; writes results.json"],
       ["tests.js", "13 automated tests of the algorithms"],
       ["tools/", "Scripts that generate charts, this report, the presentation and the poster"]], [1.6, 4.7])
para("When the page loads the sample documents are processed immediately. Every change of a slider recomputes shingles, signatures, "
     "buckets and candidates, and the animation panel reveals the results stage by stage. The comparison statistics are computed on the same data: the brute-force pairs are all pairs, the LSH "
     "comparisons are the candidate pairs, and recall is the share of truly similar pairs (exact Jaccard at or above the lower "
     "threshold) that appear among the candidates.")
h("3.3 Source Code (key parts)")
para("Cleaning and shingling:", b=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
code('''function clean(t){return t.toLowerCase().replace(/[^a-z0-9\\s]/g,' ').split(/\\s+/).filter(Boolean)}
function shingles(text,k){const w=clean(text),s=new Set();
  if(w.length<k){if(w.length)s.add(w.join(' '));return s}
  for(let i=0;i+k<=w.length;i++)s.add(w.slice(i,i+k).join(' '));return s}''')
para("Hash family and MinHash signature (a\u00b7x + b) mod p, with a safe modular multiplication:", b=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
code('''const P = 2147483647;                       // prime 2^31 - 1
function fnv(str){let h=2166136261;for(let i=0;i<str.length;i++){h^=str.charCodeAt(i);h=Math.imul(h,16777619)}return (h>>>0)%P}
function mulmod(a,x){const hi=x>>>16,lo=x&65535;return(((a*hi)%P)*65536+a*lo)%P}
function makeHashes(n){seed=12345;const f=[];for(let i=0;i<n;i++)f.push([1+Math.floor(rnd()*(P-2)),Math.floor(rnd()*(P-1))]);return f}
function minhash(set,fns){const xs=[...set].map(fnv);
  return fns.map(([a,b])=>{let m=Infinity;for(const x of xs){const v=(mulmod(a,x)+b)%P;if(v<m)m=v}return m})}''')
para("LSH banding, Jaccard similarity and estimate:", b=True, align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
code('''function lsh(sigs,b,r){const buckets=[],cand=new Set();
  for(let i=0;i<b;i++){const m=new Map();
    sigs.forEach((s,d)=>{const key=s.slice(i*r,(i+1)*r).join(',');if(!m.has(key))m.set(key,[]);m.get(key).push(d)});
    buckets.push(m);
    for(const g of m.values())for(let x=0;x<g.length;x++)for(let y=x+1;y<g.length;y++)cand.add(g[x]+'-'+g[y])}
  return{buckets,cand}}
function jaccard(A,B){let i=0;for(const x of A)if(B.has(x))i++;const u=A.size+B.size-i;return u?i/u:0}
function est(a,b){let m=0;for(let i=0;i<a.length;i++)if(a[i]===b[i])m++;return m/a.length}''')
h("3.4 DSA Concepts Used")
bullets([("Hashing and universal hash families. ", "The functions (a\u00b7x + b) mod p with random a, b and prime p form a universal family, which gives the min-wise behaviour that MinHash needs. The modular product is split into 16-bit halves so that it stays exact inside JavaScript's 53-bit integer range."),
         ("Hash tables. ", "Each LSH band is a hash table (Map) whose key is the band content. Colliding documents are chained in a list, which is exactly the separate-chaining collision handling studied in the course."),
         ("Sets. ", "Shingle sets give constant-time membership checks, so the intersection size is computed in O(min(|A|,|B|)) and the union size follows from |A| + |B| - |A \u2229 B|."),
         ("Sorting. ", "Candidate pairs and search results are sorted by similarity in descending order."),
         ("Probability and analysis. ", "The estimator J = (matching entries) / h, the band probability 1 - (1 - s^r)^b and the complexity comparison of Section 2.5 are all analysed and verified experimentally in Chapter 4.")])
h("3.5 Visualisation (Dashboard)")
para("The dashboard follows the pipeline. Step 1 shows each document as a card. Step 2 shows the shingles as chips, highlighting "
     "those shared with other documents. Step 3 fills a table whose cells are the MinHash values (rows are hash functions, columns "
     "are documents). Step 4 re-draws the signature as colour-coded bands. Step 5 shows the buckets that contain two or more "
     "documents, in the colour of their band. Step 6 lists candidate pairs with estimated and exact similarity and draws an animated "
     "candidate graph. Step 7 shows the statistics (comparisons, saving, recall), the S-curve for the chosen b and r, and the search "
     "box. The user can step manually or use autoplay.")

# ---------------- CHAPTER 4 ----------------
chapter("Chapter 4: Testing, Results and Discussion")
h("4.1 Test Cases")
para("Fourteen automated tests (tests.js) were written; all 14 pass.")
table([["#", "Test case", "Expected result", "Result"],
       ["T1", "Shingling of the example sentence (k = 2)", "5 shingles: data structures, structures are, ...", "Pass"],
       ["T2", "Identical documents", "Jaccard = 1", "Pass"],
       ["T3", "Identical documents, MinHash", "All signature entries equal, estimate = 1", "Pass"],
       ["T4", "Documents with no common word", "Jaccard = 0", "Pass"],
       ["T5", "Hand-computed example (Section 2.2)", "J = 2/10 = 0.20", "Pass (0.2)"],
       ["T6", "Case and punctuation differences", "Jaccard = 1", "Pass"],
       ["T7", "Empty document", "No error, Jaccard = 0", "Pass"],
       ["T8", "Document shorter than k words", "One shingle", "Pass"],
       ["T9", "k = 1", "Set of distinct words", "Pass"],
       ["T10", "MinHash estimate, h = 400", "Within 0.08 of exact", "Pass (0.345 vs 0.339)"],
       ["T11", "Near-duplicate pair (J = 0.84), b = 20, r = 5", "Becomes a candidate", "Pass"],
       ["T12", "Unrelated document", "Not a candidate", "Pass"],
       ["T13", "Empty MinHash signatures", "Never form an LSH candidate pair", "Pass"],
       ["T14", "400 random trials at s = 0.6", "Candidate rate close to 1 - (1 - s^5)^20 = 0.802", "Pass (0.810)"]],
      [0.4, 2.3, 2.3, 1.3], size=9.5)
h("4.2 Program Execution Results")
para("Run 1 - Dashboard with the eight sample documents (k = 2, h = 40, b = 10, r = 4). Documents 1, 2, 3 are rewrites of one "
     "sentence, 4 and 5 are rewrites of another, 6 and 8 are rewrites of a third, and 7 is unrelated.", b=False)
table([["Pair", "Shared buckets (bands)", "MinHash estimate", "Exact Jaccard", "Label"],
       ["Doc 1 - Doc 3", "\u2265 1", "80%", "73%", "Similar"],
       ["Doc 6 - Doc 8", "\u2265 1", "57%", "59%", "Similar"],
       ["Doc 4 - Doc 5", "\u2265 1", "50%", "48%", "Not similar"]], [1.3, 1.5, 1.2, 1.1, 1.2])
para("For the 8 sample documents brute force needs 28 comparisons while LSH needs 3 (89% fewer), and every pair with exact "
     "similarity of 50% or more was found (recall 100%). The estimates differ from the exact values by at most 7 percentage "
     "points, which is within the expected error for h = 40. The rewrites 1-2 (exact 44%) and 2-3 (30%) are below the 50% level and were not produced as candidates, which is consistent with the S-curve: at b = 10, r = 4 the candidate probability is only about 32% at s = 0.44 and 8% at s = 0.30. Document 7 is not similar to any other document.")
para("Run 2 - Terminal benchmark (node benchmark.js). Synthetic collections were generated in which about 30% of the documents are "
     "copies of an earlier document with 5% to 40% of the words replaced; the other documents are unrelated, 60 words each, k = 2, "
     "h = 100, b = 20, r = 5.")
rows = [["Docs", "Brute force pairs", "LSH candidates", "Pairs saved", "Brute ms", "LSH ms", "Speed-up", "Recall \u226550%", "Recall \u226580%"]]
for x in R["scale"]:
    rows.append([x["n"], f"{x['total']:,}", x["candidates"], f"{x['saved']*100:.2f}%", f"{x['T']['brute']:.0f}", f"{x['lshTotal']:.0f}",
                 f"{x['speedup']:.1f}x", f"{x['recall50']*100:.1f}%", f"{x['recall80']*100:.1f}%"])
table(rows, [0.5, 0.85, 0.7, 0.7, 0.6, 0.6, 0.65, 0.7, 0.7], size=9)
fig("D:/el/dsa/figs/comparisons.png", "Figure 4.1: Number of exact comparisons, brute force versus LSH (log scale)", 4.6)
fig("D:/el/dsa/figs/time.png", "Figure 4.2: Running time versus number of documents", 4.6)
para("Parameter study (n = 500 documents, h = 100):")
rows = [["b", "r", "Threshold (1/b)^(1/r)", "Candidates", "Precision of candidates", "Recall \u226550%", "Recall \u226580%"]]
for x in R["params"]:
    rows.append([x["b"], x["r"], f"{(1/x['b'])**(1/x['r']):.2f}", x["candidates"], f"{x['precision50']*100:.1f}%", f"{x['recall50']*100:.1f}%", f"{x['recall80']*100:.1f}%"])
table(rows, [0.5, 0.5, 1.2, 0.9, 1.3, 0.9, 0.9], size=9.5)
fig("D:/el/dsa/figs/params.png", "Figure 4.3: Effect of the band/row split on recall and precision", 4.6)
para("Accuracy of the MinHash estimate (300 documents, all pairs with true similarity above 0.2):")
rows = [["Hash functions h", "Mean absolute error"]] + [[x["h"], f"{x['mae']:.4f}"] for x in R["error"]]
table(rows, [2, 2])
fig("D:/el/dsa/figs/error.png", "Figure 4.4: Error of the MinHash estimate versus the number of hash functions", 4.6)
h("4.3 Validation of Results")
bullets(["The hand-computed similarity of the two example sentences (2 / 10 = 0.20) equals the value produced by the program (test T5).",
         "The theoretical candidate probability at s = 0.6, b = 20, r = 5 is 1 - (1 - 0.6^5)^20 = 0.802; 400 simulated trials gave 0.810 (test T13), confirming the S-curve formula.",
         "The MinHash estimate error falls from 0.114 (h = 10) to 0.017 (h = 400), following the expected 1/sqrt(h) trend (Figure 4.4).",
         "The brute-force pair counts equal n(n-1)/2 exactly (for example 499,500 for 1,000 documents)."])
h("4.4 Special and Edge Case Handling")
para("Empty documents and documents shorter than k produce an empty or single-shingle set and never cause an error; the Jaccard "
     "function returns 0 when the union is empty. If the chosen number of bands does not divide the number of hash functions, the "
     "interface moves to the nearest divisor so that every band has the same number of rows. Pairs that collide in several bands "
     "are stored once because the candidates are kept in a set. Very long documents only increase the shingle count, while the "
     "signature length stays fixed.")
h("4.5 Discussion")
para("The results confirm the design. First, the number of exact comparisons drops by more than 99.9% for 500 or more documents "
     f"(for example {sc[1000]['candidates']} instead of {sc[1000]['total']:,} for 1,000 documents). Second, the speed-up grows with the "
     f"collection size: at 100 documents LSH is slower ({sc[100]['speedup']:.1f}x) because the fixed cost of computing signatures "
     f"outweighs the cheap exact comparisons, the break-even is between 200 and 500 documents, and at 2,000 documents LSH is "
     f"{sc[2000]['speedup']:.1f} times faster. Brute-force time grows with n\u00b2 while the LSH time grows almost linearly, so the gap "
     "widens with larger collections.")
para("Third, the quality of the filter depends on the band/row split. With b = 20, r = 5 the method found 100% of the pairs with "
     "similarity of 80% or more (the near-duplicate class) but only about 84% of the pairs near 50%, which is expected because the "
     "S-curve threshold is 0.55. Choosing b = 25, r = 4 raised recall at 50% to 98.4% at the cost of more candidates (precision "
     "55% instead of 75%), and b = 10, r = 10 produced no false candidates but found almost none of the moderately similar pairs. "
     "The correct choice therefore depends on the similarity level that the user wants to catch. The system lets the user choose.")
para("The timings were measured with performance.now() in Node.js on a single machine and include JavaScript start-up effects, "
     "so they should be read as relative values.")

# ---------------- CHAPTER 5 ----------------
chapter("Chapter 5: Conclusion and Future Enhancements")
h("5.1 Conclusion")
para("This project implemented a complete near-duplicate document finder based on shingling, MinHash and Locality-Sensitive "
     "Hashing, written from scratch, together with an animated dashboard that shows each stage. The experiments showed that the "
     "method examines only a tiny fraction of all pairs (0.014% of the pairs for 2,000 documents), is 9.7 times faster than brute "
     "force at that size with a gap that keeps growing, finds all pairs of 80% similarity or more, and gives a similarity "
     "estimate whose error shrinks with the number of hash functions. The analysis and the measurements agree on the S-curve "
     "behaviour of the candidate probability, so b and r can be chosen deliberately for a required similarity threshold.")
h("5.2 Learning Outcomes")
para("The project gave practical experience with universal hash functions and the care needed to keep modular arithmetic exact "
     "with limited integer precision, with hash tables and chaining as a real filtering structure instead of a lookup table, and "
     "with set operations for similarity. It showed how a probabilistic method can be analysed (expected value of the estimator, "
     "candidate probability) and then verified by simulation and by unit tests, and how complexity analysis is checked against "
     "measured running times. Building the visualisation also made it clear which intermediate data (signatures, bands, buckets) "
     "are the essential state of the algorithm.")
h("5.3 Future Enhancements")
bullets(["Character shingles and weighted MinHash to detect small spelling changes and give more weight to rare words.",
         "Semantic similarity using sentence embeddings together with another LSH family (random hyperplanes) to catch paraphrases.",
         "File upload for text, PDF and Word documents, and a persistent index so that new documents can be added incrementally.",
         "Automatic selection of b and r from a required similarity threshold and a target recall.",
         "Animated documents moving into buckets and a larger real-world dataset for the benchmark.",
         "A Web Worker or WebAssembly implementation for collections of many thousands of documents."])
h("5.4 Real-World Applications")
bullets(["Plagiarism and duplicate-assignment detection in universities.",
         "Search engines removing near-duplicate web pages and news articles from their index.",
         "Cleaning and de-duplicating text datasets used for training machine-learning models.",
         "Detecting repeated questions in forums and near-duplicate code files in repositories.",
         "Recommendation and clustering of similar content."])

# ---------------- REFERENCES ----------------
d.add_page_break()
center("References", 16, True, 12)
refs = ["Leskovec, J., Rajaraman, A. and Ullman, J. D., Mining of Massive Datasets, 3rd ed., Cambridge University Press, 2020, Chapter 3: Finding Similar Items.",
        "Broder, A. Z., \u201cOn the resemblance and containment of documents,\u201d Proceedings of Compression and Complexity of Sequences, IEEE, 1997, pp. 21-29.",
        "Indyk, P. and Motwani, R., \u201cApproximate nearest neighbors: towards removing the curse of dimensionality,\u201d Proceedings of the 30th ACM Symposium on Theory of Computing, 1998, pp. 604-613.",
        "Cormen, T. H., Leiserson, C. E., Rivest, R. L. and Stein, C., Introduction to Algorithms, 4th ed., MIT Press, 2022 (chapter on hash tables and universal hashing).",
        "Carter, J. L. and Wegman, M. N., \u201cUniversal classes of hash functions,\u201d Journal of Computer and System Sciences, vol. 18, no. 2, 1979, pp. 143-154.",
        "Fowler, G., Noll, L. C. and Vo, P., FNV hash function, http://www.isthe.com/chongo/tech/comp/fnv/ (accessed 2026)."]
for i, r in enumerate(refs, 1):
    para(f"[{i}] {r}", align=WD_ALIGN_PARAGRAPH.LEFT, after=8)

# page numbers in footer
f = sec.footer.paragraphs[0]; f.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = f.add_run(); r.font.size = Pt(10)
for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    if tag:
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tag)
    else:
        e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = txt
    r._r.append(e)

d.save(ROOT / "Project_Report.docx"); print("saved")
