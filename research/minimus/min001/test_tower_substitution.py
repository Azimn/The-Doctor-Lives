"""Bounded real Tower pilot. Only recurrent methods replaced in treatment."""
import argparse
from contextlib import contextmanager, closing
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import uuid
from unittest.mock import patch

import numpy as np
from replay import HERE, ROOT, ACTIONS, PretoriusRecurrentSubstrate as Net, export, source_check, ATOL, RTOL
from migration import snapshot, STATIC, digest
from test_migration import compare_arrays
from doctor_lives.small_tower import initialize_tower, run_tower_pulse, verify_source, SmallTowerSource
from doctor_lives.store import BrainStore
from doctor_lives.tower_ipseity import verify_subject_history


def verify_kit():
    source_check()
    manifest=(HERE/'tower-kit-blobs.txt').read_text().splitlines()
    assert len(manifest)==121
    for line in manifest:
        name,sha=line.rsplit(' ',1); raw=(ROOT/name).read_bytes()
        assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==sha,name


class Bridge:
    def __init__(self,work):
        self.infile=work/'in.bin';self.outfile=work/'out.bin';lib=work/'bridge.so'
        subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror','-shared','-fPIC',str(HERE/'tower_bridge.c'),str(HERE/'encoder.c'),'-lm','-o',str(lib)],check=True)
        self.lib=C.CDLL(str(lib));self.fn=self.lib.bridge_call
        self.fn.argtypes=[C.c_char_p,C.c_char_p,C.c_int,C.c_char_p,C.c_size_t,C.POINTER(C.c_double),C.c_float,C.c_int,C.POINTER(C.c_double)];self.fn.restype=C.c_int
        self.counts=dict(step=0,reinforce=0,scores=0)
    def call(self,net,op,text='',scalars=None,value=0.,flag=0):
        export(net,self.infile);raw=self.infile.read_bytes();data=text.encode('utf-8')
        vals=(C.c_double*12)(*((scalars or {}).get(k,0.) for k in net.encoder.scalar_keys));out=(C.c_double*10)()
        assert self.fn(os.fsencode(self.infile),os.fsencode(self.outfile),op,data,len(data),vals,value,flag,out)==1
        if op!=3:
            a,b=snapshot(raw),snapshot(self.outfile.read_bytes());assert all(np.array_equal(a[k],b[k]) for k in STATIC)
            assert b['tick']==a['tick']+(op==1)
            net.W.data[:]=b['w'];net.eligibility=b['elig'];net.v=b['v'];net.rate=b['rate'];net.bias=b['bias'];net.motor_w=b['mw'];net.motor_b=b['mb'];net.tick=b['tick']
        return dict(zip(ACTIONS,out))
    @contextmanager
    def installed(self):
        def step(net,text,scalars=None,reward=0.,learn=True,confidence=1.):
            self.counts['step']+=1;result=self.call(net,1,text,scalars,reward,int(learn))
            net.last_diagnostics={'plastic_gate':1.,'state_saturation':float(np.mean((net.rate<.01)|(net.rate>.99))),'state_gain':1.,'synaptic_tag_norm':0.,'recurrent_gain':None,'homeostasis_events':0}
            return result
        def reinforce(net,action,strength=1.):
            if action not in ACTIONS:return
            self.counts['reinforce']+=1;self.call(net,2,value=strength,flag=ACTIONS.index(action))
        def scores(net):
            self.counts['scores']+=1;return self.call(net,3)
        with patch.object(Net,'step',step),patch.object(Net,'reinforce_action',reinforce),patch.object(Net,'action_scores',scores):yield


def inspect(state):
    store=BrainStore(state/'brain.sqlite3')
    with closing(store.connect()) as db:
        rows=db.execute('SELECT trigger,selected_action,base_action_scores_json,action_scores_json,state_pressure_json FROM policy_decisions ORDER BY rowid').fetchall()
        history=verify_subject_history(db)
        result={'policies':[dict(trigger=r['trigger'],selected=r['selected_action'],base=json.loads(r['base_action_scores_json']),scores=json.loads(r['action_scores_json']),pressure=json.loads(r['state_pressure_json'])) for r in rows], 'history_count':len(history),'memory_count':db.execute('SELECT COUNT(*) FROM memories').fetchone()[0], 'waking_tick':store.tick}
    return result


