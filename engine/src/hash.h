/* hash.h - hashing helpers.
 * FNV-1a turns shingle text into 64-bit numbers; mix64 spreads integer keys
 * over hash-table slots; rng_next is a seeded generator (splitmix64) so every
 * run picks the same MinHash coefficients. */
#ifndef HASH_H
#define HASH_H
#include <stddef.h>
#include <stdint.h>

#define FNV64_OFFSET 0xcbf29ce484222325ULL
#define FNV64_PRIME  0x100000001b3ULL

uint64_t fnv1a64_update(uint64_t h, const void *data, size_t len);
uint64_t fnv1a64(const char *s);
uint64_t mix64(uint64_t x);
uint64_t rng_next(uint64_t *state);

#endif
