#include "heap.h"
#include "util.h"
#include <stdlib.h>

/* a ranks below b: lower score, or equal score and higher id */
static int below(HeapItem a, HeapItem b) {
    return a.score < b.score || (a.score == b.score && a.id > b.id);
}

static void swap(HeapItem *a, HeapItem *b) { HeapItem t = *a; *a = *b; *b = t; }

static void sift_up(MinHeap *h, int i) {
    while (i > 0) {
        int parent = (i - 1) / 2;
        if (!below(h->items[i], h->items[parent])) break;
        swap(&h->items[i], &h->items[parent]);
        i = parent;
    }
}

static void sift_down(MinHeap *h, int i) {
    for (;;) {
        int l = 2 * i + 1, r = l + 1, m = i;
        if (l < h->size && below(h->items[l], h->items[m])) m = l;
        if (r < h->size && below(h->items[r], h->items[m])) m = r;
        if (m == i) break;
        swap(&h->items[i], &h->items[m]);
        i = m;
    }
}

void heap_init(MinHeap *h, int cap) {
    h->cap = cap > 0 ? cap : 1;
    h->size = 0;
    h->items = xmalloc((size_t)h->cap * sizeof(HeapItem));
}

void heap_push(MinHeap *h, HeapItem item) {
    if (h->size == h->cap) {
        h->cap *= 2;
        h->items = xrealloc(h->items, (size_t)h->cap * sizeof(HeapItem));
    }
    h->items[h->size] = item;
    sift_up(h, h->size++);
}

HeapItem heap_peek(const MinHeap *h) { return h->items[0]; }

HeapItem heap_pop(MinHeap *h) {
    HeapItem top = h->items[0];
    h->items[0] = h->items[--h->size];
    sift_down(h, 0);
    return top;
}

void heap_offer_topk(MinHeap *h, HeapItem item, int k) {
    if (k <= 0) return;
    if (h->size < k) heap_push(h, item);
    else if (below(h->items[0], item)) {           /* better than the weakest kept */
        h->items[0] = item;
        sift_down(h, 0);
    }
}

int heap_drain_desc(MinHeap *h, HeapItem *out) {
    int n = h->size;
    for (int i = n - 1; i >= 0; i--) out[i] = heap_pop(h);  /* pops weakest first */
    return n;
}

void heap_free(MinHeap *h) {
    free(h->items);
    h->items = NULL;
    h->size = h->cap = 0;
}
