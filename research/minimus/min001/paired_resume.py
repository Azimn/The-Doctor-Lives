"""Research-only, single-writer, recoverable paired Tower boundaries."""
import argparse
from contextlib import nullcontext
import fcntl
import json
import os
from pathlib import Path
import shutil
import time
import uuid
from unittest.mock import patch
from test_tower_substitution import Bridge, Net, verify_kit, verify_source, run_tower_pulse, inspect, match_scores, compare_arrays, digest
from doctor_lives.cascade_background import BackgroundLease
from doctor_lives.canonical_background import issue

ARMS=('python','native')
NAME='pretorius_recurrent.npz'
EXPECTED='88bcc50b89f2135b7b0cf2a55feefa8768d22e3ada1df5988d8672becae9c12d'


def inventory(root):
    result={}
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise ValueError('symlink in boundary')
        if p.is_file():result[str(p.relative_to(root))]=digest(p.read_bytes())
        elif not p.is_dir():raise ValueError('nonregular file in boundary')
    return result


def stable(value):return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()


def sync_dir(path):
    fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


def sync_tree(path):
    for p in sorted(path.rglob('*'),key=lambda x:len(x.parts),reverse=True):
        if p.is_file():
            with p.open('rb') as f:os.fsync(f.fileno())
        elif p.is_dir():sync_dir(p)
    sync_dir(path)


def chain(root):
    entries=sorted(p for p in root.iterdir() if p.name.startswith('pair-'))
    prior=None;records=[]
    for i,p in enumerate(entries):
        if p.name!=f'pair-{i:03d}' or not p.is_dir() or p.is_symlink():raise ValueError('boundary gap or invalid entry')
        raw=(p/'receipt.json').read_bytes();r=json.loads(raw)
        if r['index']!=i or r['parent_sha256']!=prior:raise ValueError('receipt chain mismatch')
        if set(x.name for x in p.iterdir())!=set(ARMS)|{'receipt.json'}:raise ValueError('unexpected boundary entry')
        if any(inventory(p/arm)!=r['files'][arm] for arm in ARMS):raise ValueError('boundary inventory mismatch')
        prior=digest(raw);records.append(r)
    return records,prior


def publish(root,stage,r,fault):
    r['files']={arm:inventory(stage/arm) for arm in ARMS}
    (stage/'receipt.json').write_bytes(stable(r));sync_tree(stage)
    if fault=='before_publish':os._exit(91)
    target=root/f"pair-{r['index']:03d}"
    if target.exists():raise FileExistsError(target)
    stage.rename(target);sync_dir(root)
    if fault=='after_publish':os._exit(91)


def initialize(root,base):
    if digest((base/'state'/NAME).read_bytes())!=EXPECTED:raise ValueError('wrong shared base')
    stage=root/('.stage-'+uuid.uuid4().hex);stage.mkdir()
    lease=BackgroundLease('minimus-continuation',8,1,1,time.time_ns()//1000000+86400000)
    for arm in ARMS:
        shutil.copytree(base,stage/arm);issue(stage/arm/'state',lease,authorized=True)
    r={'index':0,'parent_sha256':None,'base_files':inventory(base),'lease_id':lease.lease_id}
    publish(root,stage,r,None)


def advance(root,records,parent,tower,fault):
    i=len(records);prev=root/f'pair-{i-1:03d}';stage=root/('.stage-'+uuid.uuid4().hex);stage.mkdir()
    for arm in ARMS:shutil.copytree(prev/arm,stage/arm)
    scratch=root/('.bridge-'+uuid.uuid4().hex);scratch.mkdir();bridge=Bridge(scratch)
    initial=inspect(stage/'python'/'state');n=len(initial['policies'])
    def pulse(arm):
        ids=(uuid.UUID(int=i*100000+j+1) for j in range(99999))
        with patch('uuid.uuid4',side_effect=lambda:next(ids)),(bridge.installed() if arm=='native' else nullcontext()):
            p=run_tower_pulse(stage/arm/'state',tower,stage/arm/'world.json',authorize=True,steps=100,_background_lease=records[0]['lease_id'],_background_every_ticks=10,_background_during_activity=True)
        receipt=p['source_receipt'];return {k:p[k] for k in ('choice','subject_narrative','background_clock','background_receipt')}|{k:receipt[k] for k in ('elapsed','cursor','busy','deceased','replayed')}
    a=pulse('python')
    if fault=='first_arm':os._exit(91)
    b=pulse('native');assert a==b,(i,a,b)
    pa,pb=(inspect(stage/arm/'state') for arm in ARMS)
    assert len(pa['policies'])==len(pb['policies'])
    assert (pa['history_count'],pa['memory_count'],pa['waking_tick'])==(pb['history_count'],pb['memory_count'],pb['waking_tick'])
    pairs=[]
    for x,y in zip(pa['policies'][n:],pb['policies'][n:]):
        assert (x['trigger'],x['selected'])==(y['trigger'],y['selected'])
        pairs.append(dict(trigger=x['trigger'],selected=x['selected'],max_base_abs=match_scores(x['base'],y['base']),max_score_abs=match_scores(x['scores'],y['scores'])))
    ref,actual=(Net.load(stage/arm/'state'/NAME) for arm in ARMS)
    errors=compare_arrays(actual,ref);assert actual.rng.bit_generator.state==ref.rng.bit_generator.state
    r=dict(index=i,parent_sha256=parent,pulse=a,policies=pairs,neural_tick=actual.tick,waking_tick=pa['waking_tick'],memory_count=pa['memory_count'],owned_history_count=pa['history_count'],max_abs=errors,native_calls=bridge.counts)
    assert inventory(prev/'python')==records[-1]['files']['python'] and inventory(prev/'native')==records[-1]['files']['native']
    verify_kit();verify_source(tower)
    shutil.rmtree(scratch);publish(root,stage,r,fault)


def run(root,base,tower,limit,fault):
    if not __debug__:raise RuntimeError('assertions required')
    if os.environ.get('PRETORIUS_PHANTA_DONOR'):raise ValueError('donor excluded')
    verify_kit();verify_source(tower)
    if root==base or base in root.parents or root in base.parents:raise ValueError('overlapping run and base')
    root.mkdir(parents=True,exist_ok=True)
    with (root/'writer.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        records,parent=chain(root)
        if not records:initialize(root,base);records,parent=chain(root)
        if inventory(base)!=records[0]['base_files']:raise ValueError('base changed')
        for _ in range(limit):
            if len(records)>8 or (len(records)>1 and records[-1]['pulse']['deceased']):break
            advance(root,records,parent,tower,fault);records,parent=chain(root)
            print('committed pair',len(records)-1,records[-1]['pulse']['choice'],flush=True)
        if inventory(base)!=records[0]['base_files']:raise ValueError('base changed')
        return {'completed_pairs':len(records)-1,'head_sha256':parent,'unpublished_attempts':len(list(root.glob('.stage-*'))),'receipts':[{k:v for k,v in r.items() if k not in ('files','base_files')} for r in records]}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--base',type=Path,required=True);p.add_argument('--tower-source',type=Path,required=True);p.add_argument('--pairs',type=int,default=1,choices=range(9));p.add_argument('--fault',choices=('first_arm','before_publish','after_publish'));a=p.parse_args()
    print(json.dumps(run(a.root.resolve(),a.base.resolve(),a.tower_source.resolve(),a.pairs,a.fault),indent=2))
