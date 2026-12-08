#include "check.h"
#include "hash.h"
#include "hashset.h"

int main(void) {
    HashSet s;
    hs_init(&s, 0);
    CHECK(s.cap == 16, "minimum capacity 16");
    CHECK(hs_add(&s, 0) == 1, "key 0 can be stored");
    CHECK(hs_add(&s, 0) == 0, "duplicate add returns 0");
    CHECK(hs_contains(&s, 0) && !hs_contains(&s, 1), "lookup of present and absent key");

    for (uint64_t i = 1; i <= 10000; i++) hs_add(&s, i * 0x9e3779b97f4a7c15ULL);
    CHECK(s.size == 10001, "size counts distinct keys across resizes");
    CHECK((double)s.size <= s.cap * HS_MAX_LOAD, "load factor stays at or below 0.7");
    int all = 1;
    for (uint64_t i = 1; i <= 10000; i++) all &= hs_contains(&s, i * 0x9e3779b97f4a7c15ULL);
    CHECK(all, "every key found after resizes");
    int none = 1;
    for (uint64_t i = 10001; i <= 20000; i++) none &= !hs_contains(&s, i * 0x9e3779b97f4a7c15ULL);
    CHECK(none, "no false positives");

    /* keys that land in the same slot force long probe chains */
    HashSet c;
    hs_init(&c, 4);
    for (uint64_t i = 0; i < 64; i++) hs_add(&c, i << 40);
    int found = 1;
    for (uint64_t i = 0; i < 64; i++) found &= hs_contains(&c, i << 40);
    CHECK(found && c.size == 64, "colliding keys survive linear probing");
    hs_free(&c);

    CHECK(fnv1a64("") == FNV64_OFFSET, "FNV-1a of empty string is the offset basis");
    CHECK(fnv1a64("a") == 0xaf63dc4c8601ec8cULL, "FNV-1a 64 test vector for 'a'");
    CHECK(fnv1a64("foobar") == 0x85944171f73967e8ULL, "FNV-1a 64 test vector for 'foobar'");
    hs_free(&s);
    END_TESTS("hashset");
}
