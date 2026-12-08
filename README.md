# Visual Near-Duplicate Document Finder

A Data Structures and Algorithms experiential-learning project that finds similar plain-text documents with MinHash and Locality-Sensitive Hashing.

The browser dashboard explains every stage of the pipeline and verifies candidate pairs with exact Jaccard similarity. The supporting Node scripts include repeatable tests and a synthetic scalability benchmark.

## Run the dashboard

Open `index.html` in a modern browser. Load text files or paste documents, then select **find similar documents**. The dashboard starts with an eight-document sample set and supports a step-by-step view of shingling, MinHash, LSH buckets, verification, and results.

## Verify the implementation

```powershell
node tests.js
node benchmark.js
```

`tests.js` runs fourteen correctness and statistical checks. `benchmark.js` regenerates `results.json` with scaling, parameter-tuning, and MinHash-error measurements.

## Project structure

| Path | Purpose |
| --- | --- |
| `index.html` | Self-contained interactive visual dashboard |
| `core.js` | Reusable MinHash, LSH, and Jaccard implementation |
| `tests.js` | Automated verification suite |
| `benchmark.js` | Synthetic benchmark and result generator |
| `results.json` | Latest reproducible benchmark results |
| `figs/` | Charts and dashboard screenshots |
| `tools/` | Scripts for charts, report, presentation, and poster |
| `Project_Report.docx` | Final written report |
| `Project_Presentation.pptx` | Presentation deck |
| `Project_Poster_A3.pptx` | A3 project poster |

## Method

1. Clean text and create a set of overlapping `k`-word shingles.
2. Estimate Jaccard similarity with a fixed-length MinHash signature.
3. Split signatures into bands and hash each band into LSH buckets.
4. Compute exact Jaccard similarity only for pairs that share a bucket.

For `b` bands of `r` rows, a pair with similarity `s` becomes a candidate with probability `1 - (1 - s^r)^b`.

## Limits

The system measures lexical overlap. It is probabilistic at the LSH candidate stage, so tuning bands and rows trades recall against the number of exact checks. The current dashboard accepts plain-text inputs.
