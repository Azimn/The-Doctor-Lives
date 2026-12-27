"""Execute the frozen actual IC-005B continuation with process fault controls."""
import argparse, fcntl, hashlib, json, os, pathlib, shutil, subprocess, sys
from recover_pairs import inventory
HERE=pathlib.Path(__file__).resolve().parent

def run(a):
    base={k:inventory(a.base/k) for k in ('reference','first')};checks=[]
    cmd=[sys.executable,str(HERE/'recover_pairs.py'),'--run',str(a.run),'--base',str(a.base),'--worker',str(a.worker),'--source',str(a.source),'--archive',str(a.archive)]
    def invoke(until,fault=None,expected=0):
        p=subprocess.run(cmd+['--until',str(until)]+(['--fault',fault] if fault else []),capture_output=True,text=True)
        if p.returncode!=expected:raise RuntimeError((p.returncode,expected,p.stdout,p.stderr))
        checks.append(dict(until=until,fault=fault,exit=p.returncode,stdout=p.stdout.strip(),stderr=p.stderr.strip()));return json.loads(p.stdout) if expected==0 else None
    assert invoke(4)['head']==4
    head=(a.run/'pair-004'/'receipt.json').read_bytes()
    invoke(5,'first_arm',91);assert not (a.run/'pair-005').exists() and (a.run/'pair-004'/'receipt.json').read_bytes()==head
    invoke(5,'before_publish',91);assert not (a.run/'pair-005').exists()
    assert invoke(5)['results']=={'reference':'walk','first':'move_kitchen'}
    invoke(6,'after_publish',91);r=invoke(6);assert r['head']==6 and r['results']=={'reference':'walk','first':'prepare'}
    assert invoke(6)==r
    # Tamper only on a copied research run; never mutate the authoritative run.
    bad=a.run.with_name(a.run.name+'-tamper');shutil.copytree(a.run,bad)
    p=bad/'pair-006'/'first'/'state'/'pretorius_recurrent.npz';b=bytearray(p.read_bytes());b[0]^=1;p.write_bytes(b)
    q=cmd.copy();q[q.index('--run')+1]=str(bad);ret=subprocess.run(q+['--until','6'],capture_output=True,text=True);assert ret.returncode!=0 and 'boundary inventory mismatch' in ret.stderr;checks.append(dict(control='tamper',exit=ret.returncode))
    with (a.run/'writer.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        ret=subprocess.run(cmd+['--until','6'],capture_output=True,text=True);assert ret.returncode!=0 and 'BlockingIOError' in ret.stderr;checks.append(dict(control='competing_writer',exit=ret.returncode))
    assert base=={k:inventory(a.base/k) for k in base}
    r5=json.loads((a.run/'pair-005'/'receipt.json').read_bytes());r6=json.loads((a.run/'pair-006'/'receipt.json').read_bytes())
    assert any(g['origin']['target']=='prepare' and g['status']=='open' for g in r5['results']['first']['goals'])
    assert any(g['origin']['target']=='prepare' and g['status']=='kept' and g['completion'] for g in r6['results']['first']['goals'])
    report=dict(status='pass',checks=checks,final=r,base_unchanged=True,actual_goal_kept=True,receipt_hashes={str(i):hashlib.sha256((a.run/f'pair-{i:03d}'/'receipt.json').read_bytes()).hexdigest() for i in (4,5,6)})
    a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('run','base','worker','source','archive','report'):p.add_argument('--'+key,type=pathlib.Path,required=True)
    run(p.parse_args())
