#include "check.h"
#include "hash.h"
#include "heap.h"

int main(void) {
    MinHeap h;
    heap_init(&h, 2);
    double vals[] = { 0.5, 0.1, 0.9, 0.3, 0.7, 0.2, 0.8 };
    for (int i = 0; i < 7; i++) heap_push(&h, (HeapItem){ vals[i], i });
    CHECK(h.size == 7, "push grows past the initial capacity");
    CHECK(heap_peek(&h).score == 0.1, "root is the minimum");
    int sorted = 1;
    double prev = -1;
    while (h.size) {
        HeapItem x = heap_pop(&h);
        sorted &= x.score >= prev;
        prev = x.score;
    }
    CHECK(sorted, "pops come out in increasing order");

    /* top-3 of 1000 pseudo-random scores */
    uint64_t state = 1;
    double best[3] = { -1, -1, -1 };
    for (int i = 0; i < 1000; i++) {
        double s = (double)(rng_next(&state) % 1000000) / 1e6;
        heap_offer_topk(&h, (HeapItem){ s, i }, 3);
        if (s > best[0]) { best[2] = best[1]; best[1] = best[0]; best[0] = s; }
        else if (s > best[1]) { best[2] = best[1]; best[1] = s; }
        else if (s > best[2]) best[2] = s;
    }
    CHECK(h.size == 3, "top-k heap never holds more than k items");
    HeapItem out[3];
    int n = heap_drain_desc(&h, out);
    CHECK(n == 3 && out[0].score == best[0] && out[1].score == best[1] && out[2].score == best[2], "drain gives the 3 best, best first");
    CHECK(h.size == 0, "drain empties the heap");

    heap_offer_topk(&h, (HeapItem){ 0.5, 7 }, 2);
    heap_offer_topk(&h, (HeapItem){ 0.5, 3 }, 2);
    heap_offer_topk(&h, (HeapItem){ 0.5, 1 }, 2);
    n = heap_drain_desc(&h, out);
    CHECK(n == 2 && out[0].id == 1 && out[1].id == 3, "ties keep the lower document ids");
    heap_free(&h);
    END_TESTS("heap");
}
