/* shingle.h - a document's set of k-word shingles.
 * Each shingle ("w1 w2 ... wk") is hashed with FNV-1a and its 64-bit hash goes
 * into a HashSet. The first few distinct shingles are also kept as text so the
 * frontend can show them. A document shorter than k words becomes one shingle
 * of all its words; an empty document has an empty set. */
#ifndef SHINGLE_H
#define SHINGLE_H
#include <stdint.h>
#include "hashset.h"
#include "tokenizer.h"

typedef struct {
    HashSet   set;
    char    **samples;      /* first distinct shingles, in order of appearance */
    uint64_t *sample_hash;
    int       nsamples;
} Shingles;

void shingles_build(const Tokens *t, int k, int max_samples, Shingles *out);
void shingles_free(Shingles *s);

#endif
