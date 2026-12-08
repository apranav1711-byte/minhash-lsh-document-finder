# Near-Duplicate Document Finder

Finds near-duplicate plain-text documents without comparing every pair. The whole similarity engine is written in C with no external libraries: shingles → MinHash → LSH → exact Jaccard → ranking and clustering. A thin Python bridge runs the engine for the browser, and the frontend only displays and animates the engine's JSON.

On 8,000 synthetic documents, LSH checks 1,572 candidate pairs instead of 31,996,000. It finishes in 108 ms instead of 30.8 s (285× faster) and still finds 95% of the truly similar pairs.

## Quick start

```sh
make -C engine                      # build engine/finder
make -C engine test                 # unit tests + CLI checks
python3 server/server.py            # then open http://127.0.0.1:8000
```

From the terminal alone (the engine works without the frontend):

```sh
engine/finder -d data/demo                                   # JSON to stdout
engine/finder -d data/demo -q data/demo_queries/query_hash_tables_edited.txt -o results.json
engine/finder --help
```

`results.json` can be opened in the page with **open a results .json from the CLI**. This works without the server, which makes it a backup for the demo.

Needs a C11 compiler and `make`. `make valgrind` needs valgrind, `make crosscheck` needs Node, and `server/server.py` and `bench/bench.py` need Python 3 (standard library only; the charts are drawn if matplotlib is installed). The engine uses only C11 plus `dirent.h`/`sys/stat.h`, so it should also build with MinGW on Windows, but this hasn't been tested. The tests need a POSIX system: `test_io.c` uses `mkdtemp` and `cli_test.sh` needs `sh`.

## Project structure

| Path | What it holds |
| --- | --- |
| `engine/src/main.c` | CLI: parse arguments, run the pipeline, write JSON or CSV |
| `engine/src/io.c` | Read documents from a folder or file list; skip empty and binary files with a warning |
| `engine/src/dynarray.c` | Growable array (`realloc` doubling) for tokens and the document list |
| `engine/src/tokenizer.c` | Lowercase, treat every non-`[a-z0-9]` byte as a separator, split into words |
| `engine/src/hash.c` | FNV-1a 64-bit string hash, integer mixer, seeded generator (splitmix64) |
| `engine/src/hashset.c` | Hash set of `uint64_t` (open addressing, linear probing, resize at 0.7 load) |
| `engine/src/shingle.c` | Each document's set of k-word shingle hashes |
| `engine/src/jaccard.c` | Exact Jaccard and the brute-force all-pairs baseline |
| `engine/src/minhash.c` | Hash coefficients and the n × k signature matrix |
| `engine/src/lsh.c` | One hash table per band, chained buckets, candidate pairs (deduplicated with a pair set) |
| `engine/src/heap.c` | Min-heap for top-k query matches |
| `engine/src/unionfind.c` | Disjoint sets (path compression, union by rank) for duplicate clusters |
| `engine/src/json_out.c` | Streaming JSON writer with escaping |
| `engine/src/util.c` | Checked allocation and timing helpers |
| `engine/tests/` | One test program per module, `cli_test.sh`, `crosscheck.js` |
| `engine/Makefile` | `make`, `make test`, `make valgrind`, `make crosscheck` |
| `server/server.py` | Thin bridge: saves uploads to a temp folder, runs the engine, returns its JSON |
| `web/index.html` | Frontend: upload or paste, parameters, a view per stage, search, C source panel |
| `data/` | Sample, demo, query and edge-case document sets (see below) |
| `bench/bench.py` | Benchmarks; results in `bench/results/` |
| `legacy-js/` | The first JavaScript prototype, kept only as the reference for `make crosscheck` |

## How it works

1. **Shingles.** Text is lowercased and split into words. Every run of k consecutive words (default k = 2) is hashed with FNV-1a into a 64-bit number and stored in a hash set. A document shorter than k words becomes a single shingle.
2. **MinHash.** There are 100 hash functions of the form h_i(x) = (a_i·x + b_i) mod p, where p = 2³¹ − 1 and x = shingle hash mod p. Because a_i and x are both below 2³¹, the product fits in `uint64_t` with no overflow. Each signature value is the minimum of h_i over the set, and the share of equal positions between two signatures estimates the Jaccard similarity.
3. **LSH.** The signature is split into b = 25 bands of r = 4 rows. Each band is hashed into its own table, and any two documents that share a bucket in any band become a candidate pair. A pair with similarity s becomes a candidate with probability 1 − (1 − s^r)^b. With b = 25 and r = 4 the S-curve's midpoint is (1/b)^(1/r) ≈ 0.45.
4. **Verify.** Only candidate pairs get exact Jaccard. Pairs are labelled *near duplicate* (≥ 0.8), *similar* (≥ 0.5) or *not similar*, sorted, and near duplicates are grouped with union-find.
5. **Query.** A new document is hashed with the same functions and looked up in one bucket per band. A size-k min-heap keeps the best matches.
6. **Baseline.** Brute force compares all n(n−1)/2 pairs. It runs only to measure recall, and `--no-brute` skips it.

### Why b = 25, r = 4

The figures below are for k = 100 hash functions and 1,000 synthetic documents (`bench/results/params.csv`). Recall and precision count pairs with Jaccard ≥ 0.5.

