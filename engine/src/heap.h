/* heap.h - binary min-heap used to keep the top-k matches.
 * The root is the weakest kept match; a better one replaces it in O(log k). */
#ifndef HEAP_H
#define HEAP_H

typedef struct { double score; int id; } HeapItem;

typedef struct {
    HeapItem *items;
    int size, cap;
} MinHeap;

void     heap_init(MinHeap *h, int cap);
void     heap_push(MinHeap *h, HeapItem item);        /* grows if full */
HeapItem heap_peek(const MinHeap *h);
HeapItem heap_pop(MinHeap *h);
/* keep only the k best items seen so far */
void     heap_offer_topk(MinHeap *h, HeapItem item, int k);
/* empties the heap into out[] best first; returns the count */
int      heap_drain_desc(MinHeap *h, HeapItem *out);
void     heap_free(MinHeap *h);

#endif
