"""Actual selected P4 and original subject admission on matched covered checkpoints."""
import argparse,contextlib,json,os,pathlib,shutil,sqlite3,subprocess,sys
import individual_continuity as ic
import test_ic007 as prior
import test_ic008 as trial
import test_ic008b as p4
import ipseity_adapter as adapter
HERE=pathlib.Path(__file__).resolve().parent

def state(path):
    from doctor_lives.tower_ipseity import verify_subject_history,HEAD,TAIL,RECORD
    with contextlib.closing(sqlite3.connect(path/'state'/'brain.sqlite3')) as db:
        db.row_factory=sqlite3.Row;assert db.execute('pragma integrity_check').fetchone()[0]=='ok';history=verify_subject_history(db)
        meta={r[0]:r[1] for r in db.execute("SELECT key,value FROM meta WHERE key LIKE ? OR key IN (?,?,?,?) ORDER BY key",(RECORD+'%',HEAD,TAIL,'tick','state_version'))}
    return dict(history=history,meta=meta)
def worker(root,archive,path,arm,stage,label,epoch,lib):
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive);counts=dict(append=0)
    with adapter.installed(lib,counts) if arm=='native' else contextlib.nullcontext():
        r=p4.worker(root,archive,path,arm,stage,label,epoch)
    return dict(result=r,counts=counts,state=state(path))
def run(root,archive,base,out,lib):
    ic.verify(root,archive);p4.verify();out.mkdir();journal=out/'pairs.jsonl'
    for i,label in enumerate(trial.LABELS):
        epoch='ic008-'+str(i);frozen=base/epoch/'covered-frozen';before=prior.hashes(frozen);work=out/epoch;work.mkdir();results={}
        for arm in ('reference','native'):
            dest=work/arm;shutil.copytree(frozen,dest);assert prior.hashes(dest)==before;rows={}
            for stage in ('recall','choice'):
                cmd=[sys.executable,str(HERE/'test_ipn01.py'),'--root',str(root),'--archive',str(archive),'--base',str(dest),'--out',str(out),'--lib',str(lib),'--worker',arm,'--stage',stage,'--label',label,'--epoch',epoch]
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
                if p.returncode:
                    with journal.open('a') as f:f.write(json.dumps(dict(index=i,arm=arm,stage=stage,error=p.stderr))+'\n')
                    raise RuntimeError(p.stderr)
                rows[stage]=json.loads(p.stdout)
            results[arm]=rows
        a,b=results['reference'],results['native'];assert prior.hashes(frozen)==before
        for stage in ('recall','choice'):
            assert a[stage]['state']==b[stage]['state'],(i,stage,'canonical history/revision mismatch')
            assert b[stage]['counts']['append']>0
        assert len(b['recall']['result']['native_candidate_ids'])==1
        for key in ('source_memory','subject_text','world_fact_created'):assert a['recall']['result']['recall'][key]==b['recall']['result']['recall'][key]
        x,y=a['choice']['result'],b['choice']['result'];assert x['decision']['selected_action']==y['decision']['selected_action']=='calibrate_'+label;assert x['decision']['action_scores']==y['decision']['action_scores'];assert x['after']==y['after']=={'phase':'complete','action_count':1}
        with journal.open('a') as f:f.write(json.dumps(dict(index=i,label=label,arms=results),ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
        print(i,label,b['recall']['counts'],b['choice']['counts'],y['decision']['selected_action'],flush=True)
    ic.verify(root,archive);p4.verify()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--base',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--lib',type=pathlib.Path,required=True);p.add_argument('--worker',choices=['reference','native']);p.add_argument('--stage',choices=['recall','choice']);p.add_argument('--label');p.add_argument('--epoch');a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root,a.archive,a.base,a.worker,a.stage,a.label,a.epoch,a.lib),ensure_ascii=False))
    else:run(a.root,a.archive,a.base,a.out,a.lib)
