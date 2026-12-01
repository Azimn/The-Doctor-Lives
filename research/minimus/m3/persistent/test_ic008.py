"""IC-008 controlled cold-process Noesis competition."""
import argparse,contextlib,json,os,pathlib,shutil,subprocess,sys,uuid
from unittest.mock import patch
import knowledge_competition as kc
import test_ic007 as previous
import individual_continuity as ic
HERE=pathlib.Path(__file__).resolve()
ARMS=('intact','lesion','restored','no_recall','visible')
LABELS=('amber','cobalt','cobalt','amber')
def worker(root,archive,path,stage,label,epoch,arm):
    if stage!='choice':return previous.worker(root,archive,path,stage,label,epoch,arm)
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.tower_ipseity import TowerIpseity
    from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
    ids=(uuid.UUID(int=4000000+i+1) for i in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)):
        runtime=SixOrganRuntime.open(path/'state');brain=runtime._port.brain;world=kc.CompetingWorld(path/'world.json')
        mid=VirtualWorldEnvironmentPort(runtime,world,authorized=True).observe().memory_id
        with contextlib.closing(brain.store.connect()) as db:rec=db.execute("SELECT id FROM policy_decisions WHERE trigger='preview_endogenous_recall_v01' ORDER BY rowid DESC LIMIT 1").fetchone()
        rid=rec[0] if rec else None
        assert (rid is not None)==(arm in ('intact','lesion','restored'))
        decision=kc.select(brain,world,mid,rid,withhold=arm=='lesion',visible=arm=='visible');pid=decision['policy_decision_id']
        with contextlib.closing(brain.store.connect()) as db:
            p=dict(db.execute('SELECT * FROM policy_decisions WHERE id=?',(pid,)).fetchone());assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert p['selected_action']==decision['selected_action']==max(sorted(decision['action_scores']),key=decision['action_scores'].get)
        feedback=kc.dispatch(runtime,world,pid,'calibration-1');assert feedback['action']==decision['selected_action']
        runtime.checkpoint();return dict(pid=os.getpid(),after=world.outcome(),policy=p,decision=decision,feedback=feedback,history=TowerIpseity(brain).verify_history())
def run(root,archive,out):
    ic.verify(root,archive);out.mkdir();journal=out/'journal.jsonl'
    def log(r):
        with journal.open('a') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    def invoke(path,stage,label,epoch,arm):
        p=subprocess.run([sys.executable,str(HERE),'--root',str(root),'--archive',str(archive),'--work',str(path),'--worker',stage,'--label',label,'--epoch',epoch,'--arm',arm],capture_output=True,text=True,timeout=120)
        if p.returncode:log(dict(kind='error',arm=arm,stage=stage,stderr=p.stderr));raise RuntimeError(p.stderr)
        return json.loads(p.stdout)
    for i,label in enumerate(LABELS):
        epoch='ic008-'+str(i);base=out/epoch;base.mkdir();visible=base/'visible-frozen';visible.mkdir();initial=invoke(visible,'init',label,epoch,'base');vhash=previous.hashes(visible);covered=base/'covered-frozen';shutil.copytree(visible,covered);cover=invoke(covered,'cover',label,epoch,'base');chash=previous.hashes(covered);recall=base/'recalled-frozen';shutil.copytree(covered,recall);rec=invoke(recall,'recall',label,epoch,'base');rhash=previous.hashes(recall);results={}
        for arm in ARMS:
            source,expected=(visible,vhash) if arm=='visible' else (covered,chash) if arm=='no_recall' else (recall,rhash)
            dest=base/arm;shutil.copytree(source,dest);assert previous.hashes(dest)==expected
            r=invoke(dest,'choice',label,epoch,arm);results[arm]=r
            print(i,label,arm,r['decision']['selected_action'],r['after']['phase'],r['decision']['action_scores'],{k:v['knowledge_pressure'] for k,v in r['decision']['appraisals'].items()},flush=True)
        assert previous.hashes(visible)==vhash and previous.hashes(covered)==chash and previous.hashes(recall)==rhash
        log(dict(kind='task',index=i,label=label,initial=initial,cover=cover,recall=rec,arms=results))
    ic.verify(root,archive)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--work',type=pathlib.Path,required=True);p.add_argument('--worker',choices=['init','cover','recall','choice']);p.add_argument('--label',default='amber');p.add_argument('--epoch',default='ic008');p.add_argument('--arm',default='base');a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root.resolve(),a.archive.resolve(),a.work.resolve(),a.worker,a.label,a.epoch,a.arm),ensure_ascii=False))
    else:run(a.root.resolve(),a.archive.resolve(),a.work.resolve())
