"""Shared waking cadence, ported from MINIMUS native waking_gate.

A scheduler opportunity is not a thought until the existing owning Noesis
transaction commits it. No external query, new clock or separate memory.
"""
import math
import os


def enabled():
    return os.environ.get("PRETORIUS_EXPERIMENTAL_SPONTANEOUS") == "1"


def due(next_tick, last_thought_tick, curiosity):
    if (not math.isfinite(curiosity) or not 0 <= curiosity <= 1
            or not 0 <= last_thought_tick < next_tick):
        raise ValueError("Invalid spontaneous thought inputs")
    interval = 4 if curiosity >= .60 else 5 if curiosity >= .53 else 6
    return next_tick - last_thought_tick >= interval
