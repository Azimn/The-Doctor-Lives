"""Live first-person boundary using the original pinned Ipseity governor.

The governor is a linguistic form gate, not evidence authority. Conscious
reads must separately come from the owned set. Raw evidence is not experience;
it is never promoted by adding a first-person wrapper. Existing admission
history is tamper-evident, not tamper-proof. No old entry is rewritten.
"""
from __future__ import annotations
import re
from .self_reference_governor import ReferenceBindings, ReferenceContext, SelfReferenceGovernor
from .phenomenology import implementation_leaks, control_instruction_markers

DONOR_COMMIT = "a70a7e9fc61ddf1706d27bfa0b0edf3caf71b7fa"
_BINDINGS = ReferenceBindings("pretorius", "Doctor Septimus Pretorius",
                             ("Pretorius", "Septimus", "Doctor Pretorius", "Dr. Pretorius"))
_CONTEXT = ReferenceContext("pretorius", addressee_subject_id="operator")
_GOVERNOR = SelfReferenceGovernor()
_LEGACY_FIRST = re.compile(r"^(?:I\b|My\b|Mine\b|Me\b)", re.I)
_FIRST = re.compile(r"\b(?:I|my|mine|me|myself)\b", re.I)
# Quoted speakers cannot establish the narrator's own stance. Apostrophes
# in ordinary contractions/possessives are not single quotation delimiters.
_QUOTES = re.compile(r'“[^”]*”|"[^"\n]*"|‘[^’]*’|(?<!\w)\'[^\'\n]*\'(?!\w)')
_SELF_NAME = r"(?:Doctor Septimus Pretorius|Doctor Pretorius|Dr\. Pretorius|Septimus Pretorius|Pretorius|Septimus)"
# Bounded English clause-position test, not a general semantic parser.
_SELF_SUBJECT = re.compile(
    r"(?:^|[.!?;:]\s*|\b(?:that|because|although|while|when|and|but|if)\s+)" + _SELF_NAME
    + r"\s+(?:is|was|were|has|had|did|does|will|would|must|could|can|should|might|[A-Za-z]+ed|[A-Za-z]+s)\b", re.I)
_DIARY_PAST = re.compile(r"^(?:drank|ate|went|saw|slept|woke|wrote|read|felt|thought|made|took|gave|found|left|came|sat|stood|heard|spoke|kept|spent|met|ran|began|forgot|remembered|[A-Za-z]+ed)\b", re.I)

# The original governor licenses vocatives based on addressee identity.
# In this product's own voice, addressing one's own name is never licensed.
_SELF_ADDRESS = re.compile(
    r"(?:^|[.!?]\s*|\n\s*)(?:Doctor Septimus Pretorius|Doctor Pretorius|Dr\. Pretorius|Pretorius|Septimus)\s*,"
    r"|\bI\s+(?:want|wish|need|seek|hope|yearn)\s+(?:Doctor Septimus Pretorius|Pretorius|Septimus)\b",
    re.I)
_ENGINEERING = re.compile(r"\b(?:world_epoch|centibeats|policyRef|sourceEventId|candidate_final_scores|neural_tick|policy_decision_id|neural_checkpoint_sha256)\b|\b(?:mem|policy|event)_[a-f0-9]{16,}\b", re.I)
_FALLBACK = "I cannot put that into words with confidence."


_ACCOUNT_PREFIX = "I have this account in mind, without claiming I witnessed it: “"


def _safe(text):
    return not (implementation_leaks(text) or control_instruction_markers(text) or _ENGINEERING.search(text))


def subject_line_form(text, *, diary_fragment=False):
    """Validate form only; a trusted writer must separately bind provenance.

    Subjectless past-tense diary fragments are accepted only with explicit
    trusted diary context. A quoted pronoun or a name in subject position
    is not proof of the owning speaker. Ambiguous content is refused.
    """
    if type(text) is not str or not text.strip() or not _safe(text):
        return False
    own = _QUOTES.sub(" ", text).strip()
    if _SELF_SUBJECT.search(own) or _SELF_ADDRESS.search(own):
        return False
    if _FIRST.search(own):
        return True
    return bool(diary_fragment and _DIARY_PAST.match(own)
                and not re.search(r"\b(?:he|she|they|it|you|Pretorius|Septimus)\b", own, re.I))


