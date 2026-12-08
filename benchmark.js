// Terminal benchmark: brute force vs MinHash + LSH.   Run:  node benchmark.js
const C = require('./core.js');
const fs = require('fs');

let seed = 2026;
const rnd = () => { seed = (Math.imul(seed, 1103515245) + 12345) & 0x7fffffff; return seed / 0x7fffffff; };
const VOCAB = Array.from({ length: 3000 }, (_, i) => 'w' + i.toString(36));
const word = () => VOCAB[Math.floor(Math.pow(rnd(), 1.6) * VOCAB.length)]; // skewed like natural text

// ~30% of docs are edited copies of an earlier doc (5-40% of words replaced), the rest are fresh.
function dataset(n, len = 60) {
  seed = 2026 + n;
  const docs = [];
  for (let i = 0; i < n; i++) {
    if (i > 5 && rnd() < 0.3) {
      const src = docs[Math.floor(rnd() * i)].split(' '), rate = 0.05 + rnd() * 0.35;
      docs.push(src.map(w => (rnd() < rate ? word() : w)).join(' '));
    } else docs.push(Array.from({ length: len }, word).join(' '));
  }
  return docs;
}

function run(n, k, h, b) {
  const r = h / b, docs = dataset(n);
  const T = {};
  let t = performance.now();
  const sh = docs.map(d => C.shingles(d, k));
  T.shingle = performance.now() - t;

  t = performance.now();
  const fns = C.makeHashes(h), sigs = sh.map(s => C.minhash(s, fns));
  T.minhash = performance.now() - t;

  t = performance.now();
  const L = C.lsh(sigs, b, r);
  T.lsh = performance.now() - t;

  t = performance.now();
  const cand = [...L.cand].map(c => { const [i, j] = c.split('-').map(Number); return [i, j, C.jaccard(sh[i], sh[j])]; });
  T.verify = performance.now() - t;

  t = performance.now();
  const truth = [];
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) truth.push([i, j, C.jaccard(sh[i], sh[j])]);
  T.brute = performance.now() - t;

  const total = n * (n - 1) / 2, out = { n, k, h, b, r, total, candidates: cand.length, T };
  for (const th of [0.5, 0.8]) {
    const tp = truth.filter(x => x[2] >= th), found = tp.filter(x => L.cand.has(x[0] + '-' + x[1])).length;
    out['true' + th * 100] = tp.length; out['recall' + th * 100] = tp.length ? found / tp.length : 1;
  }
  out.precision50 = cand.length ? cand.filter(x => x[2] >= 0.5).length / cand.length : 1;
  out.lshTotal = T.shingle + T.minhash + T.lsh + T.verify;
  out.speedup = T.brute / out.lshTotal;
  out.saved = 1 - cand.length / total;
  return out;
}

const pad = (v, w) => String(v).padStart(w);
const res = { scale: [], params: [], error: [] };

console.log('\n=== Scaling (k=2, h=100, b=20, r=5) ===');
console.log(pad('docs', 6), pad('brute pairs', 12), pad('LSH cand', 9), pad('saved', 7), pad('brute ms', 9), pad('LSH ms', 8), pad('speedup', 8), pad('recall50', 9), pad('recall80', 9));
for (const n of [100, 200, 500, 1000, 2000]) {
  const o = run(n, 2, 100, 20); res.scale.push(o);
  console.log(pad(n, 6), pad(o.total, 12), pad(o.candidates, 9), pad((o.saved * 100).toFixed(1) + '%', 7), pad(o.T.brute.toFixed(0), 9), pad(o.lshTotal.toFixed(0), 8),
    pad(o.speedup.toFixed(1) + 'x', 8), pad((o.recall50 * 100).toFixed(1) + '%', 9), pad((o.recall80 * 100).toFixed(1) + '%', 9));
}

console.log('\n=== Parameter study (n=500, k=2, h=100) ===');
console.log(pad('b', 4), pad('r', 4), pad('threshold', 10), pad('LSH cand', 9), pad('precision', 10), pad('recall50', 9), pad('recall80', 9));
for (const b of [50, 25, 20, 10, 5]) {
  const o = run(500, 2, 100, b); res.params.push(o);
  console.log(pad(b, 4), pad(o.r, 4), pad(Math.pow(1 / b, 1 / o.r).toFixed(2), 10), pad(o.candidates, 9), pad((o.precision50 * 100).toFixed(1) + '%', 10), pad((o.recall50 * 100).toFixed(1) + '%', 9), pad((o.recall80 * 100).toFixed(1) + '%', 9));
}

console.log('\n=== MinHash estimate error vs number of hash functions (n=300 docs, all pairs with J>0.2) ===');
{
  const docs = dataset(300), sh = docs.map(d => C.shingles(d, 2));
  for (const h of [10, 20, 50, 100, 200, 400]) {
    const fns = C.makeHashes(h), sigs = sh.map(s => C.minhash(s, fns));
    let sum = 0, cnt = 0;
    for (let i = 0; i < 300; i++) for (let j = i + 1; j < 300; j++) {
      const J = C.jaccard(sh[i], sh[j]); if (J > 0.2) { sum += Math.abs(C.est(sigs[i], sigs[j]) - J); cnt++; }
    }
    const mae = sum / cnt; res.error.push({ h, mae, pairs: cnt });
    console.log('h=' + pad(h, 4), ' mean abs error =', mae.toFixed(4), ' (pairs: ' + cnt + ')');
  }
}
fs.writeFileSync('results.json', JSON.stringify(res, null, 1));
console.log('\nsaved results.json');
