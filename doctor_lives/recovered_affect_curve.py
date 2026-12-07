"""Recovered PersonaConsole V4 fixed-point affect curves.

Source: Azimn/Pretorius b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9
PersonaConsole_v4/memory/affect_curve.c blob 082217750480a5c74708a950aaa5d0aeb29c91ac.
C99 signed division truncates toward zero. Match that behavior exactly.
Trait amplifier depends on the original schema and is not ported here.
"""
import math
import os


def _clamp(value, low, high):
    return min(high, max(low, value))


def _div(n, d):
    return n // d if n >= 0 else -((-n) // d)


def affect_decay(current, salience, base_rate_per_mille):
    if current == 0:
        return 0
    inv_sal = 1000 - _clamp(salience, 0, 1000)
    sq = inv_sal * inv_sal // 1000
    decay = _clamp(base_rate_per_mille, 0, 1000) * sq // 1000
    result = _div(current * (1000 - decay), 1000)
    return 0 if -2 < result < 2 else _clamp(result, -1000, 1000)


def affect_hysteresis_apply(current, delta):
    magnitude = abs(current)
    same_sign = (current >= 0 and delta >= 0) or (current <= 0 and delta <= 0)
    if same_sign:
        damp = 1000 - magnitude * 700 // 1000
        effective = _div(delta * damp, 1000)
    else:
        resist = magnitude * 600 // 1000
        effective = _div(delta * (1000 - resist), 1000)
    return _clamp(current + effective, -1000, 1000)


def affect_habituate(raw_magnitude, consecutive_hits, gap_turns):
    if gap_turns > 0:
        consecutive_hits = 0
    while consecutive_hits > 0 and raw_magnitude > 1:
        raw_magnitude = (raw_magnitude + 1) // 2
        consecutive_hits -= 1
    return _clamp(raw_magnitude, 0, 255)


def enabled():
    return os.environ.get("PRETORIUS_RECOVERED_AFFECT_CURVE") == "1"


def _milli(value):
    return -math.floor(-value * 1000 + .5) if value < 0 else math.floor(value * 1000 + .5)


def recovered_affect_delta(actual, target, delta):
    current = _milli(actual - target)
    return (affect_hysteresis_apply(current, _milli(delta)) - current) / 1000.0
