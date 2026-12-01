"""Four paired ordinary Tower opportunities, native subject append only."""
import argparse,contextlib,json,os,pathlib,shutil,sqlite3,subprocess,sys,uuid
from unittest.mock import patch
import individual_continuity as ic
import ipseity_adapter as adapter
from test_ic007 import hashes
from test_ipn01 import state
HERE=pathlib.Path(__file__).resolve()
def worker(root,archive,path,arm,index,lib):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive);counts=dict(append=0)
    ids=(uuid.UUID(int=(index+1)*100000+n+1) for n in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),(adapter.installed(lib,counts) if arm=='native' else contextlib.nullcontext()):r=ic.worker(root,archive,path,'pulse')
    with contextlib.closing(sqlite3.connect(path/'state'/'brain.sqlite3')) as db:
        scores=list(db.execute('SELECT id,base_action_scores_json,action_scores_json FROM policy_decisions ORDER BY rowid'))
    return dict(result=r,state=state(path),scores=scores,counts=counts)
def run(root,archive,out,lib):
    ic.verify(root,archive);sys.path.insert(0,str(root));from doctor_lives.small_tower import verify_source
    out.mkdir();base=out/'base';base.mkdir();ic.worker(root,archive,base,'init');before=hashes(base)
    for arm in ('reference','native'):shutil.copytree(base,out/arm);assert hashes(out/arm)==before
    for i in range(1,5):
        results={}
        for arm in ('reference','native'):
            cmd=[sys.executable,str(HERE),'--root',str(root),'--archive',str(archive),'--out',str(out/arm),'--lib',str(lib),'--worker',arm,'--index',str(i)]
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
            if p.returncode:
                with (out/'tower.jsonl').open('a') as f:f.write(json.dumps(dict(index=i,arm=arm,error=p.stderr))+'\n')
                raise RuntimeError(p.stderr)
            results[arm]=json.loads(p.stdout)
        a,b=results['reference'],results['native'];assert a['state']==b['state'] and a['scores']==b['scores'];assert a['result']['pulse']['choice']==b['result']['pulse']['choice'];assert a['result']['pulse']['source_receipt']==b['result']['pulse']['source_receipt'];assert b['counts']['append']>0
        with (out/'tower.jsonl').open('a') as f:f.write(json.dumps(dict(index=i,arms=results),ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
        print(i,a['result']['pulse']['choice'],b['counts'],flush=True)
    for arm in ('reference','native'):ic.worker(root,archive,out/arm,'revoke')
    assert hashes(base)==before;ic.verify(root,archive);verify_source(root/'pinned-tower')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,required=True);p.add_argument('--worker',choices=['reference','native']);p.add_argument('--index',type=int);a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root,a.archive,a.out,a.worker,a.index,a.lib),ensure_ascii=False))
    else:run(a.root,a.archive,a.out,a.lib)
