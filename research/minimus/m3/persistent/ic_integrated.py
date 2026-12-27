"""Cold-process paired hybrid participant trial. No goal/action/recall input."""
import argparse, contextlib, hashlib, json, os, pathlib, shutil, sqlite3, subprocess, sys, time, uuid
from unittest.mock import patch
HERE=pathlib.Path(__file__).resolve().parent

def configure(root, archive):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)

def verify(root,archive):
    manifest=(root/'source-sha256.txt').read_text().splitlines();assert len(manifest)==250
    for line in manifest:
        h,name=line.split('  ',1);assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h,name
    assert (root/'doctor-commit.txt').read_text().strip()=='bc8f1e085a8604e4c65a24c96090aa4cd2513f62'
    assert hashlib.sha256(archive.read_bytes()).hexdigest()=='31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'
    import zipfile
    with zipfile.ZipFile(archive) as z:
        prefix='Phantasmagorium_v0.5/';m=json.loads(z.read(prefix+'RELEASE_MANIFEST.json'));assert len(m['files'])==141
        for f in m['files']:
            b=z.read(prefix+f['path']);assert len(b)==f['bytes'] and hashlib.sha256(b).hexdigest()==f['sha256']

@contextlib.contextmanager
def installed():
    from doctor_lives import tower_prospective as tp, lab_phantasmagorium as lab, tower_phantasmagorium as tower, mnemosyne_reconstruction as mn
    from doctor_lives.phenomenology import PhenomenalMode, SubjectiveSourceKind
    from doctor_lives.store import new_id
    from mn_reconstruct_adapter import bind,reconstruct_native
    from tl_completion_adapter import install,complete_native
    lib=bind(HERE/'mn_reconstruct.so');counts=dict(reserve_calls=0,reserved=0,complete_calls=0,closed=0,reconstruction=0,donor_calls=0,rng=0,rng_fallback=0,oscillator=0,fancy=0)
    def reserve(store,db,request,*,subject=None):
        pid=request['policyRef']
        if not pid:return
        row=db.execute('SELECT selected_action,state_pressure_json FROM policy_decisions WHERE id=?',(pid,)).fetchone()
        audit=json.loads(row['state_pressure_json']).get('prospective_goals')
        if not audit:return
        selected=request['choice']
        if selected!=row['selected_action']:raise PermissionError('Prospective origin differs from Noesis decision')
        candidate=audit['candidates'].get(selected)
        if candidate is None or audit['links'].get(selected):return
        rid='telos_prospective_'+pid;goal=dict(candidate,id=rid,origin_policy_id=pid)
        goal['description']='return to '+candidate['room']+' to '+candidate['target'].replace('_',' ')
        thought=new_id('thought');install(db,HERE/'pf_extension.so');counts['reserve_calls']+=1
        rc=db.execute('SELECT minimus_telos_reserve(?,?,?,?,?)',(pid,selected,json.dumps(goal,sort_keys=True),thought,json.dumps([goal['prior_memory_id']]))).fetchone()[0]
        if rc!=1:raise RuntimeError('native reservation did not write expected goal')
        counts['reserved']+=1
        if subject is not None:
            owned=subject.event('Telos','I intend to '+goal['description']+'.',PhenomenalMode.INTENTION,(rid,pid,thought,goal['prior_memory_id']),attribution=SubjectiveSourceKind.SELF_OBSERVED)
            subject.record(db,'prospective:'+rid,(owned,),phase='intention')
    def complete(store,db,pid,outcome):
        counts['complete_calls']+=1
        before=db.execute("SELECT count(*) FROM commitments WHERE source LIKE ? AND status='kept'",(tp.PREFIX+'%',)).fetchone()[0]
        install(db,HERE/'tl_completion.so');complete_native(store,db,pid,outcome)
        counts['closed']+=db.execute("SELECT count(*) FROM commitments WHERE source LIKE ? AND status='kept'",(tp.PREFIX+'%',)).fetchone()[0]-before
    def reconstruct(traces,episode,*,config=None):
        counts['reconstruction']+=1;return reconstruct_native(traces,episode,lib,config)
    old=lab._run
    needle='    from phantasmagorium import Phantasmagorium\n';assert lab.WORKER.count(needle)==1
    insert=needle+f'    sys.path.insert(0, {str(HERE)!r})\n    from ic_donor import install as native_install\n    native_counts = native_install({str(HERE)!r})\n'
    worker=lab.WORKER.replace(needle,insert)
    needle2='"echo": echo}, ensure_ascii=False, allow_nan=False))';assert worker.count(needle2)==1
    worker=worker.replace(needle2,'"echo": echo, "minimus_counts": native_counts}, ensure_ascii=False, allow_nan=False))')
    def dream(archive,request):
        with patch.object(lab,'WORKER',worker):res=old(archive,request)
        receipt=res.pop('minimus_counts');counts['donor_calls']+=1
        for k,v in receipt.items():counts[k]+=v
        return res
    with patch.object(tp,'reserve',reserve),patch.object(tp,'complete',complete),patch.object(mn,'reconstruct_recollection',reconstruct),patch.object(tower,'_run',dream):yield counts