def match_scores(a,b):
    assert a.keys()==b.keys()
    for key in a:assert abs(a[key]-b[key])<=ATOL+RTOL*abs(a[key]),(key,a[key],b[key])
    return max((abs(a[k]-b[k]) for k in a),default=0.)


def run(work,tower):
    verify_kit();verify_source(tower)
    if os.environ.get('PRETORIUS_PHANTA_DONOR'):raise RuntimeError('Pilot excludes donor; unset PRETORIUS_PHANTA_DONOR')
    base=work/'base';base.mkdir();state=base/'state';world=base/'world.json'
    initialize_tower(state,tower,world,epoch='minimus-runtime-pilot')
    pre=[]
    for _ in range(2):pre.append(run_tower_pulse(state,tower,world,authorize=True,steps=100)['choice'])
    initial_hash=digest((state/'pretorius_recurrent.npz').read_bytes());initial=inspect(state);initial_tick=Net.load(state/'pretorius_recurrent.npz').tick
    for arm in ('python','native'):shutil.copytree(base,work/arm)
    bridge=Bridge(work);summaries={};max_base=max_adjusted=0.;matched=0;decisions=0
    def pulse(arm,i):
        root=work/arm
        # Deterministic shared UUID stream for this pulse, no selected actions supplied.
        ids=(uuid.UUID(int=(i+1)*100000+n+1) for n in range(99999))
        with patch('uuid.uuid4',side_effect=lambda:next(ids)):
            p=run_tower_pulse(root/'state',tower,root/'world.json',authorize=True,steps=100)
        receipt=p['source_receipt'];return {k:p[k] for k in ('choice','subject_narrative','background_clock','phantasmagorium_configured')}|{k:receipt[k] for k in ('elapsed','cursor','busy','deceased','replayed')}
    for arm in ('python','native'):assert digest((work/arm/'state'/'pretorius_recurrent.npz').read_bytes())==initial_hash
    results=[]
    for i in range(4):
        a=pulse('python',i)
        with bridge.installed():b=pulse('native',i)
        assert a==b,(i,a,b)
        pa,pb=(inspect(work/arm/'state') for arm in ('python','native'))
        assert len(pa['policies'])==len(pb['policies'])
        for x,y in zip(pa['policies'][len(initial['policies'])+matched:],pb['policies'][len(initial['policies'])+matched:]):
            assert (x['trigger'],x['selected'])==(y['trigger'],y['selected'])
            max_base=max(max_base,match_scores(x['base'],y['base']));max_adjusted=max(max_adjusted,match_scores(x['scores'],y['scores']));matched+=1
            decisions+=x['trigger']=='noesis_world_affordance'
        assert (pa['history_count'],pa['memory_count'],pa['waking_tick'])==(pb['history_count'],pb['memory_count'],pb['waking_tick'])
        results.append(a)
        assert not a['deceased']
    assert decisions>0 and digest((state/'pretorius_recurrent.npz').read_bytes())==initial_hash
    ref,actual=(Net.load(work/arm/'state'/'pretorius_recurrent.npz') for arm in ('python','native'))
    errors=compare_arrays(actual,ref);verify_kit();verify_source(tower)
    assert actual.rng.bit_generator.state==ref.rng.bit_generator.state
    return {'status':'bounded_tower_substitution_pass','prelude_choices':pre,'starting_neural_tick':initial_tick,'starting_checkpoint_sha256':initial_hash,'matched_pulses':results,'matched_policy_records':matched,'matched_situated_decisions':decisions,'native_calls':bridge.counts,'max_base_abs':max_base,'max_final_score_abs':max_adjusted,'final_neural_max_abs':errors,'final_neural_tick':actual.tick,'final_waking_tick':pa['waking_tick'],'final_memory_count':pa['memory_count'],'final_owned_history_count':pa['history_count'],'source_unchanged':True,'original_state_unchanged':True,'rng_preserved':True}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tower-source',type=Path,required=True);args=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='minimus-tower-pilot-') as tmp:print(json.dumps(run(Path(tmp),args.tower_source.resolve()),indent=2))
