#include "check.h"
#include "dynarray.h"

int main(void) {
    DynArray a;
    da_init(&a, sizeof(int));
    CHECK(a.len == 0, "starts empty");
    for (int i = 0; i < 1000; i++) da_push(&a, &i);
    CHECK(a.len == 1000, "1000 pushes stored");
    CHECK(a.cap >= 1000 && (a.cap & (a.cap - 1)) == 0, "capacity grew by doubling");
    int ok = 1;
    for (int i = 0; i < 1000; i++) ok &= DA_GET(&a, int, i) == i;
    CHECK(ok, "values keep their order after reallocations");
    CHECK(*(int *)da_at(&a, 999) == 999, "da_at reads the last element");
    da_free(&a);
    CHECK(a.data == NULL && a.len == 0, "free resets the array");
    END_TESTS("dynarray");
}
