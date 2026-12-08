/* util.h - allocation helpers that stop the program with a clear message
 * instead of returning NULL, so the rest of the engine stays readable. */
#ifndef UTIL_H
#define UTIL_H
#include <stddef.h>

void *xmalloc(size_t size);
void *xcalloc(size_t count, size_t size);
void *xrealloc(void *ptr, size_t size);
char *xstrdup(const char *s);
char *xstrndup(const char *s, size_t n);
double now_ms(void);              /* wall-clock milliseconds for stage timings */

#endif
