"""Restricted role-preserving event frames for semantic research.

Only explicit agent/patient relations in a small reviewed verb inventory.
No inferred participants, inferred causality, or truth adjudication.
"""
import re

# Inflection tables are explicit, intentionally small, and portable.
_VERBS={
 "repair":("repair","repairs","repaired","mend","mends","mended","fix","fixes","fixed"),
 "inspect":("inspect","inspects","inspected","examine","examines","examined"),
 "postpone":("postpone","postpones","postponed","defer","defers","deferred","put off"),
 "recall":("recall","recalls","recalled","remember","remembers","remembered"),
 "deliver":("deliver","delivers","delivered","bring","brings","brought"),
 "receive":("receive","receives","received","accept","accepts","accepted"),
 "open":("open","opens","opened"),
 "close":("close","closes","closed","shut","shuts"),
 "measure":("measure","measures","measured","weigh","weighs","weighed"),
 "sign":("sign","signs","signed"),
 "cancel":("cancel","cancels","cancelled","canceled"),
 "approve":("approve","approves","approved"),
 "reject":("reject","rejects","rejected"),
}
_LEMMA={form:lemma for lemma,forms in _VERBS.items() for form in forms}
_PAST=frozenset("repaired mended fixed inspected examined postponed deferred recalled remembered delivered brought received accepted opened closed measured weighed signed cancelled canceled approved rejected".split())
# Do not collapse underspecified meanings such as "shut", "put off" into a
# guessed past tense in the unmarked active construction.
_AMBIGUOUS_TENSE={"shut","put off"}
_V="|".join(re.escape(x) for x in sorted(_LEMMA,key=lambda x:(-len(x),x)))
_NP=r"[A-Za-z][A-Za-z0-9' -]{0,70}?"
_ACTIVE=re.compile(rf"^({_NP}) ({_V}) ({_NP})$",re.I)
_AUX=re.compile(rf"^({_NP}) (did not|does not|do not|will not|might not|may not|could not|cannot|did|will|might|may|could|can|must|should) ({_V}) ({_NP})$",re.I)
_PASSIVE=re.compile(rf"^({_NP}) (was|were|is|are|will be|might be|may be) (not )?({_V}) by ({_NP})$",re.I)
# No compound, quantified, adverbial or relative clauses interpreted as NPs.
_BAD_NP=re.compile(r"\b(?:and|or|but|if|when|after|before|because|not|never|every|all|no|only|always|some|with|from|to|by|in|on|at|about|yesterday|tomorrow|now|then|who|which|that|very|carefully|quickly)\b",re.I)
# Strict morphology for passive; base forms must not masquerade as participles.
_PARTICIPLE=_PAST|{"shut"}


def event_parts(clause, *, speaker, addressee, referent):
    """Return (agent, predicate, patient, polarity, modality, tense) or None."""
    m=_PASSIVE.fullmatch(clause)
    if m:
        patient,aux,neg,verb,agent=m.groups()
        aux,verb=aux.lower(),verb.lower()
        if verb not in _PARTICIPLE:
            return None
        polarity=not bool(neg)
        modality="possible" if aux.startswith(("might","may")) else "asserted"
        tense="past" if aux in ("was","were") else "future" if aux=="will be" else "present"
    elif (m:=_AUX.fullmatch(clause)):
        agent,aux,verb,patient=m.groups()
        aux,verb=aux.lower(),verb.lower()
        # An auxiliary requires the base form, not a second finite verb.
        if verb not in {forms[0] for forms in _VERBS.values()}:
            return None
        polarity="not" not in aux and aux!="cannot"
        modality=("possible" if aux.startswith(("might","may","could","can")) else
                  "obligation" if aux in ("must","should") else "asserted")
        tense="past" if aux.startswith("did") else "future" if aux.startswith("will") else "present"
    elif (m:=_ACTIVE.fullmatch(clause)):
        agent,verb,patient=m.groups()
        verb=verb.lower()
        if verb in _AMBIGUOUS_TENSE:
            return None
        polarity=True
        modality="asserted"
        tense="past" if verb in _PAST else "present"
    else:
        return None
    if _BAD_NP.search(agent) or _BAD_NP.search(patient):
        return None
    a,p=referent(agent,speaker,addressee),referent(patient,speaker,addressee)
    if a is None or p is None:
        return None
    return a,_LEMMA[verb],p,polarity,modality,tense
