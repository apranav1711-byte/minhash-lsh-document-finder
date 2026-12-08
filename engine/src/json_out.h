/* json_out.h - minimal streaming JSON writer.
 * Commas are inserted automatically; strings are escaped. Large integers that
 * JavaScript cannot hold exactly (64-bit hashes) are written as hex strings. */
#ifndef JSON_OUT_H
#define JSON_OUT_H
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#define JW_MAX_DEPTH 32

typedef struct {
    FILE *f;
    int   depth;
    int   count[JW_MAX_DEPTH];   /* values written so far at each level */
    int   after_key;
} JsonWriter;

void jw_init(JsonWriter *w, FILE *f);
void jw_key(JsonWriter *w, const char *key);
void jw_obj_begin(JsonWriter *w);
void jw_obj_end(JsonWriter *w);
void jw_arr_begin(JsonWriter *w);
void jw_arr_end(JsonWriter *w);
void jw_str(JsonWriter *w, const char *s);
void jw_strn(JsonWriter *w, const char *s, size_t n);
void jw_int(JsonWriter *w, long long v);
void jw_num(JsonWriter *w, double v);
void jw_bool(JsonWriter *w, int v);
void jw_null(JsonWriter *w);
void jw_hex64(JsonWriter *w, uint64_t v);

#endif
