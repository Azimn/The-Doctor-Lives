"""AS-003 cold paired all-ten participant assembly, immutable boundaries."""
import argparse, contextlib, fcntl, hashlib, json, os, pathlib, shutil, sqlite3, subprocess, sys, tempfile, time
HERE=pathlib.Path(__file__).resolve()
ARMS=('reference','native')
PINS={'test_as002.py':'c5be784e04cf4e1cabfd9c97eac2b8e6d0662ebe','as002.py':'34f1c447d18fdcbb17116392facf596fc4298b2a','ipseity_adapter.py':'4d3a2deece688002fc8dcf444b046efca5e665e6','ipseity_append.c':'da09175c0f77d951a940d22ca8988b54161aac78'}
LEASE='minimus-as003-postdream'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def setup(a):
    sys.path[:0]=[str(a.as002),str(a.ip),str(a.assembly),str(a.root)]
    for n,pin in PINS.items():
        if blob((a.as002 if n in ('test_as002.py','as002.py') else a.ip)/n)!=pin:raise ValueError('participant source drift: '+n)
    import test_as002 as prior
    prior.setup(a)
    import individual_continuity as lc
    if a.index and a.index>24:lc.LEASE=LEASE
    return prior,lc
def history(work):
    from doctor_lives.tower_ipseity import verify_subject_history,HEAD,TAIL,RECORD
    with contextlib.closing(sqlite3.connect(work/'state'/'brain.sqlite3')) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        h=verify_subject_history(db);m=dict(db.execute('SELECT key,value FROM meta WHERE key LIKE ? OR key IN (?,?,?,?) ORDER BY key',(RECORD+'%',HEAD,TAIL,'tick','state_version')))
    return dict(history=h,meta=m)
def worker(a):
    prior,_=setup(a);import ipseity_adapter as ip
    counts={'append':0}
    with ip.installed(a.lib,counts) if a.worker=='native' else contextlib.nullcontext():r=prior.worker(a)
    return dict(result=r,history=history(a.work),ipseity=counts)
def chain(out,identity):
    from trial import inventory
    parent=None;records=[]
    for i,p in enumerate(sorted(out.glob('pair-*'))):
        if p.name!=f'pair-{i:03d}' or p.is_symlink() or set(x.name for x in p.iterdir())!=set(ARMS)|{'receipt.json'}:raise ValueError('invalid boundary')
        raw=(p/'receipt.json').read_bytes();r=json.loads(raw)
        if r['index']!=i or r['parent']!=parent or r['identity']!=identity or r['files']!={k:inventory(p/k) for k in ARMS}:raise ValueError('boundary drift')
        parent=sha(raw);records.append(r)
    return records,parent
