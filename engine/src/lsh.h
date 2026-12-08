/* lsh.h - locality-sensitive hashing over MinHash signatures.
 * Each signature of k = b * r values is split into b bands of r rows.
 * Every band has its own hash table with chained (linked-list) buckets;
 * a bucket holds the ids of documents whose r values in that band are
 * identical. Documents sharing any bucket become candidate pairs. */
#ifndef LSH_H
#define LSH_H
#include <stdint.h>
#include "dynarray.h"
#include "hashset.h"

typedef struct Bucket {
    uint64_t       key;     /* FNV-1a of the band's r values */
    int           *docs;    /* document ids, increasing */
    int            ndocs, cap;
    struct Bucket *next;    /* chaining */
} Bucket;

typedef struct {
    Bucket **heads;
    size_t   nheads;        /* power of two */
    size_t   nkeys;         /* distinct buckets in this band */
} BandTable;

typedef struct {
    int b, r, k, n;
    const uint32_t *sigs;   /* n * k matrix, not owned */
    BandTable *tables;      /* one per band */
} Lsh;

typedef struct { int a, b; } Pair;

uint64_t      lsh_band_key(const uint32_t *band_values, int r);
/* valid[d] == 0 marks an empty document: it is never put in a bucket */
void          lsh_build(Lsh *l, const uint32_t *sigs, const unsigned char *valid, int n, int b, int r);
/* bucket in `band` whose documents have exactly these r values, or NULL */
const Bucket *lsh_find(const Lsh *l, int band, const uint32_t *band_values);
/* every pair sharing a bucket, once; seen is filled with keys a * n + b */
void          lsh_candidates(const Lsh *l, DynArray *pairs, HashSet *seen);
int           lsh_shared_bands(const Lsh *l, int x, int y);
void          lsh_free(Lsh *l);

static inline uint64_t pair_key(int a, int b, int n) { return (uint64_t)a * (uint64_t)n + (uint64_t)b; }

#endif
