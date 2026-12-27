"""IC-004 experimental appraisal; never an action, memory or goal writer."""
import contextlib, hashlib, inspect, json, math, textwrap
from unittest.mock import patch

DISCRETIONARY=frozenset('walk converse read study work inspect diary tend prepare'.split())
GAP='minimus:owned-intention-gap:'


def completed(brain, provider, *, policies=None, limit=64):
    """Verified source completions, optionally by exact policy ID rather than recency.

    Targeted reads remain possible for an old commitment; no alternate memory store.
    All events come from the original source history, not hidden world resources.
    """
    from doctor_lives import tower_prospective as tp
    store=brain.store; snap=provider.snapshot(); prefix='virtual-world:small-tower:'+snap['epoch']+':'
    events={}; invalid=set()
    for e in snap['events']:
        if e['kind']!='completed' or not e.get('policyRef'):continue
        pid=e['policyRef']
        if pid in events:invalid.add(pid)
        else:events[pid]=e
    sql=("SELECT c.id,c.outcome,c.updated_tick,p.id pid,p.selected_action,p.state_pressure_json "
         "FROM commitments c JOIN policy_decisions p ON c.source='telos:native:tower:'||p.id "
         "WHERE c.status='kept' AND p.trigger='noesis_world_affordance'")
    args=[]
    if policies is not None:
        policies=tuple(sorted(set(policies)))
        if not policies:return []
        if len(policies)>tp.MAX_ACTIVE:raise ValueError('goal-specific query exceeds active budget')
        sql+=' AND p.id IN ('+','.join('?' for _ in policies)+')';args.extend(policies)
    sql+=' ORDER BY c.updated_tick DESC,c.id DESC'
    if policies is None:sql+=' LIMIT ?';args.append(limit)
    with contextlib.closing(store.connect()) as db:rows=db.execute(sql,args).fetchall()
    result=[];seen=set()
    for row in rows:
        pid=row['pid'];e=events.get(pid); raw=store.meta('telos:tower-outcome:'+pid)
        if not e or pid in invalid or not raw:continue
        receipt=provider.event_receipt(e);o=json.loads(raw);m=store.get_memory(o['source_memory_id']);a=json.loads(row['state_pressure_json']);obs=store.get_memory(a['observation_memory_id']);action=row['selected_action'];expected='doctor_move' if action.startswith('move_') else action
        if (not m or not obs or not m['active'] or not obs['active'] or m['external'] or obs['external'] or m['evidence_class']!='lived_runtime_memory' or obs['evidence_class']!='lived_runtime_memory' or not obs['source'].startswith(prefix+'observation:') or m['source']!=prefix+'action:'+receipt.event_id or m['text']!=receipt.first_person or m['text']!=row['outcome'] or not m.get('source_event_id') or m['source_event_id']!=o['source_event_id'] or o['status']!='kept' or o['origin_policy_id']!=pid or o['commitment_id']!=row['id'] or e['operation']!=expected or e['sequence'] in seen):continue
        seen.add(e['sequence']);result.append(dict(action=action,room=tp._room(obs['text']),peer='I see Rosa Brandl here' in obs['text'],tick=row['updated_tick'],pid=pid,mid=m['id'],text=m['text'],seq=e['sequence'],event_id=receipt.event_id))
    return sorted(result,key=lambda x:-x['seq'])


def history_for_goals(brain,provider,goals):
    recent=completed(brain,provider);by_pid={e['pid']:e for e in recent}
    missing={g['prior_policy_id'] for g in goals}-by_pid.keys()
    for e in completed(brain,provider,policies=missing):by_pid[e['pid']]=e
    return sorted(by_pid.values(),key=lambda x:-x['seq'])


