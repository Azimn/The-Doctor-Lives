# Independent runtime research build. No Python required for these targets.
CC ?= cc
BUILD_DIR ?= build
CPPFLAGS ?=
CFLAGS ?= -O2 -Wall -Wextra -Werror -pedantic
SQLITE_LIBS ?= -lsqlite3
# Default: checked-in upstream source, built locally, static 8-bit matcher.
# System library is a research comparison only.
PCRE2_MODE ?= embedded
CMAKE ?= cmake
PCRE2_DIR = ../vendor/pcre2
PCRE2_BUILD = $(BUILD_DIR)/pcre2
PCRE2_ARCHIVE = $(PCRE2_BUILD)/libpcre2-8.a
ifeq ($(PCRE2_MODE),embedded)
PCRE2_LIBS = $(PCRE2_ARCHIVE)
PCRE2_CPPFLAGS = -I$(PCRE2_BUILD) -DPCRE2_STATIC
PCRE2_DEP = $(PCRE2_ARCHIVE)
else ifeq ($(PCRE2_MODE),system)
PCRE2_LIBS ?= -lpcre2-8
PCRE2_CPPFLAGS =
PCRE2_DEP =
else
$(error PCRE2_MODE must be embedded or system)
endif
NATIVE_FLAGS = -std=c99 -ffp-contract=off -fno-fast-math
EXPRESSION = speech_self_hearing.c speech_self_hearing.h speech_delivery.c speech_delivery.h speech_native.c
SOURCES = lifecycle.c mn_epistemic_policy.h mn_epistemic_native.h mn_epistemic_outcome.h mnemosyne_reconstruction.h mnemosyne_source.h mn_time.h ../m3/mn_reconstruct.c ../m3/mn_reconsolidation.c tower_experience.c tower_experience.h certified_tower_experience.h tower_host_status.h tower_source_progress.h tower_phanta_life.h ../phantasmagorium/ph_recall_native.c ../phantasmagorium/ph_night_stats.c tower_telos_native.c ../m3/persistent/pf_telos.c tower_regulation.c dialogue_moves.c dialogue_moves.h certified_weather.h tower_weather_drivers.h ../m3/weather_sensus.c ../m3/weather_sensus.h ../phantasmagorium/ph_fancy_native.c ../phantasmagorium/ph_rng.h certified_event.h certified_reflection.h ../m3/conclave.c certified_waking.h certified_policy.h certified_situated.h certified_reply.h certified_prospective.h certified_sleep.h query_tokens.h certified_ownership.h custody.h waking.h expression_lifecycle.h hearing_lifecycle.h sensory_lifecycle.h policy_bridge.h deliberation_retrieval.h owned_memory.h retrieval_scope.h emotional_charge.h social_appraisal.h attention_habituation.h emotion_palette.h recovered_affect_curve.h thought_lifecycle.h ../min001/minimus.c ../min001/durable.h ../min001/encoder.c ../m2/canonical_core.c ../m2/ipseity_append.c ../m2/state_digest.h $(EXPRESSION) ../m2/first_person.c ../m2/first_person.h ../m2/fp_unicode.h
LIFECYCLE_UNITS = lifecycle.c ../m3/mn_reconstruct.c ../m3/mn_reconsolidation.c tower_experience.c ../phantasmagorium/ph_recall_native.c ../phantasmagorium/ph_night_stats.c tower_telos_native.c ../m3/persistent/pf_telos.c tower_regulation.c dialogue_moves.c ../m3/weather_sensus.c ../phantasmagorium/ph_fancy_native.c ../m3/conclave.c ../min001/encoder.c speech_self_hearing.c ../m2/first_person.c

.PHONY: all controls
all: $(BUILD_DIR)/minimus-lifecycle
controls: $(BUILD_DIR)/minimus-lifecycle-fault $(BUILD_DIR)/min001-oracle

$(BUILD_DIR):
	mkdir -p "$@"

