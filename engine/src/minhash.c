#include "minhash.h"
#include "hash.h"
#include "util.h"
#include <stdlib.h>

void minhash_init(MinHash *m, int k, uint64_t seed) {
    uint64_t state = seed;
    m->k = k;
    m->a = xmalloc((size_t)k * sizeof *m->a);
    m->b = xmalloc((size_t)k * sizeof *m->b);
    for (int i = 0; i < k; i++) {
        m->a[i] = 1 + rng_next(&state) % (MH_PRIME - 1);
        m->b[i] = rng_next(&state) % MH_PRIME;
    }
}

uint64_t minhash_apply(const MinHash *m, int i, uint64_t shingle_hash) {
    uint64_t x = shingle_hash % MH_PRIME;
    return (m->a[i] * x + m->b[i]) % MH_PRIME;
}

int minhash_signature(const MinHash *m, const HashSet *set, uint32_t *sig) {
    for (int i = 0; i < m->k; i++) sig[i] = MH_EMPTY;
    if (set->size == 0) return 0;
    for (size_t s = 0; s < set->cap; s++) {
        if (!set->used[s]) continue;
        uint64_t x = set->keys[s] % MH_PRIME;
        for (int i = 0; i < m->k; i++) {
            uint32_t v = (uint32_t)((m->a[i] * x + m->b[i]) % MH_PRIME);
            if (v < sig[i]) sig[i] = v;
        }
    }
    return 1;
}

double minhash_estimate(const uint32_t *x, const uint32_t *y, int k) {
    if (k <= 0 || x[0] == MH_EMPTY || y[0] == MH_EMPTY) return 0.0;
    int same = 0;
    for (int i = 0; i < k; i++) same += x[i] == y[i];
    return (double)same / k;
}

void minhash_free(MinHash *m) {
    free(m->a);
    free(m->b);
    m->a = m->b = NULL;
}