def owned_goals(brain,provider):
    from doctor_lives import tower_prospective as tp
    from doctor_lives.tower_ipseity import TowerIpseity, RECORD
    store=brain.store;goals=tp._active(store)
    if not goals:return []
    subject=TowerIpseity(brain);entries={e['key']:e for e in subject.verify_history()};rows={r['id']:r for r in store.open_commitments()};episodes=history_for_goals(brain,provider,goals);by_pid={e['pid']:e for e in episodes};epoch=provider.snapshot()['epoch'];out=[]
    for g in goals:
        row=rows.get(g['id']);origin=entries.get(RECORD+'prospective:'+g['id']);prior=by_pid.get(g['prior_policy_id'])
        if (not row or not origin or origin['phase']!='intention' or not prior or prior['mid']!=g['prior_memory_id'] or prior['action']!=g['target'] or prior['room']!=g['room'] or g['epoch']!=epoch or subject.commitment_event(row,store.digest()) is None):continue
        if not any(i['organ']=='Telos' and i['mode']=='intention' and i['text']=='I intend to '+g['description']+'.' and g['id'] in i['source_refs'] and g['prior_memory_id'] in i['source_refs'] and not i.get('external',False) for i in origin['content']):continue
        if not any(e['tick']>row['created_tick'] and e['pid']!=g['origin_policy_id'] and e['action']!=g['target'] and not e['action'].startswith('move_') for e in episodes):continue
        remembered=False
        for k,entry in entries.items():
            if not k.startswith(RECORD+'recollection:') or entry['tick']<row['created_tick']:continue
            rid=k.removeprefix(RECORD+'recollection:');raw=store.meta('mnemosyne:p6:recall:'+rid)
            if raw:
                rr=json.loads(raw)
                if rr['source_memory']==g['prior_memory_id'] and rr['world_fact_created'] is False and any(i['organ']=='Mnemosyne' and i['mode']=='recollection' and i['text']==rr['subject_text'] and i['source_refs']==[rid] and not i['external'] for i in entry['content']):remembered=True
        out.append(dict(goal=g,age=max(0,store.tick-row['created_tick']),prior=prior,remembered=remembered))
    return out


def gaps(brain,provider,*,include_remembered=False):
    from doctor_lives.subject_inquiry import validate_subject_inquiry,SubjectInquiryError
    result=[]
    for item in owned_goals(brain,provider):
        if item['remembered'] and not include_remembered:continue
        g=item['goal'];question='What do I remember of my intention to '+g['description'].rstrip('.?')+'?'
        try:validate_subject_inquiry(question)
        except SubjectInquiryError:continue
        result.append((g['importance']*(.5+.5*min(1,item['age']/8)),GAP+g['id'],question))
    return result


def load_evidence(episodes,action,room,peer):
    return [(e,.75**i) for i,e in enumerate(episodes[:8]) if e['action']==action and e['room']==room and (action!='converse' or peer and e['peer'])]


def acquisition_pressure(candidate):
    x=float(candidate['appraisal'])
    if not math.isfinite(x) or not 0<x<=1:raise ValueError('invalid prospective appraisal')
    return .02*x


def route_assessor(original):
    """Modify only the direct-neighbor condition of the exact reference function.

    Compile once against its existing module namespace. Fail closed on source drift.
    No new graph construction or receipt validation, and no new goal target.
    """
    src=textwrap.dedent(inspect.getsource(original))
    needle='move = "move_" + dest if dest else None'
    if src.count(needle)!=1:raise RuntimeError('reference acquisition source drift')
    namespace=dict(original.__globals__);exec(compile(src.replace(needle,'move = first_step(graph, room, dest)'),'<IC-004 route-aware acquisition>','exec'),namespace)
    return namespace['assess']


