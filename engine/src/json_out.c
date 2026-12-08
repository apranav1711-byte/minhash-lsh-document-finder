#include "json_out.h"
#include <math.h>

void jw_init(JsonWriter *w, FILE *f) {
    w->f = f;
    w->depth = 0;
    w->count[0] = 0;
    w->after_key = 0;
}

/* comma before every value or key except the first in its container */
static void sep(JsonWriter *w) {
    if (w->after_key) { w->after_key = 0; return; }
    if (w->count[w->depth]++ > 0) fputc(',', w->f);
}

void jw_key(JsonWriter *w, const char *key) {
    sep(w);
    jw_strn(w, key, (size_t)-1);
    fputc(':', w->f);
    w->after_key = 1;
}

static void jw_open(JsonWriter *w, char c) {
    sep(w);
    fputc(c, w->f);
    if (w->depth + 1 < JW_MAX_DEPTH) w->depth++;
    w->count[w->depth] = 0;
}

static void jw_close(JsonWriter *w, char c) {
    fputc(c, w->f);
    if (w->depth > 0) w->depth--;
    if (w->depth == 0) fputc('\n', w->f);
}

void jw_obj_begin(JsonWriter *w) { jw_open(w, '{'); }
void jw_obj_end(JsonWriter *w)   { jw_close(w, '}'); }
void jw_arr_begin(JsonWriter *w) { jw_open(w, '['); }
void jw_arr_end(JsonWriter *w)   { jw_close(w, ']'); }

/* n == (size_t)-1 means "up to the terminating NUL" (used for keys, no sep) */
void jw_strn(JsonWriter *w, const char *s, size_t n) {
    int raw_key = n == (size_t)-1;
    if (!raw_key) sep(w);
    fputc('"', w->f);
    for (size_t i = 0; raw_key ? s[i] != '\0' : i < n; i++) {
        unsigned char c = (unsigned char)s[i];
        switch (c) {
        case '"':  fputs("\\\"", w->f); break;
        case '\\': fputs("\\\\", w->f); break;
        case '\n': fputs("\\n", w->f); break;
        case '\r': fputs("\\r", w->f); break;
        case '\t': fputs("\\t", w->f); break;
        default:
            if (c < 0x20 || c == 0x7f) fprintf(w->f, "\\u%04x", c);
            else fputc(c, w->f);
        }
    }
    fputc('"', w->f);
}

void jw_str(JsonWriter *w, const char *s) {
    size_t n = 0;
    while (s[n]) n++;
    jw_strn(w, s, n);
}

void jw_int(JsonWriter *w, long long v) { sep(w); fprintf(w->f, "%lld", v); }

void jw_num(JsonWriter *w, double v) {
    sep(w);
    if (isfinite(v)) fprintf(w->f, "%.10g", v);
    else fputs("null", w->f);
}

void jw_bool(JsonWriter *w, int v) { sep(w); fputs(v ? "true" : "false", w->f); }
void jw_null(JsonWriter *w)        { sep(w); fputs("null", w->f); }

void jw_hex64(JsonWriter *w, uint64_t v) {
    sep(w);
    fprintf(w->f, "\"%016llx\"", (unsigned long long)v);
}
