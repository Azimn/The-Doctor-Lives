"""Experimental short-term attention habituation, not memory loss."""
import os


def identity_balance_enabled():
    return os.environ.get("PRETORIUS_EXPERIMENTAL_IDENTITY_BALANCE") == "1"


def identity_attention_cost(*, pinned, query_present, concern_related):
    """Keep pins as retention anchors, not permanent priority over present life.

    Reduce only the original unconditional .55 salience bonus, leaving .15.
    Explicit search and current concerns retain the original full bonus.
    """
    return .40 if pinned and not query_present and not concern_related else 0.0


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
