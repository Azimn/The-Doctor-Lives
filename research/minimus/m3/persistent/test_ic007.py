"""Controlled IC-007 cold-process task, not autonomous goal formation."""
import argparse,contextlib,hashlib,json,os,pathlib,shutil,subprocess,sys,time,uuid
from unittest.mock import patch
import knowledge_task as k
import individual_continuity as ic
HERE=pathlib.Path(__file__).resolve();LEASE='minimus-ic007';LABELS=('amber','cobalt','cobalt','amber')
def hashes(root):return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}

def worker(root,archive,path,stage,label,epoch,arm):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
    from doctor_lives.tower_ipseity import LABORATORY_OWNERSHIP,TowerIpseity
    from doctor_lives.canonical_background import issue,wake,revoke
    from doctor_lives.cascade_background import BackgroundLease
    ids=(uuid.UUID(int=1000000*('init','cover','recall','action').index(stage)+i+1) for i in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)):
        state=path/'state';worldpath=path/'world.json';runtime=SixOrganRuntime.open(state);brain=runtime._port.brain
        if stage=='init':
            world=k.SpecimenWorld.create(worldpath,epoch,label)
            # Restriction only: no assertion of an authentic Laboratory enrollment.
            with brain.store.transaction() as db:brain.store.set_meta(LABORATORY_OWNERSHIP,'required',db);brain.store.bump_state_version(db)
            obs=VirtualWorldEnvironmentPort(runtime,world,authorized=True).observe();runtime.checkpoint();return dict(origin=obs.memory_id,history=TowerIpseity(brain).verify_history())
        world=k.SpecimenWorld(worldpath);port=VirtualWorldEnvironmentPort(runtime,world,authorized=True)
        if stage=='cover':
            source=k.PREFIX+epoch+':observation:assignment-note'
            with contextlib.closing(brain.store.connect()) as db:mid=db.execute('SELECT id FROM memories WHERE source=?',(source,)).fetchone()[0]
            world.cover();obs=port.observe();task=dict(epoch=epoch,origin=mid,covered=obs.memory_id,status='open')
            with brain.store.transaction() as db:brain.store.set_meta(k.TASK,k.stable(dict(payload=task,sha256=k.digest(task))),db);brain.store.bump_state_version(db)
            assert k.load_task(brain,world)==task;runtime.checkpoint();return dict(task=task,history=TowerIpseity(brain).verify_history())
        if stage=='recall':
            assert k.load_task(brain,world);issue(state,BackgroundLease(LEASE,1,1,1,time.time_ns()//1000000+86400000),authorized=True);before=worldpath.read_bytes()
            with k.installed(world):r=wake(state,lease_id=LEASE,wake_id='ic007-wake',now_ms=time.time_ns()//1000000,ticks=1,authorized=True)
            revoke(state,LEASE,authorized=True);assert worldpath.read_bytes()==before and r['external_actions']==0 and r['renderer_calls']==0
            brain=SixOrganRuntime.open(state)._port.brain;rid=r['mnemosyne_policy_id'];history=TowerIpseity(brain).verify_history()
            with contextlib.closing(brain.store.connect()) as db:p=dict(db.execute('SELECT * FROM policy_decisions WHERE id=?',(rid,)).fetchone())
            raw=brain.store.meta('mnemosyne:p6:recall:'+rid)
            return dict(wake=r,policy=p,recall=json.loads(raw) if raw else None,history=history,tick=brain.store.tick)
        if stage=='action':
            with contextlib.closing(brain.store.connect()) as db:p=db.execute("SELECT id FROM policy_decisions WHERE trigger='preview_endogenous_recall_v01' ORDER BY rowid DESC LIMIT 1").fetchone()
            rid=p[0];choice=k.recover_choice(brain,world,rid,withhold=arm=='lesion');before=world.outcome();result=None;duplicate=None
            if choice:
                feedback=port.act('calibrate',event_id='calibration-1',specimen=choice);result=dict(status=feedback.status,memory_id=feedback.memory_id,text=feedback.first_person)
                replay=port.act('calibrate',event_id='calibration-1',specimen=choice);duplicate=dict(status=replay.status,same_memory=replay.memory_id==feedback.memory_id);assert world.outcome()['action_count']==1
            runtime.checkpoint();return dict(choice=choice,before=before,after=world.outcome(),receipt=result,replay=duplicate,history=TowerIpseity(brain).verify_history())

def run(root,archive,work):
    ic.verify(root,archive);work.mkdir();journal=work/'journal.jsonl'
    def invoke(path,stage,label,epoch,arm):
        cmd=[sys.executable,str(HERE),'--root',str(root),'--archive',str(archive),'--work',str(path),'--worker',stage,'--label',label,'--epoch',epoch,'--arm',arm]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
        if p.returncode:
            with journal.open('a') as f:f.write(json.dumps(dict(stage=stage,arm=arm,error=p.stderr))+'\n')
            raise RuntimeError(p.stderr)
        return json.loads(p.stdout)
    for i,label in enumerate(LABELS):
        epoch='ic007-'+str(i);base=work/epoch;base.mkdir();frozen=base/'frozen';frozen.mkdir();a=invoke(frozen,'init',label,epoch,'base');b=invoke(frozen,'cover',label,epoch,'base');before=hashes(frozen);results={}
        for arm in ('intact','lesion','restored'):
            target=base/arm;shutil.copytree(frozen,target);assert hashes(target)==before
            recall=invoke(target,'recall',label,epoch,arm);action=invoke(target,'action',label,epoch,arm);results[arm]=dict(recall=recall,action=action)
            print(i,arm,recall['policy']['selected_action'],recall['recall'],action['choice'],action['after'],flush=True)
        assert hashes(frozen)==before
        with journal.open('a') as f:f.write(json.dumps(dict(index=i,assignment=label,origin=a,cover=b,arms=results),ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    ic.verify(root,archive)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--work',type=pathlib.Path,required=True);p.add_argument('--worker',choices=['init','cover','recall','action']);p.add_argument('--label',default='amber');p.add_argument('--epoch',default='ic007');p.add_argument('--arm',default='base');a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root,a.archive,a.work,a.worker,a.label,a.epoch,a.arm),ensure_ascii=False))
    else:run(a.root,a.archive,a.work)
