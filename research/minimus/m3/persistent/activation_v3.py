"""IC-005: experimental first-time prospective acquisition, not reference parity.

One original Noesis chooses the departure. A closely competing perceived
opportunity can remain an intention, not a fabricated accomplished memory.
The original motor transaction, Telos reserve, Ipseity and completion own writes.
"""
from contextlib import contextmanager, closing
import inspect
import json
import math
import textwrap
from unittest.mock import patch

KIND = 'deferred_owned_opportunity_v1'
ELIGIBLE = frozenset('read work study inspect diary tea prepare tend preserve'.split())
ROOMS = frozenset('bedchamber library kitchen laboratory garden'.split())
MARGIN = .02
MAX_ACTIVE = 3
PREFIX = 'telos:native:tower-prospective:'
META = 'telos:tower-prospective:'


def deferred_target(selected, room, scores, blocked=(), active_count=0):
    """Deterministic local appraisal only; never selects or adjusts motor scores."""
    if (room not in ROOMS or type(active_count) is not int or not 0 <= active_count <= MAX_ACTIVE
            or not isinstance(selected, str) or not selected.startswith('move_')
            or selected[5:] not in ROOMS or selected[5:] == room or active_count == MAX_ACTIVE
            or not isinstance(scores, dict) or selected not in scores
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in scores.values())):
        return None
    if selected != max(sorted(scores), key=scores.get):
        return None
    candidates = [k for k in ELIGIBLE if k in scores and k not in blocked
                  and scores[k] > 0 and scores[selected]-scores[k] <= MARGIN]
    return min(candidates, key=lambda k: (-scores[k], k)) if candidates else None


def _candidate(pid, selected, evidence, observation, admission, blocked):
    from doctor_lives.tower_prospective import _room
    prospective = evidence['prospective_goals']
    room = _room(observation['text'])
    if (prospective['room'] != room or prospective['links'].get(selected)
            or not observation['active'] or observation['external']
            or observation['evidence_class'] != 'lived_runtime_memory'
            or not observation['source_event_id'] or not admission
            or admission['phase'] != 'deliberation'
            or evidence['ipseity']['admission_key'] != admission['key']
            or evidence['ipseity']['admission_sha256'] != admission['sha256']):
        return None
    target = deferred_target(selected, room, evidence['candidate_final_scores'], blocked,
                             len(prospective['active_ids']))
    if target is None:
        return None
    offer = 'I could ' + evidence['offer_appraisals'][target]['cue'].removeprefix(target.replace('_',' ')+' ')
    base = evidence['candidate_base_scores'][target] / .20
    if not math.isfinite(base) or not 0 < base <= 1:
        return None
    if not any(e['organ']=='Corpus' and e['mode']=='expectation' and e['text']==offer
               and e['source_refs']==[observation['id']] and not e['external'] for e in admission['content']):
        return None
    if not any(e['organ']=='Sensus' and e['mode']=='percept' and e['source_refs']==[observation['id']]
               and not e['external'] and e['text'] in observation['text'] for e in admission['content']):
        return None
    source = observation['source'].split(':')
    if len(source)!=5 or source[:2]!=['virtual-world','small-tower'] or source[3]!='observation':
        return None
    return dict(origin_kind=KIND, target=target, room=room, epoch=source[2], prior_policy_id=pid,
                prior_memory_id=observation['id'], origin_observation_event=observation['source_event_id'],
                origin_admission_key=admission['key'], origin_admission_sha256=admission['sha256'],
                origin_offer=offer, origin_departure=selected, origin_score=evidence['candidate_final_scores'][target],
                description=offer.removeprefix('I could ').rstrip('.'), importance=min(.85,.45+base), appraisal=base)


def add_candidate(brain, subject, pid, selected, evidence, observation, admission, counts):
    from doctor_lives import tower_prospective as tp
    if subject is None or not evidence['ipseity']['required']:
        return
    p = evidence['prospective_goals']
    if not p or selected in p['candidates'] or p['links'].get(selected):
        return
    active = tp._active(brain.store)
    if [g['id'] for g in active] != p['active_ids']:
        raise PermissionError('Active intentions changed during original Noesis appraisal')
    blocked = sorted({g['target'] for g in active if g['room']==p['room'] and g['target'] in ELIGIBLE})
    candidate = _candidate(pid,selected,evidence,observation,admission,blocked)
    if candidate is None:
        return
    p['first_time_acquisition'] = dict(origin_kind=KIND, blocked_targets=blocked, selected=selected)
    p['candidates'][selected] = candidate
    counts['candidate'] += 1


