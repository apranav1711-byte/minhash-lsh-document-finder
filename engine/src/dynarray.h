/* dynarray.h - growable array of fixed-size elements.
 * Capacity doubles with realloc when full, so push is O(1) amortised. */
#ifndef DYNARRAY_H
#define DYNARRAY_H
#include <stddef.h>

typedef struct {
    void  *data;
    size_t len;    /* elements in use */
    size_t cap;    /* elements allocated */
    size_t elem;   /* size of one element in bytes */
} DynArray;

void   da_init(DynArray *a, size_t elem_size);
void  *da_push(DynArray *a, const void *item);   /* copies item, returns pointer to the stored copy */
void  *da_at(const DynArray *a, size_t i);
void   da_free(DynArray *a);

#define DA_GET(a, type, i) (((type *)(a)->data)[i])

#endif
