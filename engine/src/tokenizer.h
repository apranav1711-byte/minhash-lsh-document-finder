/* tokenizer.h - turn raw text into lowercase words.
 * Letters a-z and digits 0-9 are kept (A-Z lowercased); every other byte,
 * including punctuation and non-ASCII bytes, separates words. */
#ifndef TOKENIZER_H
#define TOKENIZER_H
#include <stddef.h>
#include "dynarray.h"

typedef struct {
    char    *buf;     /* cleaned copy of the text; each word ends in '\0' */
    DynArray words;   /* char* pointers into buf */
} Tokens;

void        tokenize(const char *text, size_t len, Tokens *out);
size_t      tok_count(const Tokens *t);
const char *tok_word(const Tokens *t, size_t i);
void        tokens_free(Tokens *t);

#endif
