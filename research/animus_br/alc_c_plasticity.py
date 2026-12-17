"""ALC-C-007: source-bound conversational preference adaptation.

Experimental host-side selector. The existing ANIMUS BrainStore is the only
persistent evidence store. No new learned weights, dialogue text or beliefs.
Explicit visitor feedback changes choices among existing public utterances.
The donor's ordinary response-selection function retains authority over topic
and eligibility. This adapter is NOT an authenticated speech host.
"""
import re
from dataclasses import dataclass

# Deliberately bounded, explicit feedback about conversational style.
# Never infer a preference from a quotation, reported opinion or an action.
_FEEDBACK = (
    (re.compile(r"(?:please ask me (?:more|some more) questions|i prefer you to ask me questions)[.!]?", re.I), 1),
    (re.compile(r"(?:please ask me fewer questions|please do not ask me so many questions|i prefer fewer questions)[.!]?", re.I), -1),
)
_QUOTE = re.compile(r'^I read a message from ([^:\n]+): “(.*)”$', re.S)

@dataclass(frozen=True)
class Preference:
    score: float
    source_ids: tuple[str, ...]
    @property
    def style(self):
        return "question" if self.score >= .25 else "statement" if self.score <= -.25 else "neutral"

def preference(brain, actor):
    """Reconstruct bounded adaptive state from actual active testimony.

    Reopen the same brain and obtain the same result. Never write an
    interpreted preference into autobiographical memory as an event.
    """
    if not isinstance(actor,str) or not actor.strip():
        raise ValueError("Named host actor required")
    observations=[]
    for m in brain.store.memories():
        if (m["source"]!="operator:conversation" or not m["external"]
                or m["evidence_class"]!="external_statement" or m["authored"]):
            continue
        q=_QUOTE.fullmatch(m["text"])
        if not q or q[1]!=actor:
            continue
        for pattern,sign in _FEEDBACK:
            if pattern.fullmatch(q[2]):
                observations.append((m["created_tick"],m["id"],sign))
                break
    # Source-bound, bounded recency-sensitive preference rather than last
    # string wins. Each admitted memory counts once, even after cold reopen.
    score=0.0
    source_ids=[]
    for _,mid,sign in sorted(observations)[-12:]:
        score=.5*score+.5*sign
        source_ids.append(mid)
    return Preference(score,tuple(source_ids))

def choose_variant(original, rules, recent, pref):
    """Choose a same-rule existing variant, never invent an utterance.

    Only openings with both styles are eligible. Follow-up licensing and
    protected/semantic routes stay in the original donor.
    """
    if original is None or pref.style=="neutral":
        return original
    key,target,line=original
    options=[tuple(lines) for k,t,_,lines in rules if k==key and t==target and line in lines]
    if len(options)!=1:
        return original
    lines=options[0]
    if not any("?" in s for s in lines) or not any("?" not in s for s in lines):
        return original
    want_question=pref.style=="question"
    selected=next((s for s in lines if ("?" in s)==want_question and s not in recent),None)
    return (key,target,selected) if selected else original
