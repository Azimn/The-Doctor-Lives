"""AS-001 optional three-pair post-dream continuation, separate from original run."""
import argparse, hashlib, json, os, pathlib, shutil, subprocess, sys, time

LEASE='minimus-as001-postdream'
HEAD='8b606d17d1ffe0dfd843f0a51d05d766206d59209e3b4c47314ba01ea6b6058f'
ARMS=('reference','native')

def configure(a):
    sys.path.insert(0,str(a.build.resolve()));sys.path.insert(0,str(a.root.resolve()))
    from build import verify_build
    verify_build(a.build.resolve())
    import ic_integrated as ic
    ic.verify(a.root.resolve(),a.archive.resolve())

def run(a):
    configure(a)
    from trial import compare, arrays, inventory, stable, publish, sha
    from doctor_lives.canonical_background import issue,revoke,BackgroundLease
    pair=a.pair.resolve();out=a.out.resolve();root=a.root.resolve();archive=a.archive.resolve()
    if any(out==p or out in p.parents or p in out.parents for p in (pair,root,archive,a.build.resolve())):raise ValueError('overlapping paths')
    raw=(pair/'receipt.json').read_bytes();receipt=json.loads(raw)
    if sha(raw)!=HEAD or receipt['index']!=24:raise ValueError('wrong frozen AS-001 endpoint')
    original={k:inventory(pair/k) for k in ARMS}
    if original!=receipt['files']:raise ValueError('original boundary drift')
    goals=[g for g in receipt['result']['goals'] if g['status']=='open'];assert len(goals)==1 and receipt['result']['dreams'];gid=goals[0]['id']
    out.mkdir();lease=BackgroundLease(LEASE,12,1,1,time.time_ns()//1000000+86400000)
    for arm in ARMS:
        shutil.copytree(pair/arm,out/arm);revoke(out/arm/'state','minimus-ic001',authorized=True);issue(out/arm/'state',lease,authorized=True)
    results=[]
    # Disposable continuation, non-resumable on failure; preserve original boundary.
    for i in range(25,28):
        r={}
        for arm in ARMS:
            cmd=[sys.executable,str(pathlib.Path(__file__).resolve()),'--build',str(a.build),'--root',str(root),'--archive',str(archive),'--worker',arm,'--work',str(out/arm),'--index',str(i)]
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=180,check=True);r[arm]=json.loads(p.stdout);(out/f'{i}-{arm}.json').write_bytes(stable(r[arm]))
        x,y=(r[k] for k in ARMS);err=compare({k:v for k,v in x.items() if k not in ('calls','activation')},{k:v for k,v in y.items() if k not in ('calls','activation')});ae=arrays(out)
        assert not x['state']['deceased'];g=next(g for g in y['state']['goals'] if g['id']==gid)
        item=dict(index=i,choice=y['choice'],goal=g,completion=y['state']['completions'].get('telos:tower-prospective-completion:'+gid),calls=y['calls'],max_numeric_error=err,arrays=ae,history=len(y['state']['history']),tick=y['state']['tick']);results.append(item)
        (out/'report.json').write_bytes(stable(dict(goal=gid,results=results,complete=False)));print(i,item['choice'],g['status'],flush=True)
    for arm in ARMS:revoke(out/arm/'state',LEASE,authorized=True)
    assert original=={k:inventory(pair/k) for k in ARMS};assert (pair/'receipt.json').read_bytes()==raw
    configure(a)
    (out/'report.json').write_bytes(stable(dict(goal=gid,results=results,complete=True,original_unchanged=True)))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',type=pathlib.Path,required=True);p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--pair',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path);p.add_argument('--worker',choices=ARMS);p.add_argument('--work',type=pathlib.Path);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:
        configure(a);import individual_continuity as ic;ic.LEASE=LEASE
        from runtime import worker
        print(json.dumps(worker(a.root.resolve(),a.archive.resolve(),a.work.resolve(),a.index,a.worker),allow_nan=False))
    else:run(a)