def first_time_origin(pid, prospective, candidate, goal=None):
    """Any marker of the new origin invokes strict verification, never legacy fallback."""
    return ('first_time_acquisition' in prospective or any(
        x and ('origin_kind' in x or x.get('prior_policy_id')==pid) for x in (candidate,goal)))


def validate_origin(db, pid, *, reserving=False):
    """Revalidate sealed original policy, admitted offer and actual choice receipt.

    This does not verify physical completion or replace original source custody.
    Caller must be the original authorized host/owning subject.
    """
    from doctor_lives.tower_ipseity import RECORD, verify_subject_history
    row=db.execute("SELECT * FROM policy_decisions WHERE id=? AND trigger='noesis_world_affordance'",(pid,)).fetchone()
    if row is None:
        raise PermissionError('First-time intention lacks original decision')
    audit=json.loads(row['state_pressure_json']); selected=row['selected_action']; p=audit.get('prospective_goals') or {}
    candidate=p.get('candidates',{}).get(selected)
    if not candidate or candidate.get('origin_kind')!=KIND:
        raise PermissionError('First-time intention lacks explicit origin type')
    marker=p.get('first_time_acquisition') or {}
    blocked=marker.get('blocked_targets')
    if (marker.get('origin_kind')!=KIND or marker.get('selected')!=selected or not isinstance(blocked,list)
            or blocked!=sorted(set(blocked)) or any(k not in ELIGIBLE for k in blocked)
            or audit.get('selector_authority')!='original_noesis' or audit.get('physical_authority')!='none'
            or audit.get('ipseity',{}).get('required') is not True
            or json.loads(row['action_scores_json'])!=audit['candidate_final_scores']
            or json.loads(row['base_action_scores_json'])!=audit['candidate_base_scores']):
        raise PermissionError('Invalid first-time decision audit')
    mid=audit['observation_memory_id']; observation=db.execute('SELECT * FROM memories WHERE id=?',(mid,)).fetchone()
    if observation is None:
        raise PermissionError('Missing original perception')
    history={e['key']:e for e in verify_subject_history(db)}
    admission=history.get(audit['ipseity']['admission_key']); decision=history.get(RECORD+'decision:'+pid)
    acquisition=history.get(RECORD+'acquisition:'+mid)
    raw=db.execute('SELECT value FROM meta WHERE key=?',('small-tower:choice:'+pid,)).fetchone()
    if not raw or not acquisition or not admission or not decision:
        raise PermissionError('Missing original admitted decision or choice receipt')
    receipt=json.loads(raw[0]); thought=db.execute("SELECT id,text FROM thoughts WHERE generated_by=? AND trigger='noesis_world_affordance'",('noesis_world_affordance:'+pid,)).fetchone()
    if (receipt['choice']!=selected or receipt['observation_id']!=mid or receipt['scores']!=audit['candidate_final_scores']
            or receipt['offers']!=sorted(audit['candidate_final_scores']) or receipt['selector_authority']!='original_noesis'
            or observation['source'].split(':')[-1]!=receipt['revision'][:48]
            or not thought or decision['phase']!='decision' or decision['sequence']<=admission['sequence']
            or acquisition['phase']!='acquisition' or acquisition['sequence']>=admission['sequence']
            or not any(e['organ']=='Sensus' and e['text']==observation['text'] and e['mode']=='percept'
                       and e['source_refs']==[mid,observation['source_event_id']] and not e['external'] for e in acquisition['content'])
            or not any(e['organ']=='Noesis' and e['mode']=='intention' and e['text']==thought['text']
                       and e['source_refs']==[pid,thought['id']] and not e['external'] for e in decision['content'])):
        raise PermissionError('First-time origin differs from canonical opportunity')
    if reserving:
        active=db.execute("SELECT id FROM commitments WHERE source LIKE ? AND status='open' ORDER BY created_tick,id",(PREFIX+'%',)).fetchall()
        if [r[0] for r in active]!=p['active_ids']:
            raise PermissionError('Active intention budget changed before reservation')
        current=[]
        for r in active:
            g=json.loads(db.execute('SELECT value FROM meta WHERE key=?',(META+r[0],)).fetchone()[0])
            if g['room']==p['room']:
                current.append(g['target'])
        # Only eligible first-time targets influence the duplicate check.
        if sorted(set(current)&ELIGIBLE)!=blocked:
            raise PermissionError('First-time duplicate evidence differs')
    expected=_candidate(pid,selected,audit,observation,admission,blocked)
    if expected!=candidate:
        raise PermissionError('First-time origin differs from original Noesis appraisal')
    return candidate,history


