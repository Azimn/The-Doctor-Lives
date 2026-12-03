"""Source-bound semantic research, not truth or belief authority.

Restricted English interpreter; uncertain syntax abstains. Derived
annotations never become admitted experiences or replace canonical history.
"""
from dataclasses import dataclass
from .semantic_events import event_parts as _event_parts
import re
import math

_WORD = re.compile(r"[a-z0-9]+(?:'[a-z]+)?", re.I)
_QUOTE = re.compile(r'^I read a message from ([^:\n]+): “(.*)”$', re.S)
_SPEECH = re.compile(r'^I see my words appear in the conversation: “(.*)”$', re.S)
_ATTITUDE = re.compile(r'^(I|you|[A-Za-z][A-Za-z ]{0,40}?) (believe|believes|think|thinks|suspect|suspects|said|says|reported|claims|claim|know|knows) (?:that )?(.+)$', re.I)
_COPULA = re.compile(r'^(.+?) (is|are|was|were|seems|seemed|might be|may be|could be|will be) (not )?(.+)$', re.I)
_EQUIVALENT = {
    "incorrect":"wrong", "mistaken":"wrong", "erroneous":"wrong",
    "accurate":"correct", "right":"correct",
    "secure":"safe", "hazardous":"dangerous", "unsafe":"dangerous",
    "completed":"finished", "done":"finished", "uncompleted":"unfinished",
}
_OPPOSITES = {frozenset(("correct","wrong")),frozenset(("safe","dangerous")),
              frozenset(("finished","unfinished"))}
_AMBIGUOUS = re.compile(r'\b(?:it|that one|this one|they|them|he|she|someone|something|there)\b',re.I)
_COMPLEX = re.compile(r'\b(?:and|or|but|unless|because|although|if|except|until)\b|[;“”"]',re.I)
_PRIVATE = frozenset(("protected","private_only","do_not_disclose","confidential","content_withheld"))


@dataclass(frozen=True)
class Proposition:
    subject: str
    predicate: str
    object: str
    polarity: bool
    modality: str
    tense: str


@dataclass(frozen=True)
class Interpretation:
    source_id: str
    speaker: str
    evidence_kind: str
    speech_act: str
    literal: str
    attitude_owner: str | None
    attitude: str | None
    proposition: Proposition | None
    unresolved: tuple[str,...]


def normalize(text):
    text = " ".join(_WORD.findall(text.casefold()))
    text = re.sub(r'^(?:the|a|an) ', '', text)
    return _EQUIVALENT.get(text,text)


def referent(text, speaker, addressee):
    value = normalize(text)
    if value in ("i","me","myself"):
        return speaker
    if value in ("you","yourself"):
        return addressee
    for prefix, owner in (("my ",speaker),("your ",addressee)):
        if value.startswith(prefix):
            return owner + ":" + normalize(value[len(prefix):])
    if _AMBIGUOUS.search(value):
        return None
    return value or None


def interpret(text, *, speaker, addressee="pretorius", source_id,
              evidence_kind="testimony"):
    """Caller binds speaker and source; reported attitudes remain attributed."""
    literal = text.strip()
    clause = literal.rstrip(".?!").strip()
    clause = re.sub(r"^(?:Doctor|Dr\. Pretorius),\s*", "", clause, flags=re.I)
    question = literal.endswith("?")
    act = "question" if question else "assertion"
    owner = attitude = None
    unresolved = []
    attitude_match = _ATTITUDE.fullmatch(clause)
    if attitude_match:
        raw_owner, attitude, clause = attitude_match.groups()
        owner = referent(raw_owner,speaker,addressee)
        attitude = attitude.lower()
        if owner is None:
            unresolved.append("attitude_owner")
        act = "question" if question else "attributed_attitude"
    prop = None
    if _COMPLEX.search(clause) or _ATTITUDE.fullmatch(clause):
        unresolved.append("compound_or_nested_scope")
    elif (parts := _event_parts(clause, speaker=speaker, addressee=addressee, referent=referent)) is not None:
        prop = Proposition(*parts)
    elif (match := _COPULA.fullmatch(clause)):
        subject, verb, neg, obj = match.groups()
        entity = referent(subject,speaker,addressee)
        target = referent(obj,speaker,addressee)
        if entity is None or target is None:
            unresolved.append("referent")
        elif re.search(r"\b(?:not|never|always|every|all|no|only|none|by|yesterday|tomorrow|now|then)\b",subject+" "+obj,re.I):
            unresolved.append("quantifier_or_negation_scope")
        else:
            v = verb.lower()
            modality = "possible" if v in ("might be","may be","could be","seems","seemed") else "asserted"
            tense = "past" if v in ("was","were","seemed") else "future" if v=="will be" else "present"
            prop = Proposition(entity,"be",target,not bool(neg),modality,tense)
    else:
        unresolved.append("unsupported_syntax")
    return Interpretation(source_id,speaker,evidence_kind,act,literal,owner,
                          attitude,prop,tuple(unresolved))


