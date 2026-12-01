"""Fixed-budget cold-process H vs HAMT, with no supplied action or intention."""
import argparse, hashlib, json, os, pathlib, shutil, sqlite3, subprocess, sys, time, uuid, zipfile
from unittest.mock import patch
import activation_v2 as activation
HERE=pathlib.Path(__file__).resolve();BUDGET=24;LEASE='minimus-ic004';ARMS=('H','HAMT')

def verify(root,archive):
    assert (root/'doctor-commit.txt').read_text().strip()=='bc8f1e085a8604e4c65a24c96090aa4cd2513f62'
    manifest=(root/'source-sha256.txt').read_text().splitlines();assert len(manifest)==250
    for line in manifest:
        digest,name=line.split(maxsplit=1);assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest,name
    assert hashlib.sha256(archive.read_bytes()).hexdigest()=='31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'
    with zipfile.ZipFile(archive) as z:
        prefix='Phantasmagorium_v0.5/';m=json.loads(z.read(prefix+'RELEASE_MANIFEST.json'));assert len(m['files'])==141
        for f in m['files']:
            b=z.read(prefix+f['path']);assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256']

def configure(root,archive):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)

def worker(root,archive,arm,base,index):
    configure(root,archive)
    from doctor_lives.small_tower import SmallTowerSource,run_tower_pulse
    from doctor_lives.tower_ipseity import verify_subject_history
    provider=SmallTowerSource(root/'pinned-tower',base/'world.json');counts=dict(habituation=0,acquisition=0,gap=0,reactivation=0)
    ids=(uuid.UUID(int=(index+1)*100000+j+1) for j in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),activation.installed(arm,provider,counts):
        p=run_tower_pulse(base/'state',root/'pinned-tower',base/'world.json',authorize=True,steps=100,_background_lease=LEASE,_background_every_ticks=10,_background_during_activity=True,require_phantasmagorium=True)
    with sqlite3.connect(base/'state'/'brain.sqlite3') as db:
        db.row_factory=sqlite3.Row;history=verify_subject_history(db);assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        meta={r[0]:r[1] for r in db.execute('select key,value from meta')};goals=[]
        for row in db.execute("select * from commitments where source like 'telos:native:tower-prospective:%' order by created_tick,id"):
            g=dict(row);g['origin']=json.loads(meta['telos:tower-prospective:'+g['id']]);g['completion']=json.loads(meta.get('telos:tower-prospective-completion:'+g['id'],'null'));goals.append(g)
        dreams=[json.loads(v) for k,v in meta.items() if k.startswith('phantasmagorium:tower-event:') and json.loads(v).get('operation')=='night'];recalls=[json.loads(v) for k,v in meta.items() if k.startswith('mnemosyne:p6:recall:')];policy=None
        if p['policy_id']:
            row=db.execute('select selected_action,state_pressure_json,action_scores_json from policy_decisions where id=?',(p['policy_id'],)).fetchone();policy=dict(row);policy['audit']=json.loads(policy.pop('state_pressure_json'));policy['scores']=json.loads(policy.pop('action_scores_json'))
        return dict(arm=arm,index=index,choice=p['choice'],policy_id=p['policy_id'],cursor=p['source_receipt']['cursor'],tick=int(meta['tick']),goals=goals,dreams=dreams,recalls=recalls,counts=counts,policy=policy,history_count=len(history),dead=p['source_receipt']['deceased'])

def run(root,archive,work):
    verify(root,archive);configure(root,archive)
    from doctor_lives.small_tower import initialize_tower,verify_source
    from doctor_lives.canonical_background import issue,BackgroundLease
    verify_source(root/'pinned-tower');work.mkdir();base=work/'base';base.mkdir();initialize_tower(base/'state',root/'pinned-tower',base/'world.json',epoch=LEASE);issue(base/'state',BackgroundLease(LEASE,BUDGET,1,1,time.time_ns()//1000000+86400000),authorized=True)
    for arm in ARMS:shutil.copytree(base,work/arm)
    for i in range(BUDGET):
        procs={arm:subprocess.Popen([sys.executable,str(HERE),'--root',str(root),'--archive',str(archive),'--worker',arm,'--base',str(work/arm),'--index',str(i)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for arm in ARMS}
        results=[]
        for arm,proc in procs.items():
            out,err=proc.communicate(timeout=180);(work/f'{i:02}-{arm}.stderr').write_text(err)
            if proc.returncode:results.append(dict(arm=arm,index=i,error=err,exit=proc.returncode))
            else:results.append(json.loads(out))
        with (work/'pulses.jsonl').open('a') as f:
            for r in results:f.write(json.dumps(r,ensure_ascii=False)+'\n')
            f.flush();os.fsync(f.fileno())
        for r in results:print(r['arm'],i+1,r.get('choice'),r.get('counts'), 'goals',len(r.get('goals',[])),'dreams',len(r.get('dreams',[])),'recalls',len(r.get('recalls',[])),r.get('error',''),flush=True)
        if any('error' in r or r['dead'] for r in results):raise RuntimeError('paired run stopped; preserve prefix')
    verify(root,archive);verify_source(root/'pinned-tower')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--work',type=pathlib.Path);p.add_argument('--worker',choices=ARMS);p.add_argument('--base',type=pathlib.Path);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root,a.archive,a.worker,a.base,a.index),ensure_ascii=False))
    else:run(a.root,a.archive,a.work)