@contextmanager
def installed(counts):
    from doctor_lives import noesis_situated_choice as choice,tower_prospective as tp
    from doctor_lives.tower_ipseity import TowerIpseity, RECORD
    original=choice.select_world_affordance; src=textwrap.dedent(inspect.getsource(original))
    needle='    pid, tid = new_id("policy"), new_id("thought")'
    if src.count(needle)!=1:
        raise RuntimeError('Reference Noesis source drift; do not install')
    ns=dict(original.__globals__, _ic005_add=lambda *args: add_candidate(*args,counts))
    exec(compile(src.replace(needle,needle+'\n    _ic005_add(brain, subject, pid, selected, evidence, observation, admission)'),'<IC-005 original selector extension>','exec'),ns)
    original_reserve=tp.reserve; original_commitment=TowerIpseity.commitment_event
    def reserve(store,db,request,*,subject=None):
        pid=request['policyRef']
        if pid:
            row=db.execute('SELECT state_pressure_json,selected_action FROM policy_decisions WHERE id=?',(pid,)).fetchone()
            if row:
                p=json.loads(row[0]).get('prospective_goals') or {}
                c=p.get('candidates',{}).get(row[1])
                if first_time_origin(pid,p,c):
                    if type(subject) is not TowerIpseity or subject.store is not store or request['choice']!=row[1]:
                        raise PermissionError('Original owning subject and chosen departure required')
                    validate_origin(db,pid,reserving=True)
                    result=original_reserve(store,db,request,subject=subject)
                    counts['reserved']+=1
                    return result
        return original_reserve(store,db,request,subject=subject)
    def commitment(subject,item,digest):
        if item['source'].startswith(PREFIX):
            raw=subject.store.meta(META+item['id'])
            if raw:
                goal=json.loads(raw)
                pid=item['source'].removeprefix(PREFIX)
                with closing(subject.store.connect()) as db:
                    db.execute('BEGIN')
                    policy=db.execute('SELECT state_pressure_json,selected_action FROM policy_decisions WHERE id=?',(pid,)).fetchone()
                    p=(json.loads(policy[0]).get('prospective_goals') or {}) if policy else {}
                    c=p.get('candidates',{}).get(policy[1]) if policy else None
                    novel=first_time_origin(pid,p,c,goal)
                    if novel:
                        candidate,history=validate_origin(db,pid)
                if novel:
                    expected=dict(candidate,id='telos_prospective_'+pid,origin_policy_id=pid,
                                  description='return to '+candidate['room']+' to '+candidate['target'].replace('_',' '))
                    origin=history.get(RECORD+'prospective:'+item['id'])
                    if (goal!=expected or item['id']!=expected['id'] or item['source']!=PREFIX+pid
                            or item['status']!='open' or item['outcome'] is not None or item['description']!=expected['description']
                            or not origin or origin['phase']!='intention' or not any(e['organ']=='Telos' and e['mode']=='intention'
                              and e['text']=='I intend to '+goal['description']+'.' and not e['external']
                              and item['id'] in e['source_refs'] and goal['prior_memory_id'] in e['source_refs'] for e in origin['content'])):
                        raise PermissionError('First-time goal differs from original owned intention')
                    counts['reacquired']+=1
        return original_commitment(subject,item,digest)
    with patch.object(choice,'select_world_affordance',ns['select_world_affordance']), patch.object(tp,'reserve',reserve), patch.object(TowerIpseity,'commitment_event',commitment):
        yield
