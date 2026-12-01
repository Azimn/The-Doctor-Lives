"""SR-N02: frozen language challenge and native/Python differential.
No runtime integration, no new authority, no claim of independent human labels.
Usage: python semantic_differential.py --reference PATH --out NEW.json
Reference is the exact pinned ANIMUS semantic_grounding.py.
"""
import argparse
import ctypes as C
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
PY_BLOB = "b55da8015252996166fb1b3d827279b2a5beeeb1"
C_BLOB = "261cf66963d45ec586bd4dbf1484e0c1ab61482a"
REL = ("unresolved", "question", "different", "agreement", "conflict",
       "uncertain", "cross_source_agreement", "cross_source_conflict",
       "cross_source_uncertain")
# Each row freezes an engineer-authored expectation before execution.
# Relations are content comparisons, not claims about the world.
# Unsupported but meaningful language is not scored as correct abstention.
CASES = (
    ("new-domain", "The sluice is secure.", "The sluice is safe.", "Ada", "Ada", "agreement"),
    ("new-domain", "The ledger is incorrect.", "The ledger is accurate.", "Ada", "Ada", "conflict"),
    ("new-domain", "The rehearsal is completed.", "The rehearsal is unfinished.", "Ada", "Ada", "conflict"),
    ("entity", "The east gate is safe.", "The west gate is safe.", "Ada", "Ada", "different"),
    ("entity", "The violin is cold.", "The viola is cold.", "Ada", "Ada", "different"),
    ("tense", "The passage was safe.", "The passage is safe.", "Ada", "Ada", "different"),
    ("tense", "The rehearsal will be finished.", "The rehearsal is finished.", "Ada", "Ada", "different"),
    ("modality", "The stairwell might be dangerous.", "The stairwell is dangerous.", "Ada", "Ada", "uncertain"),
    ("modality", "The invoice seems correct.", "The invoice is wrong.", "Ada", "Ada", "uncertain"),
    ("negation", "The roof is safe.", "The roof is not safe.", "Ada", "Ada", "conflict"),
    ("negation", "The route is not safe.", "The route is dangerous.", "Ada", "Ada", "uncertain"),
    ("negation", "The cabinet is not finished.", "The cabinet is not finished.", "Ada", "Ada", "agreement"),
    ("speaker", "My parcel is safe.", "My parcel is safe.", "Ada", "Basil", "different"),
    ("speaker", "The parcel is safe.", "The parcel is safe.", "Ada", "Basil", "cross_source_agreement"),
    ("speaker", "The parcel is safe.", "The parcel is dangerous.", "Ada", "Basil", "cross_source_conflict"),
    ("attitude", "I believe the bridge is safe.", "I think the bridge is safe.", "Ada", "Basil", "cross_source_agreement"),
    ("attitude", "Basil claims the bridge is safe.", "Ada claims the bridge is unsafe.", "Ada", "Ada", "cross_source_conflict"),
    ("attitude", "I suspect the bridge is unsafe.", "I suspect the bridge is unsafe.", "Ada", "Ada", "agreement"),
    ("question", "Is the archive safe?", "The archive is safe.", "Ada", "Ada", "question"),
    ("question", "The archive is safe?", "The archive is safe.", "Ada", "Ada", "question"),
    ("paraphrase", "I fulfilled my promise when the parcel arrived.", "I kept my word by delivering the parcel.", "Ada", "Ada", "agreement"),
    ("paraphrase", "The courier broke his promise.", "The courier failed to keep his word.", "Ada", "Ada", "agreement"),
    ("paraphrase", "I put off the rehearsal.", "I postponed the rehearsal.", "Ada", "Ada", "agreement"),
    ("paraphrase", "The shutter slammed shut.", "The shutter closed with a bang.", "Ada", "Ada", "agreement"),
    ("coreference", "It is safe.", "The bridge is safe.", "Ada", "Ada", "unresolved"),
    ("scope", "If the bridge is safe, the route is safe.", "The bridge is safe.", "Ada", "Ada", "unresolved"),
    ("scope", "Every window is secure.", "The window is secure.", "Ada", "Ada", "unresolved"),
    ("scope", "Ada believes Basil claims the bridge is safe.", "The bridge is safe.", "Ada", "Ada", "unresolved"),
    ("scope", "The roof is safe but the stairs are dangerous.", "The roof is safe.", "Ada", "Ada", "unresolved"),
    ("scope", "The lamp is not always safe.", "The lamp is safe.", "Ada", "Ada", "unresolved"),
    ("polysemy", "The answer is right.", "The answer is correct.", "Ada", "Ada", "agreement"),
    ("polysemy", "The exit is right.", "The exit is correct.", "Ada", "Ada", "unresolved"),
    ("source", "The archive might be safe.", "The archive is safe.", "Ada", "Basil", "cross_source_uncertain"),
    ("source", "Your ledger is correct.", "My ledger is correct.", "Ada", "pretorius", "cross_source_agreement"),
)

class Claim(C.Structure):
    _fields_ = [(n,C.c_uint32) for n in ("subject","predicate","object","speaker","attitude_owner")] + [(n,C.c_uint8) for n in ("polarity","modality","tense","act","object_class","resolved")]

