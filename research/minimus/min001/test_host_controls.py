"""Independent host controls from the frozen two-pulse shared base."""
import argparse
from contextlib import closing, nullcontext
import json, shutil, tempfile, uuid
from pathlib import Path
from unittest.mock import patch
import numpy as np
from test_tower_substitution import Bridge, Net, verify_kit, verify_source, inspect, compare_arrays, digest, BrainStore
from doctor_lives.cognition import PretoriusBrain

EXPECTED='88bcc50b89f2135b7b0cf2a55feefa8768d22e3ada1df5988d8672becae9c12d'
NAME='pretorius_recurrent.npz'
ARMS=('python','native')


def inventory(root, world_only=False):
    return {str(p.relative_to(root)):digest(p.read_bytes()) for p in sorted(root.rglob('*')) if p.is_file() and (not world_only or p.relative_to(root).parts[0]!='state')}


def run(work,base,tower,report_path):
    verify_kit();verify_source(tower)
    assert digest((base/'state'/NAME).read_bytes())==EXPECTED
    before=inventory(base);bridge=Bridge(work)
    for arm in ARMS:shutil.copytree(base,work/arm)
    worlds={arm:inventory(work/arm,True) for arm in ARMS}
    report={'status':'incomplete','initial_sha256':EXPECTED}
    def save():report_path.write_text(json.dumps(report,indent=2)+'\n')
    def perform(arm,index,fn):
        ids=(uuid.UUID(int=(index+1)*100000+n+1) for n in range(99999))
        with patch('uuid.uuid4',side_effect=lambda:next(ids)), (bridge.installed() if arm=='native' else nullcontext()):
            return fn(PretoriusBrain(work/arm/'state'))
    def phase():
        a,b=(inspect(work/arm/'state') for arm in ARMS)
        assert (a['waking_tick'],a['memory_count'],a['history_count'])==(b['waking_tick'],b['memory_count'],b['history_count'])
        ref,actual=(Net.load(work/arm/'state'/NAME) for arm in ARMS)
        errors=compare_arrays(actual,ref);assert actual.rng.bit_generator.state==ref.rng.bit_generator.state
        assert all(inventory(work/arm,True)==worlds[arm] for arm in ARMS)
        return dict(waking_tick=a['waking_tick'],neural_tick=actual.tick,memory_count=a['memory_count'],owned_history_count=a['history_count'],max_abs=errors,native_calls=dict(bridge.counts))
    def rows(arm,sql):
        with closing(BrainStore(work/arm/'state'/'brain.sqlite3').connect()) as db:return [list(row) for row in db.execute(sql)]
    report['before']=phase();save()
    a,b=(perform(arm,8,lambda brain:brain.sleep(ticks=4)) for arm in ARMS)
    assert a==b and a['fragments']==4;after=report['after_sleep']=phase()
    assert after['waking_tick']==report['before']['waking_tick'] and after['neural_tick']==report['before']['neural_tick']+4 and after['native_calls']['step']==4
    x,y=(rows(arm,'SELECT tick,trigger,record_ids_json,summary FROM sleep_fragments ORDER BY rowid') for arm in ARMS)
    assert x==y and len(x)==4 and all(row[1]=='associative_replay' for row in x);report['sleep_fragments']=x;save()
    before_motor=Net.load(work/'native'/'state'/NAME).motor_w.copy()
    def feedback(brain):
        brain.record_action_outcome('explore',True,.75);brain.record_action_outcome('avoid',False,.5)
    for arm in ARMS:perform(arm,9,feedback)
    final=report['after_feedback']=phase();assert final['waking_tick']==after['waking_tick']+2 and final['neural_tick']==after['neural_tick'] and final['native_calls']['reinforce']==2
    x,y=(rows(arm,'SELECT action,value,uses,successes,updated_tick FROM action_values ORDER BY action') for arm in ARMS);assert x==y;report['action_values']=x
    report['changed_motor_weights']=int(np.count_nonzero(before_motor!=Net.load(work/'native'/'state'/NAME).motor_w));assert report['changed_motor_weights']>0
    assert inventory(base)==before;verify_kit();verify_source(tower)
    report.update(status='host_controls_pass',physical_world_unchanged=True,base_unchanged=True,source_unchanged=True);save()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--tower-source',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='minimus-host-controls-') as temp:run(Path(temp),a.base.resolve(),a.tower_source.resolve(),a.report.resolve())
