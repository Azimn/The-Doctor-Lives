# Independent runtime research build. No Python required for these targets.
CC ?= cc
BUILD_DIR ?= build
CPPFLAGS ?=
CFLAGS ?= -O2 -Wall -Wextra -Werror -pedantic
SQLITE_LIBS ?= -lsqlite3
NATIVE_FLAGS = -std=c99 -ffp-contract=off -fno-fast-math
SOURCES = lifecycle.c waking.h ../min001/minimus.c ../min001/durable.h ../min001/encoder.c ../m2/canonical_core.c ../m2/ipseity_append.c

.PHONY: all controls
all: $(BUILD_DIR)/minimus-lifecycle
controls: $(BUILD_DIR)/minimus-lifecycle-fault $(BUILD_DIR)/min001-oracle

$(BUILD_DIR):
	mkdir -p "$@"

$(BUILD_DIR)/minimus-lifecycle: $(SOURCES) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) lifecycle.c ../min001/encoder.c $(SQLITE_LIBS) -lm -o "$@"

$(BUILD_DIR)/minimus-lifecycle-fault: $(SOURCES) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -DRT_FAULT_TEST lifecycle.c ../min001/encoder.c $(SQLITE_LIBS) -lm -o "$@"

$(BUILD_DIR)/min001-oracle: ../min001/minimus.c ../min001/durable.h ../min001/encoder.c | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) ../min001/minimus.c ../min001/encoder.c -lm -o "$@"