def inspect(state,world,tower):
    from doctor_lives.tower_ipseity import verify_subject_history
    from doctor_lives.small_tower import SmallTowerSource
    db=sqlite3.connect(state/'brain.sqlite3');db.row_factory=sqlite3.Row
    try:
        history=verify_subject_history(db)
        def records(prefix):return {r[0]:json.loads(r[1]) for r in db.execute('SELECT key,value FROM meta WHERE key LIKE ? ORDER BY key',(prefix+'%',))}
        goals=[dict(r) for r in db.execute("SELECT * FROM commitments WHERE source LIKE 'telos:native:tower-prospective:%' ORDER BY id")]
        pol=[dict(r) for r in db.execute('SELECT id,tick,trigger,selected_action,state_pressure_json FROM policy_decisions ORDER BY rowid')]
        for p in pol:
            audit=json.loads(p.pop('state_pressure_json'));g=audit.get('prospective_goals',{});p['links']=g.get('links',{});p['room']=g.get('room')
        reports=records('phantasmagorium:tower-event:');dreams=[dict(r) for r in db.execute("SELECT id,text,source,evidence_class,external FROM memories WHERE kind='dream_recollection' ORDER BY id")]
        for r in reports.values():assert not any(r[k] for k in ('world_authority','motor_authority','factual_memory_eligible'))
        for d in dreams:assert d['external'] and d['evidence_class']=='dreamed_not_lived'
        env=db.execute("SELECT value FROM meta WHERE key='phantasmagorium:canonical-v05'").fetchone()
        tick=int(db.execute("SELECT value FROM meta WHERE key='tick'").fetchone()[0])
        snap=SmallTowerSource(tower,world).snapshot()
        return dict(tick=tick,cursor=snap['cursor'],busy=snap['busy'],deceased=snap['deceased'],goals=goals,origins=records('telos:tower-prospective:'),completions=records('telos:tower-prospective-completion:'),policies=pol,reports=reports,dreams=dreams,donor_sha=json.loads(env[0])['sha256'] if env else None,recalls=records('mnemosyne:p6:recall:'),history=[dict(key=e['key'],phase=e['phase'],content=e['content']) for e in history],world_events=[{k:r.get(k) for k in ('sequence','kind','operation','policyRef')} for r in snap['events']])
    finally:db.close()

def worker(root,archive,arm,base,index):
    configure(root,archive)
    from doctor_lives.small_tower import run_tower_pulse
    ids=(uuid.UUID(int=(index+1)*100000+j+1) for j in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),(installed() if arm=='native' else contextlib.nullcontext({})) as calls:
        p=run_tower_pulse(base/'state',root/'pinned-tower',base/'world.json',authorize=True,steps=100,_background_lease='minimus-ic002',_background_every_ticks=10,_background_during_activity=True,require_phantasmagorium=True)
    s=inspect(base/'state',base/'world.json',root/'pinned-tower');receipt=p['source_receipt'];b=p['background_receipt']
    return dict(choice=p['choice'],policy=p['policy_id'],cursor=receipt['cursor'],elapsed=receipt['elapsed'],busy=receipt['busy'],reflection=b.get('reflection_policy_id') if b else None,calls=calls,state=s)

def run(root,archive,work):
    verify(root,archive);configure(root,archive)
    from doctor_lives.small_tower import initialize_tower,verify_source
    from doctor_lives.canonical_background import issue,BackgroundLease
    verify_source(root/'pinned-tower');work.mkdir(parents=True,exist_ok=False);base=work/'base';base.mkdir();initialize_tower(base/'state',root/'pinned-tower',base/'world.json',epoch='minimus-ic002')
    issue(base/'state',BackgroundLease('minimus-ic002',24,1,1,time.time_ns()//1000000+86400000),authorized=True)
    for arm in ('reference','native'):shutil.copytree(base,work/arm)
    out=work/'pulses.jsonl'
    for i in range(24):
        procs={arm:subprocess.Popen([sys.executable,str(HERE/'ic_integrated.py'),'--root',str(root),'--archive',str(archive),'--worker',arm,'--base',str(work/arm),'--index',str(i)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for arm in ('reference','native')}
        results={}
        for arm,proc in procs.items():
            stdout,stderr=proc.communicate(timeout=180);(work/f'{i:02}-{arm}.stderr').write_text(stderr);(work/f'{i:02}-{arm}.json').write_text(stdout)
            if proc.returncode:results[arm]={'error':stderr[-5000:],'exit':proc.returncode}
            else:results[arm]=json.loads(stdout)
        a,b=results['reference'],results['native'];record=dict(pulse=i+1,reference=a,native=b)
        with out.open('a') as fp:fp.write(json.dumps(record,ensure_ascii=False)+'\n');fp.flush();os.fsync(fp.fileno())
        if 'error' in a or 'error' in b:print('FAILED',i+1,a.get('error'),b.get('error'),flush=True);break
        keys=('choice','policy','cursor','elapsed','busy','reflection');diff=[k for k in keys if a[k]!=b[k]]
        sa,sb=a['state'],b['state'];diff += [k for k in sa if k!='recalls' and sa[k]!=sb[k]]
        def recallview(s):return {k:{x:v for x,v in r.items() if x in ('source_memory','parent','successor','subject_text','world_fact_created')} for k,r in s['recalls'].items()}
        if recallview(sa)!=recallview(sb):diff.append('recalls')
        print('PULSE',i+1,a['choice'],a['cursor'],'goals',len(sb['goals']),'dreams',len(sb['reports']),'recalls',len(sb['recalls']),'native',b['calls'],'diff',diff,flush=True)
        if diff:break
    verify(root,archive);verify_source(root/'pinned-tower')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--work',type=pathlib.Path);p.add_argument('--worker',choices=['reference','native']);p.add_argument('--base',type=pathlib.Path);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root,a.archive,a.worker,a.base,a.index),ensure_ascii=False))
    else:run(a.root,a.archive,a.work)
