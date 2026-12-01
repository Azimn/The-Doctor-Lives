"""IC-003 scoped reference hypotheses. No world, memory, or motor writer."""
import contextlib, hashlib, inspect, json, math, textwrap
from unittest.mock import patch

DISCRETIONARY=frozenset('walk converse read study work inspect diary tend prepare'.split())
GAP='minimus:owned-intention-gap:'

def load_weights(episodes, action, room, peer=False):
    """Newest first, verified, deduplicated completed actions only."""
    return sum(.75**i for i,e in enumerate(episodes[:8]) if e['action']==action and e['room']==room and (action!='converse' or peer and e['peer']))

def habituation(load):
    return -.04*load/(1+load)

def reactivation(importance, age, remembered):
    return .02*importance*min(1,max(0,age)/8)*(2 if remembered else 1)

def completed(brain, provider):
    from doctor_lives import tower_prospective as tp
    store=brain.store; snap=provider.snapshot(); prefix='virtual-world:small-tower:'+snap['epoch']+':'
    events={e['policyRef']:e for e in snap['events'] if e['kind']=='completed' and e.get('policyRef')}
    result=[]
    with contextlib.closing(store.connect()) as db:
        rows=db.execute("SELECT c.id,c.outcome,c.updated_tick,p.id pid,p.selected_action,p.state_pressure_json FROM commitments c JOIN policy_decisions p ON c.source='telos:native:tower:'||p.id WHERE c.status='kept' AND p.trigger='noesis_world_affordance' ORDER BY c.updated_tick DESC,c.id DESC LIMIT 64").fetchall()
    for row in rows:
        e=events.get(row['pid']); raw=store.meta('telos:tower-outcome:'+row['pid'])
        if not e or not raw:continue
        receipt=provider.event_receipt(e); o=json.loads(raw); m=store.get_memory(o['source_memory_id']); a=json.loads(row['state_pressure_json']); obs=store.get_memory(a['observation_memory_id']); action=row['selected_action']; expected='doctor_move' if action.startswith('move_') else action
        if (not m or not obs or not m['active'] or not obs['active'] or m['external'] or obs['external'] or m['evidence_class']!='lived_runtime_memory' or obs['evidence_class']!='lived_runtime_memory' or not obs['source'].startswith(prefix+'observation:') or m['source']!=prefix+'action:'+receipt.event_id or m['text']!=receipt.first_person or m['text']!=row['outcome'] or not m.get('source_event_id') or m['source_event_id']!=o['source_event_id'] or o['status']!='kept' or o['origin_policy_id']!=row['pid'] or o['commitment_id']!=row['id'] or e['operation']!=expected):continue
        result.append(dict(action=action,room=tp._room(obs['text']),peer='I see Rosa Brandl here' in obs['text'],tick=row['updated_tick'],pid=row['pid'],mid=m['id'],text=m['text'],seq=e['sequence']))
    return sorted(result,key=lambda x:-x['seq'])

def eligible_goals(brain,provider,episodes=None):
    from doctor_lives import tower_prospective as tp
    from doctor_lives.tower_ipseity import TowerIpseity, RECORD
    store=brain.store; goals=tp._active(store)
    if not goals:return []
    subject=TowerIpseity(brain); hist=subject.verify_history(); entries={e['key']:e for e in hist}; rows={r['id']:r for r in store.open_commitments()}; episodes=completed(brain,provider) if episodes is None else episodes
    by_pid={e['pid']:e for e in episodes}; out=[]
    for g in goals:
        row=rows.get(g['id']); origin=entries.get(RECORD+'prospective:'+g['id']); prior=by_pid.get(g['prior_policy_id'])
        if (not row or not origin or origin['phase']!='intention' or not prior or prior['mid']!=g['prior_memory_id'] or prior['action']!=g['target'] or prior['room']!=g['room'] or g['epoch']!=provider.snapshot()['epoch'] or subject.commitment_event(row,store.digest()) is None):continue
        if not any(i['organ']=='Telos' and i['mode']=='intention' and i['text']=='I intend to '+g['description']+'.' and g['id'] in i['source_refs'] and g['prior_memory_id'] in i['source_refs'] for i in origin['content']):continue
        if not any(e['tick']>row['created_tick'] and e['pid']!=g['origin_policy_id'] and e['action']!=g['target'] and not e['action'].startswith('move_') for e in episodes):continue
        remembered=False
        for k,entry in entries.items():
            if not k.startswith(RECORD+'recollection:') or entry['tick']<row['created_tick']:continue
            rid=k.removeprefix(RECORD+'recollection:'); raw=store.meta('mnemosyne:p6:recall:'+rid)
            if raw:
                rr=json.loads(raw)
                if rr['source_memory']==g['prior_memory_id'] and rr['world_fact_created'] is False and any(i['organ']=='Mnemosyne' and i['mode']=='recollection' and i['text']==rr['subject_text'] and i['source_refs']==[rid] and not i['external'] for i in entry['content']):remembered=True
        out.append(dict(goal=g,age=max(0,store.tick-row['created_tick']),prior=prior,remembered=remembered))
    return out

