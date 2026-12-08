// Cross-check: exact all-pairs Jaccard from the C engine (finder --pairs)
// must equal the original JavaScript implementation (legacy-js/core.js).
// Run from engine/:  node tests/crosscheck.js ./finder DIR [DIR...]
const { execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');
const C = require('../../legacy-js/core.js');
const [finder, ...dirs] = process.argv.slice(2);
let worst = 0, pairs = 0, failed = 0;
for (const dir of dirs) for (const k of [1, 2, 3, 5]) {
  const files = fs.readdirSync(dir).filter(f => !f.startsWith('.') && fs.statSync(path.join(dir, f)).isFile()).sort();
  const texts = files.map(f => fs.readFileSync(path.join(dir, f), 'latin1'))      // bytes, like the C engine
    .filter(t => !t.includes('\0') && /[a-z0-9]/i.test(t));
  const sets = texts.map(t => C.shingles(t, k));
  const out = execFileSync(finder, ['--pairs', '-s', String(k), '-d', dir], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
  for (const line of out.trim().split('\n')) {
    const [i, j, s] = line.split(',');
    const d = Math.abs(C.jaccard(sets[+i], sets[+j]) - Number(s));
    worst = Math.max(worst, d); pairs++;
    if (d > 1e-12) { failed++; if (failed < 5) console.log(`mismatch ${dir} k=${k} ${i},${j}: C=${s}`); }
  }
}
console.log(`crosscheck     ${pairs} pairs compared, max difference ${worst.toExponential(1)}, ${failed} mismatches`);
process.exit(failed ? 1 : 0);
