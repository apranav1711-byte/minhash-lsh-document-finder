// ============ ALGORITHMS (from scratch) ============
const P = 2147483647; // prime 2^31-1
function clean(t){return t.toLowerCase().replace(/[^a-z0-9\s]/g,' ').split(/\s+/).filter(Boolean)}
function shingles(text,k){const w=clean(text),s=new Set();
  if(w.length<k){if(w.length)s.add(w.join(' '));return s}
  for(let i=0;i+k<=w.length;i++)s.add(w.slice(i,i+k).join(' '));return s}
function fnv(str){let h=2166136261;for(let i=0;i<str.length;i++){h^=str.charCodeAt(i);h=Math.imul(h,16777619)}return (h>>>0)%P}
function mulmod(a,x){const hi=x>>>16,lo=x&65535;return(((a*hi)%P)*65536+a*lo)%P}
let seed=12345;function rnd(){seed=(Math.imul(seed,1103515245)+12345)&0x7fffffff;return seed/0x7fffffff}
function makeHashes(n){seed=12345;const f=[];for(let i=0;i<n;i++)f.push([1+Math.floor(rnd()*(P-2)),Math.floor(rnd()*(P-1))]);return f}
function minhash(set,fns){const xs=[...set].map(fnv);
  if(!xs.length)return fns.map(()=>null);
  return fns.map(([a,b])=>{let m=Infinity;for(const x of xs){const v=(mulmod(a,x)+b)%P;if(v<m)m=v}return m})}
function lsh(sigs,b,r){const buckets=[],cand=new Set();
  for(let i=0;i<b;i++){const m=new Map();
    sigs.forEach((s,d)=>{if(s.some(v=>v===null))return;const key=s.slice(i*r,(i+1)*r).join(',');if(!m.has(key))m.set(key,[]);m.get(key).push(d)});
    buckets.push(m);
    for(const g of m.values())for(let x=0;x<g.length;x++)for(let y=x+1;y<g.length;y++)cand.add(g[x]+'-'+g[y])}
  return{buckets,cand}}
function jaccard(A,B){let i=0;for(const x of A)if(B.has(x))i++;const u=A.size+B.size-i;return u?i/u:0}
function est(a,b){if(!a.length||a.some(v=>v===null)||b.some(v=>v===null))return 0;let m=0;for(let i=0;i<a.length;i++)if(a[i]===b[i])m++;return m/a.length}


if(typeof module!=='undefined')module.exports={clean,shingles,fnv,makeHashes,minhash,lsh,jaccard,est,P};
