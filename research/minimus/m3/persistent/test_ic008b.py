"""Actual selected native P4 substitution, followed by original Noesis competition."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,sys
from unittest.mock import patch
import test_ic008 as trial
import test_ic007 as prior
import individual_continuity as ic
HERE=pathlib.Path(__file__).resolve().parent
PINS={'mn_reconstruct.c':'73c4cf7db8d362ec62c3c21fbbb2c8574c0b5f90','mn_reconstruct_adapter.py':'e3c656e8937cf5f6da3be01353b610da66b54875'}
def verify():
    for name,pin in PINS.items():
        b=(HERE/name).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==pin

def worker(root,archive,path,arm,stage,label,epoch):
    if stage=='choice':return trial.worker(root,archive,path,'choice',label,epoch,'intact')
    sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive);verify()
    from doctor_lives import mnemosyne_reconstruction as mn
    from mn_reconstruct_adapter import bind,reconstruct_native
    lib=bind(HERE/'mn_reconstruct.so');original=mn.reconstruct_recollection;calls=[]
    def native(traces,episode,*,config=None):
        result=reconstruct_native(traces,episode,lib,config);expected=original(traces,episode,config=config);assert result==expected,'native candidate mismatch'
        calls.append(result.candidate_id);return result
    if arm=='native':
        with patch.object(mn,'reconstruct_recollection',native):r=prior.worker(root,archive,path,'recall',label,epoch,'base')
    else:r=prior.worker(root,archive,path,'recall',label,epoch,'base')
    assert r['policy']['selected_action']=='recall' and r['recall'] is not None
    assert len(calls)==(1 if arm=='native' else 0)
    return dict(r,native_candidate_ids=calls)

def run(root,archive,base,out):
    ic.verify(root,archive);verify();out.mkdir()
    for i,label in enumerate(trial.LABELS):
        epoch='ic008-'+str(i);frozen=base/epoch/'covered-frozen';before=prior.hashes(frozen);work=out/epoch;work.mkdir();results={}
        for arm in ('reference','native'):
            dest=work/arm;shutil.copytree(frozen,dest);assert prior.hashes(dest)==before
            rows={}
            for stage in ('recall','choice'):
                cmd=[sys.executable,str(HERE/'test_ic008b.py'),'--root',str(root),'--archive',str(archive),'--base',str(dest),'--out',str(out),'--worker',arm,'--stage',stage,'--label',label,'--epoch',epoch]
                p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
                if p.returncode:
                    with (out/'native.jsonl').open('a') as f:f.write(json.dumps(dict(index=i,arm=arm,stage=stage,error=p.stderr))+'\n')
                    raise RuntimeError(p.stderr)
                rows[stage]=json.loads(p.stdout)
            results[arm]=rows
        a,b=results['reference'],results['native'];assert prior.hashes(frozen)==before
        for key in ('source_memory','subject_text','world_fact_created'):assert a['recall']['recall'][key]==b['recall']['recall'][key]
        assert a['choice']['decision']['selected_action']==b['choice']['decision']['selected_action']=='calibrate_'+label
        assert a['choice']['after']==b['choice']['after']=={'phase':'complete','action_count':1}
        for key,v in a['choice']['decision']['action_scores'].items():assert abs(v-b['choice']['decision']['action_scores'][key])<=2e-6+2e-5*abs(v)
        with (out/'native.jsonl').open('a') as f:f.write(json.dumps(dict(index=i,label=label,arms=results),ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
        print(i,label,b['recall']['native_candidate_ids'],b['choice']['decision']['selected_action'],flush=True)
    ic.verify(root,archive);verify()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--base',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--worker',choices=['reference','native']);p.add_argument('--stage',choices=['recall','choice']);p.add_argument('--label');p.add_argument('--epoch');a=p.parse_args()
    if a.worker:print(json.dumps(worker(a.root.resolve(),a.archive.resolve(),a.base.resolve(),a.worker,a.stage,a.label,a.epoch),ensure_ascii=False))
    else:run(a.root.resolve(),a.archive.resolve(),a.base.resolve(),a.out.resolve())
