"""Post-trial origin hardening and one-opportunity same-state causal control."""
import argparse, contextlib, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile, uuid
from unittest.mock import patch
import individual_continuity as ic
from activation_v3 import installed, KIND, META
HERE=pathlib.Path(__file__).resolve()

def tree_hash(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file()}

def worker(root,archive,work,arm,gid):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)
    from doctor_lives.tower_ipseity import TowerIpseity
    counts=dict(candidate=0,reserved=0,reacquired=0,withheld=0)
    original=TowerIpseity.owned_events
    def withheld(subject,digest=None):
        events=original(subject,digest);result=[e for e in events if e[0]!=gid];counts['withheld']+=len(events)-len(result);return result
    ids=(uuid.UUID(int=6*100000+n+1) for n in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),installed(counts),(patch.object(TowerIpseity,'owned_events',withheld) if arm=='lesion' else contextlib.nullcontext()):
        row=ic.worker(root,archive,work,'pulse')
    return dict(row,activation=counts)

def guards(root,checkpoint,gid):
    sys.path.insert(0,str(root))
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.tower_ipseity import TowerIpseity, RECORD
    cases=('valid','remove_kind','remove_marker','remove_both','corrupt_offer','corrupt_receipt','externalize','corrupt_history','corrupt_goal')
    results={}
    for case in cases:
        with tempfile.TemporaryDirectory(prefix='ic005-guard-') as tmp:
            target=pathlib.Path(tmp)/'copy';shutil.copytree(checkpoint,target)
            brain=PretoriusBrain(target/'state');subject=TowerIpseity(brain);store=brain.store
            item=next(x for x in store.open_commitments() if x['id']==gid);digest=store.digest();goal=json.loads(store.meta(META+gid));pid=goal['origin_policy_id']
            with store.transaction() as db:
                row=db.execute('SELECT state_pressure_json,selected_action FROM policy_decisions WHERE id=?',(pid,)).fetchone();audit=json.loads(row[0]);p=audit['prospective_goals'];c=p['candidates'][row[1]]
                if case in ('remove_kind','remove_both'):c.pop('origin_kind');goal.pop('origin_kind')
                if case in ('remove_marker','remove_both'):p.pop('first_time_acquisition')
                if case=='corrupt_offer':c['origin_offer']='I could invent an unobserved activity.'
                if case=='corrupt_goal':goal['origin_offer']='I could invent an unobserved activity.'
                if case in ('remove_kind','remove_marker','remove_both','corrupt_offer'):
                    db.execute('UPDATE policy_decisions SET state_pressure_json=? WHERE id=?',(json.dumps(audit,sort_keys=True),pid))
                if case in ('remove_kind','remove_both','corrupt_goal'):store.set_meta(META+gid,json.dumps(goal,sort_keys=True),db)
                if case=='corrupt_receipt':
                    key='small-tower:choice:'+pid;r=json.loads(store.meta(key));r['choice']='move_library';store.set_meta(key,json.dumps(r),db)
                if case=='externalize':db.execute('UPDATE memories SET external=1 WHERE id=?',(goal['prior_memory_id'],))
                if case=='corrupt_history':
                    key=RECORD+'decision:'+pid;r=json.loads(store.meta(key));r['content'][0]['text']='I intend to invent something.';store.set_meta(key,json.dumps(r),db)
            counts=dict(candidate=0,reserved=0,reacquired=0)
            with installed(counts):
                try:result=subject.commitment_event(item,digest)
                except PermissionError:
                    assert case!='valid';results[case]='rejected'
                else:
                    assert case=='valid' and result is not None;results[case]='accepted'
    return results

def run(root,archive,checkpoint,out):
    ic.verify(root,archive);before=tree_hash(checkpoint)
    from sqlite3 import connect
    with contextlib.closing(connect(checkpoint/'state'/'brain.sqlite3')) as db:
        rows=db.execute("SELECT id FROM commitments WHERE status='open' AND source LIKE 'telos:native:tower-prospective:%'").fetchall()
    assert len(rows)==1;gid=rows[0][0]
    out.mkdir();results={};controls=guards(root,checkpoint,gid)
    for arm in ('intact','lesion','restored'):
        path=out/arm;shutil.copytree(checkpoint,path);assert tree_hash(path)==before
        cmd=[sys.executable,str(HERE),'--root',str(root),'--archive',str(archive),'--checkpoint',str(path),'--worker',arm,'--gid',gid]
        p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr;results[arm]=json.loads(p.stdout)
        (out/(arm+'.json')).write_text(json.dumps(results[arm],indent=2)+'\n')
        print(arm,results[arm]['pulse']['choice'],results[arm]['activation'],flush=True)
    assert tree_hash(checkpoint)==before;ic.verify(root,archive)
    summary={'goal_id':gid,'controls':controls,'matched_start':before,'arms':results}
    (out/'control.json').write_text(json.dumps(summary,indent=2)+'\n');return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--checkpoint',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path);p.add_argument('--worker',choices=['intact','lesion','restored']);p.add_argument('--gid');a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root.resolve(),a.archive.resolve(),a.checkpoint.resolve(),a.worker,a.gid),ensure_ascii=False))
    else:run(a.root.resolve(),a.archive.resolve(),a.checkpoint.resolve(),a.out.resolve())