$(PCRE2_ARCHIVE): $(PCRE2_DIR)/CMakeLists.txt $(PCRE2_DIR)/config-cmake.h.in $(wildcard $(PCRE2_DIR)/src/*) | $(BUILD_DIR)
	$(CMAKE) -S "$(PCRE2_DIR)" -B "$(PCRE2_BUILD)" -DCMAKE_C_COMPILER="$(CC)" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DBUILD_STATIC_LIBS=ON -DPCRE2_BUILD_PCRE2_8=ON -DPCRE2_BUILD_PCRE2_16=OFF -DPCRE2_BUILD_PCRE2_32=OFF -DPCRE2_SUPPORT_UNICODE=OFF -DPCRE2_SUPPORT_JIT=OFF -DPCRE2_STATIC_PIC=ON -DPCRE2_BUILD_PCRE2GREP=OFF -DPCRE2_BUILD_TESTS=OFF -DPCRE2_SUPPORT_LIBBZ2=OFF -DPCRE2_SUPPORT_LIBZ=OFF -DPCRE2_SUPPORT_LIBREADLINE=OFF
	$(CMAKE) --build "$(PCRE2_BUILD)" --target pcre2-8-static --parallel 2

$(BUILD_DIR)/minimus-lifecycle: $(SOURCES) $(PCRE2_DEP) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(PCRE2_CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -DMINIMUS_RUNTIME_SHA256 $(LIFECYCLE_UNITS) $(SQLITE_LIBS) $(PCRE2_LIBS) -lm -o "$@"

$(BUILD_DIR)/minimus-lifecycle-fault: $(SOURCES) $(PCRE2_DEP) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(PCRE2_CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -DRT_FAULT_TEST -DMINIMUS_RUNTIME_SHA256 $(LIFECYCLE_UNITS) $(SQLITE_LIBS) $(PCRE2_LIBS) -lm -o "$@"

$(BUILD_DIR)/min001-oracle: ../min001/minimus.c ../min001/durable.h ../min001/encoder.c | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) ../min001/minimus.c ../min001/encoder.c -lm -o "$@"

.PHONY: matcher-controls
matcher-controls: $(BUILD_DIR)/first-person.so $(BUILD_DIR)/first-person-cli
$(BUILD_DIR)/first-person.so: ../m2/first_person.c ../m2/first_person.h ../m2/fp_unicode.h $(PCRE2_DEP) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(PCRE2_CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -shared -fPIC ../m2/first_person.c $(PCRE2_LIBS) -o "$@"
$(BUILD_DIR)/first-person-cli: ../m2/first_person.c ../m2/first_person.h ../m2/fp_unicode.h $(PCRE2_DEP) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(PCRE2_CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -DMINIMUS_FP_CLI ../m2/first_person.c $(PCRE2_LIBS) -o "$@"

.PHONY: prospective-controls
prospective-controls: $(BUILD_DIR)/test-prospective-lifecycle
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; PRETORIUS_EXPERIMENTAL_PROSPECTIVE=1 $(BUILD_DIR)/test-prospective-lifecycle "$$tmp/prospective-test.db"

$(BUILD_DIR)/test-prospective-lifecycle: $(SOURCES) test_prospective_lifecycle.c $(PCRE2_DEP) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(PCRE2_CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -DMINIMUS_RUNTIME_SHA256 test_prospective_lifecycle.c $(filter-out lifecycle.c,$(LIFECYCLE_UNITS)) $(SQLITE_LIBS) $(PCRE2_LIBS) -lm -o "$@"

.PHONY: mnemosyne-controls
mnemosyne-controls: $(BUILD_DIR)/test-mnemosyne-reconstruction
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4=1 $(BUILD_DIR)/test-mnemosyne-reconstruction "$$tmp/mnemosyne.db"
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6=1 $(BUILD_DIR)/test-mnemosyne-reconstruction "$$tmp/mnemosyne.db"
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6D_LESION=1 $(BUILD_DIR)/test-mnemosyne-reconstruction "$$tmp/mnemosyne.db"
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6=1 $(BUILD_DIR)/test-mnemosyne-reconstruction "$$tmp/mnemosyne.db"
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6_LESION=1 $(BUILD_DIR)/test-mnemosyne-reconstruction "$$tmp/mnemosyne.db"
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5=1 PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5_LESION=1 $(BUILD_DIR)/test-mnemosyne-reconstruction "$$tmp/mnemosyne.db"

$(BUILD_DIR)/test-mnemosyne-reconstruction: $(SOURCES) test_mnemosyne_reconstruction.c $(PCRE2_DEP) | $(BUILD_DIR)
	$(CC) $(CPPFLAGS) $(PCRE2_CPPFLAGS) $(CFLAGS) $(NATIVE_FLAGS) -DMINIMUS_RUNTIME_SHA256 test_mnemosyne_reconstruction.c $(filter-out lifecycle.c,$(LIFECYCLE_UNITS)) $(SQLITE_LIBS) $(PCRE2_LIBS) -lm -o "$@"

.PHONY: epistemic-controls
epistemic-controls: $(BUILD_DIR)/test-mn-epistemic-policy
	python3 test_mn_epistemic_policy.py $(BUILD_DIR)/test-mn-epistemic-policy

$(BUILD_DIR)/test-mn-epistemic-policy: test_mn_epistemic_policy.c mn_epistemic_policy.h | $(BUILD_DIR)
	$(CC) $(CFLAGS) $(NATIVE_FLAGS) test_mn_epistemic_policy.c -lm -o "$@"
