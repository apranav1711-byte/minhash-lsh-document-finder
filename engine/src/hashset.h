/* hashset.h - set of 64-bit keys (shingle hashes, encoded document pairs).
 * Open addressing with linear probing; the table doubles when it is 70% full. */
#ifndef HASHSET_H
#define HASHSET_H
#include <stddef.h>
#include <stdint.h>

#define HS_MAX_LOAD 0.7

typedef struct {
    uint64_t      *keys;
    unsigned char *used;   /* 1 = slot holds a key (so key 0 is allowed) */
    size_t         cap;    /* always a power of two */
    size_t         size;   /* keys stored */
} HashSet;

void hs_init(HashSet *s, size_t expected);
int  hs_add(HashSet *s, uint64_t key);              /* 1 if newly added, 0 if already present */
int  hs_contains(const HashSet *s, uint64_t key);
void hs_free(HashSet *s);

/* iterate: for (size_t i = 0; i < s->cap; i++) if (s->used[i]) use(s->keys[i]); */

#endif
