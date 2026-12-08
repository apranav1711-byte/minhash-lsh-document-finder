/* unionfind.h - disjoint sets for grouping near-duplicates into clusters.
 * Path compression + union by rank make each operation nearly O(1). */
#ifndef UNIONFIND_H
#define UNIONFIND_H

typedef struct {
    int *parent;
    int *rank;
    int  n;
} UnionFind;

void uf_init(UnionFind *u, int n);
int  uf_find(UnionFind *u, int x);
int  uf_union(UnionFind *u, int x, int y);   /* 1 if two sets were merged */
void uf_free(UnionFind *u);

#endif
