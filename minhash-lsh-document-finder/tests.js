// Unit tests. Run: node tests.js
const C = require('./core.js'); let pass = 0, fail = 0;
const T = (name, ok, info = '') => { console.log((ok ? 'PASS' : 'FAIL') + '  ' + name + (info ? '  -> ' + info : '')); ok ? pass++ : fail++; };
const J = (a, b, k = 2) => C.jaccard(C.shingles(a, k), C.shingles(b, k));
const fns = C.makeHashes(100), sig = t => C.minhash(C.shingles(t, 2), fns);

const A = 'Data structures are important for efficient programming', B = 'Efficient programming depends on good data structures';
T('T1 shingling (k=2) of example sentence', [...C.shingles('data structures are important for programming', 2)].join('|') === 'data structures|structures are|are important|important for|for programming');
T('T2 identical documents: Jaccard = 1', J(A, A) === 1, J(A, A));
T('T3 identical documents: signatures equal (estimate = 1)', C.est(sig(A), sig(A)) === 1);
T('T4 disjoint documents: Jaccard = 0', J('alpha beta gamma delta', 'one two three four') === 0);
T('T5 hand-computed example: J(A,B) = 2/10 = 0.2', Math.abs(J(A, B) - 0.2) < 1e-12, J(A, B));
T('T6 punctuation and case ignored', J('Hello, World! Foo bar.', 'hello world foo BAR') === 1);
T('T7 empty document: no crash, Jaccard = 0', J('', 'some text here') === 0 && J('', '') === 0);
T('T8 document shorter than k: becomes one shingle', C.shingles('hi', 3).size === 1);
T('T9 k = 1 gives word set', C.shingles('a b a c', 1).size === 3);
// estimate accuracy on a mid-similarity pair
const base = Array.from({ length: 80 }, (_, i) => 'w' + i), edit = base.map((w, i) => (i % 4 === 0 ? 'x' + i : w));
const t1 = base.join(' '), t2 = edit.join(' '), exact = J(t1, t2), f400 = C.makeHashes(400);
const e = C.est(C.minhash(C.shingles(t1, 2), f400), C.minhash(C.shingles(t2, 2), f400));
T('T10 MinHash estimate within 0.08 of exact (h=400)', Math.abs(e - exact) < 0.08, 'exact ' + exact.toFixed(3) + ' est ' + e.toFixed(3));
// LSH: near-duplicates collide, unrelated do not
const t3 = base.map((w, i) => (i % 20 === 0 ? 'y' + i : w)).join(' ');
const sigs = [sig(t1), sig(t3), sig('completely different words appear in this unrelated sentence about rivers and mountains')];
const L = C.lsh(sigs, 20, 5);
T('T11 LSH: near-duplicate pair (J=' + J(t1, t3).toFixed(2) + ') becomes candidate', L.cand.has('0-1'));
T('T12 LSH: unrelated document is not a candidate', !L.cand.has('0-2') && !L.cand.has('1-2'));
const emptySig = C.minhash(new Set(), fns);
T('T13 empty documents never collide as LSH candidates', C.est(emptySig, emptySig) === 0 && C.lsh([emptySig, emptySig, sig(A)], 20, 5).cand.size === 0);
// S-curve empirical vs theory
let hit = 0, trials = 400; const s0 = base.slice(0, 40), target = 0.6;
for (let t = 0; t < trials; t++) {
  const f = C.makeHashes(100);
  // build two sets with Jaccard 0.6: 30 shared, 10+10 private -> 30/50
  const A1 = new Set(), B1 = new Set(); for (let i = 0; i < 30; i++) { A1.add('s' + t + '_' + i); B1.add('s' + t + '_' + i); }
  for (let i = 0; i < 10; i++) { A1.add('a' + t + '_' + i); B1.add('b' + t + '_' + i); }
  // vary seed per trial by shifting hash params
  const ff = f.map(([a, b], i) => [(a + t * 7919) % (C.P - 1) + 1, (b + t * 104729) % C.P]);
  const sa = C.minhash(A1, ff), sb = C.minhash(B1, ff);
  if (C.lsh([sa, sb], 20, 5).cand.size) hit++;
}
const theory = 1 - Math.pow(1 - Math.pow(0.6, 5), 20);
T('T14 empirical P(candidate) at s=0.6 matches 1-(1-s^r)^b', Math.abs(hit / trials - theory) < 0.07, 'empirical ' + (hit / trials).toFixed(3) + ' theory ' + theory.toFixed(3));
console.log('\n' + pass + ' passed, ' + fail + ' failed'); process.exit(fail ? 1 : 0);
