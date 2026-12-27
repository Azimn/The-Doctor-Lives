"""Validate final trial summaries and source-bound projection guards."""
import json,sys
from pathlib import Path
from contextlib import closing
from copy import deepcopy
from doctor_lives.tower_ipseity import TowerIpseity
from social_knowledge import open_runtime
from social_integration import World,projection,comparator

root=Path(sys.argv[1]);compare=comparator(sys.argv[2])
rows=[json.loads(line) for p in ('final0123.jsonl','final4567.jsonl') for line in (root/p).read_text().splitlines()]
assert [r['index'] for r in rows]==list(range(8))
intact=restored=withheld=rule=changed=reopens=0
for r in rows:
    a,b,c=(r['arms'][n] for n in ('intact','withheld','restored'))
    assert a['scores']==c['scores'] and a['selected']==c['selected']==r['expected']
    assert r['checkpoint_unchanged'] and all(v['replay'] and v['reopen'] for v in r['arms'].values())
    assert sum(v['pressure'] for v in a['appraisals'].values())==.1 and all(v['pressure']==0 for v in b['appraisals'].values())
    model=a['appraisals']['ask']['model'];direct='defer' if r['competing'] else {'agreement':'continue','disagreement':'clarify','uncertain':'ask'}[model['relation']]
    intact+=a['selected']==r['expected'];restored+=c['selected']==r['expected'];withheld+=b['selected']==r['expected'];rule+=direct==r['expected'];changed+=a['selected']!=b['selected'];reopens+=3
assert rows[2]['arms']['intact']['appraisals']['ask']['model']['peer']['status']=='contested'
for i in (3,4,7):assert rows[i]['arms']['intact']['appraisals']['ask']['model']['peer']['status']=='unknown'
assert rows[5]['arms']['intact']['appraisals']['clarify']['pressure']==.1
p=root/'final/0-intact';w=World(p/'world.json');brain=open_runtime(p/'brain',w)._port.brain
with closing(brain.store.connect()) as db:row=db.execute("SELECT state_pressure_json FROM policy_decisions WHERE trigger='noesis_world_affordance'").fetchone()
audit=json.loads(row[0]);mid=audit['observation_memory_id'];entry=next(e for e in TowerIpseity(brain).verify_history() if e['key']==audit['ipseity']['admission_key']);before=brain.store.digest();model=projection(brain,w,entry,mid,compare);assert model['relation']=='agreement'
guards=[]
def reject(fn,name):
    try:fn()
    except PermissionError:guards.append(name)
    else:raise AssertionError(name)
copy=deepcopy(entry);copy['content']=[e for e in copy['content'] if e['organ']!='Sensus'];reject(lambda:projection(brain,w,copy,mid,compare),'missing_current_perception')
copy=deepcopy(entry);report=next(e for e in copy['content'] if e['source_refs']==list(model['peer']['sources']));report['text']=report['text'].replace('locked','unlocked');reject(lambda:projection(brain,w,copy,mid,compare),'changed_recollection')
reject(lambda:projection(brain,w,entry,model['peer']['sources'][0],compare),'wrong_current_memory')
copy=deepcopy(entry);report=next(e for e in copy['content'] if e['source_refs']==list(model['peer']['sources']));copy['content'].append(deepcopy(report));assert projection(brain,w,copy,mid,compare)==model;guards.append('duplicate_source')
assert brain.store.digest()==before
print(json.dumps(dict(scenarios=8,arms=24,intact=intact,restored=restored,withheld=withheld,rule_baseline=rule,changed_choices=changed,reopened=reopens,replayed=24,unchanged_checkpoints=8,guards=guards),indent=2))
