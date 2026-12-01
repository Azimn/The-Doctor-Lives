"""IC-006: typed evidence adapter for existing owned-intention gap/reactivation.
No selector, goal writer or alternate memory authority.
"""
from contextlib import contextmanager, closing
import json
from unittest.mock import patch
import activation_v2 as v2
import activation_v3 as v3


def origin_evidence(brain,provider,g,row,subject,episodes):
    """Return a reference to an authentic origin; never treat an offer as a success."""
    if g['epoch']!=provider.snapshot()['epoch'] or subject.commitment_event(row,brain.store.digest()) is None:
        return None
    if g.get('origin_kind')==v3.KIND:
        with closing(brain.store.connect()) as db:
            db.execute('BEGIN');candidate,history=v3.validate_origin(db,g['origin_policy_id'])
        if candidate['prior_memory_id']!=g['prior_memory_id'] or candidate['target']!=g['target'] or candidate['room']!=g['room']:
            raise PermissionError('Novel origin differs from owned commitment')
        return dict(kind=v3.KIND,mid=candidate['prior_memory_id'],pid=g['origin_policy_id'],action=candidate['target'],room=candidate['room'])
    if 'origin_kind' in g or g['prior_policy_id']==g['origin_policy_id']:
        raise PermissionError('Unknown or stripped prospective origin')
    prior=next((e for e in episodes if e['pid']==g['prior_policy_id']),None)
    if prior and prior['mid']==g['prior_memory_id'] and prior['action']==g['target'] and prior['room']==g['room']:
        return dict(kind='prior_completed_activity',mid=prior['mid'],pid=prior['pid'],action=prior['action'],room=prior['room'])
    return None


def owned_goals(brain,provider):
    from doctor_lives import tower_prospective as tp
    from doctor_lives.tower_ipseity import TowerIpseity, RECORD
    store=brain.store;goals=tp._active(store)
    if not goals:return []
    subject=TowerIpseity(brain);entries={e['key']:e for e in subject.verify_history()};rows={r['id']:r for r in store.open_commitments()}
    # The recent window is used only for interruption, not proof of old origin.
    episodes=v2.history_for_goals(brain,provider,[g for g in goals if g.get('origin_kind')!=v3.KIND]);out=[]
    for g in goals:
        row=rows.get(g['id']);origin=entries.get(RECORD+'prospective:'+g['id'])
        if not row or not origin or origin['phase']!='intention':continue
        if not any(i['organ']=='Telos' and i['mode']=='intention' and i['text']=='I intend to '+g['description']+'.' and g['id'] in i['source_refs'] and g['prior_memory_id'] in i['source_refs'] and not i.get('external',False) for i in origin['content']):continue
        prior=origin_evidence(brain,provider,g,row,subject,episodes)
        if not prior:continue
        interrupted=[e for e in episodes if e['tick']>row['created_tick'] and e['pid']!=g['origin_policy_id'] and e['action']!=g['target'] and not e['action'].startswith('move_')]
        if not interrupted:continue
        remembered=False
        for k,entry in entries.items():
            if not k.startswith(RECORD+'recollection:') or entry['sequence']<=origin['sequence']:continue
            rid=k.removeprefix(RECORD+'recollection:');raw=store.meta('mnemosyne:p6:recall:'+rid)
            if raw:
                rr=json.loads(raw)
                if rr['source_memory']==prior['mid'] and rr['world_fact_created'] is False and any(i['organ']=='Mnemosyne' and i['mode']=='recollection' and i['text']==rr['subject_text'] and i['source_refs']==[rid] and not i['external'] for i in entry['content']):remembered=True
        out.append(dict(goal=g,age=max(0,store.tick-row['created_tick']),prior=prior,remembered=remembered))
    return out


@contextmanager
def installed(counts,provider,*,memory=False):
    # v3 owns origin validation/reservation; v2 owns gap and pressure, with typed
    # evidence substituted only while the original host is running.
    with v3.installed(counts):
        if memory:
            with patch.object(v2,'owned_goals',owned_goals),v2.installed('MT',provider,counts):yield
        else:yield
