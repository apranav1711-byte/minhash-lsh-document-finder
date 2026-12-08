/* main.c - command-line near-duplicate document finder.
 *
 * Pipeline: read documents -> tokenize -> k-word shingles (hash sets)
 *        -> MinHash signatures -> LSH band buckets -> candidate pairs
 *        -> exact Jaccard on candidates -> labels, clusters, optional query
 *        -> brute-force baseline for recall -> JSON (or CSV) output.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "dynarray.h"
#include "hash.h"
#include "hashset.h"
#include "heap.h"
#include "io.h"
#include "jaccard.h"
#include "json_out.h"
#include "lsh.h"
#include "minhash.h"
#include "shingle.h"
#include "tokenizer.h"
#include "unionfind.h"
#include "util.h"

#define VERSION "1.0"
#define SAMPLE_SHINGLES 20      /* shingles kept as text per document */
#define PREVIEW_BYTES 220       /* start of each document, for the frontend */
#define TRACE_SHINGLES 4

/* ------------------------------------------------------------------ options */

typedef struct {
    const char *dir, *query, *out;
    DynArray files;                    /* const char* */
    int shingle, hashes, bands, rows, top;
    double near, similar;
    unsigned long long seed;
    int lean, no_brute, csv, csv_header, pairs;
} Options;

static void usage(FILE *f) {
    fputs(
        "usage: finder [options] [-d DIR] [FILE...]\n"
        "\n"
        "Finds near-duplicate plain-text documents with MinHash + LSH.\n"
        "\n"
        "  -d, --dir DIR      read every file in DIR (sorted by name)\n"
        "  -s, --shingle N    words per shingle            (default 2)\n"
        "  -k, --hashes N     MinHash functions            (default 100)\n"
        "  -b, --bands N      LSH bands                    (default 25)\n"
        "  -r, --rows N       rows per band, b*r must be k (default 4)\n"
        "  -t, --near X       near-duplicate threshold     (default 0.8)\n"
        "      --similar X    similar threshold            (default 0.5)\n"
        "  -q, --query FILE   rank stored documents by similarity to FILE\n"
        "  -n, --top N        matches kept for --query     (default 5)\n"
        "      --seed N       seed for hash coefficients   (default 42)\n"
        "  -o, --out FILE     write JSON to FILE           (default stdout)\n"
        "      --lean         leave out per-document detail (shingles,\n"
        "                     signatures, bands, buckets)\n"
        "      --no-brute     skip the brute-force baseline (no recall)\n"
        "      --csv          print one CSV summary line instead of JSON\n"
        "      --csv-header   print the CSV header line and exit\n"
        "      --pairs        print every pair's exact Jaccard as CSV and exit\n"
        "  -h, --help         show this help\n",
        f);
}

static int fail_usage(const char *msg, const char *arg) {
    fprintf(stderr, "error: %s%s%s\n", msg, arg ? " " : "", arg ? arg : "");
    fputs("run 'finder --help' for usage\n", stderr);
    return 2;
}

static int parse_int(const char *s, int lo, int hi, int *out) {
    char *end;
    long v = strtol(s, &end, 10);
    if (*s == '\0' || *end != '\0' || v < lo || v > hi) return -1;
    *out = (int)v;
    return 0;
}

static int parse_frac(const char *s, double *out) {
    char *end;
    double v = strtod(s, &end);
    if (*s == '\0' || *end != '\0' || !(v >= 0.0 && v <= 1.0)) return -1;
    *out = v;
    return 0;
}

static int is_opt(const char *a, const char *s, const char *l) {
    return (s && strcmp(a, s) == 0) || strcmp(a, l) == 0;
}

