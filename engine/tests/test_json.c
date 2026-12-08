#include <stdio.h>
#include <string.h>
#include "check.h"
#include "json_out.h"

int main(void) {
    char buf[1024];
    FILE *f = tmpfile();
    JsonWriter w;
    jw_init(&w, f);
    jw_obj_begin(&w);
    jw_key(&w, "name"); jw_str(&w, "a \"quoted\"\\path\n\x01");
    jw_key(&w, "list"); jw_arr_begin(&w); jw_int(&w, 1); jw_num(&w, 0.5); jw_null(&w); jw_bool(&w, 1); jw_arr_end(&w);
    jw_key(&w, "empty"); jw_arr_begin(&w); jw_arr_end(&w);
    jw_key(&w, "hash"); jw_hex64(&w, 0xffffffffffffffffULL);
    jw_key(&w, "cut"); jw_strn(&w, "abcdef", 3);
    jw_obj_end(&w);
    rewind(f);
    size_t n = fread(buf, 1, sizeof buf - 1, f);
    buf[n] = '\0';
    fclose(f);
    const char *expect = "{\"name\":\"a \\\"quoted\\\"\\\\path\\n\\u0001\",\"list\":[1,0.5,null,true],"
                         "\"empty\":[],\"hash\":\"ffffffffffffffff\",\"cut\":\"abc\"}\n";
    CHECK(strcmp(buf, expect) == 0, "commas, escaping, nesting and hex output");
    if (strcmp(buf, expect) != 0) printf("got: %s", buf);
    END_TESTS("json");
}
