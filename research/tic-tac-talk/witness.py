"""Distinguishable history prefixes. No claim of minimal implementation."""
from itertools import product, permutations
from math import log2, ceil
from pilot import fresh, turn

items = ("tea", "coffee", "rain")
questions = ["Do I like " + x + "?" for x in items] + ["What do I like?", "Back to my question."]
signatures = set()
for values in product(range(3), repeat=len(items)):
    positive = [x for x, v in zip(items, values) if v == 1]
    negative = ["I don't like " + x for x, v in zip(items, values) if v == 2]
    for order in permutations(positive):
        for lost in (None, "hat", "book"):
            prefix = negative + ["I like " + x for x in order]
            if lost:
                prefix.append("Where is my " + lost + "?")
            s = fresh()
            for utterance in prefix:
                s = turn(s, utterance)[0]
            signature = tuple(turn(s, q)[2] for q in questions)
            assert signature not in signatures
            signatures.add(signature)
print(len(signatures), "distinct future reply vectors,", ceil(log2(len(signatures))), "bits minimum for exact reproduction")
