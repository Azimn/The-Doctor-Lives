"""Certified owned quiet waking: actual original founder, native cold continuation.
No physical action, deliberation, arbitrary admission or historical migration claim."""
import argparse, contextlib, hashlib, json, os, pathlib, shutil, sqlite3, subprocess, sys
from unittest.mock import patch
from test_rt_n01 import envelope
from test_rt_n06 import frozen_copy, original_rows, table

def run(a):
    sys.path.insert(0,str(a.root))
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.neural import ACTIONS
    from doctor_lives.tower_ipseity import TowerIpseity, LABORATORY_OWNERSHIP, verify_subject_history
    from doctor_lives import tower_ipseity as ip
    a.out.mkdir()
    env=dict(os.environ,PATH="/nonexistent")
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    def call(*args,exe=None,code=0,fault=None,binary=False,resource=None):
        e=dict(env)
        if fault:e["MINIMUS_RT_FAULT"]=fault
        cmd=[str(exe or a.exe),*map(str,args)]
        if resource:cmd=["/usr/bin/time","-f","%M %e","-o",str(resource),*cmd]
        p=subprocess.run(cmd,env=e,capture_output=True,timeout=60)
        assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors="replace"))
        if code:return None
        return p.stdout if binary else json.loads(p.stdout)
    founder=a.out/"founder"
    brain=PretoriusBrain(founder)
    assert brain.neural.n==4096
    subject=TowerIpseity(brain)
    with brain.store.transaction() as db:
        brain.store.set_meta(LABORATORY_OWNERSHIP,"required",db)
        subject.initialize_owned_state(db)
        subject.admit_pinned_preawakening(db)
    assert len(subject.owned_memory_ids())==15
    brain.heartbeat(2)
    assert len(subject.verify_history())==19
    source=a.out/"frozen.sqlite3";frozen_copy(brain.store.path,source)
    pack=a.out/"start.minp";pack.write_bytes(envelope(brain.neural,brain.neural_path.read_bytes(),ACTIONS))
    source_bytes=sha(source);pack_bytes=sha(pack)
    custody=call("certified-quiet-source-digest",source)["custody_sha256"]
    native=a.out/"native.sqlite3"
    call("init-certified-quiet",native,source,pack,pack_bytes,custody)
    initial=a.out/"initial.sqlite3";shutil.copyfile(native,initial)
    refdir=a.out/"reference";shutil.copytree(founder,refdir)
    ref=PretoriusBrain(refdir)
    checks=[];resources=[]
    def check(name,result):
        assert result,name
        checks.append(name)
    for i in range(4):
        wake=ref.store.tick;resource=a.out/f"resource-{i}.txt"
        receipt=call("certified-heartbeat",native,f"quiet-{i}",wake,resource=resource)
        rss,wall=resource.read_text().split();resources.append(dict(rss_kib=int(rss),wall_seconds=float(wall)))
        check("actual native tick "+str(i),receipt["scope"]=="certified_quiet_waking_heartbeat" and receipt["waking_tick"]==wake+1 and not receipt["replayed"])
        with contextlib.closing(sqlite3.connect(native)) as db:
            db.row_factory=sqlite3.Row
            hist=verify_subject_history(db)
        key=hist[-1]["key"].removeprefix(ip.RECORD)
        with patch.object(ip,"new_id",return_value=key):
            result=ref.heartbeat(1)
        check("no forced thought "+str(i),not result["thoughts"])
        check("exact canonical state and history "+str(i),original_rows(native)==original_rows(ref.store.path))
        check("exact cold replay "+str(i),call("certified-heartbeat",native,f"quiet-{i}",wake)==dict(receipt,replayed=True))
        check("unchanged recurrent envelope "+str(i),call("certified-quiet-export",native,binary=True)==pack.read_bytes())
    check("source unchanged",sha(source)==source_bytes and sha(pack)==pack_bytes)
    for fault in ("heartbeat-mutated","heartbeat-recorded","heartbeat-committed"):
        path=a.out/(fault+".sqlite3");shutil.copyfile(initial,path)
        call("certified-heartbeat",path,"fault",brain.store.tick,exe=a.fault,code=91,fault=fault)
        committed=fault=="heartbeat-committed"
        check("fault recovery "+fault,int(call("certified-quiet-inspect",path)["waking_tick"])==brain.store.tick+int(committed))
        check("fault retry "+fault,call("certified-heartbeat",path,"fault",brain.store.tick)["replayed"]==committed)
    for family,sql in [
        ("needs","UPDATE needs SET actual=.9 WHERE key='fatigue'"),
        ("relationships","UPDATE relationships SET trust=.999"),
        ("concerns","INSERT INTO concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,actor,source) VALUES('unowned',1,1,'forged','open',.9,.9,NULL,'fixture')"),
    ]:
        path=a.out/("tamper-"+family+".sqlite3");shutil.copyfile(source,path)
        with sqlite3.connect(path) as db:db.execute(sql)
        before=sha(path)
        call("certified-quiet-source-digest",path,code=2)
        check("unowned "+family+" refused",sha(path)==before)
    path=a.out/"wrong-custody.sqlite3"
    call("init-certified-quiet",path,source,pack,pack_bytes,"0"*64,code=2)
    check("wrong source custody leaves no published cartridge",not path.exists())
    for cmd,args in [
        ("heartbeat",("legacy",brain.store.tick)),
        ("think-tick",("unsupported",brain.store.tick)),
        ("live-run",("unsupported",brain.store.tick,1)),
    ]:
        before=sha(initial);call(cmd,initial,*args,code=2)
        check("unsupported path blocked "+cmd,sha(initial)==before)
    out=dict(matched_ticks=4,checks=checks,resources=resources,executable_bytes=a.exe.stat().st_size,
             scope="certified_owned_quiet_needs_only")
    (a.out/"report.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","exe","fault","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
