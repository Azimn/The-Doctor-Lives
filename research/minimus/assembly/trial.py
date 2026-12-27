"""AS-001: cold-process paired assembly acceptance, immutable boundaries."""
import argparse, contextlib, fcntl, hashlib, json, math, os, pathlib, shutil, subprocess, sys, tempfile
import numpy as np
from build import verify_build
HERE=pathlib.Path(__file__).resolve().parent
ARMS=('reference','native');BASE=4;ATOL=2e-6;RTOL=2e-5
BASE_JOURNAL='f716b4d9f19e4e86bd628a33f0f834c669a181ac2d34576001fee04f68bd2da6'

def sha(b):return hashlib.sha256(b).hexdigest()
def stable(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n').encode()
def inventory(p):
    result={}
    for f in sorted(p.rglob('*')):
        if f.is_symlink():raise ValueError('symlink in boundary')
        if f.is_file():result[str(f.relative_to(p))]=sha(f.read_bytes())
        elif not f.is_dir():raise ValueError('nonregular entry')
    return result

def sync(p):
    for f in sorted(p.rglob('*'),key=lambda x:len(x.parts),reverse=True):
        if f.is_file():
            with f.open('rb') as h:os.fsync(h.fileno())
        else:
            fd=os.open(f,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)

def chain(root,identity):
    records=[];parent=None
    for i,p in enumerate(sorted(root.glob('pair-*')),BASE):
        if p.name!=f'pair-{i:03d}' or p.is_symlink() or {q.name for q in p.iterdir()}!=set(ARMS)|{'receipt.json'}:raise ValueError('invalid boundary')
        b=(p/'receipt.json').read_bytes();r=json.loads(b)
        if r['index']!=i or r['parent']!=parent or r['identity']!=identity or r['files']!={a:inventory(p/a) for a in ARMS}:raise ValueError('boundary verification failed')
        parent=sha(b);records.append(r)
    return records,parent

def publish(root,stage,index,parent,identity,result):
    r=dict(index=index,parent=parent,identity=identity,files={a:inventory(stage/a) for a in ARMS},result=result);(stage/'receipt.json').write_bytes(stable(r));sync(stage)
    target=root/f'pair-{index:03d}'
    if target.exists():raise FileExistsError(target)
    stage.rename(target);fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);os.fsync(fd);os.close(fd)

def compare(a,b,where='root'):
    if type(a) in (int,float) and type(b) in (int,float):
        if type(a) is int and type(b) is int:
            if a!=b:raise ValueError((where,a,b))
            return 0.
        if not math.isfinite(a) or not math.isfinite(b) or abs(a-b)>ATOL+RTOL*abs(a):raise ValueError((where,a,b))
        return abs(a-b)
    if type(a)!=type(b):raise ValueError((where,type(a),type(b)))
    if isinstance(a,dict):
        if a.keys()!=b.keys():raise ValueError((where,'keys',a.keys(),b.keys()))
        return max((compare(a[k],b[k],where+'.'+k) for k in a),default=0.)
    if isinstance(a,list):
        if len(a)!=len(b):raise ValueError((where,'length',len(a),len(b)))
        return max((compare(x,y,where+f'[{i}]') for i,(x,y) in enumerate(zip(a,b))),default=0.)
    if a!=b:raise ValueError((where,a,b))
    return 0.

def arrays(stage):
    from doctor_lives.neural import PretoriusRecurrentSubstrate as Net
    a,b=(Net.load(stage/k/'state'/'pretorius_recurrent.npz') for k in ARMS)
    if a.tick!=b.tick or a.cfg!=b.cfg or a.rng.bit_generator.state!=b.rng.bit_generator.state:raise ValueError('neural configuration/RNG divergence')
    for x,y in ((a.W.indptr,b.W.indptr),(a.W.indices,b.W.indices),(a.Win.indptr,b.Win.indptr),(a.Win.indices,b.Win.indices),(a.Win.data,b.Win.data),(a.excitatory,b.excitatory)):
        if not np.array_equal(x,y):raise ValueError('static neural divergence')
    if any(not np.array_equal(a.action_populations[k],b.action_populations[k]) for k in a.action_populations):raise ValueError('action population divergence')
    errors={}
    for name in ('v','rate','bias','eligibility','motor_w','motor_b','synaptic_tags','noise_state','W'):
        x,y=(a.W.data,b.W.data) if name=='W' else (getattr(a,name),getattr(b,name))
        if not np.allclose(x,y,atol=ATOL,rtol=RTOL):raise ValueError('neural divergence: '+name)
        errors[name]=float(np.max(np.abs(x-y)))
    return errors

