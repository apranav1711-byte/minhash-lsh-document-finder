#include "lsh.h"
#include "hash.h"
#include "util.h"
#include <stdlib.h>
#include <string.h>

uint64_t lsh_band_key(const uint32_t *band_values, int r) {
    return fnv1a64_update(FNV64_OFFSET, band_values, (size_t)r * sizeof(uint32_t));
}

static const uint32_t *band_of(const Lsh *l, int doc, int band) {
    return l->sigs + (size_t)doc * l->k + (size_t)band * l->r;
}

/* the key alone could (very rarely) collide, so the values are compared too */
static int same_band(const Lsh *l, const Bucket *bk, int band, const uint32_t *values) {
    return memcmp(band_of(l, bk->docs[0], band), values, (size_t)l->r * sizeof(uint32_t)) == 0;
}

const Bucket *lsh_find(const Lsh *l, int band, const uint32_t *values) {
    const BandTable *t = &l->tables[band];
    uint64_t key = lsh_band_key(values, l->r);
    for (const Bucket *bk = t->heads[mix64(key) & (t->nheads - 1)]; bk; bk = bk->next)
        if (bk->key == key && same_band(l, bk, band, values)) return bk;
    return NULL;
}

static void bucket_add(Bucket *bk, int doc) {
    if (bk->ndocs == bk->cap) {
        bk->cap = bk->cap ? bk->cap * 2 : 2;
        bk->docs = xrealloc(bk->docs, (size_t)bk->cap * sizeof(int));
    }
    bk->docs[bk->ndocs++] = doc;
}

void lsh_build(Lsh *l, const uint32_t *sigs, const unsigned char *valid, int n, int b, int r) {
    l->b = b; l->r = r; l->k = b * r; l->n = n; l->sigs = sigs;
    l->tables = xcalloc((size_t)b, sizeof(BandTable));
    size_t nheads = 16;
    while (nheads < (size_t)n * 2) nheads *= 2;
    for (int band = 0; band < b; band++) {
        BandTable *t = &l->tables[band];
        t->nheads = nheads;
        t->heads = xcalloc(nheads, sizeof(Bucket *));
        for (int d = 0; d < n; d++) {
            if (!valid[d]) continue;
            const uint32_t *values = band_of(l, d, band);
            Bucket *bk = (Bucket *)lsh_find(l, band, values);
            if (!bk) {                                  /* new bucket at the head of its chain */
                uint64_t key = lsh_band_key(values, r);
                size_t h = mix64(key) & (nheads - 1);
                bk = xcalloc(1, sizeof(Bucket));
                bk->key = key;
                bk->next = t->heads[h];
                t->heads[h] = bk;
                t->nkeys++;
            }
            bucket_add(bk, d);
        }
    }
}

void lsh_candidates(const Lsh *l, DynArray *pairs, HashSet *seen) {
    for (int band = 0; band < l->b; band++) {
        const BandTable *t = &l->tables[band];
        for (size_t h = 0; h < t->nheads; h++)
            for (const Bucket *bk = t->heads[h]; bk; bk = bk->next)
                for (int x = 0; x < bk->ndocs; x++)
                    for (int y = x + 1; y < bk->ndocs; y++) {
                        Pair p = { bk->docs[x], bk->docs[y] };
                        if (hs_add(seen, pair_key(p.a, p.b, l->n))) da_push(pairs, &p);
                    }
    }
}

int lsh_shared_bands(const Lsh *l, int x, int y) {
    int shared = 0;
    for (int band = 0; band < l->b; band++)
        shared += memcmp(band_of(l, x, band), band_of(l, y, band), (size_t)l->r * sizeof(uint32_t)) == 0;
    return shared;
}

void lsh_free(Lsh *l) {
    if (!l->tables) return;
    for (int band = 0; band < l->b; band++) {
        BandTable *t = &l->tables[band];
        for (size_t h = 0; h < t->nheads; h++) {
            Bucket *bk = t->heads[h];
            while (bk) {
                Bucket *next = bk->next;
                free(bk->docs);
                free(bk);
                bk = next;
            }
        }
        free(t->heads);
    }
    free(l->tables);
    l->tables = NULL;
}