/* returns -1 to continue, otherwise an exit code */
static int parse_args(int argc, char **argv, Options *o) {
    memset(o, 0, sizeof *o);
    da_init(&o->files, sizeof(const char *));
    o->shingle = 2; o->hashes = 100; o->bands = 25; o->rows = 4; o->top = 5;
    o->near = 0.8; o->similar = 0.5; o->seed = 42;

    for (int i = 1; i < argc; i++) {
        const char *a = argv[i];
        const char *v = i + 1 < argc ? argv[i + 1] : NULL;
#define NEED_VALUE() do { if (!v) return fail_usage("missing value for", a); i++; } while (0)
        if (is_opt(a, "-h", "--help")) { usage(stdout); return 0; }
        else if (is_opt(a, "-d", "--dir")) { NEED_VALUE(); o->dir = v; }
        else if (is_opt(a, "-q", "--query")) { NEED_VALUE(); o->query = v; }
        else if (is_opt(a, "-o", "--out")) { NEED_VALUE(); o->out = v; }
        else if (is_opt(a, "-s", "--shingle")) {
            NEED_VALUE(); if (parse_int(v, 1, 16, &o->shingle)) return fail_usage("shingle size must be 1-16, got", v);
        } else if (is_opt(a, "-k", "--hashes")) {
            NEED_VALUE(); if (parse_int(v, 1, 4096, &o->hashes)) return fail_usage("hashes must be 1-4096, got", v);
        } else if (is_opt(a, "-b", "--bands")) {
            NEED_VALUE(); if (parse_int(v, 1, 4096, &o->bands)) return fail_usage("bands must be 1-4096, got", v);
        } else if (is_opt(a, "-r", "--rows")) {
            NEED_VALUE(); if (parse_int(v, 1, 4096, &o->rows)) return fail_usage("rows must be 1-4096, got", v);
        } else if (is_opt(a, "-n", "--top")) {
            NEED_VALUE(); if (parse_int(v, 1, 1000000, &o->top)) return fail_usage("top must be a positive number, got", v);
        } else if (is_opt(a, "-t", "--near")) {
            NEED_VALUE(); if (parse_frac(v, &o->near)) return fail_usage("near threshold must be 0-1, got", v);
        } else if (is_opt(a, NULL, "--similar")) {
            NEED_VALUE(); if (parse_frac(v, &o->similar)) return fail_usage("similar threshold must be 0-1, got", v);
        } else if (is_opt(a, NULL, "--seed")) {
            NEED_VALUE(); char *end; o->seed = strtoull(v, &end, 10);
            if (*v == '\0' || *end != '\0') return fail_usage("seed must be a number, got", v);
        } else if (is_opt(a, NULL, "--lean")) o->lean = 1;
        else if (is_opt(a, NULL, "--no-brute")) o->no_brute = 1;
        else if (is_opt(a, NULL, "--csv")) o->csv = 1;
        else if (is_opt(a, NULL, "--csv-header")) o->csv_header = 1;
        else if (is_opt(a, NULL, "--pairs")) o->pairs = 1;
        else if (a[0] == '-' && a[1] != '\0') return fail_usage("unknown option", a);
        else da_push(&o->files, &argv[i]);
#undef NEED_VALUE
    }
    if (o->bands * o->rows != o->hashes) {
        fprintf(stderr, "error: bands x rows must equal hashes (got %d x %d = %d, hashes = %d)\n",
                o->bands, o->rows, o->bands * o->rows, o->hashes);
        return 2;
    }
    if (o->similar > o->near) return fail_usage("--similar must not be above --near", NULL);
    return -1;
}

/* ------------------------------------------------------------------ run state */

typedef struct {
    int a, b;
    double jaccard, estimate;
    size_t inter;
    int shared_bands;
} Result;

typedef struct { int doc, band; } Hit;

typedef struct {
    Options *o;
    int n, k;
    DynArray docs, warnings;       /* InputDoc, char* */
    Tokens *tokens;
    Shingles *sh;
    const HashSet **sets;
    MinHash mh;
    uint32_t *sigs;
    unsigned char *valid;
    Lsh lsh;
    DynArray pairs;                /* Pair */
    HashSet cand;
    Result *results;
    int nresults;
    int *cluster_of;               /* cluster root per document, -1 if alone */
    /* query */
    InputDoc qdoc;
    int has_query;
    Tokens qtok;
    Shingles qsh;
    uint32_t *qsig;
    DynArray qhits;                /* Hit */
    HeapItem *qtop;
    int nqtop;
    /* brute force */
    int brute_done;
    long long true_sim, found_sim, true_near, found_near, err_pairs, cand_sim;
    double err_sum;
    double t_read, t_shingle, t_minhash, t_lsh, t_verify, t_query, t_brute;
} Run;

static const char *label_of(double j, const Options *o) {
    return j >= o->near ? "near_duplicate" : j >= o->similar ? "similar" : "not_similar";
}

