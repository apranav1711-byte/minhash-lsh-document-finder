#include <math.h>
#include <stdlib.h>
#include <string.h>
#include "check.h"
#include "jaccard.h"
#include "minhash.h"
#include "shingle.h"

__extension__ typedef unsigned __int128 u128;   /* reference only: the engine never needs it */

static void set_of(const char *text, Shingles *s) {
    Tokens t;
    tokenize(text, strlen(text), &t);
    shingles_build(&t, 2, 0, s);
    tokens_free(&t);
}

int main(void) {
    MinHash m, m2;
    minhash_init(&m, 100, 42);
    minhash_init(&m2, 100, 42);
    int in_range = 1, same_seed = 1;
    for (int i = 0; i < 100; i++) {
        in_range &= m.a[i] >= 1 && m.a[i] < MH_PRIME && m.b[i] < MH_PRIME;
        same_seed &= m.a[i] == m2.a[i] && m.b[i] == m2.b[i];
    }
    CHECK(in_range, "coefficients: 1 <= a < p, 0 <= b < p");
    CHECK(same_seed, "same seed gives the same hash functions");
    minhash_free(&m2);

    /* worst case for overflow: x and a both just below p */
    uint64_t big = MH_PRIME - 1;
    uint64_t expect = (uint64_t)(((u128)m.a[0] * big + m.b[0]) % MH_PRIME);
    CHECK(minhash_apply(&m, 0, big) == expect, "(a*x + b) mod p matches 128-bit arithmetic at x = p-1");
    CHECK(minhash_apply(&m, 0, big + MH_PRIME) == expect, "x is reduced mod p first");

    const char *A = "Data structures are important for efficient programming";
    Shingles sa, se;
    set_of(A, &sa);
    set_of("", &se);
    uint32_t s1[100], s2[100], s3[100];
    minhash_signature(&m, &sa.set, s1);
    minhash_signature(&m, &sa.set, s2);
    CHECK(minhash_estimate(s1, s2, 100) == 1.0, "T3 identical documents: estimate = 1");
    CHECK(minhash_signature(&m, &se.set, s3) == 0 && s3[0] == MH_EMPTY, "empty set gets the empty marker");
    CHECK(minhash_estimate(s3, s3, 100) == 0.0, "T13a two empty signatures estimate 0, not 1");
    shingles_free(&sa); shingles_free(&se);
    minhash_free(&m);

    /* T10: estimate within 0.08 of exact for k = 400 on a mid-similarity pair */
    char t1[1024] = "", t2[1024] = "", w[16];
    for (int i = 0; i < 80; i++) {
        snprintf(w, sizeof w, "w%d ", i); strcat(t1, w);
        snprintf(w, sizeof w, i % 4 == 0 ? "x%d " : "w%d ", i); strcat(t2, w);
    }
    Shingles x, y;
    set_of(t1, &x);
    set_of(t2, &y);
    double exact = jaccard(&x.set, &y.set, NULL);
    MinHash m4;
    minhash_init(&m4, 400, 7);
    uint32_t *sx = malloc(400 * sizeof *sx), *sy = malloc(400 * sizeof *sy);
    minhash_signature(&m4, &x.set, sx);
    minhash_signature(&m4, &y.set, sy);
    double est = minhash_estimate(sx, sy, 400);
    CHECK(fabs(est - exact) < 0.08, "T10 estimate within 0.08 of exact Jaccard (k = 400)");

    /* error shrinks as k grows: average over 30 seeds */
    double err[3] = { 0, 0, 0 };
    int ks[3] = { 25, 100, 400 };
    for (int a = 0; a < 3; a++)
        for (int seed = 1; seed <= 30; seed++) {
            MinHash mm;
            minhash_init(&mm, ks[a], (uint64_t)seed);
            minhash_signature(&mm, &x.set, sx);
            minhash_signature(&mm, &y.set, sy);
            err[a] += fabs(minhash_estimate(sx, sy, ks[a]) - exact) / 30;
            minhash_free(&mm);
        }
    CHECK(err[0] > err[1] && err[1] > err[2], "mean estimate error falls as k grows (25 > 100 > 400)");
    printf("               exact %.3f, mean |error| k=25: %.3f  k=100: %.3f  k=400: %.3f\n", exact, err[0], err[1], err[2]);
    free(sx); free(sy);
    shingles_free(&x); shingles_free(&y);
    minhash_free(&m4);
    END_TESTS("minhash");
}
