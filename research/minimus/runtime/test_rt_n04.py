"""Read-only common executable lexical preflight, not experiential admission."""
import argparse, hashlib, json, os, pathlib, subprocess
from test_rt_n03 import digest

def run(a):
    db=a.db.resolve()
    before=hashlib.sha256(db.read_bytes()).hexdigest()
    expected=digest(db)
    cases=[("I feel cold.",True,True),("Pretorius feels cold.",False,False),
           ("I think that Pretorius is cold.",True,False),
           ("I hear “Pretorius is cold.”",True,True),
           ("I see state_version",False,False),(" I feel cold.",False,True),
           ("I want Pretorius to rest.",True,False),("I feel café warmth.",True,True)]
    env=dict(os.environ,PATH="/nonexistent")
    p=a.out.resolve()
    p.mkdir()
    f=p/"subject.txt"
    for s,unchanged,output in cases:
        f.write_bytes(s.encode())
        result=subprocess.run([str(a.exe.resolve()),"validate-subject",str(db),str(f)],env=env,capture_output=True,check=True)
        receipt=json.loads(result.stdout)
        assert receipt==dict(scope="lexical_preflight_only",unchanged_subject=unchanged,direct_output=output,state_sha256=expected,admission_authority=False),receipt
    for raw in (b"",b"\xff",b"I "+b"x"*1048576):
        f.write_bytes(raw)
        result=subprocess.run([str(a.exe.resolve()),"validate-subject",str(db),str(f)],env=env,capture_output=True)
        assert result.returncode==2 and not result.stdout
    assert hashlib.sha256(db.read_bytes()).hexdigest()==before
    assert digest(db)==expected
    print(json.dumps(dict(cases=len(cases),invalid=3,unchanged=True)))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("exe","db","out"):p.add_argument("--"+name,type=pathlib.Path,required=True)
    run(p.parse_args())
