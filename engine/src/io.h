/* io.h - read input documents from files or a folder. */
#ifndef IO_H
#define IO_H
#include <stddef.h>
#include "dynarray.h"

#define IO_MAX_FILE (64u * 1024u * 1024u)   /* 64 MiB per document */

typedef struct {
    char  *name;   /* file name without its folder */
    char  *text;   /* NUL-terminated contents */
    size_t len;
} InputDoc;

/* 0 on success; otherwise a message is written to err */
int  io_read_file(const char *path, char **text, size_t *len, char *err, size_t errlen);

/* Appends one InputDoc. Empty or binary files are skipped with a message added
 * to warnings (DynArray of char*). Returns 0, or -1 if the file can't be read. */
int  io_add_file(const char *path, DynArray *docs, DynArray *warnings, char *err, size_t errlen);

/* Adds every regular file in dir (not starting with '.'), sorted by name.
 * Returns -1 with err set if the folder cannot be opened. */
int  io_add_folder(const char *dir, DynArray *docs, DynArray *warnings, char *err, size_t errlen);

const char *io_basename(const char *path);
void io_free_docs(DynArray *docs);

#endif
