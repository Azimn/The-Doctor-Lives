"""Experimental relationship-conditioned neural arousal, not a truth judgment."""
import math
import os


def enabled():
    return os.environ.get("PRETORIUS_EXPERIMENTAL_SOCIAL_APPRAISAL") == "1"


def social_arousal(arousal, trust, irritation):
    """Prior owned relationship state modulates only latent arousal."""
    if not all(math.isfinite(x) for x in (arousal, trust, irritation)):
        raise ValueError("Nonfinite social appraisal")
    if not (-1 <= arousal <= 1 and 0 <= trust <= 1 and 0 <= irritation <= 1):
        raise ValueError("Social appraisal outside reviewed range")
    vigilance = 0.4 * max(0.0, 0.5 - trust) + 0.1 * irritation
    return min(1.0, arousal + vigilance)
