#include "tokenizer.h"
#include "util.h"
#include <stdlib.h>

void tokenize(const char *text, size_t len, Tokens *out) {
    out->buf = xmalloc(len + 1);
    da_init(&out->words, sizeof(char *));
    size_t w = 0;
    int in_word = 0;
    for (size_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)text[i];
        if (c >= 'A' && c <= 'Z') c = (unsigned char)(c - 'A' + 'a');
        int keep = (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9');
        if (keep) {
            if (!in_word) {
                char *start = out->buf + w;
                da_push(&out->words, &start);
                in_word = 1;
            }
            out->buf[w++] = (char)c;
        } else if (in_word) {
            out->buf[w++] = '\0';
            in_word = 0;
        }
    }
    out->buf[w] = '\0';
}

size_t tok_count(const Tokens *t) { return t->words.len; }

const char *tok_word(const Tokens *t, size_t i) { return DA_GET(&t->words, char *, i); }

void tokens_free(Tokens *t) {
    free(t->buf);
    t->buf = NULL;
    da_free(&t->words);
}
