#include <math.h>
#include <stdlib.h>
#include <string.h>
#include "check.h"
#include "lsh.h"
#include "minhash.h"
#include "shingle.h"
#include "hash.h"

static int has_pair(const DynArray *pairs, int a, int b) {
    for (size_t i = 0; i < pairs->len; i++) {
        Pair p = DA_GET(pairs, Pair, i);
        if (p.a == a && p.b == b) return 1;
    }
    return 0;
}

static void set_of(const char *text, Shingles *s) {
    Tokens t;
    tokenize(text, strlen(text), &t);
    shingles_build(&t, 2, 0, s);
    tokens_free(&t);
}

int main(void) {
    /* hand-made signatures: k = 6, b = 3 bands of r = 2 */
    uint32_t sigs[4 * 6] = {
        1, 2,  3, 4,  5, 6,     /* doc 0 */
        1, 2,  9, 9,  9, 9,     /* doc 1: band 0 equal to doc 0 */
        7, 7,  3, 4,  5, 6,     /* doc 2: bands 1 and 2 equal to doc 0 */
        8, 8,  8, 8,  8, 8,     /* doc 3: shares nothing */
    };
    unsigned char valid[4] = { 1, 1, 1, 1 };
    Lsh l;
    lsh_build(&l, sigs, valid, 4, 3, 2);
    DynArray pairs;
    HashSet seen;
    da_init(&pairs, sizeof(Pair));
    hs_init(&seen, 0);
    lsh_candidates(&l, &pairs, &seen);
    CHECK(pairs.len == 2 && has_pair(&pairs, 0, 1) && has_pair(&pairs, 0, 2), "pairs sharing a band bucket become candidates");
    CHECK(!has_pair(&pairs, 1, 2) && !has_pair(&pairs, 0, 3), "pairs with no equal band are not candidates");
    CHECK(lsh_shared_bands(&l, 0, 2) == 2, "pair found in 2 bands is listed once, shared_bands = 2");
    CHECK(hs_contains(&seen, pair_key(0, 2, 4)), "pair set holds a*n + b keys");
    CHECK(l.tables[0].nkeys == 3 && l.tables[1].nkeys == 3 && l.tables[2].nkeys == 3, "bucket counts per band");
    uint32_t probe[2] = { 3, 4 };
    const Bucket *bk = lsh_find(&l, 1, probe);
    CHECK(bk && bk->ndocs == 2 && bk->docs[0] == 0 && bk->docs[1] == 2, "lookup by band values finds the bucket");
    uint32_t missing[2] = { 4, 3 };
    CHECK(lsh_find(&l, 1, missing) == NULL, "lookup of unseen band values returns NULL");
    lsh_free(&l); da_free(&pairs); hs_free(&seen);

    /* T13b: empty documents are never put in buckets */
    uint32_t empty[3 * 6];
    for (int i = 0; i < 12; i++) empty[i] = MH_EMPTY;
    for (int i = 12; i < 18; i++) empty[i] = (uint32_t)i;
    unsigned char valid2[3] = { 0, 0, 1 };
    lsh_build(&l, empty, valid2, 3, 3, 2);
    da_init(&pairs, sizeof(Pair));
    hs_init(&seen, 0);
    lsh_candidates(&l, &pairs, &seen);
    CHECK(pairs.len == 0, "T13 empty documents never collide");
    lsh_free(&l); da_free(&pairs); hs_free(&seen);

    /* T11 / T12 on real text, b = 20, r = 5 */
    char base[2048] = "", near[2048] = "", w[16];
    for (int i = 0; i < 80; i++) {
        snprintf(w, sizeof w, "w%d ", i); strcat(base, w);
        snprintf(w, sizeof w, i % 20 == 0 ? "y%d " : "w%d ", i); strcat(near, w);
    }
    Shingles s[3];
    set_of(base, &s[0]);
    set_of(near, &s[1]);
    set_of("completely different words appear in this unrelated sentence about rivers and mountains", &s[2]);
    MinHash m;
    minhash_init(&m, 100, 42);
    uint32_t *sg = malloc(3 * 100 * sizeof *sg);
    unsigned char ok[3];
    for (int d = 0; d < 3; d++) ok[d] = (unsigned char)minhash_signature(&m, &s[d].set, sg + d * 100);
    lsh_build(&l, sg, ok, 3, 20, 5);
    da_init(&pairs, sizeof(Pair));
    hs_init(&seen, 0);
    lsh_candidates(&l, &pairs, &seen);
    CHECK(has_pair(&pairs, 0, 1), "T11 near-duplicate pair (J ~ 0.84) becomes a candidate");
    CHECK(!has_pair(&pairs, 0, 2) && !has_pair(&pairs, 1, 2), "T12 unrelated document is not a candidate");
    lsh_free(&l); da_free(&pairs); hs_free(&seen);
    for (int d = 0; d < 3; d++) shingles_free(&s[d]);
    free(sg);
    minhash_free(&m);

    /* T14: share of trials where a pair with J = 0.6 becomes a candidate ~ 1 - (1 - s^r)^b */
    int hits = 0, trials = 400;
    uint32_t pair_sig[2 * 100];
    unsigned char both[2] = { 1, 1 };
    for (int t = 0; t < trials; t++) {
        HashSet A, B;
        hs_init(&A, 40); hs_init(&B, 40);
        uint64_t base_key = (uint64_t)t * 1000003ULL;
        /* mix64 makes the keys look like real shingle hashes rather than consecutive numbers */
        for (uint64_t i = 0; i < 30; i++) { hs_add(&A, mix64(base_key + i)); hs_add(&B, mix64(base_key + i)); }
        for (uint64_t i = 0; i < 10; i++) { hs_add(&A, mix64(base_key + 100 + i)); hs_add(&B, mix64(base_key + 200 + i)); }
        MinHash mt;
        minhash_init(&mt, 100, (uint64_t)t + 1);
        minhash_signature(&mt, &A, pair_sig);
        minhash_signature(&mt, &B, pair_sig + 100);
        lsh_build(&l, pair_sig, both, 2, 20, 5);
        da_init(&pairs, sizeof(Pair));
        hs_init(&seen, 0);
        lsh_candidates(&l, &pairs, &seen);
        hits += pairs.len > 0;
        lsh_free(&l); da_free(&pairs); hs_free(&seen);
        minhash_free(&mt);
        hs_free(&A); hs_free(&B);
    }
    double theory = 1 - pow(1 - pow(0.6, 5), 20), empirical = (double)hits / trials;
    CHECK(fabs(empirical - theory) < 0.07, "T14 empirical P(candidate) at s = 0.6 matches the S-curve");
    printf("               S-curve at s=0.6: empirical %.3f, theory %.3f\n", empirical, theory);
    END_TESTS("lsh");
}