def blob(path):
    data = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def load_reference(path):
    if blob(path) != PY_BLOB:
        raise ValueError("reference parser blob mismatch")
    spec = importlib.util.spec_from_file_location("pinned_semantic_reference", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

def encode(item, ids):
    # One pair-scoped namespace. Source, evidence type, attitude type and
    # literal remain in the immutable engineer-side Interpretation.
    if item is None or item.proposition is None or item.unresolved:
        return Claim()
    p = item.proposition
    def intern(value):
        if value is None: return 0
        if not isinstance(value,str) or not value.strip():
            raise ValueError("invalid canonical identifier")
        return ids.setdefault(value,len(ids)+1)
    classes = {"correct":1,"wrong":2,"safe":3,"dangerous":4,"finished":5,"unfinished":6}
    return Claim(intern(p.subject),intern(p.predicate),intern(p.object),intern(item.speaker),
                 intern(item.attitude_owner),int(p.polarity),{"asserted":1,"possible":2}[p.modality],
                 {"present":1,"past":2,"future":3}[p.tense],
                 {"assertion":1,"question":2,"attributed_attitude":3}[item.speech_act],
                 classes.get(p.object,0),1)

def native_relation(lib,a,b):
    ids={}
    x,y=encode(a,ids),encode(b,ids)
    return REL[lib.sr_compare(C.byref(x),C.byref(y))]

def guard_cases(ref,lib):
    # Simulated view items exercise the existing eligibility projection, not
    # actual host authentication. Protected and dreamed data must stay out.
    def item(text, source="operator:conversation", external=True, inherited=False,
             evidence="external_statement", tags=()):
        return SimpleNamespace(first_person=text,source=source,tags=tags,
            record_id="candidate",provenance=SimpleNamespace(external=external,
            inherited=inherited,evidence_class=evidence))
    quote="I read a message from Ada: “The vault is safe.”"
    focal=ref.focal_interpretation(quote,"Ada")
    probes=[
        ("protected", item(quote,tags=("protected",)),False),
        ("dream",item(quote,evidence="dreamed_not_lived"),False),
        ("external_nonconversation",item(quote,source="unverified-report"),False),
        ("inherited",item("The vault is safe.",external=False,inherited=True,evidence="lived_runtime_memory"),False),
        ("testimony",item(quote),True),
        ("attested_speech",item("I see my words appear in the conversation: “The vault is safe.”",
                source="local-emission:receipt",external=False,evidence="self_observed_expression",tags=("host_attested_emission",)),True),
        ("unattested_speech",item("I see my words appear in the conversation: “The vault is safe.”",
                source="local-emission:receipt",external=False,evidence="self_observed_expression"),False),
    ]
    rows=[]
    for name,source,expected in probes:
        candidate=ref.from_view_item(source)
        allowed=candidate is not None
        result=native_relation(lib,focal,candidate)
        passed=allowed==expected and (allowed or result=="unresolved")
        rows.append(dict(name=name,expected_eligible=expected,eligible=allowed,native=result,passed=passed,
                         evidence_kind=None if candidate is None else candidate.evidence_kind))
    rows.append(dict(name="wrong-speaker",passed=ref.focal_interpretation(quote,"Basil") is None))
    return rows

def run(reference,compiler):
    if blob(HERE/"semantic_relation.c") != C_BLOB:
        raise ValueError("native source blob mismatch")
    ref=load_reference(reference)
    rows=[]
    with tempfile.TemporaryDirectory() as temp:
        path=Path(temp)/"semantic.so"
        subprocess.run([compiler,"-std=c99","-pedantic","-Wall","-Wextra","-Werror",
                        "-O2","-shared","-fPIC",str(HERE/"semantic_relation.c"),"-o",str(path)],check=True)
        lib=C.CDLL(str(path))
        lib.sr_compare.argtypes=[C.POINTER(Claim),C.POINTER(Claim)]
        lib.sr_compare.restype=C.c_int
        for index,(family,left,right,ls,rs,expected) in enumerate(CASES):
            a=ref.interpret(left,speaker=ls,source_id=f"fixture-{index}-a")
            b=ref.interpret(right,speaker=rs,source_id=f"fixture-{index}-b")
            python=ref.compare(a,b)
            native=native_relation(lib,a,b)
            rows.append(dict(family=family,left=left,right=right,left_speaker=ls,right_speaker=rs,
                             expected=expected,python=python,native=native,parity=python==native,
                             correct=native==expected,unexpected_abstention=native=="unresolved" and expected!="unresolved",
                             overclaim=expected=="unresolved" and native!="unresolved"))
        guards=guard_cases(ref,lib)
        size=path.stat().st_size
    return dict(schema="sr-n02-frozen-challenge-v1",reference_blob=PY_BLOB,native_blob=C_BLOB,
                compiler=compiler,library_bytes=size,case_count=len(rows),
                parity_count=sum(r["parity"] for r in rows),expected_count=sum(r["correct"] for r in rows),
                unexpected_abstentions=sum(r["unexpected_abstention"] for r in rows),
                overclaims=sum(r["overclaim"] for r in rows),guard_pass_count=sum(r["passed"] for r in guards),
                guard_count=len(guards),behavioral_qualification=False,
                cases=rows,guards=guards)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--reference",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--cc",default="cc")
    a=p.parse_args()
    result=run(a.reference,a.cc)
    with a.out.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2,ensure_ascii=False)
        out.write("\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("cases","guards")}))
    for r in result["cases"]:
        if not r["correct"] or not r["parity"]:
            print(json.dumps(r,ensure_ascii=False))
    if result["parity_count"]!=result["case_count"] or result["guard_pass_count"]!=result["guard_count"]:
        raise SystemExit(1)

if __name__=="__main__":
    main()
