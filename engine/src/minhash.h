/* minhash.h - compress a shingle set into a signature of k numbers.
 * Hash function i is h_i(x) = (a_i * x + b_i) mod p with p = 2^31 - 1 and
 * x = shingle_hash mod p. Because a_i, x < 2^31, a_i * x + b_i < 2^63 fits in
 * uint64_t without overflow. sig[i] = min over the set of h_i(x); the share of
 * equal positions between two signatures estimates their Jaccard similarity. */
#ifndef MINHASH_H
#define MINHASH_H
#include <stdint.h>
#include "hashset.h"

#define MH_PRIME 2147483647ULL         /* 2^31 - 1 */
#define MH_EMPTY UINT32_MAX            /* signature of an empty document (never a real value) */

typedef struct {
    int       k;
    uint64_t *a;    /* 1 <= a < p */
    uint64_t *b;    /* 0 <= b < p */
} MinHash;

void     minhash_init(MinHash *m, int k, uint64_t seed);
uint64_t minhash_apply(const MinHash *m, int i, uint64_t shingle_hash);
int      minhash_signature(const MinHash *m, const HashSet *set, uint32_t *sig); /* 0 if set empty */
double   minhash_estimate(const uint32_t *x, const uint32_t *y, int k);
void     minhash_free(MinHash *m);

#endif
