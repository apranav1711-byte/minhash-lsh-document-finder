#include <string.h>
#include "check.h"
#include "tokenizer.h"

static int words_are(const char *text, const char **expect, size_t n) {
    Tokens t;
    tokenize(text, strlen(text), &t);
    int ok = tok_count(&t) == n;
    for (size_t i = 0; ok && i < n; i++) ok = strcmp(tok_word(&t, i), expect[i]) == 0;
    tokens_free(&t);
    return ok;
}

int main(void) {
    const char *e1[] = { "hello", "world", "foo", "bar" };
    CHECK(words_are("Hello, World! Foo bar.", e1, 4), "punctuation removed, case lowered");
    const char *e2[] = { "it", "s", "a", "test", "2026" };
    CHECK(words_are("It's a TEST--2026", e2, 5), "apostrophes and dashes split words, digits kept");
    const char *e3[] = { "line", "one", "line", "two" };
    CHECK(words_are("line one\r\n\tline   two\n", e3, 4), "CRLF, tabs and repeated spaces");
    const char *e4[] = { "caf", "na", "ve" };
    CHECK(words_are("caf\xc3\xa9 na\xc3\xafve", e4, 3), "non-ASCII bytes separate words");
    CHECK(words_are("", NULL, 0), "empty text has no words");
    CHECK(words_are("!!! ... ---", NULL, 0), "punctuation only has no words");
    END_TESTS("tokenizer");
}