| b × r | Candidate threshold | Candidates | Recall | Precision |
| --- | --- | --- | --- | --- |
| 50 × 2 | 0.14 | 492 | 100% | 26% |
| **25 × 4** | **0.45** | **207** | **97.6%** | **59%** |
| 20 × 5 | 0.55 | 155 | 87.3% | 71% |
| 10 × 10 | 0.79 | 33 | 26.2% | 100% |

At 20 × 5 the threshold sits above the 0.5 "similar" cutoff, so about 1 in 8 similar pairs is missed. 25 × 4 puts the threshold just below the cutoff. Candidates that turn out not to be similar cost nothing in accuracy, because exact Jaccard removes them.

## JSON contract

The frontend reads only these keys and never recomputes them. `--lean` leaves out the keys marked *full*.

| Key | Contents | Drives |
| --- | --- | --- |
| `params` | shingle, hashes, bands, rows, near, similar, seed, prime, threshold | Parameter summary, S-curve |
| `warnings` | Files skipped and why | Notice on the Documents tab |
| `documents` | id, name, words, shingle_count, cluster; *full:* preview, first 20 shingles with a `shared` flag | Cards with shingle chips |
| `hash_functions` *(full)* | [a, b] per hash function | Trace panel |
| `signatures` *(full)* | n × k integers (`[]` for an empty document) | Signature table |
| `bands` *(full)* | Per document, b band keys as 16-digit hex strings (too big for JS numbers) | Band colouring |
| `buckets` *(full)* | Per band: bucket count, and the buckets holding 2+ documents | Documents moving into buckets |
| `candidates` *(full)* | Document id pairs | Lines between documents |
| `trace` *(full)* | Worked example: document 0's first words and h1 of its first shingles | Trace panel |
| `results` | Pair, jaccard, estimate, intersection and set sizes, shared_bands, label; best first | Verdict labels, ranking |
| `clusters` | Groups of document ids | Duplicate groups |
| `query` | Query name and top-k matches with scores and the bands that matched, or `null` | Check a new document |
| `stats` | Pair counts, recall, precision, MinHash error, time per stage in ms | Comparison counter |

`--csv` prints one summary line instead (header: `--csv-header`), which is what the benchmarks use. `--pairs` prints every pair's exact Jaccard.

## Test data

| Folder | Contents |
| --- | --- |
| `data/sample/` | 10 short documents, including one exact copy, used by `make test` and `make valgrind` |
| `data/demo/` | 29 documents for the demo: 6 originals with exact copies, light, medium and heavy edits, half-copied mixes, hand-written paraphrases, and 6 unrelated texts. `data/demo/EXPECTED.md` lists every intended relationship with its true Jaccard |
| `data/demo_queries/` | 3 documents to use with `--query` or "check a new document" |
| `data/edge/` | Uppercase copy, Windows line endings, extra punctuation, Unicode, one word, empty, punctuation only, binary, repeated line. See `data/EDGE_CASES.md` |

`python3 data/make_demo.py` regenerates the demo, query and edge sets. The edits use a fixed seed, so the files come out the same every time.

On `data/demo`, the engine checks 20 of 435 pairs and finds all 19 similar pairs and all 10 near-duplicate pairs.

## Testing

- `make test`: 82 checks in 11 unit-test programs (one per module), plus 19 end-to-end CLI checks. They include ports of all 14 original JavaScript tests, such as the hand-computed J = 0.2 example and the empirical S-curve check.
- `make valgrind`: every test plus the CLI (folder, query, lean, CSV, error paths) under valgrind. Any leak or memory error fails the build.
- `make crosscheck`: exact all-pairs Jaccard from the C engine must equal `legacy-js/core.js` on every bundled set for k = 1, 2, 3 and 5. Currently 2,004 pairs agree with a difference of 0.
- `python3 bench/bench.py`: scaling, parameter and MinHash-error benchmarks (about 1 minute). Writes CSV files and charts to `bench/results/`.

## Benchmarks

Synthetic documents of 80 words; about 30% are edited copies of an earlier document. Settings: k = 100 hash functions, b = 25 bands, r = 4 rows. Times exclude shingling, which both methods share.

| Documents | Brute-force pairs | LSH candidates | Brute force | MinHash + LSH | Speedup | Recall (J ≥ 0.5) |
| --- | --- | --- | --- | --- | --- | --- |
| 1,000 | 499,500 | 207 | 511 ms | 13 ms | 39× | 97.6% |
| 2,000 | 1,999,000 | 389 | 1,981 ms | 28 ms | 71× | 97.4% |
| 4,000 | 7,998,000 | 749 | 7,960 ms | 56 ms | 142× | 93.8% |
| 8,000 | 31,996,000 | 1,572 | 30,770 ms | 108 ms | 285× | 95.1% |

MinHash estimate error (mean |estimate − exact| over pairs with J > 0.2) falls from 0.122 with 10 hash functions to 0.036 with 100 and 0.019 with 400.

## Limits

- The engine measures copied wording, not meaning. The hand-written paraphrases in `data/demo` score about 0.02–0.03.
- Jaccard compares whole documents. A document that copies half of another scores only about 0.3, because the half it didn't copy counts against it.
- Only ASCII letters and digits count as word characters, so text in other scripts acts as separators.
- LSH is probabilistic: a similar pair can be missed. Recall is measured against brute force in every run.
- Clusters chain: if A ≈ B and B ≈ C, union-find puts A, B and C in one group even when A and C are not near duplicates themselves.
