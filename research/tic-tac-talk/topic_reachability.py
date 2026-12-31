"""Character-agnostic conversation-key selection.

Adaptation of adv3Lite's conversation-key priority and reachability semantics.
The caller owns parsing, topic identity, access permissions and actual spoken
receipts. The selector has no biography, dialogue corpus or mutable history.
"""
from dataclasses import dataclass
from typing import Any, Hashable, Iterable


@dataclass(frozen=True)
class TopicState:
    topic: Hashable
    keys: frozenset = frozenset()
    used: frozenset = frozenset()
    recent: frozenset = frozenset()
    allowed: bool = True


@dataclass(frozen=True)
class TopicEntry:
    ident: Hashable
    topic: Hashable
    value: Any
    keys: frozenset = frozenset()
    matched: bool = True
    enabled: bool = True
    priority: int = 0
    once: Hashable | None = None
    response: Hashable | None = None


def select(entries: Iterable[TopicEntry], state: TopicState) -> TopicEntry | None:
    """The unique highest-priority eligible entry, or None.

    Contextual entries outrank generic ones. Explicit priority can preserve
    an authored order; ties abstain. Keys are alternatives, not prerequisites
    from an independent or inferred dialogue history.
    """
    if not state.allowed:
        return None
    winner = None
    best = None
    tied = False
    for entry in entries:
        if (entry.topic != state.topic or not entry.matched or not entry.enabled
                or (entry.keys and not entry.keys.intersection(state.keys))
                or (entry.once is not None and entry.once in state.used)
                or (entry.response is not None and entry.response in state.recent)):
            continue
        rank = (bool(entry.keys), entry.priority)
        if best is None or rank > best:
            best, winner, tied = rank, entry, False
        elif rank == best:
            tied = True
    return None if tied else winner


def is_reachable(ident: Hashable, entries: Iterable[TopicEntry], state: TopicState) -> bool:
    """A candidate is reachable exactly when selection would deliver it."""
    winner = select(entries, state)
    return winner is not None and winner.ident == ident
