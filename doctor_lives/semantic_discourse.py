"""Conservative discourse interpretation over admitted working-set evidence.

A reference hypothesis is a read-only annotation with source IDs. It cannot
rewrite testimony, promote a belief, authorize action or introduce a memory.
No recency ordering is inferred from a salience-ranked working set.
"""
from dataclasses import dataclass, replace
import re
from .semantic_grounding import (
    Interpretation, Proposition, compare, focal_interpretation,
    from_view_item, interpret,
)

_INVERTED = re.compile(r"^(is|are|was|were) (.+?) (not )?([a-z][a-z0-9 -]{0,60})\?$",re.I)
_PRONOUN = re.compile(r"^(it|that one|this one) (is|was|might be|may be|could be|will be) (.+)$",re.I)
_PRONOUN_Q = re.compile(r"^(is|was) (it|that one|this one) (.+)\?$",re.I)
_RELATIVE_TIME = re.compile(r"\b(?:yesterday|tomorrow|last week|next week|earlier today|later today|now|then)\b",re.I)
# Only explicit descriptions of a physical object, task, result, etc. A
# closed-world reference resolver must not silently infer people or gender.
_NOMINAL = re.compile(r"^[a-z][a-z0-9 -]{0,72}$")
_EXCLUDED = {"pretorius","user","i","you","me","we","they","he","she"}


@dataclass(frozen=True)
class Discourse:
    interpretation: Interpretation | None
    antecedent_ids: tuple[str,...]
    resolution: str


def interpret_question(text, *, speaker, source_id, addressee="pretorius",
                       evidence_kind="testimony"):
    """Handle bounded copular inversion; preserve the original question."""
    if _RELATIVE_TIME.search(text):
        base=interpret(text,speaker=speaker,source_id=source_id,
                       addressee=addressee,evidence_kind=evidence_kind)
        return replace(base,proposition=None,unresolved=("relative_time_unanchored",))
    if not text.endswith("?"):
        return interpret(text,speaker=speaker,source_id=source_id,
                         addressee=addressee,evidence_kind=evidence_kind)
    # Only accept a single unambiguous split with a known property token.
    # Arbitrary nouns/long complements require a real parser, not guessing.
    words=text[:-1].split()
    properties={"safe","dangerous","accurate","incorrect","correct","wrong",
                "mistaken","cold","hot","ready","finished","unfinished",
                "empty","full","open","closed","hazardous","unsafe",
                "complete","completed","erroneous"}
    if (len(words)>=3 and words[0].lower() in ("is","are","was","were")
            and words[-1].lower() in properties):
        neg=len(words)>=4 and words[-2].lower()=="not"
        subject=" ".join(words[1:-2] if neg else words[1:-1])
        if subject:
            canonical=f"{subject} {words[0].lower()} {'not ' if neg else ''}{words[-1]}"
            base=interpret(canonical,speaker=speaker,source_id=source_id,
                           addressee=addressee,evidence_kind=evidence_kind)
            return replace(base,literal=text,speech_act="question")
    return interpret(text,speaker=speaker,source_id=source_id,
                     addressee=addressee,evidence_kind=evidence_kind)


def resolve_discourse(query, peer_id, candidates):
    """Resolve singular neuter anaphora only with one explicit same-speaker
    antecedent in the supplied eligible set. Ambiguity is a first-class result.
    """
    focal=focal_interpretation(query,peer_id)
    if focal is None:
        return Discourse(None,(),"unbound")
    literal=focal.literal
    focal=interpret_question(literal,speaker=focal.speaker,source_id=focal.source_id)
    if "relative_time_unanchored" in focal.unresolved:
        return Discourse(focal,(),"unanchored_time")
    if focal.proposition is not None and not focal.unresolved:
        return Discourse(focal,(),"explicit")
    match=_PRONOUN.fullmatch(literal.rstrip(".!").strip())
    question=_PRONOUN_Q.fullmatch(literal)
    if not match and not question:
        return Discourse(focal,(),"unsupported")
    # No use of a current-message duplicate or another speaker's assertion.
    groups={}
    for item in candidates:
        prior=from_view_item(item)
        if (prior is None or prior.speaker.casefold()!=focal.speaker.casefold()
                or prior.evidence_kind!="testimony" or prior.literal==literal
                or prior.proposition is None or prior.unresolved
                or prior.speech_act!="assertion" or prior.attitude_owner is not None):
            continue
        subject=prior.proposition.subject
        if (subject.casefold() in _EXCLUDED or not _NOMINAL.fullmatch(subject)
                or prior.proposition.modality!="asserted"):
            continue
        groups.setdefault(subject,[]).append(prior.source_id)
    if len(groups)!=1:
        return Discourse(focal,tuple(sorted({x for ids in groups.values() for x in ids})),
                         "ambiguous" if groups else "no_antecedent")
    subject, ids=next(iter(groups.items()))
    if question:
        verb,_,obj=question.groups()
    else:
        _,verb,obj=match.groups()
    synthetic=f"{subject} {verb} {obj.rstrip('?')}"
    bound=interpret(synthetic,speaker=focal.speaker,source_id=focal.source_id)
    if bound.proposition is None or bound.unresolved:
        return Discourse(focal,(),"unsupported")
    resolved=replace(bound,literal=literal,speech_act="question" if question else focal.speech_act)
    return Discourse(resolved,tuple(sorted(set(ids))),"unique_working_set_hypothesis")


def discourse_relevance(discourse, item):
    if item.record_id in discourse.antecedent_ids and discourse.resolution=="unique_working_set_hypothesis":
        return 1.0
    focal=discourse.interpretation
    prior=from_view_item(item)
    if focal is None or prior is None or focal.proposition is None or prior.proposition is None:
        return 0.
    if focal.unresolved or prior.unresolved:
        return 0.
    # Questions can be relevant without making a claim of their own.
    a,b=focal.proposition,prior.proposition
    if a.subject==b.subject and a.predicate==b.predicate and focal.speech_act=="question":
        return .8
    relation=compare(focal,prior)
    return 1. if relation in ("agreement","conflict","cross_source_agreement",
                              "cross_source_conflict","uncertain","cross_source_uncertain") else 0.
