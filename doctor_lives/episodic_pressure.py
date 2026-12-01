"""Bounded, source-restricted experimental analogical recall.

A deterministic lexical hypothesis, not a truth evaluator or learned
semantic model. No data access, no second store, no decision authority.
"""
import re

_DOMAINS = (
    frozenset("error errors mistake mistaken wrong incorrect accurate accuracy correction corrected correct revise revision reconsider disagreement dispute conclusion claim evidence proof measurement verification verify test experiment result findings falsify".split()),
    frozenset("danger dangerous harm injury unsafe safe safety risk threat protect protection warning caution accident".split()),
    frozenset("promise promised agreement agreed obligation commitment commitments appointment deadline overdue unfinished responsibility duty".split()),
    frozenset("trust trusted reliable unreliable deception deceptive betrayed betrayal honest dishonest cooperation collaborate collaboration help helpful assistance".split()),
    frozenset("fatigue tired exhausted rest sleep rested energy weary exhaustion".split()),
)
_NEG = frozenset("wrong incorrect false unreliable failed failure deceptive dishonest dangerous unsafe harmful betrayal broken".split())
_POS = frozenset("careful accurate verified reliable helpful successful correct honest safe resolved fulfilled".split())
_UNCERTAIN = frozenset("unresolved uncertain disputed unclear unknown doubtful inconclusive ambiguous challenge".split())
_STOP = frozenset("the and that this with from into have for are was were not but you your our their they its can may will would should about than then read message user doctor".split())


def words(text):
    return frozenset(re.findall(r"[a-z]{3,}", text.lower())) - _STOP


def semantic_overlap(query, text):
    q, t = words(query), words(text)
    return bool(q & t or any(q & domain and t & domain for domain in _DOMAINS))


def episode_eligible(row, query):
    return (bool(query) and row.get("autobiographical_class") == "lived_runtime_memory"
            and row.get("evidence_class") == "lived_runtime_memory"
            and not row.get("external") and not row.get("authored")
            and row.get("kind") in ("outcome", "observation", "action_outcome", "world_observation")
            and bool(row.get("source_event_id"))
            and not str(row.get("source", "")).startswith(("local-emission:", "local-conversation:"))
            and semantic_overlap(query, str(row.get("text", ""))))


def episode_deltas(row, query, score):
    if not episode_eligible(row, query):
        return {}
    tokens = words(str(row["text"]))
    # Only words from an admitted prior event. These are hypotheses about
    # retrieval pressure, never factual propositions or new commitments.
    strength = .035 * min(1., max(0., float(score))) * float(row["confidence"])
    negative = bool(tokens & _NEG)
    positive = bool(tokens & _POS)
    uncertain = bool(tokens & _UNCERTAIN)
    # Negation and competing evidence are conservative uncertainty, not assent.
    if tokens & {"not", "never"} or (negative and positive) or uncertain:
        return {"explore": strength}
    if negative:
        return {"challenge": strength, "explore": .4 * strength}
    if positive:
        return {"cooperate": strength, "explore": .4 * strength}
    return {"explore": .25 * strength}
