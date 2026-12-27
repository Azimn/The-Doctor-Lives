"""SR-N03 frozen paired transfer-event challenge, no behavioral claim."""
import argparse
import ctypes as C
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from dataclasses import asdict, replace

HERE=Path(__file__).resolve().parent
REFERENCE_COMMIT="a88a65a1803ffcf1d8ea06646675a59c8dc0545a"
NATIVE_COMMIT="6346cc73d6d4088544ffd9e936cf6c24953a8aa2"
REL=("unresolved","different","role_mismatch","uncertain","aligned","opposed","cross_source_aligned","cross_source_opposed")
# Authored before execution; these test the declared restricted grammar,
# not comprehensive natural language competence or independent human labels.
CASES=(
 ("voice","Ada handed the lantern to Basil.","The lantern was given to Basil by Ada.","aligned"),
 ("voice","The ledger was returned to Nora by Felix.","Felix returned the ledger to Nora.","aligned"),
 ("voice","The parcel was sent to Mira by Owen.","Owen dispatched the parcel to Mira.","aligned"),
 ("voice","Nora offered a coat to Felix.","A coat was offered to Felix by Nora.","aligned"),
 ("stage","Ada sent the key to Basil.","Ada delivered the key to Basil.","different"),
 ("stage","Ada offered the lantern to Basil.","Ada gave the lantern to Basil.","different"),
 ("stage","Ada returned the lantern to Basil.","Ada gave the lantern to Basil.","different"),
 ("stage","Ada handed the key to Basil.","Ada sent the key to Basil.","different"),
 ("roles","Ada gave the key to Basil.","Basil gave the key to Ada.","role_mismatch"),
 ("roles","Ada handed the key to Basil.","Ada handed the lock to Basil.","role_mismatch"),
 ("roles","Ada gave the key to Basil.","Ada gave the key to Nora.","role_mismatch"),
 ("roles","Ada gave the key to Basil.","Nora gave the key to Basil.","role_mismatch"),
 ("tense","Ada gives the key to Basil.","Ada gave the key to Basil.","different"),
 ("tense","Ada will give the key to Basil.","Ada gave the key to Basil.","different"),
 ("tense","Ada will give the key to Basil.","Ada will hand the key to Basil.","aligned"),
 ("polarity","Ada did not give the key to Basil.","Ada gave the key to Basil.","opposed"),
 ("polarity","The key was not given to Basil by Ada.","Ada did not give the key to Basil.","aligned"),
 ("polarity","Ada will not give the key to Basil.","Ada will give the key to Basil.","opposed"),
 ("modality","Ada might give the key to Basil.","Ada gives the key to Basil.","uncertain"),
 ("modality","Ada could not give the key to Basil.","Ada may give the key to Basil.","uncertain"),
 ("speaker","I gave the key to Basil.","Ada gave the key to Basil.","aligned"),
 ("speaker","Basil gave the key to me.","Basil gave the key to Ada.","aligned"),
 ("speaker","Basil gave the key to you.","Basil gave the key to Pretorius.","aligned"),
 ("missing","The lantern was given to Basil.","Ada gave the lantern to Basil.","unresolved"),
 ("missing","Ada gave the lantern.","Ada gave the lantern to Basil.","unresolved"),
 ("missing","Ada gave it to Basil.","Ada gave the lantern to Basil.","unresolved"),
 ("missing","She gave the lantern to Basil.","Ada gave the lantern to Basil.","unresolved"),
 ("scope","If Ada gave the key to Basil, I left.","Ada gave the key to Basil.","unresolved"),
 ("scope","Ada gave the key to Basil yesterday.","Ada gave the key to Basil.","unresolved"),
 ("scope","Ada gave the key to Basil and left.","Ada gave the key to Basil.","unresolved"),
 ("unsupported","Ada promised to deliver the parcel to Basil.","Ada delivered the parcel to Basil.","unresolved"),
 ("unsupported","Ada gave Basil the key.","Ada gave the key to Basil.","unresolved"),
 ("unsupported","Ada fulfilled her promise when the parcel arrived.","Ada delivered the parcel to Basil.","unresolved"),
 ("unsupported","Did Ada give the key to Basil?","Ada gave the key to Basil.","unresolved"),
)

