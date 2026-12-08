# Near-duplicate document finder - C engine
#   make            build ./finder
#   make test       build and run every unit test, then the CLI checks
#   make valgrind   run tests and the CLI under valgrind (fails on any leak)
#   make crosscheck exact Jaccard must equal the original JS version (needs node)
#   make clean

CC      ?= cc
CFLAGS  ?= -std=c11 -Wall -Wextra -Wpedantic -O2 -g
LDLIBS  = -lm

SRC_DIR   = src
TEST_DIR  = tests
BUILD     = build

MODULES = util dynarray hash hashset tokenizer shingle jaccard minhash lsh heap unionfind json_out io
OBJS    = $(MODULES:%=$(BUILD)/%.o)
TESTS   = test_dynarray test_hashset test_tokenizer test_shingle test_jaccard test_minhash \
          test_lsh test_heap test_unionfind test_json test_io
TEST_BINS = $(TESTS:%=$(BUILD)/%)

VALGRIND = valgrind --quiet --leak-check=full --show-leak-kinds=all --errors-for-leak-kinds=all --error-exitcode=1

.PHONY: all test valgrind crosscheck clean

all: finder

finder: $(OBJS) $(BUILD)/main.o
	$(CC) $(CFLAGS) -o $@ $^ $(LDLIBS)

$(BUILD)/%.o: $(SRC_DIR)/%.c $(wildcard $(SRC_DIR)/*.h) | $(BUILD)
	$(CC) $(CFLAGS) -c -o $@ $<

$(BUILD)/test_%: $(TEST_DIR)/test_%.c $(TEST_DIR)/check.h $(OBJS) | $(BUILD)
	$(CC) $(CFLAGS) -I$(SRC_DIR) -o $@ $< $(OBJS) $(LDLIBS)

$(BUILD):
	mkdir -p $(BUILD)

test: finder $(TEST_BINS)
	@for t in $(TEST_BINS); do $$t || exit 1; done
	@sh $(TEST_DIR)/cli_test.sh ./finder

valgrind: finder $(TEST_BINS)
	@for t in $(TEST_BINS); do echo "valgrind $$t"; $(VALGRIND) $$t > /dev/null || exit 1; done
	@echo "valgrind finder (folder + query)"
	@$(VALGRIND) ./finder -d ../data/sample -q ../data/query.txt > /dev/null
	@echo "valgrind finder (lean, csv, pairs, bad input)"
	@$(VALGRIND) ./finder --lean -d ../data/sample > /dev/null
	@$(VALGRIND) ./finder --csv -d ../data/sample > /dev/null
	@$(VALGRIND) ./finder --pairs -d ../data/sample > /dev/null
	@$(VALGRIND) ./finder -d ../data/no-such-folder 2> /dev/null; test $$? -eq 1
	@$(VALGRIND) ./finder -k 100 -b 30 -r 3 -d ../data/sample 2> /dev/null; test $$? -eq 2
	@echo "valgrind: no leaks or memory errors"

crosscheck: finder
	node $(TEST_DIR)/crosscheck.js ./finder ../data/sample ../data/demo ../data/edge

clean:
	rm -rf $(BUILD) finder finder.exe
