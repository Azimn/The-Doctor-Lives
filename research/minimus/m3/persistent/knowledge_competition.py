"""IC-008: provider-scoped adaptation of the original situated selector.
No action selected here by a recall translator; the original Noesis argmax owns it.
"""
from contextlib import closing
import hashlib, inspect, json, textwrap
from unittest.mock import patch
import knowledge_task as task

WEIGHT=.10
KEYS=('calibrate_amber','calibrate_cobalt')
PIN_SELECT='cca88920ef90f0b3e609f5a674cfc5b36899bd0d'
PIN_SUBJECT='ccc6f4a00578034fe301dc1b09accad8896b795d'

class CompetingWorld(task.SpecimenWorld):
    """Independent simulated authority, two equally feasible typed operations."""
    def offers(self):
        if self.outcome()['phase'] not in ('visible','covered'):return ()
        return tuple(dict(key=k,text='I could calibrate the '+k.split('_')[1]+' specimen.') for k in KEYS)
    def act(self,op,*,event_id,**args):
        if op not in KEYS or args:raise PermissionError('unknown offered operation')
        label=op.split('_')[1];prior=self._state['actions'].get(event_id)
        if prior:
            if prior['label']!=label:raise PermissionError('conflicting physical replay')
            return self._action_receipt(event_id,prior)
        if op not in {o['key'] for o in self.offers()}:raise PermissionError('operation unavailable')
        row=dict(label=label,successful=label==self._state['assignment']);self._state['actions'][event_id]=row
        if row['successful']:self._state['phase']='complete'
        self._save();return self._action_receipt(event_id,row)
    def _action_receipt(self,event,row):
        return self._receipt('action',event,'I calibrated the '+row['label']+' specimen.' if row['successful'] else 'I could not calibrate that specimen.','calibrate_'+row['label'],row['successful'])


def replace_once(src,needle,replacement):
    if src.count(needle)!=1:raise RuntimeError('pinned source drift: '+needle)
    return src.replace(needle,replacement)


def checked_source(fn,pin):
    from pathlib import Path
    b=Path(inspect.getsourcefile(fn)).read_bytes()
    if hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()!=pin:raise RuntimeError('unreviewed reference source')
    return textwrap.dedent(inspect.getsource(fn))


def recalled_projection(brain,world,rid):
    """Reuse exact IC-007 receipt/lineage validation, return only admitted text.
    No extracted label, action name, or access to the hidden assignment here.
    """
    src=checked_source(task.recover_choice,'0d278a7a52fd197842fb14a5123cc4fe09aa6734')
    src=replace_once(src,"return None if withhold else extracted(entry['content'][0]['text'])","return None if withhold else dict(text=entry['content'][0]['text'],refs=[rid],organ='Mnemosyne',mode='recollection')")
    ns=dict(task.recover_choice.__globals__);exec(compile(src,'<IC008 original validated recall projection>','exec'),ns)
    return ns['recover_choice'](brain,world,rid)


def current_percept(brain,world,mid,receipt=None):
    from doctor_lives.tower_ipseity import TowerIpseity,RECORD
    row=brain.store.get_memory(mid);receipt=receipt or world.observe();history={e['key']:e for e in TowerIpseity(brain).verify_history()};entry=history.get(RECORD+'acquisition:'+mid)
    source=task.PREFIX+world.world_epoch+':observation:'+receipt.event_id
    if not row or not entry or not row['active'] or row['external'] or row['evidence_class']!='lived_runtime_memory' or row['source']!=source or row['text']!=receipt.first_person or not world.verify_receipt(receipt) or entry['phase']!='acquisition' or not any(e['organ']=='Sensus' and e['mode']=='percept' and e['text']==row['text'] and e['source_refs']==[mid,row['source_event_id']] and e['attribution']=='lived' and e['external'] is True for e in entry['content']):raise PermissionError('unverified current specimen perception')
    return row


def contribution(admission,key,projection):
    """A bounded appraisal of each offer; no new decision or factual assertion."""
    if projection is None:return 0.
    matches=[e for e in admission['content'] if e['organ']==projection['organ'] and e['mode']==projection['mode'] and e['text']==projection['text'] and e['source_refs']==projection['refs'] and not e['external']]
    if len(matches)!=1:raise PermissionError('missing or duplicated admitted knowledge')
    label=task.extracted(matches[0]['text'])
    return WEIGHT if label and key=='calibrate_'+label else 0.