@contextlib.contextmanager
def installed(arm,provider,counts):
    from doctor_lives import noesis_situated_choice as choice,tower_development as dev,tower_prospective as tp,mnemosyne_pilot as mp,dream_resurfacing as dr
    with contextlib.ExitStack() as stack:
        if 'H' in arm:
            original_select=choice.select_world_affordance;orig_dev=dev.verified_consequence_pressure
            def select(brain,**kw):
                episodes=completed(brain,kw['tower_provider']);narrative=' '.join(kw['narrative']);room=tp._room(narrative);peer='I see Rosa Brandl here' in narrative;pressure=dict(kw['regulatory_pressure']);evidence={o['key']:load_evidence(episodes,o['key'],room,peer) for o in kw['offers'] if o['key'] in DISCRETIONARY};loads={k:sum(w for _,w in v) for k,v in evidence.items()}
                if pressure.get('converse',0)>0 and peer:pressure['converse']/=1+loads.get('converse',0)
                def appraisal(*a,**k):
                    scores,ids=orig_dev(*a,**k)
                    for key,load in loads.items():
                        if load:
                            scores[key]+=-.04*load/(1+load);ids[key]=list(dict.fromkeys(ids[key]+[e['mid'] for e,_ in evidence[key]]));counts['habituation']+=1
                    return scores,ids
                kw['regulatory_pressure']=pressure
                prior_assess=tp.assess
                def audited_assess(*a,**k):
                    result=prior_assess(*a,**k)
                    result['minimus_habituation']={key:[dict(policy_id=e['pid'],memory_id=e['mid'],event_id=e['event_id'],sequence=e['seq'],weight=w) for e,w in entries] for key,entries in evidence.items() if entries}
                    return result
                with patch.object(dev,'verified_consequence_pressure',appraisal),patch.object(tp,'assess',audited_assess):return original_select(brain,**kw)
            stack.enter_context(patch.object(choice,'select_world_affordance',select))
        if 'A' in arm or 'T' in arm:
            original_assess=route_assessor(tp.assess) if 'A' in arm else tp.assess
            def assess(brain,provider,observation,offers,abstract,affordance_map,*,owned_commitments=None):
                result=original_assess(brain,provider,observation,offers,abstract,affordance_map,owned_commitments=owned_commitments)
                if 'A' in arm:
                    contributions={}
                    for key,candidate in result['candidates'].items():
                        if key in result['scores'] and not result['links'][key]:
                            bonus=acquisition_pressure(candidate);result['scores'][key]=min(tp.PRESSURE,result['scores'][key]+bonus);contributions[key]=bonus;counts['acquisition']+=1
                    result['minimus_acquisition_pressure']=contributions
                if 'T' in arm:
                    active={x['goal']['id']:x for x in owned_goals(brain,provider)}
                    for key,links in result['links'].items():
                        for gid in links:
                            if gid in active and owned_commitments and gid in owned_commitments and gid not in result['deferred_owned_goals']:
                                x=active[gid];old=result['scores'][key];bonus=.02*x['goal']['importance']*min(1,x['age']/8)*(2 if x['remembered'] else 1);result['scores'][key]=min(tp.PRESSURE,old+bonus);counts['reactivation']+=result['scores'][key]>old
                return result
            stack.enter_context(patch.object(tp,'assess',assess))
        if 'M' in arm:
            original_deliberate=mp.MnemosyneEndogenousPilot.deliberate;src=textwrap.dedent(inspect.getsource(original_deliberate));needle='    candidates.sort(key=lambda row: (-row[0], row[1]))';assert src.count(needle)==1
            def add(brain):
                result=gaps(brain,provider);counts['gap']+=len(result);return result
            oldorigin='"origin": "trusted_host_sensus_conflict_preview",';assert src.count(oldorigin)==1
            ns=dict(vars(mp),_minimus_gaps=add,_MINIMUS_GAP=GAP)
            modified=src.replace(needle,'    candidates.extend(_minimus_gaps(brain))\n'+needle).replace(oldorigin,'"origin": ("subject_owned_prospective_gap" if best and best[1].startswith(_MINIMUS_GAP) else "trusted_host_sensus_conflict_preview"),')
            exec(compile(modified,'<IC-004 prospective gap extension>','exec'),ns);stack.enter_context(patch.object(mp.MnemosyneEndogenousPilot,'deliberate',ns['deliberate']))
            orig_question=dr.selected_recall_question
            def resolve(brain,rid):
                previous=orig_question(brain,rid)
                if previous is not None:return previous
                with contextlib.closing(brain.store.connect()) as db:row=db.execute('SELECT tick,trigger,selected_action,state_pressure_json FROM policy_decisions WHERE id=?',(rid,)).fetchone()
                if not row or row['tick']!=brain.store.tick or row['trigger']!=mp._TRIGGER or row['selected_action']!='recall':return None
                audit=json.loads(row['state_pressure_json']);selected=audit.get('selected_gap_ids')
                if audit.get('origin')!='subject_owned_prospective_gap' or not isinstance(selected,list) or len(selected)!=1 or not selected[0].startswith(GAP):return None
                for _,gid,q in gaps(brain,provider,include_remembered=True):
                    if gid==selected[0] and hashlib.sha256(q.encode()).hexdigest()==audit.get('question_sha256'):return q
                return None
            stack.enter_context(patch.object(dr,'selected_recall_question',resolve))
        yield
