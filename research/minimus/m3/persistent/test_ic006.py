"""IC-006 fixed founder reproduction and matched post-dream continuation."""
import argparse,hashlib,json,os,pathlib,shutil,sqlite3,subprocess,sys,time,uuid
from unittest.mock import patch
import individual_continuity as ic
import activation_v4 as v4
HERE=pathlib.Path(__file__).resolve();LEASE='minimus-ic006';BUDGET=12

def configure(root,archive):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)

def worker(root,archive,work,arm,index):
    configure(root,archive)
    from doctor_lives.small_tower import SmallTowerSource,run_tower_pulse
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.tower_ipseity import TowerIpseity
    from contextlib import closing
    counts=dict(candidate=0,reserved=0,reacquired=0,gap=0,reactivation=0,habituation=0)
    ids=(uuid.UUID(int=(index+1)*100000+n+1) for n in range(99999));provider=SmallTowerSource(root/'pinned-tower',work/'world.json')
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),v4.installed(counts,provider,memory=arm=='MT'):
        p=run_tower_pulse(work/'state',root/'pinned-tower',work/'world.json',authorize=True,steps=100,_background_lease=ic.LEASE if arm=='founder' else LEASE,_background_every_ticks=10,_background_during_activity=True,require_phantasmagorium=True)
        row=ic.observe(work/'state',p)
        brain=PretoriusBrain(work/'state');subject=TowerIpseity(brain)
        from doctor_lives.tower_prospective import _active
        import activation_v2 as v2
        goals=_active(brain.store);rows={r['id']:r for r in brain.store.open_commitments()};episodes=v2.history_for_goals(brain,provider,[g for g in goals if g.get('origin_kind')!=v4.v3.KIND])
        origins=[v4.origin_evidence(brain,provider,g,rows[g['id']],subject,episodes) for g in goals]
        eligibility=[dict(id=x['goal']['id'],kind=x['prior']['kind'],remembered=x['remembered'],age=x['age']) for x in v4.owned_goals(brain,provider)]
        with closing(brain.store.connect()) as db:
            previews=[dict(r) for r in db.execute("SELECT id,tick,selected_action,state_pressure_json FROM policy_decisions WHERE trigger='preview_endogenous_recall_v01' ORDER BY rowid")]
            for r in previews:r['audit']=json.loads(r.pop('state_pressure_json'))
            recalls=[dict(key=r[0],receipt=json.loads(r[1])) for r in db.execute("SELECT key,value FROM meta WHERE key LIKE 'mnemosyne:p6:recall:%'")]
        return dict(row,activation=counts,origins=origins,eligible=eligibility,previews=previews,reconstruction_receipts=recalls)

def run(root,archive,work):
    ic.verify(root,archive);configure(root,archive)
    from doctor_lives.canonical_background import issue,revoke,BackgroundLease
    work.mkdir();founder=work/'founder';founder.mkdir();initial=ic.worker(root,archive,founder,'init')
    def log(r):
        with (work/'journal.jsonl').open('a') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    log(dict(kind='init',**initial))
    def start(path,arm,i):return subprocess.Popen([sys.executable,str(HERE),'--root',str(root),'--archive',str(archive),'--work',str(path),'--worker',arm,'--index',str(i)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def finish(p,arm,i):
        out,err=p.communicate(timeout=180)
        if p.returncode:log(dict(kind='error',arm=arm,index=i,error=err));raise RuntimeError(err)
        return json.loads(out)
    def short(r):return (r['pulse']['choice'],[(g['origin']['target'],g['status']) for g in r['goals']],len(r['dreams']),len(r['reconstruction_receipts']),r['activation'],r['eligible'])
    for i in range(1,25):
        r=finish(start(founder,'founder',i),'founder',i);log(dict(kind='founder',index=i,**r));print('founder',i,short(r),flush=True)
        if i==4:shutil.copytree(founder,work/'early')
        if r['pulse']['source_receipt']['deceased']:raise RuntimeError('founder died')
    assert r['dreams'] and any(g['status']=='open' for g in r['goals']),'no naturally qualifying developed state'
    revoke(founder/'state',ic.LEASE,authorized=True)
    before={str(p.relative_to(founder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in founder.rglob('*') if p.is_file()}
    for arm in ('control','MT'):
        shutil.copytree(founder,work/arm);assert {str(p.relative_to(work/arm)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (work/arm).rglob('*') if p.is_file()}==before
        issue(work/arm/'state',BackgroundLease(LEASE,BUDGET,1,1,time.time_ns()//1000000+86400000),authorized=True)
    for i in range(25,37):
        ps={a:start(work/a,a,i) for a in ('control','MT')};pair={}
        try:
            for a,p in ps.items():pair[a]=finish(p,a,i)
        except BaseException:
            for p in ps.values():
                if p.poll() is None:p.terminate();p.communicate()
            raise
        log(dict(kind='pair',index=i,**pair));print('pair',i,[(a,short(r)) for a,r in pair.items()],flush=True)
        if any(r['pulse']['source_receipt']['deceased'] for r in pair.values()):raise RuntimeError('death')
    for arm in ('control','MT'):revoke(work/arm/'state',LEASE,authorized=True)
    assert {str(p.relative_to(founder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in founder.rglob('*') if p.is_file()}==before
    ic.verify(root,archive)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--work',type=pathlib.Path,required=True);p.add_argument('--worker',choices=['founder','control','MT']);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root,a.archive,a.work,a.worker,a.index),ensure_ascii=False))
    else:run(a.root,a.archive,a.work)
