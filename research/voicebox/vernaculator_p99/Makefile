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
