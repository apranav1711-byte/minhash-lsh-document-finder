# Edge-case inputs (data/edge)

Run `engine/finder -d data/edge`. Expected:

- `07_empty.txt`, `08_punctuation_only.txt` and `09_binary.bin` are skipped with a
  warning each; the run still succeeds.
- `01`, `02`, `03` and `04` have Jaccard 1.0 with each other: case, line endings and
  punctuation are ignored.
- `05_unicode_mixed.txt`: non-ASCII letters act as separators, so only the English words count.
- `06_one_word.txt` is shorter than k, so it becomes a single shingle.
- `10_repeated_line.txt` repeats one line 200 times; its set has only 4 distinct shingles.
