#include "jaccard.h"

double jaccard(const HashSet *a, const HashSet *b, size_t *inter_out) {
    const HashSet *small = a->size <= b->size ? a : b;
    const HashSet *large = small == a ? b : a;
    size_t inter = 0;
    for (size_t i = 0; i < small->cap; i++)
        if (small->used[i] && hs_contains(large, small->keys[i])) inter++;
    size_t uni = a->size + b->size - inter;          /* inclusion-exclusion */
    if (inter_out) *inter_out = inter;
    return uni ? (double)inter / (double)uni : 0.0;
}

long long brute_force(const HashSet *const *sets, int n, PairVisitor visit, void *ctx) {
    long long comparisons = 0;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++) {
            double s = jaccard(sets[i], sets[j], NULL);
            comparisons++;
            if (visit) visit(i, j, s, ctx);
        }
    return comparisons;
}
