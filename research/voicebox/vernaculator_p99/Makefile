CC ?= cc
CFLAGS ?= -std=c99 -Os -Wall -Wextra -Werror -pedantic
.PHONY: all test clean
all: vernaculator
vernaculator: vernaculator.c vernaculator.h vn_cli.c
	$(CC) $(CFLAGS) vernaculator.c vn_cli.c -o $@
check: vernaculator.c vernaculator.h test_vernaculator.c
	$(CC) $(CFLAGS) vernaculator.c test_vernaculator.c -o $@
test: check
	./check
clean:
	rm -f vernaculator check

# Python is only used to compile test resources; native execution is C99.
PYTHON ?= python3
.PHONY: test-v2 clean-v2
v2-check: vernaculator.c vernaculator.h v2/realizer.c v2/realizer.h v2/test_realizer.c
	$(CC) $(CFLAGS) vernaculator.c v2/realizer.c v2/test_realizer.c -o $@
test-v2: vernaculator v2-check
	PYTHONPATH=../../.. $(PYTHON) v2/fixture_profiles.py ./vernaculator .v2-fixtures
	./v2-check .v2-fixtures/formal.vnp2 .v2-fixtures/casual.vnp2
clean-v2:
	rm -rf v2-check .v2-fixtures