def select(brain,world,mid,rid=None,*,withhold=False,visible=False):
    from doctor_lives import noesis_situated_choice as choice
    from doctor_lives.tower_ipseity import TowerIpseity,ownership_required
    if type(world) is not CompetingWorld or not ownership_required(brain):raise PermissionError('research provider and original subject required')
    row=current_percept(brain,world,mid);subject=TowerIpseity(brain)
    if visible:
        if world.outcome()['phase']!='visible' or rid is not None or withhold:raise PermissionError('invalid visible-note control')
        projection=dict(text=row['text'],refs=[mid],organ='Sensus',mode='percept')
    else:
        if not task.load_task(brain,world):raise PermissionError('no authenticated covered-note task')
        projection=None if withhold or rid is None else recalled_projection(brain,world,rid)
    # No raw assignment, label, or recommended action crosses the boundary.
    # Adapt only source-specific guards and unavailable Tower-only appraisals.
    capture=checked_source(TowerIpseity.capture,PIN_SUBJECT)
    capture=replace_once(capture,'virtual-world:small-tower:',task.PREFIX)
    capture=replace_once(capture,'    frame=self.frame(events)',"    if _projection and _projection['organ']=='Mnemosyne':\n        add('Mnemosyne',_projection['text'],PhenomenalMode.RECOLLECTION,tuple(_projection['refs']),SubjectiveSourceKind.SELF_OBSERVED)\n    frame=self.frame(events)")
    ns=dict(TowerIpseity.capture.__globals__,_projection=projection);exec(compile(capture,'<IC008 provider-scoped capture>','exec'),ns)
    src=checked_source(choice.select_world_affordance,PIN_SELECT)
    src=replace_once(src,'virtual-world:small-tower:',task.PREFIX)
    for module in ('tower_development','tower_procedure','tower_prospective'):
        needle='    if tower_provider is not None:\n        from .'+module
        src=replace_once(src,needle,'    if tower_provider is not None and not _specimen_fixture:\n        from .'+module)
    src=replace_once(src,'        local[key] = {"tendency": tendency, "cue": cue,','        knowledge = _knowledge(admission,key,_projection)\n        scores[key] += knowledge\n        local[key] = {"knowledge_pressure":knowledge, "tendency": tendency, "cue": cue,')
    src=replace_once(src,'                "candidate_base_scores": base,','                "specimen_knowledge": {"projection": _projection, "weight": _weight, "motor_authority": False, "world_fact_created": False, "tower_only_appraisals": "not_applicable"},\n                "candidate_base_scores": base,')
    ss=dict(choice.select_world_affordance.__globals__,_projection=projection,_knowledge=contribution,_weight=WEIGHT,_specimen_fixture=True)
    exec(compile(src,'<IC008 original situated Noesis competition>','exec'),ss)
    offers=world.offers();assert tuple(o['key'] for o in offers)==KEYS
    with patch.object(TowerIpseity,'capture',ns['capture']):
        return ss['select_world_affordance'](brain,observation_memory_id=mid,observation_source=row['source'],narrative=(row['text'],),offers=offers,affordance_map=dict.fromkeys(KEYS,'explore'),regulatory_pressure={},tower_provider=world,subject=subject)


def dispatch(runtime,world,policy_id,event_id):
    """Dispatch only one exact operation from the original owned decision."""
    from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
    from doctor_lives.tower_ipseity import TowerIpseity,RECORD
    if type(world) is not CompetingWorld or event_id!='calibration-1':raise PermissionError('invalid fixture dispatch identity')
    brain=runtime._port.brain
    with closing(brain.store.connect()) as db:
        p=db.execute('SELECT * FROM policy_decisions WHERE id=?',(policy_id,)).fetchone()
        thought=db.execute('SELECT id,text FROM thoughts WHERE generated_by=?',('noesis_world_affordance:'+policy_id,)).fetchone()
    if not p or not thought or p['trigger']!='noesis_world_affordance':raise PermissionError('no situated decision')
    audit=json.loads(p['state_pressure_json']);scores=json.loads(p['action_scores_json']);action=p['selected_action'];mid=audit['observation_memory_id'];hist={e['key']:e for e in TowerIpseity(brain).verify_history()};decision=hist.get(RECORD+'decision:'+policy_id);admission=hist.get(audit['ipseity']['admission_key'])
    if (audit['selector_authority']!='original_noesis' or audit['physical_authority']!='none' or audit['candidate_final_scores']!=scores or set(scores)!=set(KEYS) or action!=max(sorted(scores),key=scores.get) or thought['text']!='I intend to calibrate the '+action.split('_')[1]+' specimen.' or not decision or not admission or decision['sequence']<=admission['sequence'] or admission['sha256']!=audit['ipseity']['admission_sha256'] or not any(e['organ']=='Noesis' and e['mode']=='intention' and e['text']==thought['text'] and e['source_refs']==[policy_id,thought['id']] and not e['external'] for e in decision['content'])):raise PermissionError('invalid original selected action')
    if any(not any(e['organ']=='Corpus' and e['mode']=='expectation' and e['text']=='I could calibrate the '+k.split('_')[1]+' specimen.' and e['source_refs']==[mid] for e in admission['content']) for k in KEYS):raise PermissionError('missing original offers')
    count=world.outcome()['action_count'];prior=world._state['actions'].get(event_id)
    if count==0:
        if p['tick']!=brain.store.tick:raise PermissionError('stale decision')
        current_percept(brain,world,mid)
        if action not in {o['key'] for o in world.offers()}:raise PermissionError('unavailable operation')
    else:
        if count!=1 or not prior or prior['label']!=action.split('_')[1]:raise PermissionError('conflicting dispatch replay')
        row=brain.store.get_memory(mid)
        if not row:raise PermissionError('missing source perception')
        original=world.note() if row['source'].endswith(':assignment-note') else world.covered()
        current_percept(brain,world,mid,original)
    port=VirtualWorldEnvironmentPort(runtime,world,authorized=True)
    try:feedback=port.act(action,event_id=event_id)
    except PermissionError:
        row=world._state['actions'].get(event_id)
        if not row or row['successful'] or row['label']!=action.split('_')[1] or not world.verify_receipt(world._action_receipt(event_id,row)):raise
        return dict(action=action,status='rejected',memory_id=None)
    return dict(action=action,status=feedback.status,memory_id=feedback.memory_id,text=feedback.first_person)
