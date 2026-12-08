/* check.h - tiny test helper: CHECK(cond, name) prints PASS/FAIL;
 * END_TESTS() prints the totals and returns 1 if anything failed. */
#ifndef CHECK_H
#define CHECK_H
#include <stdio.h>

static int checks_passed = 0, checks_failed = 0;

#define CHECK(cond, name) do { \
    if (cond) { checks_passed++; } \
    else { checks_failed++; printf("FAIL  %s  (%s:%d)\n", name, __FILE__, __LINE__); } \
} while (0)

#define END_TESTS(suite) do { \
    printf("%-14s %3d passed, %d failed\n", suite, checks_passed, checks_failed); \
    return checks_failed ? 1 : 0; \
} while (0)

#endif