static int cmp_results(const void *x, const void *y) {
    const Result *a = x, *b = y;
    if (a->jaccard != b->jaccard) return a->jaccard < b->jaccard ? 1 : -1;
    if (a->a != b->a) return a->a - b->a;
    return a->b - b->b;
}

typedef struct { Run *run; FILE *pairs_out; } BruteCtx;

static void brute_visit(int i, int j, double s, void *vctx) {
    BruteCtx *c = vctx;
    Run *r = c->run;
    if (c->pairs_out) { fprintf(c->pairs_out, "%d,%d,%.17g\n", i, j, s); return; }
    int is_cand = hs_contains(&r->cand, pair_key(i, j, r->n));
    if (s >= r->o->similar) { r->true_sim++; r->found_sim += is_cand; }
    if (s >= r->o->near)    { r->true_near++; r->found_near += is_cand; }
    if (s > 0.2) {
        const uint32_t *x = r->sigs + (size_t)i * r->k, *y = r->sigs + (size_t)j * r->k;
        r->err_sum += fabs(minhash_estimate(x, y, r->k) - s);
        r->err_pairs++;
    }
}

/* ------------------------------------------------------------------ stages */

static int stage_read(Run *r) {
    char err[1024] = "";
    double t = now_ms();
    if (r->o->dir && io_add_folder(r->o->dir, &r->docs, &r->warnings, err, sizeof err) != 0) {
        fprintf(stderr, "error: %s\n", err);
        return 1;
    }
    for (size_t i = 0; i < r->o->files.len; i++)
        if (io_add_file(DA_GET(&r->o->files, const char *, i), &r->docs, &r->warnings, err, sizeof err) != 0) {
            fprintf(stderr, "error: %s\n", err);
            return 1;
        }
    if (r->o->query) {
        if (io_read_file(r->o->query, &r->qdoc.text, &r->qdoc.len, err, sizeof err) != 0) {
            fprintf(stderr, "error: %s\n", err);
            return 1;
        }
        r->qdoc.name = xstrdup(io_basename(r->o->query));
        r->has_query = 1;
    }
    r->t_read = now_ms() - t;
    for (size_t i = 0; i < r->warnings.len; i++)
        fprintf(stderr, "warning: %s\n", DA_GET(&r->warnings, char *, i));
    r->n = (int)r->docs.len;
    if (r->n < 2) {
        fprintf(stderr, "error: need at least 2 documents with text, found %d\n", r->n);
        return 1;
    }
    return 0;
}

static void stage_shingle(Run *r) {
    double t = now_ms();
    int samples = r->o->lean ? TRACE_SHINGLES : SAMPLE_SHINGLES;
    r->tokens = xcalloc((size_t)r->n, sizeof(Tokens));
    r->sh = xcalloc((size_t)r->n, sizeof(Shingles));
    r->sets = xmalloc((size_t)r->n * sizeof(HashSet *));
    for (int d = 0; d < r->n; d++) {
        InputDoc *doc = da_at(&r->docs, (size_t)d);
        tokenize(doc->text, doc->len, &r->tokens[d]);
        shingles_build(&r->tokens[d], r->o->shingle, samples, &r->sh[d]);
        r->sets[d] = &r->sh[d].set;
    }
    r->t_shingle = now_ms() - t;
}

static void stage_minhash(Run *r) {
    double t = now_ms();
    minhash_init(&r->mh, r->k, r->o->seed);
    r->sigs = xmalloc((size_t)r->n * r->k * sizeof(uint32_t));
    r->valid = xmalloc((size_t)r->n);
    for (int d = 0; d < r->n; d++)
        r->valid[d] = (unsigned char)minhash_signature(&r->mh, &r->sh[d].set, r->sigs + (size_t)d * r->k);
    r->t_minhash = now_ms() - t;
}

static void stage_lsh(Run *r) {
    double t = now_ms();
    lsh_build(&r->lsh, r->sigs, r->valid, r->n, r->o->bands, r->o->rows);
    da_init(&r->pairs, sizeof(Pair));
    hs_init(&r->cand, (size_t)r->n * 4);
    lsh_candidates(&r->lsh, &r->pairs, &r->cand);
    r->t_lsh = now_ms() - t;
}

