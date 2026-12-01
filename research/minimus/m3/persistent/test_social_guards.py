"""IC-009 aggregate and source/replay controls on disposable copied fixtures."""
import json,shutil,sys,tempfile
from pathlib import Path
from social_knowledge import SocialWorld,open_runtime,verify_memory,select,dispatch,contribution,KEYS
from doctor_lives.tower_ipseity import TowerIpseity
from contextlib import closing

def reject(f):
    try:f()
    except (PermissionError,ValueError,IndexError):return
    raise AssertionError('expected rejection')

def run(root):
    rows=[json.loads(x) for x in (root/'results.jsonl').read_text().splitlines()];assert len(rows)==6
    for r in rows[:4]:
        a,b,c=(r['arms'][k] for k in ('intact','withheld','restored'))
        assert a['alignment'] is True and c['alignment'] is True and a['scores']==c['scores']
        assert b['scores'][KEYS[0]]==b['scores'][KEYS[1]] and b['selected']==KEYS[0]
        assert sum(v['pressure'] for v in a['appraisals'].values())==.1
        assert sum(v['pressure'] for v in b['appraisals'].values())==0
    assert sum(r['arms']['withheld']['alignment'] for r in rows[:4])==2
    for r in rows[4:]:
        a=r['arms']['intact'];assert all(v['pressure']==0 for v in a['appraisals'].values())
    assert rows[4]['arms']['intact']['appraisals'][KEYS[0]]['audit']['sources']==[]
    assert rows[5]['arms']['intact']['appraisals'][KEYS[0]]['audit']['topics']==['books','music']
    checks=[]
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'case';shutil.copytree(root/'run/base1',p);world=SocialWorld(p/'world.json');rt=open_runtime(p/'brain',world);brain=rt._port.brain
        mid=next(m['id'] for m in brain.store.memories(False) if m['source'].endswith(':observation:present'))
        pm=next(m['id'] for m in brain.store.memories(False) if m['source'].endswith(':observation:prior-0'))
        reject(lambda:verify_memory(brain,world,pm,world.prior(1)));checks.append('wrong_receipt')
        reject(lambda:verify_memory(brain,world,mid,world.prior(0)));checks.append('wrong_observation')
        fake=dict(content=[dict(organ='Sensus',mode='percept',text=world.present().first_person),dict(organ='Mnemosyne',mode='recollection',text=world.prior(0).first_person,external=False,source_refs=[mid])]);assert contribution(brain,world,fake,KEYS[1],False)[0]==0;checks.append('wrong_memory_reference')
        reject(lambda:contribution(brain,world,dict(content=[]),KEYS[1],False));checks.append('missing_partner')
        d=select(brain,world,mid);pid=d['policy_decision_id'];before=brain.store.digest()
        other=SocialWorld(root/'run/base0/world.json');reject(lambda:dispatch(rt,other,pid));assert brain.store.digest()==before and not world._state['actions'];checks.append('foreign_epoch')
        with brain.store.transaction() as db:brain.store.advance_tick(db)
        reject(lambda:dispatch(rt,world,pid));assert not world._state['actions'];checks.append('stale_decision')
    for r in rows:
        for arm in r['arms']:
            p=root/'run'/f"{r['index']}-{arm}";w=SocialWorld(p/'world.json');rt=open_runtime(p/'brain',w);b=rt._port.brain
            with closing(b.store.connect()) as db:assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            assert TowerIpseity(b).verify_history() and len(w._state['actions'])==1
    return dict(aggregate_pass=True,guard_checks=checks,cold_reopen_integrity=14)

if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),indent=2))
