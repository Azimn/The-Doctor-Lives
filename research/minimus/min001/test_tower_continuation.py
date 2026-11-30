"""Matched Tower continuation and separate host replay/scalar controls."""
import argparse
from contextlib import closing, nullcontext
import json, os, shutil, tempfile, time, uuid, sys
from pathlib import Path
from unittest.mock import patch
import numpy as np
from test_tower_substitution import Bridge, Net, verify_kit, verify_source, initialize_tower, run_tower_pulse, inspect, match_scores, compare_arrays, digest, BrainStore
from doctor_lives.cascade_background import BackgroundLease
from doctor_lives.canonical_background import issue, revoke
from doctor_lives.cognition import PretoriusBrain


def run(work,tower,report):
    verify_kit();verify_source(tower)
    assert not os.environ.get('PRETORIUS_PHANTA_DONOR')
    base=work/'base';base.mkdir();state=base/'state';world=base/'world.json'
    initialize_tower(state,tower,world,epoch='minimus-runtime-pilot')
    report['prelude']=[run_tower_pulse(state,tower,world,authorize=True,steps=100)['choice'] for _ in range(2)]
    name='pretorius_recurrent.npz';initial_hash=digest((state/name).read_bytes());initial=inspect(state)
    report.update(initial_sha256=initial_hash,initial_neural_tick=Net.load(state/name).tick,pulses=[],phases=[],matched_policies=0,matched_situated=0,wakes=0,reflections=0,max_base_abs=0.,max_score_abs=0.)
    lease=BackgroundLease('minimus-continuation',8,1,1,time.time_ns()//1000000+86400000)
    arms=('python','native')
    for arm in arms:
        shutil.copytree(base,work/arm);assert digest((work/arm/'state'/name).read_bytes())==initial_hash
        issue(work/arm/'state',lease,authorized=True)
    bridge=Bridge(work)
    def perform(arm,index,fn):
        ids=(uuid.UUID(int=(index+1)*100000+n+1) for n in range(99999))
        with patch('uuid.uuid4',side_effect=lambda:next(ids)), (bridge.installed() if arm=='native' else nullcontext()):
            return fn(work/arm/'state',work/arm/'world.json')
    def check(label):
        a,b=(inspect(work/arm/'state') for arm in arms)
        assert len(a['policies'])==len(b['policies']),label
        start=len(initial['policies'])+report['matched_policies']
        for x,y in zip(a['policies'][start:],b['policies'][start:]):
            assert (x['trigger'],x['selected'])==(y['trigger'],y['selected']),(label,x['trigger'],x['selected'],y['selected'])
            report['max_base_abs']=max(report['max_base_abs'],match_scores(x['base'],y['base']))
            report['max_score_abs']=max(report['max_score_abs'],match_scores(x['scores'],y['scores']))
            report['matched_policies']+=1;report['matched_situated']+=x['trigger']=='noesis_world_affordance'
        assert (a['history_count'],a['memory_count'],a['waking_tick'])==(b['history_count'],b['memory_count'],b['waking_tick']),label
        ref,actual=(Net.load(work/arm/'state'/name) for arm in arms)
        errors=compare_arrays(actual,ref);assert actual.rng.bit_generator.state==ref.rng.bit_generator.state
        phase=dict(label=label,neural_tick=actual.tick,waking_tick=a['waking_tick'],memory_count=a['memory_count'],owned_history_count=a['history_count'],max_abs=errors,native_calls=dict(bridge.counts))
        report['phases'].append(phase);return phase
    def pulse(s,w):
        p=run_tower_pulse(s,tower,w,authorize=True,steps=100,_background_lease=lease.lease_id,_background_every_ticks=10,_background_during_activity=True)
        receipt=p['source_receipt'];return {k:p[k] for k in ('choice','subject_narrative','background_clock','background_receipt')}|{k:receipt[k] for k in ('elapsed','cursor','busy','deceased','replayed')}
    for i in range(8):
        a,b=(perform(arm,i,pulse) for arm in arms)
        report['pending_pair']={'python':a,'native':b};assert a==b,(i,a,b)
        if a['background_receipt']:
            report['wakes']+=1;report['reflections']+=a['background_receipt']['reflection_policy_id'] is not None
        check('pulse_'+str(i+1));report['pulses'].append(a);report.pop('pending_pair');assert not a['deceased']
        print('matched pulse',i+1,a['choice'],'wakes',report['wakes'],flush=True,file=sys.stderr)
    assert report['wakes']>0
    for arm in arms:revoke(work/arm/'state',lease.lease_id,authorized=True)
    world_before={arm:digest((work/arm/'world.json').read_bytes()) for arm in arms}
    prior=report['phases'][-1];a,b=(perform(arm,8,lambda s,w:PretoriusBrain(s).sleep(ticks=4)) for arm in arms)
    assert a==b and a['fragments']==4;after=check('associative_replay')
    assert after['waking_tick']==prior['waking_tick'] and after['neural_tick']==prior['neural_tick']+4 and after['native_calls']['step']==prior['native_calls']['step']+4
    def rows(arm,sql):
        with closing(BrainStore(work/arm/'state'/'brain.sqlite3').connect()) as db:return [list(row) for row in db.execute(sql)]
    sql='SELECT tick,trigger,record_ids_json,summary FROM sleep_fragments ORDER BY rowid'
    x,y=(rows(arm,sql) for arm in arms);assert x==y and len(x)==4 and all(row[1]=='associative_replay' for row in x);report['sleep_fragments']=x
    before_motor=Net.load(work/'native'/'state'/name).motor_w.copy()
    def feedback(s,w):
        brain=PretoriusBrain(s);brain.record_action_outcome('explore',True,.75);brain.record_action_outcome('avoid',False,.5)
    for arm in arms:perform(arm,9,feedback)
    final=check('scalar_feedback');assert final['waking_tick']==after['waking_tick']+2 and final['neural_tick']==after['neural_tick'] and final['native_calls']['reinforce']==after['native_calls']['reinforce']+2
    sql='SELECT action,value,uses,successes,updated_tick FROM action_values ORDER BY action';x,y=(rows(arm,sql) for arm in arms);assert x==y;report['action_values']=x
    report['changed_motor_weights']=int(np.count_nonzero(before_motor!=Net.load(work/'native'/'state'/name).motor_w));assert report['changed_motor_weights']>0
    assert all(digest((work/arm/'world.json').read_bytes())==world_before[arm] for arm in arms)
    assert digest((state/name).read_bytes())==initial_hash;verify_kit();verify_source(tower)
    report.update(status='bounded_continuation_pass',physical_world_unchanged_during_host_controls=True,source_unchanged=True,original_state_unchanged=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tower-source',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();report={'status':'incomplete'}
    try:
        with tempfile.TemporaryDirectory(prefix='minimus-continuation-') as temp:run(Path(temp),a.tower_source.resolve(),report)
    except BaseException as exc:
        report.update(status='blocked_or_divergent',error_type=type(exc).__name__,error=str(exc));raise
    finally:a.report.write_text(json.dumps(report,indent=2)+'\n')
