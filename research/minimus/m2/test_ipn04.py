"""Native first-person gate in the IP-N02/IP-N03 reference differential."""
import argparse,contextlib,json,os,pathlib,shutil,subprocess,sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import digest_adapter as digest
import first_person_adapter as fp
import test_ipn02 as prior
import individual_continuity as ic
from test_ic007 import hashes
HERE=pathlib.Path(__file__).resolve()

def worker(a):
    sys.path.insert(0,str(a.root));counts=Counter();original=prior.native.installed
    @contextlib.contextmanager
    def combined(lib,inner):
        with digest.installed(a.digest,counts),original(lib,inner):yield
    prior.native.installed=combined
    lexical=Counter()
    try:
        with fp.installed(a.root,a.fp,lexical) if a.arm=='native' else contextlib.nullcontext():r=prior.worker(a)
    finally:prior.native.installed=original
    if a.stage in ('pulse','recall','choice'):
        from doctor_lives.store import BrainStore
        store=BrainStore(a.work/'state'/'brain.sqlite3')
        value=store.digest()
        with digest.installed(a.digest,counts):assert store.digest()==value
        r['digest']=value;r['digest_calls']=counts['digest'];r['digest_matches_local_oracle']=True;r['lexical_calls']=dict(lexical)
    return r

def run(a):
    ic.verify(a.root,a.archive);a.out.mkdir();journal=a.out/'journal.jsonl'
    def log(r):
        with journal.open('a') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    def invoke(work,stage,arm='reference',index=0,label='amber',epoch='ipn03'):
        cmd=[sys.executable,str(HERE),'--root',str(a.root),'--archive',str(a.archive),'--lib',str(a.lib),'--digest',str(a.digest),'--fp',str(a.fp),'--worker','--work',str(work),'--stage',stage,'--arm',arm,'--index',str(index),'--label',label,'--epoch',epoch]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
        if p.returncode:raise RuntimeError(f'{stage}/{arm}: {p.stderr}')
        return json.loads(p.stdout)
    def pair(base,stage,index=0,label='amber',epoch='ipn03'):
        with ThreadPoolExecutor(2) as pool:
            f={arm:pool.submit(invoke,base/arm,stage,arm,index,label,epoch) for arm in ('reference','native')}
            return {arm:job.result() for arm,job in f.items()}
    def compare(r):
        x,y=r.values();assert x['state']==y['state'] and x['scores']==y['scores'];assert y['digest_calls']>1 and y['lexical_calls']['project']>0 and y['lexical_calls']['prefix']>0
    base=a.out/'founder';base.mkdir()
    if a.mode=='ordinary':
        invoke(base,'init_tower');frozen=hashes(base)
        for arm in ('reference','native'):shutil.copytree(base,a.out/arm);assert hashes(a.out/arm)==frozen
        for i in range(1,5):
            r=pair(a.out,'pulse',i);compare(r);x,y=r.values();assert x['result']['pulse']['choice']==y['result']['pulse']['choice'];assert x['result']['pulse']['source_receipt']==y['result']['pulse']['source_receipt'];assert hashes(base)==frozen
            log(dict(kind='ordinary',index=i,arms=r));print(i,x['result']['pulse']['choice'],y['digest_calls'],flush=True)
        for arm in ('reference','native'):invoke(a.out/arm,'revoke')
    else:
        label=a.mode;epoch='ipn03-'+label;invoke(base,'init',label=label,epoch=epoch);invoke(base,'cover',label=label,epoch=epoch);frozen=hashes(base)
        for arm in ('reference','native'):shutil.copytree(base,a.out/arm);assert hashes(a.out/arm)==frozen
        recall=pair(a.out,'recall',label=label,epoch=epoch);compare(recall);x,y=recall.values();assert y['counts']['grant_match']==2
        for k in ('source_memory','subject_text','world_fact_created'):assert x['result']['recall'][k]==y['result']['recall'][k]
        motor=pair(a.out,'choice',label=label,epoch=epoch);compare(motor);x,y=motor.values();assert x['result']['decision']['selected_action']==y['result']['decision']['selected_action']=='calibrate_'+label;assert x['result']['after']==y['result']['after']=={'phase':'complete','action_count':1};assert hashes(base)==frozen
        log(dict(kind='knowledge',label=label,recall=recall,choice=motor));print(label,recall['native']['digest_calls'],y['digest_calls'],flush=True)
    ic.verify(a.root,a.archive)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','archive','lib','digest','fp','out','work'):p.add_argument('--'+k,type=pathlib.Path)
    p.add_argument('--mode',choices=['ordinary','amber','cobalt'],default='ordinary');p.add_argument('--worker',action='store_true');p.add_argument('--stage');p.add_argument('--arm',default='reference');p.add_argument('--index',type=int,default=0);p.add_argument('--label',default='amber');p.add_argument('--epoch',default='ipn03');a=p.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,pathlib.Path):setattr(a,k,v.resolve())
    if a.worker:print(json.dumps(worker(a),ensure_ascii=False))
    else:run(a)