def run(a):
    if not __debug__:raise RuntimeError('assertions required')
    prior,lc=setup(a);from trial import compare,arrays,inventory,stable,publish
    from doctor_lives.canonical_background import issue,revoke,BackgroundLease
    from doctor_lives.small_tower import verify_source
    for p in (a.root,a.archive,a.assembly,a.library,a.as002,a.ip,a.lib):
        if a.out==p or a.out in p.parents or p in a.out.parents:raise ValueError('overlapping paths')
    verify_source(a.root/'pinned-tower');a.out.mkdir(parents=True,exist_ok=True)
    def invoke(stage,index,case=None,resume=False):
        procs={};r={}
        for arm in ARMS:
            cmd=[sys.executable,str(HERE),'--root',str(a.root),'--archive',str(a.archive),'--assembly',str(a.assembly),'--library',str(a.library),'--as002',str(a.as002),'--ip',str(a.ip),'--lib',str(a.lib),'--worker',arm,'--work',str(stage/arm),'--index',str(index)]
            if case:cmd+=['--case',case]
            if resume:cmd+=['--resume']
            procs[arm]=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            for arm,p in procs.items():
                stdout,stderr=p.communicate(timeout=180);label=f'{index:02}-{case or "pulse"}-{arm}-{int(resume)}';(a.out/(label+'.stderr')).write_text(stderr)
                if p.returncode:raise RuntimeError(label+'\n'+stderr)
                r[arm]=json.loads(stdout);(a.out/(label+'.json')).write_bytes(stable(r[arm]))
        finally:
            for p in procs.values():
                if p.poll() is None:p.kill();p.communicate()
        return r
    with (a.out/'writer.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        base=a.out/'base';seed=a.out/'founder.json'
        if not seed.exists():
            base.mkdir();initial=lc.worker(a.root,a.archive,base,'init');seed.write_bytes(stable(initial))
        else:initial=json.loads(seed.read_bytes())
        inv=inventory(base)
        identity=dict(base=inv,initial=initial,runner=sha(HERE.read_bytes()),pins=PINS,ip_binary=sha(a.lib.read_bytes()),build=sha((a.assembly/'build.json').read_bytes()),additions=sha((a.library/'as002.json').read_bytes()),source=sha((a.root/'source-sha256.txt').read_bytes()),archive=sha(a.archive.read_bytes()))
        records,parent=chain(a.out,identity)
        if not records:
            stage=pathlib.Path(tempfile.mkdtemp(prefix='.stage-',dir=a.out))
            for arm in ARMS:shutil.copytree(base,stage/arm)
            publish(a.out,stage,0,None,identity,{'base':True});records,parent=chain(a.out,identity)
        if a.until<records[-1]['index']:raise ValueError('requested boundary precedes head')
        for i in range(records[-1]['index']+1,a.until+1):
            prev=a.out/f'pair-{i-1:03d}';old=json.loads((prev/'receipt.json').read_bytes());stage=pathlib.Path(tempfile.mkdtemp(prefix='.stage-',dir=a.out))
            for arm in ARMS:shutil.copytree(prev/arm,stage/arm)
            if i==25:
                lease=BackgroundLease(LEASE,12,1,1,time.time_ns()//1000000+86400000)
                for arm in ARMS:revoke(stage/arm/'state',lc.LEASE,authorized=True);issue(stage/arm/'state',lease,authorized=True)
            pair=invoke(stage,i);x,y=(pair[k] for k in ARMS);r,t=(v['result']['result'] for v in (x,y))
            error=compare({k:v for k,v in r.items() if k not in ('calls','activation')},{k:v for k,v in t.items() if k not in ('calls','activation')});assert x['result']['organs']==y['result']['organs'],'weather/Conclave/subject drift'
            assert x['history']==y['history'],'raw subject history or revision drift'
            ae=arrays(stage);assert not r['state']['deceased'];assert y['ipseity']['append']>0
            assert old['files']=={k:inventory(prev/k) for k in ARMS} and inventory(base)==inv
            row=dict(index=i,choice=r['choice'],error=error,arrays=ae,prior=t['calls'],extra=y['result']['extra'],ipseity=y['ipseity'],goals=t['state']['goals'],dreams=t['state']['dreams'],completions=t['state']['completions'],history=len(y['history']['history']),meta_head=y['history']['meta'].get('ipseity:tower-history-head:v1'),tick=t['state']['tick'],raw_history_equal=True)
            publish(a.out,stage,i,parent,identity,row);parent=sha((a.out/f'pair-{i:03d}'/'receipt.json').read_bytes())
            print(i,row['choice'],'append',row['ipseity']['append'],'goals',[(g['description'],g['status']) for g in row['goals']],'dreams',len(row['dreams']),flush=True)
        records,head=chain(a.out,identity);assert len(records)==a.until+1 and head==parent
        speech=[]
        if a.speech:
            assert a.until==27
            final=a.out/'pair-027';frozen={k:inventory(final/k) for k in ARMS}
            for case in ('ascii','bad_ack'):
                target=a.out/case;target.mkdir()
                for arm in ARMS:shutil.copytree(final/arm,target/arm);revoke(target/arm/'state',LEASE,authorized=True)
                first=invoke(target,28,case);again=invoke(target,29,case,True)
                for pair in (first,again):
                    x,y=(pair[k] for k in ARMS);assert {k:v for k,v in x['result'].items() if k not in ('prior','extra')}=={k:v for k,v in y['result'].items() if k not in ('prior','extra')};assert x['history']==y['history']
                assert first['native']['ipseity']['append']>0 and again['native']['ipseity']['append']==0
                speech.append(dict(case=case,first=first['native'],reopen=again['native'],arrays=arrays(target)));print('speech',case,first['native']['result']['outcome'],again['native']['result']['outcome'],flush=True)
            assert frozen=={k:inventory(final/k) for k in ARMS}
        assert inventory(base)==inv
        setup(a);verify_source(a.root/'pinned-tower');(a.out/'report.json').write_bytes(stable(dict(status='pass' if a.until==27 and a.speech else 'partial',initial=initial,pairs=[r['result'] for r in records[1:]],speech=speech,head=head,base_unchanged=True,endpoints_unchanged=True)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','archive','assembly','library','as002','ip','lib'):p.add_argument('--'+k,type=pathlib.Path,required=True)
    p.add_argument('--out',type=pathlib.Path);p.add_argument('--worker',choices=ARMS);p.add_argument('--work',type=pathlib.Path);p.add_argument('--index',type=int);p.add_argument('--case',choices=('ascii','bad_ack'));p.add_argument('--resume',action='store_true');p.add_argument('--until',type=int,choices=range(1,28),default=27);p.add_argument('--speech',action='store_true');a=p.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,pathlib.Path):setattr(a,k,v.resolve())
    if a.worker:print(json.dumps(worker(a),allow_nan=False))
    else:run(a)
