"""Separate cold knowledge pair after fixed ordinary-life trial; no resumed partial arm."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,sys
import individual_continuity as ic
from test_ic007 import hashes
HERE=pathlib.Path(__file__).resolve().parent

def run(a):
    ic.verify(a.root,a.archive);a.out.mkdir();frozen=a.out/'covered';frozen.mkdir()
    def invoke(path,stage,arm='reference'):
        cmd=[sys.executable,str(HERE/'test_ipn02.py'),'--root',str(a.root),'--archive',str(a.archive),'--lib',str(a.lib),'--worker','--work',str(path),'--stage',stage,'--arm',arm,'--label',a.label,'--epoch','ipn02-'+a.label]
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=180);(a.out/(arm+'-'+stage+'.stderr')).write_text(p.stderr)
        if p.returncode:raise RuntimeError(p.stderr)
        r=json.loads(p.stdout);(a.out/(arm+'-'+stage+'.json')).write_text(json.dumps(r,ensure_ascii=False)+'\n');return r
    invoke(frozen,'init');invoke(frozen,'cover');before=hashes(frozen);pair={}
    for arm in ('reference','native'):
        dest=a.out/arm;shutil.copytree(frozen,dest);assert hashes(dest)==before
        pair[arm]={stage:invoke(dest,stage,arm) for stage in ('recall','choice')}
    x,y=pair.values()
    for stage in ('recall','choice'):assert x[stage]['state']==y[stage]['state'] and x[stage]['scores']==y[stage]['scores']
    assert y['recall']['counts']['grant_issue']==y['recall']['counts']['grant_take']==y['recall']['counts']['grant_match']==2
    assert x['recall']['result']['policy']['selected_action']==y['recall']['result']['policy']['selected_action']=='recall'
    for key in ('source_memory','subject_text','world_fact_created'):assert x['recall']['result']['recall'][key]==y['recall']['result']['recall'][key]
    assert x['choice']['result']['decision']['selected_action']==y['choice']['result']['decision']['selected_action']=='calibrate_'+a.label
    assert x['choice']['result']['after']==y['choice']['result']['after']=={'phase':'complete','action_count':1}
    assert hashes(frozen)==before;ic.verify(a.root,a.archive)
    report=dict(label=a.label,arms=pair,frozen_unchanged=True);(a.out/'report.json').write_text(json.dumps(report,ensure_ascii=False)+'\n');print(a.label,y['recall']['counts'],y['choice']['counts'])
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('root','archive','lib','out'):p.add_argument('--'+key,type=pathlib.Path,required=True)
    p.add_argument('--label',choices=['amber','cobalt'],required=True);a=p.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,pathlib.Path):setattr(a,k,v.resolve())
    run(a)