def run(a):
    if not __debug__:raise RuntimeError('assertions required')
    root,archive,base,out=(p.resolve() for p in (a.root,a.archive,a.base,a.out));verify_build(HERE)
    for p in (root,archive,base,HERE):
        if out==p or p in out.parents or out in p.parents:raise ValueError('overlapping paths')
    sys.path.insert(0,str(root));import ic_integrated as ic;ic.verify(root,archive)
    from doctor_lives.small_tower import verify_source
    verify_source(root/'pinned-tower');journal=(base/'journal.jsonl').read_bytes()
    if sha(journal)!=BASE_JOURNAL:raise ValueError('wrong base journal')
    row=json.loads(journal.splitlines()[-1]);source=base/'first';inv=inventory(source)
    if row['index']!=BASE or inv['state/pretorius_recurrent.npz']!=row['first']['neural_checkpoint_sha256']:raise ValueError('base mismatch')
    identity=dict(journal=BASE_JOURNAL,base=inv,build=sha((HERE/'build.json').read_bytes()),source=sha((root/'source-sha256.txt').read_bytes()),archive=sha(archive.read_bytes()))
    out.mkdir(parents=True,exist_ok=True)
    with (out/'writer.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);records,parent=chain(out,identity)
        if not records:
            stage=pathlib.Path(tempfile.mkdtemp(prefix='.stage-',dir=out))
            for arm in ARMS:shutil.copytree(source,stage/arm)
            publish(out,stage,BASE,None,identity,{'base':True});records,parent=chain(out,identity)
        while records[-1]['index']<a.until:
            i=records[-1]['index']+1;prev=out/f'pair-{i-1:03d}';stage=pathlib.Path(tempfile.mkdtemp(prefix='.stage-',dir=out));results={}
            for arm in ARMS:
                shutil.copytree(prev/arm,stage/arm)
                cmd=[sys.executable,str(HERE/'trial.py'),'--root',str(root),'--archive',str(archive),'--worker',arm,'--work',str(stage/arm),'--index',str(i)]
                p=subprocess.run(cmd,text=True,capture_output=True,timeout=180);(out/f'{i:03}-{arm}.stderr').write_text(p.stderr)
                if p.returncode:raise RuntimeError(p.stderr)
                results[arm]=json.loads(p.stdout);(out/f'{i:03}-{arm}.json').write_bytes(stable(results[arm]))
            a1,b1=(results[k] for k in ARMS)
            # History hashes are independently validated; compare semantic records, not wall-clock or hashes of different floats.
            error=compare({k:v for k,v in a1.items() if k not in ('calls','activation')},{k:v for k,v in b1.items() if k not in ('calls','activation')})
            ae=arrays(stage);assert not a1['state']['deceased'];assert inventory(source)==inv
            if records[-1]['files']!={k:inventory(prev/k) for k in ARMS}:raise ValueError('prior boundary changed')
            ic.verify(root,archive);verify_build(HERE)
            publish(out,stage,i,parent,identity,dict(choices=a1['choice'],max_numeric_error=error,arrays=ae,calls=b1['calls'],activation=b1['activation'],goals=b1['state']['goals'],dreams=b1['state']['dreams'],recalls=len(b1['state']['recalls']),history=len(b1['state']['history']),tick=b1['state']['tick']));records,parent=chain(out,identity)
            print('PAIR',i,b1['choice'],'calls',b1['calls'],'goals',[(g['description'],g['status']) for g in b1['state']['goals']],'dreams',len(b1['state']['dreams']),flush=True)
        return dict(head=records[-1]['index'],receipt_sha256=parent,pairs=[r['result'] for r in records[1:]],base_unchanged=inventory(source)==inv)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--base',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path);p.add_argument('--until',type=int,choices=range(5,25),default=24);p.add_argument('--worker',choices=ARMS);p.add_argument('--work',type=pathlib.Path);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:
        from runtime import worker
        print(json.dumps(worker(a.root.resolve(),a.archive.resolve(),a.work.resolve(),a.index,a.worker),allow_nan=False))
    else:print(json.dumps(run(a),indent=2))
