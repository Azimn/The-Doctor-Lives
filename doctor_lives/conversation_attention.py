"""ANIMUS-BR: bounded conversational attention, not a new cognitive authority.

Only already admitted cognitive-view material may participate. Selection is
read-only, deterministic, and leaves the original retrieval and lifetime intact.
"""
from __future__ import annotations

from dataclasses import replace
import re

_STOP = frozenset("the and that this with from into have for are was were not but you your our their they its can may will would should about than then read message user told recall remember thought account without claiming witnessed doctor believe original".split())
_PRIVATE = frozenset({"protected", "private_only", "do_not_disclose", "confidential", "content_withheld"})


def terms(text: str) -> frozenset[str]:
    return frozenset(re.findall(r"[a-z0-9']{3,}", text.casefold())) - _STOP


def conversational_bonus(row: dict, query: str) -> float:
    """Rebalance retrieval competition without deleting identity or evidence."""
    query_terms = terms(query)
    relevant = query_terms & (terms(str(row["text"])) | set(row.get("tags", ())))
    if relevant:
        return min(.75, .75 * len(relevant) / max(1, len(query_terms)))
    from .episodic_pressure import episode_eligible
    if episode_eligible(row, query):
        return .55
    return -.65 if row.get("authored") or "pinned" in row.get("tags", ()) else 0.0


# Speech receipt records are experiences of writing, not proof that the
# proposition within the written words is true. Only this existing source
# family participates in referential accountability.
_REPAIR = re.compile(r"\b(?:you (?:said|told|promised|claimed|refused|agreed|meant|wrote)|your (?:reply|answer|promise|words|statement)|what did you mean|earlier you|previous (?:reply|answer|statement))\b", re.I)
def refers_to_previous_speech(query: str) -> bool:
    return bool(_REPAIR.search(query))


def acknowledged_utterance(item) -> bool:
    return (item.source.startswith("local-emission:")
            and "host_attested_emission" in item.tags
            and "content_withheld" not in item.tags
            and not item.provenance.external
            and item.first_person.startswith("I see my words appear in the conversation:"))


def _eligible(item) -> bool:
    return not (_PRIVATE.intersection(t.casefold() for t in item.tags)
                or item.provenance.evidence_class == "dreamed_not_lived")


def focused_view(view, query: str, peer_id: str | None, *, embeddings=None):
    """Restrict expressive attention, not memories, beliefs or motivations.

    The focal external percept is separately retained by the caller. Historical
    material is limited to relevant evidence and at most two inherited items.
    Never promote a quote to a belief. Relationship pressure is calculated by
    the existing state-policy bridge, not by this selection function.
    """
    from .semantic_grounding import embedding_relevance
    from .semantic_discourse import resolve_discourse, discourse_relevance
    cue = terms(query)
    repair = refers_to_previous_speech(query)
    candidates = [item for item in view.experiences if _eligible(item)]
    discourse = resolve_discourse(query, peer_id, candidates)
    structured = {item.record_id: discourse_relevance(discourse,item) for item in candidates}
    learned = embedding_relevance(query,candidates,embeddings) if embeddings is not None else {}
    eligible = [item for item in candidates
                if (cue & terms(item.first_person) or structured[item.record_id]
                    or learned.get(item.record_id,0.) >= .70
                    or (repair and acknowledged_utterance(item)))]
    eligible.sort(key=lambda item: (
        bool(repair and acknowledged_utterance(item)),
        structured[item.record_id],
        max(learned.get(item.record_id,0.),len(cue & terms(item.first_person)) / max(1, len(cue))),
        not item.provenance.inherited, item.salience, item.record_id), reverse=True)
    selected = []
    inherited = 0
    speech_count = 0
    for item in eligible:
        if acknowledged_utterance(item):
            if speech_count >= 2:
                continue
            speech_count += 1
        if item.provenance.inherited:
            if inherited >= 2:
                continue
            inherited += 1
        selected.append(item)
        if len(selected) >= 5:
            break
    # Relationship feelings, private concern descriptions and commitments are
    # NOT automatically passed to Expression. Their influence on the existing
    # action distribution remains intact. This is a conservative first
    # disclosure boundary, not a general semantic confidentiality guarantee.
    return replace(view, experiences=tuple(selected), relationships=(),
                   concerns=(), commitments=())


def relevant_thought(query: str, text: str) -> bool:
    return bool(terms(query) & terms(text))


def spoken_purpose(action: str) -> str:
    """Realize the existing winning action tendency as a social impulse.

    These are candidate impulses, not commitments, speech acts or permission
    to disclose evidence. No second ranking or planner occurs here.
    """
    return {
        "explore": "ask what makes them think so",
        "challenge": "question the claim rather than accept it immediately",
        "approach": "engage with what they have said",
        "avoid": "keep the exchange brief",
        "cooperate": "consider their point with them",
        "dominate": "state my position clearly",
        "create": "consider a different possibility",
        "persist": "return to the matter already occupying me",
        "conceal": "keep my private concerns to myself",
        "comply": "respond to what was asked",
    }.get(action, "consider what has been said")
