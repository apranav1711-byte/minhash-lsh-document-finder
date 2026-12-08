#include "hash.h"
#include <string.h>

uint64_t fnv1a64_update(uint64_t h, const void *data, size_t len) {
    const unsigned char *p = data;
    for (size_t i = 0; i < len; i++) {
        h ^= p[i];
        h *= FNV64_PRIME;                 /* unsigned overflow wraps mod 2^64, as FNV intends */
    }
    return h;
}

uint64_t fnv1a64(const char *s) {
    return fnv1a64_update(FNV64_OFFSET, s, strlen(s));
}

uint64_t mix64(uint64_t x) {
    x ^= x >> 30; x *= 0xbf58476d1ce4e5b9ULL;
    x ^= x >> 27; x *= 0x94d049bb133111ebULL;
    x ^= x >> 31;
    return x;
}

uint64_t rng_next(uint64_t *state) {
    *state += 0x9e3779b97f4a7c15ULL;
    return mix64(*state);
}