static void stage_verify(Run *r) {
    double t = now_ms();
    r->nresults = (int)r->pairs.len;
    r->results = xmalloc((size_t)(r->nresults ? r->nresults : 1) * sizeof(Result));
    for (int i = 0; i < r->nresults; i++) {
        Pair p = DA_GET(&r->pairs, Pair, i);
        Result *res = &r->results[i];
        res->a = p.a;
        res->b = p.b;
        res->jaccard = jaccard(r->sets[p.a], r->sets[p.b], &res->inter);
        res->estimate = minhash_estimate(r->sigs + (size_t)p.a * r->k, r->sigs + (size_t)p.b * r->k, r->k);
        res->shared_bands = lsh_shared_bands(&r->lsh, p.a, p.b);
        if (res->jaccard >= r->o->similar) r->cand_sim++;
    }
    qsort(r->results, (size_t)r->nresults, sizeof(Result), cmp_results);

    /* clusters: union every verified near-duplicate pair */
    UnionFind uf;
    uf_init(&uf, r->n);
    for (int i = 0; i < r->nresults; i++)
        if (r->results[i].jaccard >= r->o->near) uf_union(&uf, r->results[i].a, r->results[i].b);
    int *size = xcalloc((size_t)r->n, sizeof(int));
    r->cluster_of = xmalloc((size_t)r->n * sizeof(int));
    for (int d = 0; d < r->n; d++) size[uf_find(&uf, d)]++;
    for (int d = 0; d < r->n; d++) {
        int root = uf_find(&uf, d);
        r->cluster_of[d] = size[root] > 1 ? root : -1;
    }
    free(size);
    uf_free(&uf);
    r->t_verify = now_ms() - t;
}

static void stage_query(Run *r) {
    if (!r->has_query) return;
    double t = now_ms();
    tokenize(r->qdoc.text, r->qdoc.len, &r->qtok);
    shingles_build(&r->qtok, r->o->shingle, SAMPLE_SHINGLES, &r->qsh);
    r->qsig = xmalloc((size_t)r->k * sizeof(uint32_t));
    da_init(&r->qhits, sizeof(Hit));
    MinHeap heap;
    heap_init(&heap, r->o->top);
    if (minhash_signature(&r->mh, &r->qsh.set, r->qsig)) {
        unsigned char *seen = xcalloc((size_t)r->n, 1);
        for (int band = 0; band < r->o->bands; band++) {        /* one hash lookup per band */
            const Bucket *bk = lsh_find(&r->lsh, band, r->qsig + (size_t)band * r->o->rows);
            if (!bk) continue;
            for (int x = 0; x < bk->ndocs; x++) {
                Hit h = { bk->docs[x], band };
                da_push(&r->qhits, &h);
                if (!seen[h.doc]) {
                    seen[h.doc] = 1;
                    HeapItem item = { jaccard(&r->qsh.set, r->sets[h.doc], NULL), h.doc };
                    heap_offer_topk(&heap, item, r->o->top);
                }
            }
        }
        free(seen);
    }
    r->qtop = xmalloc((size_t)(heap.size ? heap.size : 1) * sizeof(HeapItem));
    r->nqtop = heap_drain_desc(&heap, r->qtop);
    heap_free(&heap);
    r->t_query = now_ms() - t;
}

static void stage_brute(Run *r) {
    if (r->o->no_brute) return;
    BruteCtx ctx = { r, NULL };
    double t = now_ms();
    brute_force(r->sets, r->n, brute_visit, &ctx);
    r->t_brute = now_ms() - t;
    r->brute_done = 1;
}

/* ------------------------------------------------------------------ output */

static long long brute_pairs(const Run *r) { return (long long)r->n * (r->n - 1) / 2; }
static double ratio(long long a, long long b) { return b ? (double)a / (double)b : 1.0; }
static double threshold(const Options *o) { return pow(1.0 / o->bands, 1.0 / o->rows); }

static size_t utf8_cut(const char *s, size_t len, size_t max) {
    if (len <= max) return len;
    size_t n = max;
    while (n > 0 && ((unsigned char)s[n] & 0xC0) == 0x80) n--;   /* don't split a character */
    return n;
}

