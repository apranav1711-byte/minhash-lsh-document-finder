/* jaccard.h - exact Jaccard similarity |A n B| / |A u B| and the brute-force
 * all-pairs baseline that MinHash + LSH is measured against. */
#ifndef JACCARD_H
#define JACCARD_H
#include <stddef.h>
#include "hashset.h"

/* Loops over the smaller set and looks each key up in the larger one.
 * Two empty sets have similarity 0. inter_out may be NULL. */
double jaccard(const HashSet *a, const HashSet *b, size_t *inter_out);

typedef void (*PairVisitor)(int i, int j, double similarity, void *ctx);

/* Calls visit for all n(n-1)/2 pairs (i < j); returns the number of comparisons. */
long long brute_force(const HashSet *const *sets, int n, PairVisitor visit, void *ctx);

#endif
