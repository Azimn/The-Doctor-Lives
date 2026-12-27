"""Read-only originals; malformed evidence controls on disposable copies."""
import argparse,contextlib,json,pathlib,shutil,sys,tempfile
import knowledge_task as k
from test_ic007 import hashes

def run(root,checkpoint):
    sys.path.insert(0,str(root))
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.tower_ipseity import RECORD
    from doctor_lives.mnemosyne_reconstruction import RECALL_PREFIX,PREFIX
    before=hashes(checkpoint);checks={}
    def check(name,ok):assert ok,name;checks[name]=True
    check('omitted detail blocked',k.extracted('I recall a specimen.') is None)
    check('both labels blocked',k.extracted('The amber specimen is assigned to this trial. The cobalt specimen is assigned to this trial.') is None)
    check('label alone blocked',k.extracted('amber') is None)
    check('exact single recovered detail',k.extracted('I see that the cobalt specimen is assigned to this trial.')=='cobalt')
    for case in ('valid','wrong_source','external_origin','foreign_epoch','stale','nonselected','missing_admission','no_trace','world_fact','wrong_question','wrong_label'):
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp)/'copy';shutil.copytree(checkpoint,target);brain=SixOrganRuntime.open(target/'state')._port.brain;world=k.SpecimenWorld(target/'world.json');store=brain.store
            task=k.load_task(brain,world);assert task
            with store.transaction() as db:
                row=db.execute("SELECT id,tick,state_pressure_json FROM policy_decisions WHERE trigger='preview_endogenous_recall_v01' ORDER BY rowid DESC LIMIT 1").fetchone();rid=row[0];audit=json.loads(row[2]);r=json.loads(store.meta(RECALL_PREFIX+rid))
                if case=='wrong_source':r['source_memory']=task['covered'];store.set_meta(RECALL_PREFIX+rid,k.stable(r),db)
                if case=='external_origin':db.execute('UPDATE memories SET external=1 WHERE id=?',(task['origin'],))
                if case=='foreign_epoch':task['epoch']='foreign';store.set_meta(k.TASK,k.stable(dict(payload=task,sha256=k.digest(task))),db)
                if case=='stale':db.execute('UPDATE policy_decisions SET tick=? WHERE id=?',(row[1]-1,rid))
                if case=='nonselected':db.execute("UPDATE policy_decisions SET selected_action='continue' WHERE id=?",(rid,))
                if case=='missing_admission':db.execute('DELETE FROM meta WHERE key=?',(RECORD+'recollection:'+rid,))
                if case=='no_trace':db.execute('DELETE FROM meta WHERE key=?',(PREFIX+task['origin'],))
                if case=='world_fact':r['world_fact_created']=True;store.set_meta(RECALL_PREFIX+rid,k.stable(r),db)
                if case=='wrong_question':audit['question_sha256']='0'*64;db.execute('UPDATE policy_decisions SET state_pressure_json=? WHERE id=?',(k.stable(audit),rid))
            if case=='wrong_label':
                label=k.recover_choice(brain,world,rid);assert label in k.LABELS;other=next(x for x in k.LABELS if x!=label);receipt=world.act('calibrate',event_id='wrong',specimen=other);check('provider rejects wrong specimen',not receipt.successful and world.verify_receipt(receipt) and world.outcome()['phase']=='covered');continue
            try:choice=k.recover_choice(brain,world,rid)
            except (ValueError,PermissionError,RuntimeError,KeyError):choice=None
            if case=='valid':check('actual recovered detail',choice in k.LABELS)
            else:check(case+' rejected',choice is None and world.outcome()['action_count']==0)
    check('original unchanged',hashes(checkpoint)==before);return dict(passed=len(checks),checks=checks)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=pathlib.Path);p.add_argument('checkpoint',type=pathlib.Path);a=p.parse_args();print(json.dumps(run(a.root,a.checkpoint),indent=2))