static void write_shingle_samples(JsonWriter *w, const Run *r, const Shingles *s, int self) {
    jw_arr_begin(w);
    for (int i = 0; i < s->nsamples; i++) {
        int shared = 0;
        for (int d = 0; d < r->n && !shared; d++)
            if (d != self && hs_contains(r->sets[d], s->sample_hash[i])) shared = 1;
        jw_obj_begin(w);
        jw_key(w, "text"); jw_str(w, s->samples[i]);
        jw_key(w, "shared"); jw_bool(w, shared);
        jw_obj_end(w);
    }
    jw_arr_end(w);
}

static void write_json(FILE *f, const Run *r) {
    const Options *o = r->o;
    JsonWriter w;
    jw_init(&w, f);
    jw_obj_begin(&w);
    jw_key(&w, "engine"); jw_str(&w, "near-dup-finder " VERSION);

    jw_key(&w, "params"); jw_obj_begin(&w);
    jw_key(&w, "shingle"); jw_int(&w, o->shingle);
    jw_key(&w, "hashes"); jw_int(&w, o->hashes);
    jw_key(&w, "bands"); jw_int(&w, o->bands);
    jw_key(&w, "rows"); jw_int(&w, o->rows);
    jw_key(&w, "near"); jw_num(&w, o->near);
    jw_key(&w, "similar"); jw_num(&w, o->similar);
    jw_key(&w, "top"); jw_int(&w, o->top);
    jw_key(&w, "seed"); jw_int(&w, (long long)o->seed);
    jw_key(&w, "prime"); jw_int(&w, (long long)MH_PRIME);
    jw_key(&w, "threshold"); jw_num(&w, threshold(o));
    jw_key(&w, "lean"); jw_bool(&w, o->lean);
    jw_obj_end(&w);

    jw_key(&w, "warnings"); jw_arr_begin(&w);
    for (size_t i = 0; i < r->warnings.len; i++) jw_str(&w, DA_GET(&r->warnings, char *, i));
    jw_arr_end(&w);

    jw_key(&w, "documents"); jw_arr_begin(&w);
    for (int d = 0; d < r->n; d++) {
        const InputDoc *doc = da_at(&r->docs, (size_t)d);
        jw_obj_begin(&w);
        jw_key(&w, "id"); jw_int(&w, d);
        jw_key(&w, "name"); jw_str(&w, doc->name);
        jw_key(&w, "words"); jw_int(&w, (long long)tok_count(&r->tokens[d]));
        jw_key(&w, "shingle_count"); jw_int(&w, (long long)r->sh[d].set.size);
        jw_key(&w, "cluster"); if (r->cluster_of[d] >= 0) jw_int(&w, r->cluster_of[d]); else jw_null(&w);
        if (!o->lean) {
            jw_key(&w, "preview"); jw_strn(&w, doc->text, utf8_cut(doc->text, doc->len, PREVIEW_BYTES));
            jw_key(&w, "truncated"); jw_bool(&w, doc->len > PREVIEW_BYTES);
            jw_key(&w, "shingles"); write_shingle_samples(&w, r, &r->sh[d], d);
        }
        jw_obj_end(&w);
    }
    jw_arr_end(&w);

    if (!o->lean) {
        jw_key(&w, "hash_functions"); jw_arr_begin(&w);
        for (int i = 0; i < r->k; i++) {
            jw_arr_begin(&w); jw_int(&w, (long long)r->mh.a[i]); jw_int(&w, (long long)r->mh.b[i]); jw_arr_end(&w);
        }
        jw_arr_end(&w);

        jw_key(&w, "signatures"); jw_arr_begin(&w);       /* empty document -> [] */
        for (int d = 0; d < r->n; d++) {
            jw_arr_begin(&w);
            if (r->valid[d])
                for (int i = 0; i < r->k; i++) jw_int(&w, r->sigs[(size_t)d * r->k + i]);
            jw_arr_end(&w);
        }
        jw_arr_end(&w);

        jw_key(&w, "bands"); jw_arr_begin(&w);
        for (int d = 0; d < r->n; d++) {
            jw_arr_begin(&w);
            if (r->valid[d])
                for (int b = 0; b < o->bands; b++)
                    jw_hex64(&w, lsh_band_key(r->sigs + (size_t)d * r->k + (size_t)b * o->rows, o->rows));
            jw_arr_end(&w);
        }
        jw_arr_end(&w);

        /* per band: number of buckets, and the buckets holding 2+ documents */
        jw_key(&w, "buckets"); jw_arr_begin(&w);
        for (int b = 0; b < o->bands; b++) {
            const BandTable *t = &r->lsh.tables[b];
            jw_obj_begin(&w);
            jw_key(&w, "band"); jw_int(&w, b);
            jw_key(&w, "keys"); jw_int(&w, (long long)t->nkeys);
            jw_key(&w, "shared"); jw_arr_begin(&w);
            for (size_t h = 0; h < t->nheads; h++)
                for (const Bucket *bk = t->heads[h]; bk; bk = bk->next) {
                    if (bk->ndocs < 2) continue;
                    jw_obj_begin(&w);
                    jw_key(&w, "key"); jw_hex64(&w, bk->key);
                    jw_key(&w, "docs"); jw_arr_begin(&w);
                    for (int x = 0; x < bk->ndocs; x++) jw_int(&w, bk->docs[x]);
                    jw_arr_end(&w);
                    jw_obj_end(&w);
                }
            jw_arr_end(&w);
            jw_obj_end(&w);
        }
        jw_arr_end(&w);

        jw_key(&w, "candidates"); jw_arr_begin(&w);
        for (size_t i = 0; i < r->pairs.len; i++) {
            Pair p = DA_GET(&r->pairs, Pair, i);
            jw_arr_begin(&w); jw_int(&w, p.a); jw_int(&w, p.b); jw_arr_end(&w);
        }
        jw_arr_end(&w);

        /* worked example for the frontend's trace panel: document 0, hash function 0 */
        jw_key(&w, "trace"); jw_obj_begin(&w);
        jw_key(&w, "doc"); jw_int(&w, 0);
        jw_key(&w, "words"); jw_arr_begin(&w);
        for (size_t i = 0; i < tok_count(&r->tokens[0]) && i < 8; i++) jw_str(&w, tok_word(&r->tokens[0], i));
        jw_arr_end(&w);
        jw_key(&w, "a"); jw_int(&w, (long long)r->mh.a[0]);
        jw_key(&w, "b"); jw_int(&w, (long long)r->mh.b[0]);
        jw_key(&w, "minhash"); jw_arr_begin(&w);
        for (int i = 0; i < r->sh[0].nsamples && i < TRACE_SHINGLES; i++) {
            uint64_t hv = r->sh[0].sample_hash[i];
            jw_obj_begin(&w);
            jw_key(&w, "shingle"); jw_str(&w, r->sh[0].samples[i]);
            jw_key(&w, "hash"); jw_hex64(&w, hv);
            jw_key(&w, "x"); jw_int(&w, (long long)(hv % MH_PRIME));
            jw_key(&w, "h1"); jw_int(&w, (long long)minhash_apply(&r->mh, 0, hv));
            jw_obj_end(&w);
        }
        jw_arr_end(&w);
        jw_obj_end(&w);
    }

    jw_key(&w, "results"); jw_arr_begin(&w);
    for (int i = 0; i < r->nresults; i++) {
        const Result *x = &r->results[i];
        jw_obj_begin(&w);
        jw_key(&w, "a"); jw_int(&w, x->a);
        jw_key(&w, "b"); jw_int(&w, x->b);
        jw_key(&w, "jaccard"); jw_num(&w, x->jaccard);
        jw_key(&w, "estimate"); jw_num(&w, x->estimate);
        jw_key(&w, "inter"); jw_int(&w, (long long)x->inter);
        jw_key(&w, "size_a"); jw_int(&w, (long long)r->sh[x->a].set.size);
        jw_key(&w, "size_b"); jw_int(&w, (long long)r->sh[x->b].set.size);
        jw_key(&w, "shared_bands"); jw_int(&w, x->shared_bands);
        jw_key(&w, "label"); jw_str(&w, label_of(x->jaccard, o));
        jw_obj_end(&w);
    }
    jw_arr_end(&w);

    jw_key(&w, "clusters"); jw_arr_begin(&w);
    for (int root = 0; root < r->n; root++) {
        int first = 1;
        for (int d = 0; d < r->n; d++) {
            if (r->cluster_of[d] != root) continue;
            if (first) { jw_arr_begin(&w); first = 0; }
            jw_int(&w, d);
        }
        if (!first) jw_arr_end(&w);
    }
    jw_arr_end(&w);

    jw_key(&w, "query");
    if (!r->has_query) jw_null(&w);
    else {
        jw_obj_begin(&w);
        jw_key(&w, "name"); jw_str(&w, r->qdoc.name);
        jw_key(&w, "words"); jw_int(&w, (long long)tok_count(&r->qtok));
        jw_key(&w, "shingle_count"); jw_int(&w, (long long)r->qsh.set.size);
        jw_key(&w, "candidates"); {
            unsigned char *seen = xcalloc((size_t)r->n, 1);
            long long c = 0;
            for (size_t i = 0; i < r->qhits.len; i++) {
                Hit h = DA_GET(&r->qhits, Hit, i);
                if (!seen[h.doc]) { seen[h.doc] = 1; c++; }
            }
            free(seen);
            jw_int(&w, c);
        }
        jw_key(&w, "matches"); jw_arr_begin(&w);
        for (int i = 0; i < r->nqtop; i++) {
            int d = r->qtop[i].id;
            jw_obj_begin(&w);
            jw_key(&w, "doc"); jw_int(&w, d);
            jw_key(&w, "jaccard"); jw_num(&w, r->qtop[i].score);
            jw_key(&w, "estimate"); jw_num(&w, minhash_estimate(r->qsig, r->sigs + (size_t)d * r->k, r->k));
            jw_key(&w, "label"); jw_str(&w, label_of(r->qtop[i].score, o));
            jw_key(&w, "bands"); jw_arr_begin(&w);
            for (size_t h = 0; h < r->qhits.len; h++) {
                Hit hit = DA_GET(&r->qhits, Hit, h);
                if (hit.doc == d) jw_int(&w, hit.band);
            }
            jw_arr_end(&w);
            jw_obj_end(&w);
        }
        jw_arr_end(&w);
        jw_obj_end(&w);
    }

    jw_key(&w, "stats"); jw_obj_begin(&w);
    jw_key(&w, "documents"); jw_int(&w, r->n);
    jw_key(&w, "brute_pairs"); jw_int(&w, brute_pairs(r));
    jw_key(&w, "candidate_pairs"); jw_int(&w, (long long)r->pairs.len);
    jw_key(&w, "saved"); jw_num(&w, brute_pairs(r) ? 1.0 - (double)r->pairs.len / brute_pairs(r) : 0.0);
    jw_key(&w, "precision_similar"); jw_num(&w, ratio(r->cand_sim, (long long)r->pairs.len));
    jw_key(&w, "brute_force"); jw_bool(&w, r->brute_done);
    if (r->brute_done) {
        jw_key(&w, "true_similar"); jw_int(&w, r->true_sim);
        jw_key(&w, "found_similar"); jw_int(&w, r->found_sim);
        jw_key(&w, "recall_similar"); jw_num(&w, ratio(r->found_sim, r->true_sim));
        jw_key(&w, "true_near"); jw_int(&w, r->true_near);
        jw_key(&w, "found_near"); jw_int(&w, r->found_near);
        jw_key(&w, "recall_near"); jw_num(&w, ratio(r->found_near, r->true_near));
        jw_key(&w, "mae_estimate"); if (r->err_pairs) jw_num(&w, r->err_sum / r->err_pairs); else jw_null(&w);
    }
    jw_key(&w, "time_ms"); jw_obj_begin(&w);
    jw_key(&w, "read"); jw_num(&w, r->t_read);
    jw_key(&w, "shingle"); jw_num(&w, r->t_shingle);
    jw_key(&w, "minhash"); jw_num(&w, r->t_minhash);
    jw_key(&w, "lsh"); jw_num(&w, r->t_lsh);
    jw_key(&w, "verify"); jw_num(&w, r->t_verify);
    jw_key(&w, "query"); jw_num(&w, r->t_query);
    jw_key(&w, "brute"); if (r->brute_done) jw_num(&w, r->t_brute); else jw_null(&w);
    jw_obj_end(&w);
    jw_obj_end(&w);

    jw_obj_end(&w);
}

