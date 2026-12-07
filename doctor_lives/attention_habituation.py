"""Experimental short-term attention habituation, not memory loss."""
import os


def enabled():
    return os.environ.get("PRETORIUS_EXPERIMENTAL_HABITUATION") == "1"


def habituation_penalty(now, last_rehearsed_tick, rehearsal_count, *, query_present, concern_related):
    """Existing rehearsal receipt supplies a recoverable attention cost.

    No effect on cued retrieval or an active concern. No preference for
    any particular biography, episode, emotional valence or action.
    """
    if query_present or concern_related or not rehearsal_count or last_rehearsed_tick is None:
        return 0.0
    age = now - last_rehearsed_tick
    if age < 0 or age >= 24:
        return 0.0
    return .60 * (1.0 - age / 24.0)
