#include "dynarray.h"
#include "util.h"
#include <stdlib.h>
#include <string.h>

void da_init(DynArray *a, size_t elem_size) {
    a->data = NULL;
    a->len = 0;
    a->cap = 0;
    a->elem = elem_size;
}

void *da_push(DynArray *a, const void *item) {
    if (a->len == a->cap) {
        a->cap = a->cap ? a->cap * 2 : 8;            /* doubling */
        a->data = xrealloc(a->data, a->cap * a->elem);
    }
    void *slot = (char *)a->data + a->len * a->elem;
    memcpy(slot, item, a->elem);
    a->len++;
    return slot;
}

void *da_at(const DynArray *a, size_t i) {
    return (char *)a->data + i * a->elem;
}

void da_free(DynArray *a) {
    free(a->data);
    a->data = NULL;
    a->len = a->cap = 0;
}
