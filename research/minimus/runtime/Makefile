# Independent runtime research build. No Python required for these targets.
CC ?= cc
BUILD_DIR ?= build
CPPFLAGS ?=
CFLAGS ?= -O2 -Wall -Wextra -Werror -pedantic
SQLITE_LIBS ?= -lsqlite3
PCRE2_LIBS ?= -lpcre2-8
NATIVE_FLAGS = -std=c99 -ffp-contract=off -fno-fast-math
EXPRESSION = speech_self_hearing.c speech_self_hearing.h speech_delivery.c speech_delivery.h speech_native.c
SOURCES = lifecycle.c waking.h expression_lifecycle.h ../min001/minimus.c ../min001/durable.h ../min001/encoder.c ../m2/canonical_core.c ../m2/ipseity_append.c ../m2/state_digest.h $(EXPRESSION) ../m2/first_person.c ../m2/first_person.h ../m2/fp_unicode.h
LIFECYCLE_UNITS = lifecycle.c ../min001/encoder.c speech_self_hearing.c ../m2/first_person.c

.PHONY: all controls
all: $(BUILD_DIR)/minimus-lifecycle
controls: $(BUILD_DIR)/minimus-lifecycle-fault $(BUILD_DIR)/min001-oracle

$(BUILD_DIR):
	mkdir -p "$@"

$(BUILD_DIR)/minimus-lifecycle: $(SOURCES) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -DMINIMUS_RUNTIME_SHA256 $(LIFECYCLE_UNITS) $(SQLITE_LIBS) $(PCRE2_LIBS) -lm -o "$@"

$(BUILD_DIR)/minimus-lifecycle-fault: $(SOURCES) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -DRT_FAULT_TEST -DMINIMUS_RUNTIME_SHA256 $(LIFECYCLE_UNITS) $(SQLITE_LIBS) $(PCRE2_LIBS) -lm -o "$@"

$(BUILD_DIR)/min001-oracle: ../min001/minimus.c ../min001/durable.h ../min001/encoder.c | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) ../min001/minimus.c ../min001/encoder.c -lm -o "$@"
