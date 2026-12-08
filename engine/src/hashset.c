#include "hashset.h"
#include "hash.h"
#include "util.h"
#include <stdlib.h>

static size_t capacity_for(size_t expected) {
    size_t cap = 16;
    while ((double)expected >= cap * HS_MAX_LOAD) cap *= 2;
    return cap;
}

void hs_init(HashSet *s, size_t expected) {
    s->cap = capacity_for(expected);
    s->size = 0;
    s->keys = xmalloc(s->cap * sizeof *s->keys);
    s->used = xcalloc(s->cap, 1);
}

/* slot holding key, or the empty slot where it would go */
static size_t probe(const HashSet *s, uint64_t key) {
    size_t mask = s->cap - 1, i = (size_t)mix64(key) & mask;
    while (s->used[i] && s->keys[i] != key) i = (i + 1) & mask;   /* linear probing */
    return i;
}

static void grow(HashSet *s) {
    HashSet bigger;
    bigger.cap = s->cap * 2;
    bigger.size = 0;
    bigger.keys = xmalloc(bigger.cap * sizeof *bigger.keys);
    bigger.used = xcalloc(bigger.cap, 1);
    for (size_t i = 0; i < s->cap; i++)
        if (s->used[i]) {
            size_t j = probe(&bigger, s->keys[i]);
            bigger.used[j] = 1;
            bigger.keys[j] = s->keys[i];
            bigger.size++;
        }
    hs_free(s);
    *s = bigger;
}

int hs_add(HashSet *s, uint64_t key) {
    if ((double)(s->size + 1) > s->cap * HS_MAX_LOAD) grow(s);
    size_t i = probe(s, key);
    if (s->used[i]) return 0;
    s->used[i] = 1;
    s->keys[i] = key;
    s->size++;
    return 1;
}

int hs_contains(const HashSet *s, uint64_t key) {
    return s->used[probe(s, key)];
}

void hs_free(HashSet *s) {
    free(s->keys);
    free(s->used);
    s->keys = NULL;
    s->used = NULL;
    s->cap = s->size = 0;
}
