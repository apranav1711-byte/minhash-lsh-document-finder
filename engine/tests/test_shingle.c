#include <string.h>
#include "check.h"
#include "hash.h"
#include "shingle.h"

static void build(const char *text, int k, Shingles *s) {
    Tokens t;
    tokenize(text, strlen(text), &t);
    shingles_build(&t, k, 20, s);
    tokens_free(&t);
}

int main(void) {
    Shingles s;
    build("data structures are important for programming", 2, &s);
    const char *expect[] = { "data structures", "structures are", "are important", "important for", "for programming" };
    int ok = s.set.size == 5 && s.nsamples == 5;
    for (int i = 0; ok && i < 5; i++) ok = strcmp(s.samples[i], expect[i]) == 0;
    CHECK(ok, "T1 2-word shingles of the example sentence, in order");
    CHECK(hs_contains(&s.set, fnv1a64("are important")), "set holds the FNV-1a hash of the shingle text");
    shingles_free(&s);

    build("a b a b a b", 2, &s);
    CHECK(s.set.size == 2, "repeated shingles are stored once");
    shingles_free(&s);

    build("a b a c", 1, &s);
    CHECK(s.set.size == 3, "T9 k = 1 gives the word set");
    shingles_free(&s);

    build("hi there", 3, &s);
    CHECK(s.set.size == 1 && strcmp(s.samples[0], "hi there") == 0, "T8 document shorter than k is one shingle");
    shingles_free(&s);

    build("", 2, &s);
    CHECK(s.set.size == 0 && s.nsamples == 0, "empty document has an empty set");
    shingles_free(&s);

    Tokens t;
    const char *long_text = "one two three four five six seven eight nine ten eleven twelve";
    tokenize(long_text, strlen(long_text), &t);
    shingles_build(&t, 2, 3, &s);
    CHECK(s.set.size == 11 && s.nsamples == 3, "only max_samples shingles kept as text");
    shingles_free(&s);
    tokens_free(&t);
    END_TESTS("shingle");
}
