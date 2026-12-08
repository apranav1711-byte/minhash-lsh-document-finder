#include "check.h"
#include "unionfind.h"

int main(void) {
    UnionFind u;
    uf_init(&u, 10);
    CHECK(uf_find(&u, 3) == 3, "every element starts alone");
    CHECK(uf_union(&u, 0, 1) == 1, "union of two sets merges them");
    CHECK(uf_union(&u, 1, 0) == 0, "union inside one set returns 0");
    uf_union(&u, 1, 2);
    uf_union(&u, 5, 6);
    CHECK(uf_find(&u, 0) == uf_find(&u, 2), "merges are transitive (0-1, 1-2 => 0-2)");
    CHECK(uf_find(&u, 0) != uf_find(&u, 5), "separate groups stay separate");
    uf_union(&u, 2, 6);
    CHECK(uf_find(&u, 0) == uf_find(&u, 5), "joining two groups links all members");
    /* long chain: path compression leaves every node pointing at the root */
    UnionFind c;
    uf_init(&c, 1000);
    for (int i = 0; i < 999; i++) uf_union(&c, i, i + 1);
    int root = uf_find(&c, 999), flat = 1;
    for (int i = 0; i < 1000; i++) { uf_find(&c, i); flat &= c.parent[i] == root; }
    CHECK(flat, "path compression flattens the tree");
    uf_free(&c);
    uf_free(&u);
    END_TESTS("unionfind");
}
