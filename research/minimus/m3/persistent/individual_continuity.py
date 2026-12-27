"""IC-001: observer-only, process-separated reference rehearsal. No action input."""
import argparse, hashlib, json, os, pathlib, subprocess, sys, time
from contextlib import closing
HERE=pathlib.Path(__file__).resolve()
DONOR='31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'
COMMIT='bc8f1e085a8604e4c65a24c96090aa4cd2513f62'
EPOCH='minimus-continuity-ic001'; LEASE='minimus-ic001'; BUDGET=24
PREFIX='telos:native:tower-prospective:'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(root,donor):
    assert (root/'doctor-commit.txt').read_text().strip()==COMMIT
    entries=(root/'source-sha256.txt').read_text().splitlines();assert len(entries)==250
    for line in entries:
        expected,path=line.split(maxsplit=1);p=(root/path).resolve();assert p.is_relative_to(root) and digest(p)==expected,path
    assert digest(donor)==DONOR
    return digest(root/'source-sha256.txt')
def observe(state,pulse):
    from doctor_lives.store import BrainStore
    from doctor_lives.tower_ipseity import verify_subject_history
    store=BrainStore(state/'brain.sqlite3')
    with closing(store.connect()) as db:
        db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
        history=verify_subject_history(db)
        meta={r[0]:r[1] for r in db.execute('SELECT key,value FROM meta')}
        goals=[]
        for row in db.execute("SELECT * FROM commitments WHERE source LIKE ? ORDER BY created_tick,id",(PREFIX+'%',)):
            g=dict(row);g['origin']=json.loads(meta['telos:tower-prospective:'+g['id']]);g['completion']=json.loads(meta.get('telos:tower-prospective-completion:'+g['id'],'null'))
            key='ipseity:tower-history:prospective:'+g['id'];g['own_admission']=next((e for e in history if e['key']==key),None);goals.append(g)
        dreams=[]
        for k,v in meta.items():
            if k.startswith('phantasmagorium:tower-event:'):
                r=json.loads(v)
                if r['operation']=='night':
                    mem=db.execute('SELECT id,evidence_class,external,source_event_id,text FROM memories WHERE id=?',(r['recollection_memory_id'],)).fetchone()
                    dreams.append({'key':k,'report':r,'memory':dict(mem) if mem else None})
        policy=None
        if pulse['policy_id']:
            row=db.execute('SELECT id,tick,selected_action,state_pressure_json FROM policy_decisions WHERE id=?',(pulse['policy_id'],)).fetchone()
            policy=dict(row);policy['pressure']=json.loads(policy.pop('state_pressure_json'))
        reflection=[e for e in history if e['phase']=='recollection' or e['key'].startswith('ipseity:tower-history:recollection:')]
        return {'pid':os.getpid(),'tick':int(meta['tick']),'state_version':int(meta['state_version']), 'neural_checkpoint_sha256':digest(state/'pretorius_recurrent.npz'),'history_count':len(history),'history_head':history[-1]['sha256'] if history else None,'goals':goals,'dreams':dreams,'recollections':reflection,'policy':policy,'pulse':pulse}
def worker(root,donor,work,op):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(donor)
    from doctor_lives.small_tower import initialize_tower,run_tower_pulse,verify_source
    from doctor_lives.canonical_background import issue,revoke
    from doctor_lives.cascade_background import BackgroundLease
    state=work/'state';world=work/'world.json';tower=root/'pinned-tower'
    if op=='init':
        verify_source(tower);initialize_tower(state,tower,world,epoch=EPOCH)
        issue(state,BackgroundLease(LEASE,BUDGET,1,1,time.time_ns()//1000000+86400000),authorized=True)
        from doctor_lives.neural import PretoriusRecurrentSubstrate
        net=PretoriusRecurrentSubstrate.load(state/'pretorius_recurrent.npz');assert net.n==4096
        return {'pid':os.getpid(),'initial_neural_tick':net.tick,'neurons':net.n,'source_manifest_sha256':verify(root,donor),'checkpoint_sha256':digest(state/'pretorius_recurrent.npz')}
    if op=='revoke':revoke(state,LEASE,authorized=True);return {'revoked':True,'source_manifest_sha256':verify(root,donor)}
    pulse=run_tower_pulse(state,tower,world,authorize=True,steps=100,_background_lease=LEASE,_background_every_ticks=10,_background_during_activity=True,require_phantasmagorium=True)
    return observe(state,pulse)
def main(root,donor,work,count):
    verify(root,donor);journal=work/'observations.jsonl'
    def log(kind,row):
        with journal.open('a') as f:f.write(json.dumps({'kind':kind,**row},ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    def invoke(op):
        proc=subprocess.run([sys.executable,str(HERE),'--root',str(root),'--donor',str(donor),'--work',str(work),'--worker',op],capture_output=True,text=True)
        if proc.returncode:
            log('error',{'op':op,'returncode':proc.returncode,'stderr':proc.stderr});raise RuntimeError(proc.stderr)
        return json.loads(proc.stdout)
    if not work.exists():work.mkdir(parents=True);log('init',invoke('init'))
    rows=[json.loads(x) for x in journal.read_text().splitlines()];assert rows[0]['kind']=='init' and all(r['kind']!='error' for r in rows)
    done=sum(r['kind']=='pulse' for r in rows)
    assert not any(r['kind']=='revoke' for r in rows)
    for i in range(done,min(BUDGET,done+count)):
        row=invoke('pulse');log('pulse',{'index':i+1,**row});p=row['pulse'];print(i+1,p['choice'],'goals',[(g['origin']['target'],g['status']) for g in row['goals']],'dreams',len(row['dreams']),'recalls',len(row['recollections']),flush=True)
        if p['source_receipt']['deceased']:log('revoke',invoke('revoke'));return
    if done+count>=BUDGET:log('revoke',invoke('revoke'))
    else:verify(root,donor)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',type=pathlib.Path,required=True);a.add_argument('--donor',type=pathlib.Path,required=True);a.add_argument('--work',type=pathlib.Path,required=True);a.add_argument('--count',type=int,default=24);a.add_argument('--worker',choices=['init','pulse','revoke']);x=a.parse_args();root=x.root.resolve();donor=x.donor.resolve();work=x.work.resolve()
    if x.worker:print(json.dumps(worker(root,donor,work,x.worker),ensure_ascii=False))
    else:assert 1<=x.count<=BUDGET;main(root,donor,work,x.count)
