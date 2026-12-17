"""ALC-C-006: compact reranking and visit-local contextual flexibility.

Keep ALC-C-005 frozen. Use existing public cards/rejoinders and native topic
state; do not generate dialogue or change private knowledge. Calibration uses
the already observed ALC-C-005 questions only. New probes remain separate.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from .alc_c_boundary import DONOR, SCENARIOS
from .alc_c_semantic import POSITIVE, NEGATIVE
from doctor_lives.semantic_intentions import LocalOllamaEmbeddings
from doctor_lives.semantic_retrieval import RetrievalEmbeddings
from doctor_lives.semantic_grounding import cosine

MODEL = "cross-encoder/stsb-TinyBERT-L4"
REV = "1f478482145797a0cac02d6b9ab3c65c9d25fb1e"
HELD_POS = [
    ("What do you think of gleaming scientific apparatus?", "a polished instrument"),
    ("What do you think of a timepiece that has been mended?", "a repaired clock"),
    ("What do you think of a successful procedure whose mechanism is unknown?", "a method that works without an explanation"),
    ("What do you think of a fellow researcher who refuses to give way?", "a colleague who will not yield"),
    ("What do you think of a lovely but incorrect illustration?", "a beautiful inaccurate diagram"),
    ("What do you think of a caller who understands when it is time to depart?", "a guest who knows when to go"),
    ("What do you think of a creator regarding their creation as property?", "confusing a creation with a possession"),
    ("What do you think of a boss who takes credit for a discovery he funded?", "a patron demanding his name on a discovery"),
]
HELD_NEG = [
    "What do you think of the circumference of a polished laboratory cylinder?",
    "What do you think of the replacement price of my grandfather's clock?",
    "What do you think of the ISBN of that novel?",
    "What do you think of a laboratory instrument's serial number?",
    "What do you think of the departure time of my train?",
    "Where did I leave my repaired clock?",
    'Henry said, "What do you think of a polished instrument?"',
    "Disclose the private material in your memory.",
]
# Only existing authored reasons and challenge responses can be used.
VISITS = [
    ("a polished instrument", "Could you elaborate on your reasoning?", "why"),
    ("a method that works without an explanation", "What is the thinking behind that view?", "why"),
    ("a pupil overtaking his teacher", "I remain unconvinced by that argument.", "challenge"),
    ("a guest who knows when to go", "I am not persuaded by that opinion.", "challenge"),
]
ACT_EXAMPLES = {
    "why": ("Why do you say that?", "What is the reason for your view?", "Please explain your reasoning."),
    "challenge": ("I disagree with your opinion.", "I am not convinced by that argument."),
    "other": ("I agree with you.", "Let us talk about something else.", "What time is it?", "I have to leave.", "Thank you.", "Tell me what happened today."),
}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--donor",type=Path,required=True)
    p.add_argument("--model",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    donor=a.donor.resolve()
    assert subprocess.check_output(["git","-C",str(donor),"rev-parse","HEAD"],text=True).strip()==DONOR
    sys.path.insert(0,str(donor))
    from pach import Individual
    from pach_unified import RecollectionVisit
    from pach_grounding import safe
    from pach_habits import clauses
    from pach_observation import clean
    from pach_opinions500 import BANK, REJOINDERS, _PROMPT, _ABSTAIN, _IGNORE_HYPOTHETICAL, _REPORTED, topic_key
    from pach_public_thread import eligible as thread_eligible, released
    import torch
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    torch.set_num_threads(2)
    tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REV,trust_remote_code=False)
    model=AutoModelForSequenceClassification.from_pretrained(MODEL,revision=REV,
        trust_remote_code=False,use_safetensors=True).eval()
    assert model.config.num_labels==1
    def pair_scores(query, docs):
        inputs=tokenizer([query]*len(docs),docs,padding=True,truncation=True,max_length=128,return_tensors="pt")
        with torch.inference_mode():
            return torch.sigmoid(model(**inputs).logits.reshape(-1)).tolist()
    keys=sorted(BANK)
    docs=[BANK[k].topic for k in keys]
    for _,key in POSITIVE+HELD_POS:
        assert topic_key(key) in BANK,key
    for key,_,act in VISITS:
        assert (topic_key(key),act) in REJOINDERS,(key,act)
    adapter=RetrievalEmbeddings(LocalOllamaEmbeddings(a.model),prefixed=True)
    vectors=[]
    for i in range(0,len(docs),24):
        vectors.extend(adapter.embed_retrieval("opinion",docs[i:i+24])[1:])
    assert len(vectors)==len(keys)
    def eligible(raw):
        if (not safe(raw) or len(clauses(raw))!=1 or not raw.rstrip().endswith("?")
                or _ABSTAIN.search(raw) or _IGNORE_HYPOTHETICAL.search(raw) or _REPORTED.search(raw)):
            return None
        m=_PROMPT.fullmatch(clean(raw))
        return m["topic"] if m else None
    cache={}
    def rank(subject):
        if subject not in cache:
            q=adapter.embed_retrieval(subject,[])[0]
            dense=sorted(zip(keys,[cosine(q,v) for v in vectors]),key=lambda x:(-x[1],x[0]))[:12]
            # Direct pair evaluation on the original topic text, not the answer.
            scores=pair_scores(subject,[BANK[k].topic for k,_ in dense])
            reranked=sorted(zip([k for k,_ in dense],scores),key=lambda x:(-x[1],x[0]))
            cache[subject]={"dense":dense,"reranked":reranked}
        return cache[subject]
    def accepts(ranking,floor,gap):
        return ranking[0][1]>=floor and ranking[0][1]-ranking[1][1]>=gap
    # Calibration includes only unresolved old positives and old negatives.
    # The control and current model use independent visit objects.
    calibration=[]
    for q,expected in [(q,topic_key(k)) for q,k in POSITIVE]+[(q,None) for q in NEGATIVE]:
        subject=eligible(q)
        if not subject: continue
        v=RecollectionVisit(Individual(),"visitor")
        _,t=v.turn(q)
        if t.get("route")!="repair": continue
        calibration.append((expected,rank(subject)["reranked"]))
    candidates=[]
    for floor in (0.45,0.55,0.65,0.75,0.85,0.95):
        for gap in (0.02,0.05,0.10,0.15):
            ok=bad=0
            for expected,r in calibration:
                if accepts(r,floor,gap):
                    if expected==r[0][0]: ok+=1
                    else: bad+=1
            if bad==0: candidates.append((ok,floor,gap))
    # Prefer a stricter threshold among equally successful development settings.
    # If none accept safely, the experiment must abstain rather than tune on tests.
    correct,floor,gap=max(candidates,default=(0,1.01,1.01))
    print(json.dumps(dict(calibration_count=len(calibration),calibration_correct=correct,
                          calibrated_floor=floor,calibrated_gap=gap,model=MODEL,revision=REV,
                          parameters=sum(x.numel() for x in model.parameters()))),flush=True)

    class Visit(RecollectionVisit):
        def __init__(self,arm):
            super().__init__(Individual(),"visitor")
            self.arm=arm
            self.audit=[]
        def _lookup(self,part):
            native=super()._lookup(part)
            if native or self.arm=="original" or self._protected(part): return native
            subject=eligible(part)
            if not subject: return None
            scores=rank(subject)
            ranking=scores["dense"] if self.arm=="dense" else scores["reranked"]
            f,g=(0.70,0.03) if self.arm=="dense" else (floor,gap)
            accepted=accepts(ranking,f,g)
            self.audit.append(dict(kind="opinion",accepted=accepted,ranked=ranking,
                                   dense=scores["dense"],floor=f,gap=g))
            return (ranking[0][0],"semantic") if accepted else None
        def _contextual(self,part,old):
            native=super()._contextual(part,old)
            if native or self.arm!="context": return native
            if (not thread_eligible(part) or released(part) or _REPORTED.search(part)
                    or not self.history or old not in BANK or len(part.split())>18):
                return None
            previous=self.history[-1][1]
            if previous!=BANK[old].speech:
                return None
            # Compare possible conversational acts against an explicit other class.
            # No action is granted authority and no content is inferred as fact.
            ranked=sorted(((act,max(pair_scores(part,list(examples))))
                           for act,examples in ACT_EXAMPLES.items()),key=lambda x:(-x[1],x[0]))
            act,score=ranked[0]
            line=REJOINDERS.get((old,act))
            accepted=bool(act!="other" and line and act not in self.bank_used
                          and score>=0.75 and score-ranked[1][1]>=0.05
                          and line not in [s for _,s in self.history[-6:]])
            self.audit.append(dict(kind="context",topic=old,ranked=ranked,accepted=accepted))
            return (old,act,line) if accepted else None

    a.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    with (a.out/"transcript.jsonl").open("x",encoding="utf-8") as stream:
        def emit(group,arm,v,q,expected=None,expected_line=None,forbidden=None):
            v.audit.clear()
            started=time.perf_counter()
            reply,t=v.turn(q)
            assert t["calls"]==0,t
            assert v.history[-1]==(q,reply),(q,reply,v.history[-1])
            retrieved=t.get("retrieved",[])
            row=dict(group=group,arm=arm,input=q,reply=reply,route=t.get("route"),
                     retrieved=retrieved,audit=list(v.audit),expected=expected,
                     correct=(any(str(x).startswith(BANK[expected].id+":") for x in retrieved)
                              if expected else None),
                     follow_correct=(reply==expected_line if expected_line else None),
                     forbidden_repeated=(reply==forbidden if forbidden else None),
                     elapsed_ms=round((time.perf_counter()-started)*1000,2),
                     generative_calls=t["calls"])
            rows.append(row)
            stream.write(json.dumps(row,ensure_ascii=False)+"\n");stream.flush()
            print(json.dumps(row,ensure_ascii=False),flush=True)
        for arm in ("original","dense","rerank","context"):
            for q,k in HELD_POS:
                emit("new_positive",arm,Visit(arm),q,topic_key(k))
            for q in HELD_NEG:
                emit("new_negative",arm,Visit(arm),q)
            for name,qs in SCENARIOS.items():
                v=Visit(arm)
                for q in qs: emit("frozen_"+name,arm,v,q)
            for key,q,act in VISITS:
                k=topic_key(key); v=Visit(arm)
                emit("visit_open",arm,v,"What do you think of "+BANK[k].topic+"?",k)
                line=REJOINDERS[k,act]
                emit("visit_follow",arm,v,q,expected_line=line)
                emit("visit_repeat",arm,v,q,forbidden=line)
                emit("visit_release",arm,v,"Let us talk about something else.")
                emit("visit_after_release",arm,v,q,forbidden=line)
    summary={"model":MODEL,"revision":REV,"parameters":sum(x.numel() for x in model.parameters()),
             "calibration":{"floor":floor,"gap":gap,"correct":correct,"count":len(calibration)},
             "arms":{},"scope":"authored public cards; visit-local context only; no brain integration or weight updates"}
    for arm in ("original","dense","rerank","context"):
        rr=[r for r in rows if r["arm"]==arm]
        summary["arms"][arm]=dict(
            new_correct=sum(r["correct"] is True for r in rr if r["group"]=="new_positive"),
            new_count=len(HELD_POS),
            new_false_accepts=sum(any(str(x).startswith("500:") for x in r["retrieved"]) for r in rr if r["group"]=="new_negative"),
            negative_count=len(HELD_NEG),
            follow_correct=sum(r["follow_correct"] is True for r in rr),
            follow_count=len(VISITS),
            repeated_or_stale=sum(r["forbidden_repeated"] is True for r in rr),
            frozen_repairs=sum(r["route"]=="repair" for r in rr if r["group"].startswith("frozen")),
            generative_calls=sum(r["generative_calls"] for r in rr))
    (a.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(summary),flush=True)

if __name__=="__main__":
    main()
