#!/bin/sh
# End-to-end checks of the finder command. Usage: sh tests/cli_test.sh ./finder
FINDER=${1:-./finder}
DATA=../data
pass=0; fail=0
ok()   { pass=$((pass + 1)); }
bad()  { fail=$((fail + 1)); echo "FAIL  $1"; }
check() { if eval "$2"; then ok; else bad "$1"; fi; }
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
json() { python3 -c "import json,sys; d=json.load(open('$1')); sys.exit(0 if ($2) else 1)"; }

$FINDER -d $DATA/sample -q $DATA/query.txt > $TMP/out.json 2> $TMP/err
check "sample run exits 0" "[ $? -eq 0 ]"
check "output is valid JSON with every contract key" \
  "json $TMP/out.json \"all(k in d for k in ['params','documents','signatures','bands','buckets','candidates','results','query','clusters','stats'])\""
check "exact copy found as near duplicate" \
  "json $TMP/out.json \"any(d['documents'][r['a']]['name']=='01_data_structures.txt' and d['documents'][r['b']]['name']=='09_data_structures_copy.txt' and r['jaccard']==1 and r['label']=='near_duplicate' for r in d['results'])\""
check "exact copies form a cluster" "json $TMP/out.json \"[0,8] in d['clusters']\""
check "results sorted by Jaccard, best first" \
  "json $TMP/out.json \"all(a['jaccard']>=b['jaccard'] for a,b in zip(d['results'],d['results'][1:]))\""
check "query finds the hash-table document first" \
  "json $TMP/out.json \"d['query']['matches'][0]['doc']==3\""
check "recall measured against brute force" "json $TMP/out.json \"d['stats']['brute_force'] and 0<=d['stats']['recall_similar']<=1\""
check "signature shape n x k" "json $TMP/out.json \"len(d['signatures'])==10 and all(len(s)==100 for s in d['signatures'])\""
check "64-bit values written as hex strings" "json $TMP/out.json \"all(len(x)==16 for x in d['bands'][0])\""

$FINDER --lean -d $DATA/sample > $TMP/lean.json
check "lean output omits signatures and buckets" "json $TMP/lean.json \"'signatures' not in d and 'buckets' not in d and 'results' in d\""

cols_head=$($FINDER --csv-header | awk -F, '{print NF}')
cols_row=$($FINDER --csv -d $DATA/sample | awk -F, '{print NF}')
check "CSV row matches header ($cols_row vs $cols_head columns)" "[ '$cols_head' = '$cols_row' ]"

pairs=$($FINDER --pairs -d $DATA/sample | wc -l)
check "--pairs prints all 45 pairs" "[ $pairs -eq 45 ]"

$FINDER -d $DATA/no-such-folder > /dev/null 2> $TMP/err; rc=$?
check "missing folder exits 1 with a message" "[ $rc -eq 1 ] && grep -q 'cannot open folder' $TMP/err"
$FINDER -k 100 -b 30 -r 3 -d $DATA/sample > /dev/null 2> $TMP/err; rc=$?
check "b x r != k exits 2 with a message" "[ $rc -eq 2 ] && grep -q 'must equal hashes' $TMP/err"
$FINDER --bogus > /dev/null 2>&1; rc=$?
check "unknown option exits 2" "[ $rc -eq 2 ]"
$FINDER > /dev/null 2>&1; rc=$?
check "no input exits 2" "[ $rc -eq 2 ]"

mkdir $TMP/in
printf 'only one real document here\n' > $TMP/in/a.txt
: > $TMP/in/empty.txt
$FINDER -d $TMP/in > /dev/null 2> $TMP/err; rc=$?
check "fewer than 2 usable documents exits 1" "[ $rc -eq 1 ] && grep -q 'at least 2 documents' $TMP/err"
check "empty file reported as a warning" "grep -q 'empty.txt: no readable words' $TMP/err"
printf 'only one real document here too\n' > $TMP/in/b.txt
printf 'name with "quotes"\n' > "$TMP/in/we\"ird name.txt"
$FINDER -d $TMP/in > $TMP/w.json 2>/dev/null
check "odd file names are escaped in JSON" "json $TMP/w.json \"any(x['name']==chr(34).join(['we','ird name.txt']) for x in d['documents']) and len(d['warnings'])==1\""

printf '%-14s %3d passed, %d failed\n' "cli" $pass $fail
[ $fail -eq 0 ]
