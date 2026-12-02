"""IP-N02 cold differential; original host remains the source authority."""
import argparse,contextlib,json,os,pathlib,shutil,sqlite3,subprocess,sys,uuid
from collections import Counter
from unittest.mock import patch
import canonical_adapter as native
import individual_continuity as ic
import test_ic007 as acq
import test_ic008 as motor
from test_ipn01 import state
HERE=pathlib.Path(__file__).resolve()

def worker(a):
    sys.path.insert(0,str(a.root));os.environ['PRETORIUS_PHANTA_DONOR']=str(a.archive)
    counts=Counter();stage=a.stage;ids=(uuid.UUID(int=(a.index+1)*100000+n+1) for n in range(99999))
    with (native.installed(a.lib,counts) if a.arm=='native' else contextlib.nullcontext()),patch('uuid.uuid4',side_effect=lambda:next(ids)):
        if stage in ('init','cover','recall'):r=acq.worker(a.root,a.archive,a.work,stage,a.label,a.epoch,'base')
        elif stage=='choice':r=motor.worker(a.root,a.archive,a.work,'choice',a.label,a.epoch,'intact')
        else:r=ic.worker(a.root,a.archive,a.work,'init' if stage=='init_tower' else stage)
        if stage in ('pulse','recall','choice'):
            with contextlib.closing(sqlite3.connect(a.work/'state'/'brain.sqlite3')) as db:scores=list(db.execute('SELECT id,base_action_scores_json,action_scores_json FROM policy_decisions ORDER BY rowid'))
            return dict(result=r,state=state(a.work),scores=scores,counts=dict(counts))
    return r

def run(a):
    ic.verify(a.root,a.archive);a.out.mkdir();journal=a.out/'journal.jsonl'
    def log(row):
        with journal.open('a') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    def invoke(work,stage,arm='reference',index=0,label='amber',epoch='ipn02'):
        cmd=[sys.executable,str(HERE),'--root',str(a.root),'--archive',str(a.archive),'--lib',str(a.lib),'--worker','--work',str(work),'--stage',stage,'--arm',arm,'--index',str(index),'--label',label,'--epoch',epoch]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        if p.returncode:log(dict(error=p.stderr,stage=stage,arm=arm,index=index));raise RuntimeError(p.stderr)
        return json.loads(p.stdout)
    base=a.out/'founder';base.mkdir();init=invoke(base,'init_tower');frozen=acq.hashes(base);log(dict(kind='founder',initial=init))
    for arm in ('reference','native'):shutil.copytree(base,a.out/arm);assert acq.hashes(a.out/arm)==frozen
    for i in range(1,5):
        pair={arm:invoke(a.out/arm,'pulse',arm,i) for arm in ('reference','native')};x,y=pair.values()
        assert x['state']==y['state'] and x['scores']==y['scores'];assert x['result']['pulse']['choice']==y['result']['pulse']['choice'];assert x['result']['pulse']['source_receipt']==y['result']['pulse']['source_receipt'];assert y['counts']['append']>0 and y['counts']['clock']>0 and y['counts']['audit']>0
        assert acq.hashes(base)==frozen;log(dict(kind='ordinary',index=i,arms=pair));print(i,x['result']['pulse']['choice'],y['counts'],flush=True)
    for arm in ('reference','native'):invoke(a.out/arm,'revoke')
    if a.ordinary_only:
        ic.verify(a.root,a.archive);return
    for i,label in enumerate(('amber','cobalt')):
        epoch='ipn02-'+str(i);task=a.out/epoch;task.mkdir();base=task/'covered';base.mkdir();invoke(base,'init',label=label,epoch=epoch);invoke(base,'cover',label=label,epoch=epoch);frozen=acq.hashes(base)
        pair={}
        for arm in ('reference','native'):
            work=task/arm;shutil.copytree(base,work);assert acq.hashes(work)==frozen
            pair[arm]={stage:invoke(work,stage,arm,i,label,epoch) for stage in ('recall','choice')}
        x,y=pair.values()
        for stage in ('recall','choice'):assert x[stage]['state']==y[stage]['state'] and x[stage]['scores']==y[stage]['scores']
        assert y['recall']['counts']['grant_issue']==y['recall']['counts']['grant_take']==y['recall']['counts']['grant_match']==2
        assert x['recall']['result']['policy']['selected_action']==y['recall']['result']['policy']['selected_action']=='recall'
        for k in ('source_memory','subject_text','world_fact_created'):assert x['recall']['result']['recall'][k]==y['recall']['result']['recall'][k]
        assert x['choice']['result']['decision']['selected_action']==y['choice']['result']['decision']['selected_action']=='calibrate_'+label
        assert x['choice']['result']['after']==y['choice']['result']['after']=={'phase':'complete','action_count':1};assert acq.hashes(base)==frozen
        log(dict(kind='knowledge',index=i,label=label,arms=pair));print(label,'recall/action passed',y['recall']['counts'],y['choice']['counts'],flush=True)
    ic.verify(a.root,a.archive)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','archive','lib','out','work'):p.add_argument('--'+k,type=pathlib.Path)
    p.add_argument('--ordinary-only',action='store_true');p.add_argument('--worker',action='store_true');p.add_argument('--stage');p.add_argument('--arm',default='reference');p.add_argument('--index',type=int,default=0);p.add_argument('--label',default='amber');p.add_argument('--epoch',default='ipn02');a=p.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,pathlib.Path):setattr(a,k,v.resolve())
    if a.worker:print(json.dumps(worker(a),ensure_ascii=False))
    else:run(a)
