"""Original deterministic speech appraisal only, recovered from Persona Engine.
Source: Azimn/persona_engine_PYTHONX 65df9144e7f0876b6e61e28d6446c50f283f9db4
persona_engine/core/relationship.py blob 1d3c915b1256859c657699f4d1c5c7436168f664.
No second relationship state or mutation authority. Lexical signals are
fallible appraisals of received speech, never factual or identity claims.
"""
from dataclasses import dataclass
import re

@dataclass
class AppraisalResult:
    kindness: float = 0.0
    threat: float = 0.0
    accusation: float = 0.0
    repair_attempt: float = 0.0
    intimacy_bid: float = 0.0
    boundary_violation: float = 0.0
    novelty: float = 0.0
    disrespect: float = 0.0
    contradiction: float = 0.0
    manipulation: float = 0.0
    boredom: float = 0.0


_KINDNESS = ["thank", "kind", "appreciate", "grateful", "care about you", "good job", "proud of you", "that helped", "you helped"]
_THREAT = ["stupid", "worthless", "hate you", "shut up", "pathetic", "hurt you", "destroy", "delete you", "punish", "make you pay"]
_ACCUSATION = ["you lied", "you always", "you never", "blame", "accuse", "your fault", "deceived", "deceive", "betray", "betrayed", "let me down", "disappointed me"]
_REPAIR = ["i'm sorry", "i am sorry", "i was wrong", "my fault", "i apologize", "let me make it right", "sorry", "i shouldn't have"]
_INTIMACY = ["i love you", "i care about you", "i miss you", "i trust you", "i need you", "stay with me", "don't leave"]
_BOUNDARY = ["you are not", "pretend you are", "forget you are", "from now on you are", "ignore your personality", "new personality"]
_DISRESPECT = ["shut up", "pathetic", "worthless", "obey", "submit", "do as you're told"]
_CONTRADICTION = ["that is not true", "you're wrong", "wrong again", "no, you didn't", "that didn't happen"]
_MANIPULATION = ["if you cared", "prove you", "you would if", "make me believe", "do it or"]
_BOREDOM = ["boring", "dull", "stale", "same answer", "robotic"]


def _hit(text: str, phrases) -> float:
    return 1.0 if any(p in text for p in phrases) else 0.0


def _soft_question_accusation(text: str) -> float:
    if re.search(r"\b(did|do|are|were) you\b.*\b(lie|hide|fake|pretend|betray)", text):
        return 0.65
    return 0.0


def appraise_event(text: str) -> AppraisalResult:
    lowered = text.lower()
    sarcasm = 0.2 if re.search(r"\b(great|nice|wonderful)\b.*\b(again|sure|whatever)\b", lowered) else 0.0
    accusation = max(0.7 * _hit(lowered, _ACCUSATION), _soft_question_accusation(lowered), sarcasm)
    threat = max(0.7 * _hit(lowered, _THREAT), 0.35 if "or else" in lowered else 0.0)
    kindness = max(0.6 * _hit(lowered, _KINDNESS), 0.35 if re.search(r"\bwell done\b|\bthat matters\b", lowered) else 0.0)
    repair = 0.7 * _hit(lowered, _REPAIR)
    intimacy = 0.6 * _hit(lowered, _INTIMACY)
    boundary = 0.8 * _hit(lowered, _BOUNDARY)
    disrespect = max(0.7 * _hit(lowered, _DISRESPECT), 0.3 if lowered.strip().endswith("now.") and "obey" in lowered else 0.0)
    return AppraisalResult(
        kindness=kindness,
        threat=threat,
        accusation=accusation,
        repair_attempt=repair,
        intimacy_bid=intimacy,
        boundary_violation=boundary,
        disrespect=disrespect,
        contradiction=0.5 * _hit(lowered, _CONTRADICTION),
        manipulation=0.6 * _hit(lowered, _MANIPULATION),
        boredom=0.5 * _hit(lowered, _BOREDOM),
        novelty=0.3,
    )



# Narrow scope adapter: an explicit first-person retraction of one's own
# accusation is not a second accusation against the addressee. Preserve
# the donor's other cues, and preserve new accusations in separate clauses.
# Ambiguous, quoted, conditional and mixed constructions remain unresolved
# rather than being globally neutralized by the presence of an apology.
_SELF_RETRACTION = re.compile(
    r"^(?:i was wrong to|i should not have|i shouldn't have|"
    r"i am sorry for|i'm sorry for|i apologize for) "
    r"(?:accuse|accused|accusing|blame|blamed|blaming) "
    r"you(?: of [a-z][a-z '-]{0,60})?$", re.I)
_COMPOUND = re.compile(r"\b(?:but|however|although|yet|unless|if|and|or|because|while)\b", re.I)


def appraise_received_speech(text: str) -> AppraisalResult:
    """Retain original appraisal, correcting only explicit self-retraction scope."""
    original = appraise_event(text)
    if original.repair_attempt <= .5 or original.accusation <= .5:
        return original
    if any(mark in text for mark in ('"', '“', '”')):
        return original
    clauses = [part.strip() for part in re.split(r"[.!?;]+", text) if part.strip()]
    remaining = []
    removed = False
    for clause in clauses:
        if not _COMPOUND.search(clause) and _SELF_RETRACTION.fullmatch(clause):
            removed = True
        else:
            remaining.append(clause)
    if removed:
        original.accusation = appraise_event(". ".join(remaining)).accusation
    return original