def gaps(brain,provider,*,include_remembered=False):
    from doctor_lives.subject_inquiry import validate_subject_inquiry,SubjectInquiryError
    result=[]
    for item in eligible_goals(brain,provider):
        if item['remembered'] and not include_remembered:continue
        g=item['goal']; desc=g['description']+' and '+item['prior']['text'].rstrip('.?'); question='What do I remember of '+desc+'?'
        try:validate_subject_inquiry(question)
        except SubjectInquiryError:continue
        result.append((g['importance']*(.5+.5*min(1,item['age']/8)),GAP+g['id'],question))
    return result

@contextlib.contextmanager
def installed(arm,provider,counts):
    from doctor_lives import noesis_situated_choice as choice,tower_development as dev,tower_prospective as tp,mnemosyne_pilot as mp,dream_resurfacing as dr
    with contextlib.ExitStack() as stack:
        if 'H' in arm:
            orig=choice.select_world_affordance; orig_dev=dev.verified_consequence_pressure
            def select(brain,**kw):
                episodes=completed(brain,kw['tower_provider']); room=tp._room(' '.join(kw['narrative'])); peer='I see Rosa Brandl here' in ' '.join(kw['narrative']); pressure=dict(kw['regulatory_pressure']); loads={o['key']:load_weights(episodes,o['key'],room,peer) for o in kw['offers'] if o['key'] in DISCRETIONARY}
                if pressure.get('converse',0)>0 and peer:pressure['converse']/=1+loads.get('converse',0)
                def appraisal(*a,**k):
                    scores,ids=orig_dev(*a,**k)
                    for key,load in loads.items():
                        if load: scores[key]+=habituation(load); counts['habituation']+=1
                    return scores,ids
                kw['regulatory_pressure']=pressure
                with patch.object(dev,'verified_consequence_pressure',appraisal):return orig(brain,**kw)
            stack.enter_context(patch.object(choice,'select_world_affordance',select))
        if 'M' in arm:
            # Only extend the latent candidates; original concern policy and grant remain unchanged.
            original=mp.MnemosyneEndogenousPilot.deliberate; src=textwrap.dedent(inspect.getsource(original)); needle='    candidates.sort(key=lambda row: (-row[0], row[1]))'; assert src.count(needle)==1
            def add(brain):
                result=gaps(brain,provider);counts['gap']+=len(result);return result
            ns=dict(vars(mp),_minimus_gaps=add);exec(compile(src.replace(needle,'    candidates.extend(_minimus_gaps(brain))\n'+needle),'<IC-003 mnemonic candidate extension>','exec'),ns)
            stack.enter_context(patch.object(mp.MnemosyneEndogenousPilot,'deliberate',ns['deliberate']))
            orig_question=dr.selected_recall_question
            def resolve(brain,rid):
                previous=orig_question(brain,rid)
                if previous is not None:return previous
                with contextlib.closing(brain.store.connect()) as db:row=db.execute('SELECT tick,trigger,selected_action,state_pressure_json FROM policy_decisions WHERE id=?',(rid,)).fetchone()
                if not row or row['tick']!=brain.store.tick or row['trigger']!=mp._TRIGGER or row['selected_action']!='recall':return None
                audit=json.loads(row['state_pressure_json']);selected=audit.get('selected_gap_ids')
                if not isinstance(selected,list) or len(selected)!=1 or not selected[0].startswith(GAP):return None
                for _,gid,q in gaps(brain,provider,include_remembered=True):
                    if gid==selected[0] and hashlib.sha256(q.encode()).hexdigest()==audit.get('question_sha256'):return q
                return None
            stack.enter_context(patch.object(dr,'selected_recall_question',resolve))
        if 'T' in arm:
            orig_assess=tp.assess
            def assess(brain,provider,observation,offers,abstract,affordance_map,*,owned_commitments=None):
                result=orig_assess(brain,provider,observation,offers,abstract,affordance_map,owned_commitments=owned_commitments); active={x['goal']['id']:x for x in eligible_goals(brain,provider)}
                for key,links in result['links'].items():
                    for gid in links:
                        if gid in active and owned_commitments and gid in owned_commitments and gid not in result['deferred_owned_goals']:
                            x=active[gid]; old=result['scores'][key];result['scores'][key]=min(tp.PRESSURE,old+reactivation(x['goal']['importance'],x['age'],x['remembered']));counts['reactivation']+=result['scores'][key]>old
                return result
            stack.enter_context(patch.object(tp,'assess',assess))
        yield
