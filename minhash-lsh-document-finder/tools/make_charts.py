import json, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = json.load(open("results.json"))
INK, BG, ACC, OR = "#161718", "#fffcee", "#0e9f8e", "#f08c00"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.facecolor": BG, "figure.facecolor": "white",
                     "axes.edgecolor": INK, "axes.spines.top": False, "axes.spines.right": False, "font.size": 11})

# 1 S-curve
s = np.linspace(0, 1, 300); fig, ax = plt.subplots(figsize=(6.4, 4))
for (b, r), c in zip([(20, 5), (25, 4), (10, 10), (50, 2)], [INK, ACC, OR, "#e4572e"]):
    ax.plot(s, 1-(1-s**r)**b, color=c, lw=2.4, label=f"b={b}, r={r}")
ax.axvline(0.8, ls="--", color="grey", lw=1); ax.text(0.81, 0.05, "0.8", color="grey")
ax.set_xlabel("true Jaccard similarity s"); ax.set_ylabel("P(pair becomes candidate)"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig("figs/scurve.png", dpi=200); plt.close()

# 2 comparisons
sc = R["scale"]; n = [x["n"] for x in sc]; x = np.arange(len(n)); fig, ax = plt.subplots(figsize=(6.4, 4))
ax.bar(x-0.2, [d["total"] for d in sc], 0.4, color=INK, label="brute force pairs")
ax.bar(x+0.2, [d["candidates"] for d in sc], 0.4, color=OR, label="LSH candidate pairs")
ax.set_yscale("log"); ax.set_xticks(x); ax.set_xticklabels(n); ax.set_xlabel("number of documents"); ax.set_ylabel("exact comparisons (log scale)")
ax.legend(frameon=False); fig.tight_layout(); fig.savefig("figs/comparisons.png", dpi=200); plt.close()

# 3 time
fig, ax = plt.subplots(figsize=(6.4, 4))
ax.plot(n, [d["T"]["brute"] for d in sc], "o-", color=INK, lw=2.4, label="brute force")
ax.plot(n, [d["lshTotal"] for d in sc], "o-", color=OR, lw=2.4, label="MinHash + LSH (total)")
ax.set_xlabel("number of documents"); ax.set_ylabel("time (ms)"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig("figs/time.png", dpi=200); plt.close()

# 4 params
P = R["params"]; lab = [f"b={d['b']}\nr={d['r']}" for d in P]; x = np.arange(len(P)); fig, ax = plt.subplots(figsize=(6.4, 4))
ax.bar(x-0.27, [d["recall50"]*100 for d in P], 0.27, color=INK, label="recall (J>=0.5)")
ax.bar(x, [d["recall80"]*100 for d in P], 0.27, color=ACC, label="recall (J>=0.8)")
ax.bar(x+0.27, [d["precision50"]*100 for d in P], 0.27, color=OR, label="precision of candidates")
ax.set_xticks(x); ax.set_xticklabels(lab); ax.set_ylabel("%"); ax.set_ylim(0, 125); ax.legend(frameon=False, fontsize=9, loc="upper center", ncol=3)
fig.tight_layout(); fig.savefig("figs/params.png", dpi=200); plt.close()

# 5 error
E = R["error"]; hs = [d["h"] for d in E]; fig, ax = plt.subplots(figsize=(6.4, 4))
ax.plot(hs, [d["mae"] for d in E], "o-", color=INK, lw=2.4, label="measured mean abs error")
hh = np.linspace(10, 400, 100); ax.plot(hh, 0.5/np.sqrt(hh)*0.8, "--", color=OR, label="~ 1/sqrt(h) trend")
ax.set_xlabel("number of hash functions h"); ax.set_ylabel("|estimate - exact Jaccard|"); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig("figs/error.png", dpi=200); plt.close()

# 6 pipeline diagram
fig, ax = plt.subplots(figsize=(11, 2.2)); ax.axis("off"); ax.set_xlim(0, 7.4); ax.set_ylim(0, 1)
names = ["documents", "clean +\nshingles", "MinHash\nsignatures", "LSH\nbuckets", "candidate\npairs", "exact\nJaccard", "ranked\nresults"]
for i, t in enumerate(names):
    ax.add_patch(plt.Rectangle((i*1.06, 0.2), 0.92, 0.6, fc=INK if i % 2 == 0 else "#ffd84d", ec=INK, lw=1.5))
    ax.text(i*1.06+0.46, 0.5, t, ha="center", va="center", color="white" if i % 2 == 0 else INK, fontsize=10, fontweight="bold")
    if i < 6: ax.annotate("", xy=(i*1.06+1.05, 0.5), xytext=(i*1.06+0.93, 0.5), arrowprops=dict(arrowstyle="->", color=INK, lw=1.6))
fig.savefig("figs/pipeline.png", dpi=200, bbox_inches="tight"); plt.close()
print("ok")
