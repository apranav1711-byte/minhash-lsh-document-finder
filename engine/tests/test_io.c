#define _POSIX_C_SOURCE 200809L   /* mkdtemp */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include "check.h"
#include "io.h"

static void write_file(const char *path, const char *data, size_t len) {
    FILE *f = fopen(path, "wb");
    fwrite(data, 1, len, f);
    fclose(f);
}

int main(void) {
    char dir[] = "build/io_test_XXXXXX";
    if (!mkdtemp(dir)) { perror("mkdtemp"); return 1; }
    char p[256];
    snprintf(p, sizeof p, "%s/b.txt", dir); write_file(p, "second file", 11);
    snprintf(p, sizeof p, "%s/a.txt", dir); write_file(p, "first file", 10);
    snprintf(p, sizeof p, "%s/empty.txt", dir); write_file(p, "", 0);
    snprintf(p, sizeof p, "%s/punct.txt", dir); write_file(p, "?!...", 5);
    snprintf(p, sizeof p, "%s/binary.bin", dir); write_file(p, "ab\0cd", 5);
    snprintf(p, sizeof p, "%s/.hidden", dir); write_file(p, "hidden text", 11);
    snprintf(p, sizeof p, "%s/sub", dir); mkdir(p, 0700);

    DynArray docs, warnings;
    da_init(&docs, sizeof(InputDoc));
    da_init(&warnings, sizeof(char *));
    char err[512] = "";
    CHECK(io_add_folder(dir, &docs, &warnings, err, sizeof err) == 0, "folder is read");
    CHECK(docs.len == 2, "only the two text files are kept");
    InputDoc *a = da_at(&docs, 0), *b = da_at(&docs, 1);
    CHECK(docs.len == 2 && strcmp(a->name, "a.txt") == 0 && strcmp(b->name, "b.txt") == 0, "files sorted by name");
    CHECK(docs.len == 2 && a->len == 10 && strcmp(a->text, "first file") == 0, "contents read whole");
    CHECK(warnings.len == 3, "empty, punctuation-only and binary files give warnings");

    CHECK(io_add_folder("build/no-such-folder", &docs, &warnings, err, sizeof err) == -1 && strstr(err, "cannot open folder"),
          "missing folder is a clear error");
    CHECK(io_add_file("build/no-such-file.txt", &docs, &warnings, err, sizeof err) == -1 && strstr(err, "cannot open"),
          "missing file is a clear error");
    CHECK(strcmp(io_basename("x/y\\z.txt"), "z.txt") == 0, "basename handles / and \\");

    io_free_docs(&docs);
    for (size_t i = 0; i < warnings.len; i++) free(DA_GET(&warnings, char *, i));
    da_free(&warnings);
    const char *names[] = { "a.txt", "b.txt", "empty.txt", "punct.txt", "binary.bin", ".hidden" };
    for (int i = 0; i < 6; i++) { snprintf(p, sizeof p, "%s/%s", dir, names[i]); remove(p); }
    snprintf(p, sizeof p, "%s/sub", dir); remove(p);
    remove(dir);
    END_TESTS("io");
}