static const char *CSV_HEADER =
    "documents,shingle,hashes,bands,rows,threshold,brute_pairs,candidate_pairs,saved,"
    "true_similar,found_similar,recall_similar,true_near,found_near,recall_near,"
    "precision_similar,mae_estimate,t_shingle,t_minhash,t_lsh,t_verify,t_lsh_total,t_brute,speedup\n";

static void write_csv(FILE *f, const Run *r) {
    const Options *o = r->o;
    /* shingling is shared by both methods, so it is left out of the comparison */
    double lsh_total = r->t_minhash + r->t_lsh + r->t_verify;
    fprintf(f, "%d,%d,%d,%d,%d,%.4f,%lld,%zu,%.6f,", r->n, o->shingle, o->hashes, o->bands, o->rows,
            threshold(o), brute_pairs(r), r->pairs.len,
            brute_pairs(r) ? 1.0 - (double)r->pairs.len / brute_pairs(r) : 0.0);
    if (r->brute_done)
        fprintf(f, "%lld,%lld,%.6f,%lld,%lld,%.6f,", r->true_sim, r->found_sim, ratio(r->found_sim, r->true_sim),
                r->true_near, r->found_near, ratio(r->found_near, r->true_near));
    else
        fputs(",,,,,,", f);
    fprintf(f, "%.6f,", ratio(r->cand_sim, (long long)r->pairs.len));
    if (r->brute_done && r->err_pairs) fprintf(f, "%.6f,", r->err_sum / r->err_pairs);
    else fputs(",", f);
    fprintf(f, "%.3f,%.3f,%.3f,%.3f,%.3f,", r->t_shingle, r->t_minhash, r->t_lsh, r->t_verify, lsh_total);
    if (r->brute_done) fprintf(f, "%.3f,%.3f\n", r->t_brute, lsh_total > 0 ? r->t_brute / lsh_total : 0.0);
    else fputs(",\n", f);
}

