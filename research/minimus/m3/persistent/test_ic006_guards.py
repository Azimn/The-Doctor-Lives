"""Read-only checks of actual frozen early and developed checkpoints."""
import argparse, hashlib, json, os, pathlib, shutil, sys, tempfile
from unittest.mock import patch
import activation_v4 as v4
import individual_continuity as ic


def hash_tree(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}


def run(root,archive,early,developed):
    ic.verify(root,archive);sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.small_tower import SmallTowerSource
    from doctor_lives.tower_ipseity import TowerIpseity
    from doctor_lives.tower_prospective import _active
    checks=[];facts={}
    def check(name,value):assert value,name;checks.append(name)
    for label,path in [('novel',early),('legacy',developed)]:
        before=hash_tree(path)
        with tempfile.TemporaryDirectory() as tmp:
            target=pathlib.Path(tmp)/'copy';shutil.copytree(path,target)
            brain=PretoriusBrain(target/'state');subject=TowerIpseity(brain);provider=SmallTowerSource(root/'pinned-tower',target/'world.json');counts=dict(candidate=0,reserved=0,reacquired=0,gap=0,reactivation=0,habituation=0)
            goals=_active(brain.store);assert len(goals)==1;g=goals[0];row=next(r for r in brain.store.open_commitments() if r['id']==g['id']);episodes=v4.v2.history_for_goals(brain,provider,[g] if label=='legacy' else [])
            with v4.installed(counts,provider),patch.object(v4.v2,'owned_goals',v4.owned_goals):
                prior=v4.origin_evidence(brain,provider,g,row,subject,episodes);check(label+' authentic typed origin',prior and prior['kind']==(v4.v3.KIND if label=='novel' else 'prior_completed_activity'));facts[label]=prior
                check(label+' rejects foreign epoch',v4.origin_evidence(brain,provider,dict(g,epoch='foreign'),row,subject,episodes) is None)
                if label=='novel':
                    check('novel origin is not a completion',not any(e['mid']==prior['mid'] for e in episodes));check('no invented interruption',v4.owned_goals(brain,provider)==[] and v4.v2.gaps(brain,provider)==[])
                    try:v4.origin_evidence(brain,provider,dict(g,prior_memory_id='unrelated'),row,subject,episodes)
                    except PermissionError:checks.append('novel wrong source rejected')
                    else:raise AssertionError('wrong novel source accepted')
                    with brain.store.transaction() as db:db.execute('UPDATE memories SET external=1 WHERE id=?',(prior['mid'],))
                    try:v4.origin_evidence(brain,provider,g,row,subject,episodes)
                    except PermissionError:checks.append('externalized novel origin rejected')
                    else:raise AssertionError('externalized novel origin accepted')
                else:
                    eligible=v4.owned_goals(brain,provider);check('authentic interruption activates legacy gap',len(eligible)==1 and not eligible[0]['remembered']);q=v4.v2.gaps(brain,provider);check('non-answer-bearing intention cue',len(q)==1 and q[0][2]=='What do I remember of my intention to '+g['description']+'?');facts['legacy_question']=q[0][2];facts['legacy_pressure']=q[0][0]
                    check('wrong legacy source withheld',v4.origin_evidence(brain,provider,dict(g,prior_memory_id='unrelated'),row,subject,episodes) is None)
                    check('missing accomplishment withheld',v4.origin_evidence(brain,provider,g,row,subject,[]) is None)
                    with brain.store.transaction() as db:db.execute('UPDATE memories SET external=1 WHERE id=?',(prior['mid'],))
                    check('externalized legacy origin withheld',v4.owned_goals(brain,provider)==[])
        check(label+' original checkpoint immutable',hash_tree(path)==before)
    ic.verify(root,archive);return dict(passed=len(checks),checks=checks,facts=facts)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--early',type=pathlib.Path,required=True);p.add_argument('--developed',type=pathlib.Path,required=True);a=p.parse_args();print(json.dumps(run(a.root,a.archive,a.early,a.developed),indent=2))
