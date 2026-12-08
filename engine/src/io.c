#include "io.h"
#include "util.h"
#include <dirent.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

static void warn(DynArray *warnings, const char *fmt, ...) {
    char buf[1024];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(buf, sizeof buf, fmt, ap);
    va_end(ap);
    char *copy = xstrdup(buf);
    da_push(warnings, &copy);
}

const char *io_basename(const char *path) {
    const char *base = path;
    for (const char *p = path; *p; p++)
        if (*p == '/' || *p == '\\') base = p + 1;
    return base;
}

int io_read_file(const char *path, char **text, size_t *len, char *err, size_t errlen) {
    FILE *f = fopen(path, "rb");
    if (!f) {
        snprintf(err, errlen, "cannot open '%s': %s", path, strerror(errno));
        return -1;
    }
    size_t cap = 4096, n = 0;
    char *buf = xmalloc(cap + 1);
    size_t got;
    while ((got = fread(buf + n, 1, cap - n, f)) > 0) {
        n += got;
        if (n > IO_MAX_FILE) {
            fclose(f);
            free(buf);
            snprintf(err, errlen, "'%s' is larger than %u MiB", path, IO_MAX_FILE >> 20);
            return -1;
        }
        if (n == cap) {
            cap *= 2;
            buf = xrealloc(buf, cap + 1);
        }
    }
    int failed = ferror(f);
    fclose(f);
    if (failed) {
        free(buf);
        snprintf(err, errlen, "error while reading '%s'", path);
        return -1;
    }
    buf[n] = '\0';
    *text = buf;
    *len = n;
    return 0;
}

static int has_words(const char *text, size_t len) {
    for (size_t i = 0; i < len; i++) {
        unsigned char c = (unsigned char)text[i];
        if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')) return 1;
    }
    return 0;
}

int io_add_file(const char *path, DynArray *docs, DynArray *warnings, char *err, size_t errlen) {
    InputDoc d;
    if (io_read_file(path, &d.text, &d.len, err, errlen) != 0) return -1;
    const char *name = io_basename(path);
    if (memchr(d.text, '\0', d.len)) {
        warn(warnings, "%s: not a plain-text file, skipped", name);
        free(d.text);
        return 0;
    }
    if (!has_words(d.text, d.len)) {
        warn(warnings, "%s: no readable words (empty file?), skipped", name);
        free(d.text);
        return 0;
    }
    d.name = xstrdup(name);
    da_push(docs, &d);
    return 0;
}

static int cmp_names(const void *a, const void *b) {
    return strcmp(*(char *const *)a, *(char *const *)b);
}

int io_add_folder(const char *dir, DynArray *docs, DynArray *warnings, char *err, size_t errlen) {
    DIR *dp = opendir(dir);
    if (!dp) {
        snprintf(err, errlen, "cannot open folder '%s': %s", dir, strerror(errno));
        return -1;
    }
    DynArray names;
    da_init(&names, sizeof(char *));
    struct dirent *e;
    while ((e = readdir(dp)) != NULL) {
        if (e->d_name[0] == '.') continue;
        char *copy = xstrdup(e->d_name);
        da_push(&names, &copy);
    }
    closedir(dp);
    qsort(names.data, names.len, sizeof(char *), cmp_names);   /* same order on every OS */

    int rc = 0;
    for (size_t i = 0; i < names.len; i++) {
        const char *name = DA_GET(&names, char *, i);
        size_t plen = strlen(dir) + strlen(name) + 2;
        char *path = xmalloc(plen);
        snprintf(path, plen, "%s/%s", dir, name);
        struct stat st;
        if (stat(path, &st) == 0 && S_ISREG(st.st_mode)) {
            if (io_add_file(path, docs, warnings, err, errlen) != 0) {
                warn(warnings, "%s", err);   /* one unreadable file does not stop the run */
                err[0] = '\0';
            }
        }
        free(path);
    }
    for (size_t i = 0; i < names.len; i++) free(DA_GET(&names, char *, i));
    da_free(&names);
    return rc;
}

void io_free_docs(DynArray *docs) {
    for (size_t i = 0; i < docs->len; i++) {
        InputDoc *d = da_at(docs, i);
        free(d->name);
        free(d->text);
    }
    da_free(docs);
}
