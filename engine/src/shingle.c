#include "shingle.h"
#include "hash.h"
#include "util.h"
#include <stdlib.h>
#include <string.h>

/* text of words[start .. start+count-1] joined by single spaces */
static char *join_words(const Tokens *t, size_t start, size_t count) {
    size_t len = 0;
    for (size_t j = 0; j < count; j++) len += strlen(tok_word(t, start + j)) + 1;
    char *s = xmalloc(len), *p = s;
    for (size_t j = 0; j < count; j++) {
        const char *w = tok_word(t, start + j);
        size_t wl = strlen(w);
        if (j) *p++ = ' ';
        memcpy(p, w, wl);
        p += wl;
    }
    *p = '\0';
    return s;
}

/* FNV-1a of the joined text, computed without building the string */
static uint64_t hash_words(const Tokens *t, size_t start, size_t count) {
    uint64_t h = FNV64_OFFSET;
    for (size_t j = 0; j < count; j++) {
        const char *w = tok_word(t, start + j);
        if (j) h = fnv1a64_update(h, " ", 1);
        h = fnv1a64_update(h, w, strlen(w));
    }
    return h;
}

void shingles_build(const Tokens *t, int k, int max_samples, Shingles *out) {
    size_t nw = tok_count(t), uk = (size_t)k;
    hs_init(&out->set, nw);
    out->samples = xmalloc((size_t)(max_samples > 0 ? max_samples : 1) * sizeof(char *));
    out->sample_hash = xmalloc((size_t)(max_samples > 0 ? max_samples : 1) * sizeof(uint64_t));
    out->nsamples = 0;
    if (nw == 0) return;

    size_t windows = nw < uk ? 1 : nw - uk + 1;   /* short document: one shingle of all words */
    size_t width = nw < uk ? nw : uk;
    for (size_t i = 0; i < windows; i++) {
        uint64_t h = hash_words(t, i, width);
        if (hs_add(&out->set, h) && out->nsamples < max_samples) {
            out->samples[out->nsamples] = join_words(t, i, width);
            out->sample_hash[out->nsamples] = h;
            out->nsamples++;
        }
    }
}

void shingles_free(Shingles *s) {
    for (int i = 0; i < s->nsamples; i++) free(s->samples[i]);
    free(s->samples);
    free(s->sample_hash);
    hs_free(&s->set);
    s->samples = NULL;
    s->sample_hash = NULL;
    s->nsamples = 0;
}