class Frame(C.Structure):
    _fields_=[(n,C.c_uint32) for n in ("action","actor","theme","recipient","speaker","source")]+[(n,C.c_uint8) for n in ("tense","modality","polarity","resolved")]

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(path):
    spec=importlib.util.spec_from_file_location("sr_n03_reference",path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module

def native(lib,a,b):
    ids={}
    def intern(x):
        return ids.setdefault(x,len(ids)+1)
    def enc(f):
        if f.unresolved: return Frame()
        return Frame(*[intern(getattr(f,k)) for k in ("action","actor","theme","recipient","speaker","source_id")],
                     {"present":1,"past":2,"future":3}[f.tense],
                     {"asserted":1,"possible":2}[f.modality],int(f.polarity),1)
    x,y=enc(a),enc(b)
    return REL[lib.er_compare(C.byref(x),C.byref(y))]

def run(path,cc):
    ref=load(path)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        so=Path(tmp)/"event.so"
        subprocess.run([cc,"-std=c99","-pedantic","-Wall","-Wextra","-Werror","-O2","-shared","-fPIC",
                        str(HERE/"event_relation.c"),"-o",str(so)],check=True)
        lib=C.CDLL(str(so))
        lib.er_compare.argtypes=[C.POINTER(Frame),C.POINTER(Frame)]
        lib.er_compare.restype=C.c_int
        for i,(family,left,right,expected) in enumerate(CASES):
            a=ref.interpret_event(left,speaker="ada",source_id=f"{i}:a")
            b=ref.interpret_event(right,speaker="ada",source_id=f"{i}:b")
            p=ref.compare_events(a,b);n=native(lib,a,b)
            rows.append(dict(family=family,left=left,right=right,expected=expected,python=p,native=n,
                             parity=p==n,correct=n==expected,symmetric=native(lib,b,a)==n,
                             left_frame=asdict(a),right_frame=asdict(b)))
        a=ref.interpret_event("Ada gave the key to Basil.",speaker="ada",source_id="a")
        b=ref.interpret_event("Ada gave the key to Basil.",speaker="nora",source_id="b",evidence_kind="testimony")
        opposite=replace(b,polarity=False)
        guard={"cross_source_aligned":native(lib,a,b)=="cross_source_aligned",
               "cross_source_opposed":native(lib,a,opposite)=="cross_source_opposed",
               "source_retained":b.source_id=="b" and b.evidence_kind=="testimony",
               "null_rejected":lib.er_compare(None,C.byref(Frame()))==0}
        good=Frame(1,2,3,4,5,6,1,1,1,1)
        for field,value in (("source",0),("actor",0),("recipient",0),("theme",0),("action",0),("speaker",0),("tense",4),("modality",3),("polarity",2),("resolved",0)):
            bad=Frame.from_buffer_copy(good)
            setattr(bad,field,value)
            guard["invalid_"+field]=lib.er_compare(C.byref(good),C.byref(bad))==0
        library_bytes=so.stat().st_size
    return dict(schema="sr-n03-event-role-v1",reference_commit=REFERENCE_COMMIT,
                native_commit=NATIVE_COMMIT,reference_sha256=sha(path),
                native_sha256=sha(HERE/"event_relation.c"),compiler=cc,library_bytes=library_bytes,
                cases=len(rows),parity=sum(r["parity"] for r in rows),correct=sum(r["correct"] for r in rows),
                symmetric=sum(r["symmetric"] for r in rows),guards_passed=sum(guard.values()),guards_total=len(guard),
                unexpected_abstentions=sum(r["native"]=="unresolved" and r["expected"]!="unresolved" for r in rows),
                overclaims=sum(r["native"]!="unresolved" and r["expected"]=="unresolved" for r in rows),
                behavioral_qualification=False,rows=rows,guards=guard)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--reference",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--cc",default="cc")
    args=p.parse_args()
    result=run(args.reference,args.cc)
    with args.out.open("x",encoding="utf-8") as out:json.dump(result,out,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ("rows","guards")}))
    for row in result["rows"]:
        if not row["correct"] or not row["parity"] or not row["symmetric"]:print(json.dumps(row))
    if (result["parity"]!=result["cases"] or result["symmetric"]!=result["cases"] or
        result["guards_passed"]!=result["guards_total"]):raise SystemExit(1)

if __name__=="__main__": main()
