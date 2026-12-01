"""IC-002B controlled authenticated physical opportunities; not autonomous behavior."""
import argparse, contextlib, json, pathlib, shutil, subprocess, sys, uuid
from unittest.mock import patch
from ic_integrated import configure,verify,installed,inspect,HERE

def worker(root,archive,arm,base,index):
    configure(root,archive)
    from doctor_lives.small_tower import SmallTowerSource,_admit_events
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
    state=base/'state';world=base/'world.json';source=root/'pinned-tower'
    action=('move_library','read','move_bedchamber','rest','sleep')[index]
    ids=(uuid.UUID(int=(index+101)*100000+j+1) for j in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),(installed() if arm=='native' else contextlib.nullcontext({})) as calls:
        provider=SmallTowerSource(source,world);s=provider.snapshot();assert action in {o['key'] for o in s['offers']},(action,s['offers'])
        receipts=[]
        for j in range(4):
            r=provider.pulse({'id':f'ic002b-{index}-{j}','revision':s['revision'],'choice':action if j==0 else None,'policyRef':f'ic002b-{index}' if j==0 else None,'steps':1000});receipts.append(r);s=provider.snapshot()
            if not s['busy']:break
        assert not s['busy'] and not s['deceased']
        runtime=SixOrganRuntime.open(state);port=VirtualWorldEnvironmentPort(runtime,provider,authorized=True)
        _admit_events(runtime,provider,port);runtime.checkpoint()
    return dict(action=action,receipts=receipts,calls=calls,state=inspect(state,world,source))

def run(root,archive,work):
    verify(root,archive);configure(root,archive)
    from doctor_lives.small_tower import initialize_tower,verify_source
    verify_source(root/'pinned-tower');work.mkdir();base=work/'base';base.mkdir();initialize_tower(base/'state',root/'pinned-tower',base/'world.json',epoch='minimus-ic002b')
    for arm in ('reference','native'):shutil.copytree(base,work/arm)
    for i in range(5):
        results={}
        for arm in ('reference','native'):
            p=subprocess.run([sys.executable,str(HERE/'ic_diagnostic.py'),'--root',str(root),'--archive',str(archive),'--worker',arm,'--base',str(work/arm),'--index',str(i)],capture_output=True,text=True,timeout=180)
            (work/f'{i:02}-{arm}.stderr').write_text(p.stderr);(work/f'{i:02}-{arm}.json').write_text(p.stdout)
            if p.returncode:results[arm]={'error':p.stderr[-5000:],'exit':p.returncode}
            else:results[arm]=json.loads(p.stdout)
        a,b=results['reference'],results['native'];rec=dict(index=i,reference=a,native=b)
        with (work/'diagnostic.jsonl').open('a') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n')
        if 'error' in a or 'error' in b:print('FAILED',i,a.get('error'),b.get('error'),flush=True);break
        diff=[k for k in a['state'] if a['state'][k]!=b['state'][k]]
        if a['receipts']!=b['receipts']:diff.append('source_receipts')
        print('CONTROL',i,a['action'],'reports',len(b['state']['reports']),'calls',b['calls'],'diff',diff,flush=True)
        if diff:break
    verify(root,archive);verify_source(root/'pinned-tower')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--work',type=pathlib.Path);p.add_argument('--worker',choices=['reference','native']);p.add_argument('--base',type=pathlib.Path);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root,a.archive,a.worker,a.base,a.index),ensure_ascii=False))
    else:run(a.root,a.archive,a.work)
