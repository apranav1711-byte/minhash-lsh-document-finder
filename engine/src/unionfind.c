#include "unionfind.h"
#include "util.h"
#include <stdlib.h>

void uf_init(UnionFind *u, int n) {
    u->n = n;
    u->parent = xmalloc((size_t)(n > 0 ? n : 1) * sizeof(int));
    u->rank = xcalloc((size_t)(n > 0 ? n : 1), sizeof(int));
    for (int i = 0; i < n; i++) u->parent[i] = i;
}

int uf_find(UnionFind *u, int x) {
    int root = x;
    while (u->parent[root] != root) root = u->parent[root];
    while (u->parent[x] != root) {          /* path compression */
        int next = u->parent[x];
        u->parent[x] = root;
        x = next;
    }
    return root;
}

int uf_union(UnionFind *u, int x, int y) {
    int a = uf_find(u, x), b = uf_find(u, y);
    if (a == b) return 0;
    if (u->rank[a] < u->rank[b]) { int t = a; a = b; b = t; }   /* union by rank */
    u->parent[b] = a;
    if (u->rank[a] == u->rank[b]) u->rank[a]++;
    return 1;
}

void uf_free(UnionFind *u) {
    free(u->parent);
    free(u->rank);
    u->parent = u->rank = NULL;
}
