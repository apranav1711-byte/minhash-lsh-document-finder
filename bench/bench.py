#!/usr/bin/env python3
"""Benchmarks for the C engine: brute force vs MinHash + LSH.

    make -C engine && python3 bench/bench.py            # full run (a few minutes)
    python3 bench/bench.py --quick                      # smaller sizes

Builds synthetic collections where about 30% of documents are edited copies
(5-40% of words replaced) of an earlier one, runs `finder --csv --lean` on each,
and writes CSV files to bench/results/:

  scaling.csv   time and comparisons as the collection grows   (k=100, b=25, r=4)
  params.csv    recall vs candidates for every b x r split of k = 100
  error.csv     MinHash estimate error vs number of hash functions

If matplotlib is installed, it also draws bench/results/*.png.
"""
import argparse
import csv
import io
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FINDER = next((p for p in (ROOT / "engine" / "finder", ROOT / "engine" / "finder.exe") if p.exists()), None)
OUT = ROOT / "bench" / "results"


def make_collection(n, length=80, seed=2026):
    """Zipf-like vocabulary so common words repeat, like real text."""
    rng = random.Random(seed + n)
    vocab = [f"w{i}" for i in range(5000)]
    word = lambda: vocab[int(rng.random() ** 1.6 * len(vocab))]
    docs = []
    for i in range(n):
        if i > 5 and rng.random() < 0.3:
            src = docs[rng.randrange(i)].split()
            rate = 0.05 + rng.random() * 0.35
            docs.append(" ".join(word() if rng.random() < rate else w for w in src))
        else:
            docs.append(" ".join(word() for _ in range(length)))
    return docs


def write_collection(docs, folder):
    for i, text in enumerate(docs):
        (folder / f"{i:06d}.txt").write_text(text + "\n")


def run(folder, hashes, bands, rows, brute=True):
    cmd = [str(FINDER), "--csv", "--lean", "-k", str(hashes), "-b", str(bands), "-r", str(rows), "-d", str(folder)]
    if not brute:
        cmd.append("--no-brute")
    out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    header = subprocess.run([str(FINDER), "--csv-header"], check=True, capture_output=True, text=True).stdout
    return next(csv.DictReader(io.StringIO(header + out)))


def save(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"  -> bench/results/{name}")


def fmt(row, *keys):
    return "  ".join(f"{k}={row[k]}" for k in keys)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="smaller collections")
    args = ap.parse_args()
    if not FINDER:
        sys.exit("engine/finder not found: run `make -C engine` first")

    sizes = [100, 250, 500, 1000, 2000] if args.quick else [100, 250, 500, 1000, 2000, 4000, 8000]
    tmp = Path(tempfile.mkdtemp(prefix="finder-bench-"))
    try:
        folders = {}
        for n in sizes + [1000]:
            if n not in folders:
                folders[n] = tmp / str(n)
                folders[n].mkdir()
                write_collection(make_collection(n), folders[n])

        print("scaling (k=100, b=25, r=4)")
        scaling = []
        for n in sizes:
            r = run(folders[n], 100, 25, 4)
            scaling.append(r)
            print("  " + fmt(r, "documents", "brute_pairs", "candidate_pairs", "t_brute", "t_lsh_total", "speedup", "recall_similar"))
        save("scaling.csv", scaling)

        print("parameters (n=1000, k=100)")
        params = []
        for b in (100, 50, 25, 20, 10, 5, 4, 2):
            r = run(folders[1000], 100, b, 100 // b)
            params.append(r)
            print("  " + fmt(r, "bands", "rows", "threshold", "candidate_pairs", "precision_similar", "recall_similar", "recall_near"))
        save("params.csv", params)

        print("MinHash error vs hashes (n=1000, pairs with J > 0.2)")
        error = []
        for k in (10, 20, 50, 100, 200, 400):
            r = run(folders[1000], k, k, 1)
            error.append({"hashes": k, "mae_estimate": r["mae_estimate"], "t_minhash": r["t_minhash"]})
            print(f"  hashes={k}  mae={r['mae_estimate']}")
        save("error.csv", error)
    finally:
        shutil.rmtree(tmp)

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: CSV files written, no charts")
        return

    n = [int(r["documents"]) for r in scaling]
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot(n, [float(r["t_brute"]) for r in scaling], marker="o", label="brute force")
    ax.plot(n, [float(r["t_lsh_total"]) for r in scaling], marker="o", label="MinHash + LSH")
    ax.set_xlabel("documents"); ax.set_ylabel("time (ms)"); ax.legend(); ax.grid(alpha=.3)
    ax.set_title("Time to find similar pairs")
    fig.tight_layout(); fig.savefig(OUT / "time.png", dpi=150)

    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot(n, [int(r["brute_pairs"]) for r in scaling], marker="o", label="brute force pairs")
    ax.plot(n, [int(r["candidate_pairs"]) for r in scaling], marker="o", label="LSH candidate pairs")
    ax.set_yscale("log"); ax.set_xlabel("documents"); ax.set_ylabel("pairs compared"); ax.legend(); ax.grid(alpha=.3)
    ax.set_title("Exact comparisons needed")
    fig.tight_layout(); fig.savefig(OUT / "comparisons.png", dpi=150)

    fig, ax = plt.subplots(figsize=(6, 3.6))
    labels = [f"{r['bands']}x{r['rows']}" for r in params]
    ax.plot(labels, [float(r["recall_similar"]) for r in params], marker="o", label="recall (J >= 0.5)")
    ax.plot(labels, [float(r["precision_similar"]) for r in params], marker="o", label="precision (J >= 0.5)")
    ax.set_xlabel("bands x rows (k = 100)"); ax.set_ylim(0, 1.05); ax.legend(); ax.grid(alpha=.3)
    ax.set_title("Choosing bands and rows")
    fig.tight_layout(); fig.savefig(OUT / "params.png", dpi=150)

    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.plot([r["hashes"] for r in error], [float(r["mae_estimate"]) for r in error], marker="o")
    ax.set_xscale("log"); ax.set_xlabel("hash functions k"); ax.set_ylabel("mean |estimate - exact|"); ax.grid(alpha=.3)
    ax.set_title("MinHash estimate error")
    fig.tight_layout(); fig.savefig(OUT / "error.png", dpi=150)
    print("charts -> bench/results/*.png")


if __name__ == "__main__":
    main()
