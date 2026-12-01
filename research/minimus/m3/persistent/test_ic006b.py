"""Matched authorized background opportunity on frozen post-dream state."""
import argparse,hashlib,json,os,pathlib,shutil,sqlite3,subprocess,sys,time,uuid
from unittest.mock import patch
import test_ic006 as trial
import activation_v4 as v4
HERE=pathlib.Path(__file__).resolve()

def hashes(root):return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}

def wake(root,archive,work,arm):
    trial.configure(root,archive)
    from doctor_lives.canonical_background import wake
    from doctor_lives.small_tower import SmallTowerSource
    from doctor_lives.tower_ipseity import verify_subject_history
    from contextlib import closing
    provider=SmallTowerSource(root/'pinned-tower',work/'world.json');before=provider.snapshot();counts=dict(candidate=0,reserved=0,reacquired=0,gap=0,reactivation=0,habituation=0);ids=(uuid.UUID(int=2600000+n+1) for n in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),v4.installed(counts,provider,memory=arm=='MT'):
        receipt=wake(work/'state',lease_id=trial.LEASE,wake_id='ic006b-background',now_ms=time.time_ns()//1000000,ticks=1,authorized=True)
    assert before==provider.snapshot(),'background changed physical world';assert receipt['external_actions']==0 and receipt['renderer_calls']==0
    with closing(sqlite3.connect(work/'state'/'brain.sqlite3')) as db:
        db.row_factory=sqlite3.Row;history=verify_subject_history(db);p=db.execute('SELECT * FROM policy_decisions WHERE id=?',(receipt['mnemosyne_policy_id'],)).fetchone();r=dict(p);audit=json.loads(r['state_pressure_json']);recollections=[e for e in history if e['key'].endswith(receipt['mnemosyne_policy_id']) and e['phase']=='private_experience'];rec=db.execute('SELECT value FROM meta WHERE key=?',('mnemosyne:p6:recall:'+receipt['mnemosyne_policy_id'],)).fetchone();goal=[dict(g) for g in db.execute("SELECT * FROM commitments WHERE source LIKE 'telos:native:tower-prospective:%' AND status='open'")]
    return dict(receipt=receipt,decision=r,audit=audit,counts=counts,reconstruction=json.loads(rec[0]) if rec else None,admissions=recollections,goals=goal,world_unchanged=True)

def run(root,archive,checkpoint,out):
    trial.ic.verify(root,archive);trial.configure(root,archive)
    from doctor_lives.canonical_background import issue,revoke,BackgroundLease
    before=hashes(checkpoint);out.mkdir()
    for arm in ('control','MT'):
        shutil.copytree(checkpoint,out/arm);assert hashes(out/arm)==before
        issue(out/arm/'state',BackgroundLease(trial.LEASE,7,1,1,time.time_ns()//1000000+86400000),authorized=True)
    def pair(index):
        cmds={a:subprocess.Popen([sys.executable,str(HERE),'--root',str(root),'--archive',str(archive),'--checkpoint',str(out/a),'--worker',a,'--index',str(index)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for a in ('control','MT')};result={}
        try:
            for arm,p in cmds.items():
                stdout,stderr=p.communicate(timeout=180);(out/f'{index}-{arm}.stderr').write_text(stderr)
                if p.returncode:result[arm]=dict(error=stderr,exit=p.returncode)
                else:result[arm]=json.loads(stdout)
        finally:
            for p in cmds.values():
                if p.poll() is None:p.terminate();p.communicate()
        with (out/'diagnostic.jsonl').open('a') as f:f.write(json.dumps(dict(index=index,**result),ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
        assert not any('error' in r for r in result.values()),result
        if index==25:print('wake',[(a,r['decision']['selected_action'],r['counts'],r['reconstruction']) for a,r in result.items()],flush=True)
        else:print(index,[(a,r['pulse']['choice'],[(g['origin']['target'],g['status']) for g in r['goals']],len(r['reconstruction_receipts'])) for a,r in result.items()],flush=True)
    for i in range(25,32):pair(i)
    for arm in ('control','MT'):revoke(out/arm/'state',trial.LEASE,authorized=True)
    assert hashes(checkpoint)==before;trial.ic.verify(root,archive)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--checkpoint',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path);p.add_argument('--worker',choices=['control','MT']);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:print(json.dumps(wake(a.root,a.archive,a.checkpoint,a.worker) if a.index==25 else trial.worker(a.root,a.archive,a.checkpoint,a.worker,a.index),ensure_ascii=False))
    else:run(a.root,a.archive,a.checkpoint,a.out)
