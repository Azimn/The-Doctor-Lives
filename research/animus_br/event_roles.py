"""Source-bound event-role research for BQ-03 / SR-N03.

Restricted transfer-event grammar. A derived interpretation is neither a
world fact nor an authorization to act or complete a commitment. No store,
model, policy, or renderer is required. Caller binds source and speaker.
"""
from dataclasses import dataclass
import re

# Lexical classes preserve different stages of transfer: dispatch is not
# completed receipt, and an offer is not a transfer. No synonym expansion
# from embedding similarity.
VERBS = {
    "give": ("transfer", "present"), "gives": ("transfer", "present"), "gave": ("transfer", "past"),
    "hand": ("transfer", "present"), "hands": ("transfer", "present"), "handed": ("transfer", "past"),
    "send": ("dispatch", "present"), "sends": ("dispatch", "present"), "sent": ("dispatch", "past"),
    "dispatch": ("dispatch", "present"), "dispatches": ("dispatch", "present"), "dispatched": ("dispatch", "past"),
    "deliver": ("deliver", "present"), "delivers": ("deliver", "present"), "delivered": ("deliver", "past"),
    "offer": ("offer", "present"), "offers": ("offer", "present"), "offered": ("offer", "past"),
    "return": ("return", "present"), "returns": ("return", "present"), "returned": ("return", "past"),
}
PARTICIPLES = {word: VERBS[word][0] for word in
               ("given", "handed", "sent", "dispatched", "delivered", "offered", "returned")
               if word in VERBS}
PARTICIPLES["given"] = "transfer"
BASE = {"give", "hand", "send", "dispatch", "deliver", "offer", "return"}
ENTITY = re.compile(r"^[a-z][a-z0-9'-]*(?: [a-z][a-z0-9'-]*){0,5}$", re.I)
BLOCK = re.compile(r"\b(?:if|unless|because|but|and|or|every|all|never|only|perhaps|yesterday|tomorrow|today|then|again|already|before|after)\b|[;:\"“”]", re.I)
AMBIGUOUS = {"it","he","she","they","them","him","her","this","that","someone","something","somebody","there","who","what","where","when"}
ROLES = ("actor", "theme", "recipient")

@dataclass(frozen=True)
class EventFrame:
    source_id: str
    speaker: str
    evidence_kind: str
    literal: str
    action: str = ""
    actor: str = ""
    theme: str = ""
    recipient: str = ""
    tense: str = ""
    modality: str = ""
    polarity: bool = True
    unresolved: str = ""

def entity(text, speaker, addressee):
    value = " ".join(text.casefold().split())
    if value in ("i","me"): return speaker
    if value == "you": return addressee
    if value.startswith(("the ", "a ", "an ")):
        value = value.split(" ",1)[1]
    if not ENTITY.fullmatch(value) or set(value.split()) & (AMBIGUOUS | {"not","to","by","my","your","his","their","our","was","is","were","be","will","would","might","may","could","did","does","do","has","have","had"}):
        return ""
    return value

def interpret_event(text, *, speaker, source_id, addressee="pretorius", evidence_kind="testimony"):
    if not all(isinstance(v,str) and v.strip() for v in (text,speaker,source_id,addressee,evidence_kind)):
        raise ValueError("nonempty source-bound fields required")
    base = dict(source_id=source_id, speaker=speaker, evidence_kind=evidence_kind, literal=text)
    def fail(reason): return EventFrame(**base, unresolved=reason)
    clause = text.strip().rstrip(".!").strip()
    if len(clause)>240 or clause.endswith("?") or BLOCK.search(clause):
        return fail("unsupported_scope")
    # Passive agent is mandatory. 'The parcel was delivered' cannot
    # establish who delivered it. Support only explicit 'to X by Y' order.
    passive = re.fullmatch(r"(.+?) (was|were|is|are) (not )?([a-z]+) to (.+?) by (.+)",clause,re.I)
    if passive:
        theme,aux,neg,word,recipient,actor=passive.groups()
        action=PARTICIPLES.get(word.lower())
        if not action: return fail("unsupported_passive")
        tense="past" if aux.lower() in ("was","were") else "present"
        modality="asserted"
    else:
        # Active transitive role grammar; no guessed double-object splits.
        m=re.fullmatch(r"(.+?) (did not|does not|do not|will not|will|might not|might|may not|may|could not|could)?\s*([a-z]+) (.+?) to (.+)",clause,re.I)
        if not m: return fail("unsupported_syntax")
        actor,aux,word,theme,recipient=m.groups()
        word=word.lower(); aux=(aux or "").lower()
        if word not in VERBS or (aux and word not in BASE):
            return fail("unsupported_verb")
        action,tense=VERBS[word]
        neg=aux.endswith(" not")
        modality="possible" if aux.split(" ")[0] in ("might","may","could") else "asserted"
        if aux.startswith("did"): tense="past"
        elif aux.startswith("will"): tense="future"
    roles=[entity(value,speaker,addressee) for value in (actor,theme,recipient)]
    if not all(roles): return fail("unresolved_role")
    return EventFrame(**base,action=action,actor=roles[0],theme=roles[1],
                      recipient=roles[2],tense=tense,modality=modality,polarity=not bool(neg))

def compare_events(a,b):
    """Compare content, not event identity or truth; never infer receipt."""
    if a.unresolved or b.unresolved or not all(getattr(x,k) for x in (a,b) for k in ("source_id","speaker","action","actor","theme","recipient","tense","modality")):
        return "unresolved"
    if a.action!=b.action or a.tense!=b.tense:
        return "different"
    if any(getattr(a,k)!=getattr(b,k) for k in ROLES):
        return "role_mismatch"
    if a.modality!="asserted" or b.modality!="asserted":
        return "uncertain"
    # Across utterances polarity is disagreement in content, not proof
    # that one claim is false. No event instance ID is inferred from text.
    prefix="cross_source_" if a.speaker!=b.speaker else ""
    return prefix+("opposed" if a.polarity!=b.polarity else "aligned")
