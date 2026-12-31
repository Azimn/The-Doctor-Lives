from pilot import fresh, turn
from pathlib import Path
hits = total = passed = n = 0
for line in Path("extra.tsv").read_text().splitlines():
    _, name, inputs, key = line.split("\t")
    state = fresh()
    good = True
    for raw, expected in zip(inputs.split("|"), key.split("|"), strict=True):
        state, plan, answer = turn(state, raw)
        print(name, raw, expected, plan, answer, sep=" | ")
        good &= plan == expected
        hits += plan == expected
        total += 1
    n += 1
    passed += good
print(hits, total, passed, n)