def compare(left, right):
    """Compare proposition content, never its truth or adoption as belief."""
    a,b=left.proposition,right.proposition
    if a is None or b is None or left.unresolved or right.unresolved:
        return "unresolved"
    if left.speech_act=="question" or right.speech_act=="question":
        return "question"
    if (a.subject,a.predicate,a.tense)!=(b.subject,b.predicate,b.tense):
        return "different"
    if a.object!=b.object and (a.predicate!="be" or frozenset((a.object,b.object)) not in _OPPOSITES):
        return "different"
    scope="cross_source_" if left.attitude_owner!=right.attitude_owner or left.speaker!=right.speaker else ""
    if a.modality!="asserted" or b.modality!="asserted":
        return scope+"uncertain"
    # Negated opposites are not necessarily logically equivalent. A sample
    # that is not correct may be incomplete rather than demonstrably wrong.
    if a.object!=b.object and (not a.polarity or not b.polarity):
        return scope+"uncertain"
    opposed=(a.object!=b.object) != (a.polarity!=b.polarity)
    return scope+("conflict" if opposed else "agreement")


def from_view_item(item):
    """Admitted ViewItem only. Never infer lived fact from reported text."""
    if _PRIVATE.intersection(t.casefold() for t in item.tags):
        return None
    provenance=item.provenance
    if provenance.evidence_class=="dreamed_not_lived":
        return None
    text=item.first_person
    # A local conversational percept is lived as an act of receiving words;
    # the proposition inside those words remains attributed testimony. The
    # operator reporting route instead records the whole statement as external.
    # Preserve both source representations without treating either as belief.
    match=_QUOTE.fullmatch(text)
    if match:
        local=item.source.startswith("local-conversation:")
        operator=item.source=="operator:conversation"
        reported=provenance.external and provenance.evidence_class=="external_statement"
        experienced=(local and not provenance.external
                     and provenance.evidence_class=="lived_runtime_memory")
        if provenance.inherited or not ((local or operator) and (reported or experienced)):
            return None
        speaker, literal=match.groups()
        return interpret(literal,speaker=speaker,source_id=item.record_id,
                         evidence_kind="testimony")
    if provenance.external:
        return None
    if provenance.evidence_class=="self_observed_expression":
        match=_SPEECH.fullmatch(text)
        if not match or not item.source.startswith("local-emission:") or "host_attested_emission" not in item.tags:
            return None
        return interpret(match.group(1),speaker="pretorius",addressee="User",
                         source_id=item.record_id,evidence_kind="acknowledged_speech")
    if provenance.inherited or provenance.evidence_class!="lived_runtime_memory":
        return None
    return interpret(text,speaker="pretorius",source_id=item.record_id,
                     evidence_kind="lived_recollection")


def focal_interpretation(query, peer_id):
    match=_QUOTE.fullmatch(query)
    if not match or not peer_id:
        return None
    speaker,literal=match.groups()
    if re.sub(r'[^a-z0-9]+','',speaker.casefold())!=re.sub(r'[^a-z0-9]+','',peer_id.casefold()):
        return None
    return interpret(literal,speaker=speaker,source_id="focal-percept")


def relation_relevance(focal, item):
    if focal is None:
        return 0.0
    prior=from_view_item(item)
    if prior is None:
        return 0.0
    relation=compare(focal,prior)
    return 1.0 if relation in ("agreement","conflict","cross_source_agreement","cross_source_conflict","uncertain","cross_source_uncertain") else 0.0


def cosine(a,b):
    if len(a)!=len(b) or not a:
        raise ValueError("Embedding dimension mismatch")
    if any(not math.isfinite(v) for v in (*a,*b)):
        raise ValueError("Nonfinite embedding")
    norm=math.sqrt(sum(v*v for v in a)*sum(v*v for v in b))
    return max(-1.,min(1.,sum(x*y for x,y in zip(a,b))/norm)) if norm else 0.


def embedding_relevance(query, candidates, embeddings):
    """Host-explicit similarity, never truth or action inference."""
    allowed=[item for item in candidates if not
             _PRIVATE.intersection(t.casefold() for t in item.tags)
             and item.provenance.evidence_class!="dreamed_not_lived"][:14]
    if not allowed:
        return {}
    if hasattr(embeddings,"embed_retrieval"):
        from .semantic_retrieval import retrieval_inputs
        allowed, needle, documents = retrieval_inputs(query,allowed)
        if not allowed:
            return {}
        texts=[needle,*documents]
        vectors=embeddings.embed_retrieval(needle,documents)
    else:
        texts=[query]+[item.first_person for item in allowed]
        vectors=embeddings.embed_many(texts)
    if len(vectors)!=len(texts):
        raise ValueError("Embedding response count mismatch")
    return {item.record_id:cosine(vectors[0],v)
            for item,v in zip(allowed,vectors[1:])}