def require_subject_line(text, *, diary_fragment=False):
    """Refuse malformed content without creating hearsay or a replacement event."""
    if type(text) is not str or not text.strip():
        raise ValueError("Subject content must be nonblank natural language")
    if not subject_line_form(text, diary_fragment=diary_fragment):
        raise PermissionError("Content lacks admissible first-person form")
    return text.strip()


def legacy_first_person_line(text):
    """Frozen v1 form for verification of preexisting hashes and unbound controls."""
    if type(text) is not str or not text.strip():
        raise ValueError("Subject content must be natural language")
    text = text.strip()
    if not _safe(text):
        return "I cannot make sense of that material."
    if not _LEGACY_FIRST.match(text):
        return _ACCOUNT_PREFIX + text + "”"
    return text


def semantic_subject_text(line):
    """Exclude a historical attribution wrapper from lexical retrieval only."""
    if line.startswith(_ACCOUNT_PREFIX) and line.endswith("”"):
        return line[len(_ACCOUNT_PREFIX):-1]
    return line


def first_person_line(text, *, diary_fragment=False):
    return require_subject_line(text, diary_fragment=diary_fragment)


def admissible_output(text, *, conversational_speech=False):
    """Check linguistic form, not factual grounding or authority to act.

    Only a trusted speech adapter may select conversational_speech.
    Autobiographical inputs and the legacy output policy remain strict.
    """
    if type(conversational_speech) is not bool:
        raise TypeError("conversational_speech must be boolean")
    if conversational_speech:
        if type(text) is not str or not text.strip() or not _safe(text):
            return False
        own = _QUOTES.sub(" ", text).strip()
        if not re.search(r"\w", own):
            return False
        if _SELF_SUBJECT.search(own) or _SELF_ADDRESS.search(own):
            return False
    elif not subject_line_form(text):
        return False
    score = _GOVERNOR.check(text, _BINDINGS, _CONTEXT)
    return score.accepted


_EMITTED_QUOTE_PREFIX = "I see my words appear in the conversation: “"


def _validate_admitted_item(item):
    """Keep a complete, host-framed speech recollection as one attribution.

    This is form validation, not source authentication. The caller is the
    typed subject transport, never an arbitrary text producer. Other items
    retain the existing per-line validation.
    """
    if (item.startswith(_EMITTED_QUOTE_PREFIX) and item.endswith("”")
            and "”" not in item[len(_EMITTED_QUOTE_PREFIX):-1]):
        return [first_person_line(item)]
    return [first_person_line(line) for line in item.splitlines() if line.strip()]


def govern_renderer(render, *, conversational_speech=False, _framed=False):
    """Keep admitted narrative strict; optionally permit natural spoken form."""
    if type(conversational_speech) is not bool:
        raise TypeError("conversational_speech must be boolean")
    if type(_framed) is not bool:
        raise TypeError("_framed must be boolean")
    def guarded(subject):
        if _framed and type(subject) is tuple:
            narrative = "\n".join(line for item in subject
                                  for line in _validate_admitted_item(item))
        else:
            # The ordinary string API is deliberately unchanged. In
            # particular it cannot manufacture an item boundary from quotes.
            narrative = "\n".join(first_person_line(line)
                                  for line in subject.splitlines() if line.strip())
        if not narrative:
            narrative = "I have nothing definite to say."
        result = render(narrative)
        return result if admissible_output(result, conversational_speech=conversational_speech) else _FALLBACK
    return guarded


def renderer_instruction(instruction):
    return _GOVERNOR.renderer_instruction(instruction, _BINDINGS, _CONTEXT)
