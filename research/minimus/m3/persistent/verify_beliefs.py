"""IC-010 aggregate validation and small source-bound negative controls."""
import json,sys
from pathlib import Path
from contextlib import closing
from copy import deepcopy
from doctor_lives.tower_ipseity import TowerIpseity
from social_beliefs import BeliefWorld,project,KEYS
from social_knowledge import open_runtime

def verify(root):
    rows=[json.loads(l) for l in (root/'results.jsonl').read_text().splitlines()];assert [r['index'] for r in rows]==list(range(10))
    simple=0;withheld=0;changed=0
    for r in rows:
        a,b,c=[r['arms'][k] for k in ('intact','withheld','restored')]
        assert a['selected']==c['selected']==r['expected'] and a['scores']==c['scores']
        assert b['selected']=='ask_assignment' and len(set(b['scores'].values()))==1
        assert all(v['cold'] and v['replay'] for v in r['arms'].values()) and r['checkpoint_unchanged']
        # Direct rule baseline using same admitted projection, not hidden world label.
        model=a['appraisals'][KEYS[0]]['audit'];direct={'agreement':'continue_assignment','disagreement':'clarify_assignment','uncertain':'ask_assignment'}[model['relation']]
        simple+=direct==r['expected'];withheld+=b['selected']==r['expected'];changed+=a['selected']!=b['selected']
        assert sum(v['pressure'] for v in a['appraisals'].values())==.1
        assert sum(v['pressure'] for v in b['appraisals'].values())==0
    assert len(rows[4]['arms']['intact']['appraisals'][KEYS[0]]['audit']['partner_report']['superseded_sources'])==1
    assert len(rows[5]['arms']['intact']['appraisals'][KEYS[0]]['audit']['partner_report']['superseded_sources'])==1
    for i,side,status in [(6,'partner_report','contested'),(7,'partner_report','unknown'),(8,'own','unknown'),(9,'own','contested')]:
        assert rows[i]['arms']['intact']['appraisals'][KEYS[0]]['audit'][side]['status']==status
    # Reuse actual committed deliberation from revised-belief trial; no synthetic memories minted.
    p=root/'run/4-intact';w=BeliefWorld(p/'world.json');brain=open_runtime(p/'brain',w)._port.brain
    with closing(brain.store.connect()) as db:row=db.execute("SELECT state_pressure_json FROM policy_decisions WHERE trigger='noesis_world_affordance'").fetchone()
    key=json.loads(row[0])['ipseity']['admission_key'];entry=next(e for e in TowerIpseity(brain).verify_history() if e['key']==key)
    before=brain.store.digest();model=project(brain,w,entry);assert model['relation']=='agreement'
    checks=[]
    altered=deepcopy(entry);altered['content']=[e for e in altered['content'] if e['organ']!='Sensus']
    try:project(brain,w,altered)
    except PermissionError:checks.append('missing_partner')
    else:raise AssertionError('missing partner accepted')
    altered=deepcopy(entry);r=next(e for e in altered['content'] if e['source_refs']==model['partner_report']['active_sources']);r['text']=r['text'].replace('amber','cobalt')
    try:project(brain,w,altered)
    except PermissionError:checks.append('modified_report')
    else:raise AssertionError('modified report accepted')
    altered=deepcopy(entry);r=next(e for e in altered['content'] if e['source_refs']==model['partner_report']['active_sources']);altered['content'].append(deepcopy(r));assert project(brain,w,altered)==model;checks.append('duplicate_source_no_double_count')
    altered=deepcopy(entry);r=next(e for e in altered['content'] if e['source_refs']==model['partner_report']['active_sources']);r['external']=True;assert project(brain,w,altered)['relation']=='disagreement';checks.append('external_projection_excluded')
    assert brain.store.digest()==before
    return dict(scenarios=10,arms=30,intact=10,restored=10,withheld=withheld,changed=changed,direct_rule=simple,replay=30,reopen=30,checkpoint_unchanged=10,guards=checks)
if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1])),indent=2))