/* ------------------------------------------------------------------ cleanup */

static void run_free(Run *r) {
    for (int d = 0; r->tokens && d < r->n; d++) tokens_free(&r->tokens[d]);
    for (int d = 0; r->sh && d < r->n; d++) shingles_free(&r->sh[d]);
    free(r->tokens);
    free(r->sh);
    free((void *)r->sets);
    if (r->mh.a) minhash_free(&r->mh);
    free(r->sigs);
    free(r->valid);
    lsh_free(&r->lsh);
    if (r->pairs.elem) da_free(&r->pairs);
    if (r->cand.keys) hs_free(&r->cand);
    free(r->results);
    free(r->cluster_of);
    if (r->has_query) {
        free(r->qdoc.name);
        free(r->qdoc.text);
        if (r->qtok.buf) tokens_free(&r->qtok);
        if (r->qsh.samples) shingles_free(&r->qsh);
        free(r->qsig);
        if (r->qhits.elem) da_free(&r->qhits);
        free(r->qtop);
    }
    io_free_docs(&r->docs);
    for (size_t i = 0; i < r->warnings.len; i++) free(DA_GET(&r->warnings, char *, i));
    da_free(&r->warnings);
}

int main(int argc, char **argv) {
    Options o;
    int rc = parse_args(argc, argv, &o);
    if (rc >= 0) { da_free(&o.files); return rc; }
    if (o.csv_header) { fputs(CSV_HEADER, stdout); da_free(&o.files); return 0; }
    if (!o.dir && o.files.len == 0) {
        da_free(&o.files);
        return fail_usage("no input: give -d DIR or document files", NULL);
    }

    Run r;
    memset(&r, 0, sizeof r);
    r.o = &o;
    r.k = o.hashes;
    da_init(&r.docs, sizeof(InputDoc));
    da_init(&r.warnings, sizeof(char *));

    rc = stage_read(&r);
    if (rc == 0) {
        stage_shingle(&r);
        if (o.pairs) {                       /* exact all-pairs dump, used to cross-check */
            BruteCtx ctx = { &r, stdout };
            brute_force(r.sets, r.n, brute_visit, &ctx);
        } else {
            stage_minhash(&r);
            stage_lsh(&r);
            stage_verify(&r);
            stage_query(&r);
            stage_brute(&r);
            FILE *f = stdout;
            if (o.out && !(f = fopen(o.out, "w"))) {
                fprintf(stderr, "error: cannot write '%s'\n", o.out);
                rc = 1;
            } else {
                if (o.csv) write_csv(f, &r);
                else write_json(f, &r);
                if (f != stdout && fclose(f) != 0) {
                    fprintf(stderr, "error: failed writing '%s'\n", o.out);
                    rc = 1;
                }
            }
        }
    }
    run_free(&r);
    da_free(&o.files);
    return rc;
}
