"""Cold-process IC-005 acquisition comparison using IC-001's verified host."""
import argparse, contextlib, json, os, pathlib, shutil, subprocess, sys, uuid
from unittest.mock import patch
import individual_continuity as ic
from activation_v3 import installed, deferred_target
HERE=pathlib.Path(__file__).resolve()

def guards():
    a='move_garden';base={a:.03,'read':.025,'tea':.025,'eat':.029}
    cases=[(a,'kitchen',base,[],0,'read'),(a,'kitchen',base,['read'],0,'tea'),(a,'kitchen',base,['read','tea'],0,None),(a,'kitchen',base,[],3,None),('read','kitchen',base,[],0,None),(a,'garden',base,[],0,None),(a,'kitchen',{a:.03,'read':.009},[],0,None),(a,'kitchen',{a:.03,'read':0},[],0,None),(a,'kitchen',{a:.03,'read':.031},[],0,None),(a,'kitchen',{a:.03,'read':float('nan')},[],0,None),(a,'kitchen',{a:.03,'eat':.029},[],0,None),(a,'kitchen',{a:.03,'read':.01},[],0,'read'),(a,'kitchen',{a:.03,'read':.02},[],2,'read')]
    for selected,room,scores,blocked,count,expected in cases:assert deferred_target(selected,room,scores,blocked,count)==expected,(scores,expected)
    return len(cases)

def worker(root,archive,work,arm,index,op):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)
    if op=='init':return ic.worker(root,archive,work,'init')
    if op=='revoke':return ic.worker(root,archive,work,'revoke')
    counts=dict(candidate=0,reserved=0,reacquired=0)
    ids=(uuid.UUID(int=(index+1)*100000+n+1) for n in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),(installed(counts) if arm=='first' else contextlib.nullcontext()):
        row=ic.worker(root,archive,work,'pulse')
    return dict(row,activation=counts)

def run(root,archive,work,count):
    ic.verify(root,archive);print('guards',guards(),flush=True)
    journal=work/'journal.jsonl'
    def append(r):
        with journal.open('a') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    def start(arm,index,op,where):
        return subprocess.Popen([sys.executable,str(HERE),'--root',str(root),'--archive',str(archive),'--work',str(where),'--arm',arm,'--index',str(index),'--worker',op],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    def finish(p):
        out,err=p.communicate();assert p.returncode==0,err;return json.loads(out)
    if not work.exists():
        work.mkdir();base=work/'base';base.mkdir();r=finish(start('reference',0,'init',base));append(dict(kind='init',**r))
        for a in ['reference','first']:shutil.copytree(base,work/a)
    rows=[json.loads(x) for x in journal.read_text().splitlines()];done=sum(r['kind']=='pair' for r in rows)
    assert rows[0]['kind']=='init' and not any(r['kind']=='error' for r in rows) and not any(r['kind']=='revoke' for r in rows)
    for i in range(done,min(24,done+count)):
        procs={a:start(a,i+1,'pulse',work/a) for a in ['reference','first']};pair={}
        try:
            for a,p in procs.items():pair[a]=finish(p)
        except BaseException as e:
            for p in procs.values():
                if p.poll() is None:p.terminate();p.communicate()
            append(dict(kind='error',index=i+1,error=str(e),completed=pair));raise
        append(dict(kind='pair',index=i+1,**pair));print(i+1,[(a,r['pulse']['choice'],r['activation'],[(g['origin']['target'],g['status']) for g in r['goals']]) for a,r in pair.items()],flush=True)
        assert not any(r['pulse']['source_receipt']['deceased'] for r in pair.values())
    if done+count>=24:
        for a in ['reference','first']:append(dict(kind='revoke',arm=a,**finish(start(a,25,'revoke',work/a))))
    ic.verify(root,archive)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--work',type=pathlib.Path,required=True);p.add_argument('--count',type=int,default=24);p.add_argument('--worker',choices=['init','pulse','revoke']);p.add_argument('--arm',default='reference');p.add_argument('--index',type=int,default=0);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root.resolve(),a.archive.resolve(),a.work.resolve(),a.arm,a.index,a.worker),ensure_ascii=False))
    else:run(a.root.resolve(),a.archive.resolve(),a.work.resolve(),a.count)
