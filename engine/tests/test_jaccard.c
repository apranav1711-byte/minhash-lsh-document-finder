#include <math.h>
#include <string.h>
#include "check.h"
#include "jaccard.h"
#include "shingle.h"

static double J(const char *x, const char *y, int k) {
    Tokens tx, ty;
    Shingles sx, sy;
    tokenize(x, strlen(x), &tx);
    tokenize(y, strlen(y), &ty);
    shingles_build(&tx, k, 0, &sx);
    shingles_build(&ty, k, 0, &sy);
    double s = jaccard(&sx.set, &sy.set, NULL);
    shingles_free(&sx); shingles_free(&sy);
    tokens_free(&tx); tokens_free(&ty);
    return s;
}

static int visits = 0;
static void count_visit(int i, int j, double s, void *ctx) { (void)i; (void)j; (void)s; (void)ctx; visits++; }

int main(void) {
    const char *A = "Data structures are important for efficient programming";
    const char *B = "Efficient programming depends on good data structures";
    CHECK(J(A, A, 2) == 1.0, "T2 identical documents: Jaccard = 1");
    CHECK(J("alpha beta gamma delta", "one two three four", 2) == 0.0, "T4 disjoint documents: Jaccard = 0");
    CHECK(fabs(J(A, B, 2) - 0.2) < 1e-12, "T5 hand-computed example: 2/10 = 0.2");
    CHECK(J("Hello, World! Foo bar.", "hello world foo BAR", 2) == 1.0, "T6 punctuation and case ignored");
    CHECK(J("", "some text here", 2) == 0.0 && J("", "", 2) == 0.0, "T7 empty documents: no crash, Jaccard = 0");

    HashSet a, b;
    hs_init(&a, 0); hs_init(&b, 0);
    for (uint64_t i = 0; i < 30; i++) { hs_add(&a, i); hs_add(&b, i); }
    for (uint64_t i = 100; i < 110; i++) hs_add(&a, i);
    for (uint64_t i = 200; i < 210; i++) hs_add(&b, i);
    size_t inter;
    double s = jaccard(&a, &b, &inter);
    CHECK(inter == 30 && fabs(s - 0.6) < 1e-12, "30 shared of 50 total = 0.6, symmetric sizes");
    CHECK(jaccard(&b, &a, NULL) == s, "Jaccard is symmetric");

    const HashSet *sets[] = { &a, &b, &a, &b };
    long long n = brute_force(sets, 4, count_visit, NULL);
    CHECK(n == 6 && visits == 6, "brute force visits n(n-1)/2 pairs");
    hs_free(&a); hs_free(&b);
    END_TESTS("jaccard");
}
