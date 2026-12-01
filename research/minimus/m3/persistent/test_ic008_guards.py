"""Dispatch replay and source/projection controls on actual frozen/copy states."""
import argparse,contextlib,json,os,pathlib,shutil,sys,tempfile,uuid
from unittest.mock import patch
import knowledge_competition as kc
import knowledge_task as k
import test_ic007 as prior

def run(root,base):
    sys.path.insert(0,str(root))
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.tower_ipseity import TowerIpseity
    from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
    checks=[]
    def check(name,x):assert x,name;checks.append(name)
    def denied(name,fn):
        try:fn()
        except (PermissionError,ValueError,KeyError):checks.append(name)
        else:raise AssertionError(name)
    for index in (0,1):
        for arm in ('intact','lesion','visible'):
            frozen=base/f'ic008-{index}'/arm;before=prior.hashes(frozen)
            with tempfile.TemporaryDirectory() as tmp:
                target=pathlib.Path(tmp)/'copy';shutil.copytree(frozen,target);runtime=SixOrganRuntime.open(target/'state');brain=runtime._port.brain;world=kc.CompetingWorld(target/'world.json')
                with contextlib.closing(brain.store.connect()) as db:pid=db.execute("select id from policy_decisions where trigger='noesis_world_affordance'").fetchone()[0]
                outcome=world.outcome();receipt=kc.dispatch(runtime,world,pid,'calibration-1')
                check(f'{index}/{arm} replay',world.outcome()==outcome and receipt['status']==('already_admitted' if outcome['phase']=='complete' else 'rejected'))
                denied(f'{index}/{arm} different event denied',lambda:kc.dispatch(runtime,world,pid,'different-event'))
                check(f'{index}/{arm} original unchanged',prior.hashes(frozen)==before)
    # New choice from identical recalled checkpoint, actual live dispatch and negatives.
    for index in (0,1):
        frozen=base/f'ic008-{index}'/'recalled-frozen';before=prior.hashes(frozen)
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp)/'copy';shutil.copytree(frozen,target);runtime=SixOrganRuntime.open(target/'state');brain=runtime._port.brain;world=kc.CompetingWorld(target/'world.json')
            with contextlib.closing(brain.store.connect()) as db:rid=db.execute("select id from policy_decisions where trigger='preview_endogenous_recall_v01'").fetchone()[0]
            mid=VirtualWorldEnvironmentPort(runtime,world,authorized=True).observe().memory_id
            projection=kc.recalled_projection(brain,world,rid);check(f'{index} real projection',projection and projection['refs']==[rid])
            check(f'{index} absent recall withheld',kc.recalled_projection(brain,world,'missing') is None)
            denied(f'{index} absent admission denied',lambda:kc.contribution({'content':[]},kc.KEYS[0],projection))
            decision=kc.select(brain,world,mid,rid);pid=decision['policy_decision_id'];foreign=kc.CompetingWorld.create(pathlib.Path(tmp)/'foreign.json','foreign','amber');foreign.cover()
            denied(f'{index} foreign world denied',lambda:kc.dispatch(runtime,foreign,pid,'calibration-1'));check(f'{index} foreign world untouched',foreign.outcome()['action_count']==0)
            with brain.store.transaction() as db:
                row=db.execute('select selected_action,action_scores_json,state_pressure_json from policy_decisions where id=?',(pid,)).fetchone();other=next(x for x in kc.KEYS if x!=row[0]);a=json.loads(row[2]);scores={row[0]:0.,other:1.};a['candidate_final_scores']=scores;db.execute('update policy_decisions set selected_action=?,action_scores_json=?,state_pressure_json=? where id=?',(other,json.dumps(scores),json.dumps(a),pid))
            denied(f'{index} altered selection denied',lambda:kc.dispatch(runtime,world,pid,'calibration-1'));check(f'{index} no effect on invalid decision',world.outcome()['action_count']==0)
            with brain.store.transaction() as db:db.execute('update policy_decisions set selected_action=?,action_scores_json=?,state_pressure_json=? where id=?',(*tuple(row),pid))
            result=kc.dispatch(runtime,world,pid,'calibration-1');check(f'{index} valid fresh effect',result['status']=='admitted' and world.outcome()=={'phase':'complete','action_count':1})
            check(f'{index} original unchanged',prior.hashes(frozen)==before)
    return dict(passed=len(checks),checks=checks)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=pathlib.Path);p.add_argument('base',type=pathlib.Path);a=p.parse_args();print(json.dumps(run(a.root.resolve(),a.base.resolve()),indent=2))
