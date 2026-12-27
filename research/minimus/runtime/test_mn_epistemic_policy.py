"""Frozen reference arithmetic from MnemosyneEndogenousPilot.deliberate.
This compares only the policy decision, not authenticated Tower behavior."""
import math
import random
import subprocess
import sys

def reference(case):
    candidate, uncertainty, importance, curiosity_felt, fatigue_felt, explore, persist, cost, cooldown = case
    if candidate not in (0, 1) or cooldown not in (0, 1) or not all(math.isfinite(v) and 0 <= v <= 1 for v in case[1:8]):
        return None
    bounded = lambda v: max(0., min(1., float(v)))
    pressure = bounded(uncertainty) * bounded(importance) if candidate else 0.
    curiosity = bounded((curiosity_felt - .5) / .45)
    fatigue = bounded((fatigue_felt - .5) / .45)
    raw = [
        .35 + .35 * persist,
        .16 + .20 * pressure * (1. - curiosity),
        .07 + .50 * fatigue,
        max(0., .12 + .72 * pressure + .12 * curiosity + .10 * explore - cost - .50 * fatigue) if candidate and not cooldown else 0.,
    ]
    chosen = max(range(4), key=lambda i: raw[i])
    return [chosen, pressure, curiosity, fatigue, *raw, *(v / sum(raw) for v in raw)]

def main(exe):
    rng = random.Random(59)
    cases = [(i, u, p, c, f, .4, .3, .12, j)
             for i in (0, 1) for j in (0, 1)
             for u in (0., .5, 1.) for p in (0., .5, 1.)
             for c in (0., .5, .95, 1.) for f in (0., .5, .95, 1.)]
    cases += [(rng.randrange(2), *(rng.random() for _ in range(7)), rng.randrange(2)) for _ in range(10000)]
    cases += [(1, 1., 1., .5, .5, .0, .0, .12, 1),
              (1, 1., 1., .95, .5, .4, .3, .12, 0),
              (1, 1., 1., .95, .5, .4, .3, .12, 1),
              (0, 1., 1., .95, .5, .4, .3, .12, 0),
              (1, float("nan"), 1., .95, .5, .4, .3, .12, 0),
              (1, 1., 1., .95, .5, .4, .3, -.12, 0)]
    actual = subprocess.run([exe], input="".join(" ".join(map(str, c)) + "\n" for c in cases), text=True, capture_output=True, check=True).stdout.splitlines()
    assert len(actual) == len(cases)
    counts = [0] * 4
    for case, line in zip(cases, actual):
        expected = reference(case)
        if expected is None:
            assert line == "invalid", (case, line)
            continue
        got = list(map(float, line.split()))
        assert len(got) == len(expected) and got[0] == expected[0], (case, got, expected)
        assert all(math.isclose(a, b, rel_tol=1e-13, abs_tol=1e-13) for a, b in zip(got, expected)), (case, got, expected)
        counts[int(got[0])] += 1
    assert all(counts), counts
    assert int(actual[-5].split()[0]) == 3
    assert int(actual[-4].split()[0]) != 3
    assert int(actual[-3].split()[0]) != 3
    print(f"Donor arithmetic parity: {len(cases)} cases; continue/ask/defer/recall {counts}; invalid controls 2; no-source and cooldown refusal passed.")

if __name__ == "__main__":
    main(sys.argv[1])
