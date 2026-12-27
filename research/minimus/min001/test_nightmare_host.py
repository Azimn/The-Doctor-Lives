"""Reference host admission plus isolated counterfactuals, no native claim."""
import argparse
from contextlib import closing
from hashlib import sha256
import json, os, tempfile
from pathlib import Path
from unittest.mock import patch
from doctor_lives.small_tower import initialize_tower, run_tower_pulse, SmallTowerSource, _admit_events, verify_source
from doctor_lives.organs import SixOrganRuntime
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
from doctor_lives.tower_ipseity import TowerIpseity, verify_subject_history
from doctor_lives import tower_phantasmagorium as tp
from doctor_lives.lab_phantasmagorium import STATE, _snapshot, _run, _nonfactual
from doctor_lives.phantasmagorium_bridge import verify_archive, DONOR_SHA256


def digest(b):return sha256(b).hexdigest()


def run(root,tower,archive,save):
    verify_source(tower);verify_archive(archive)
    os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)
    state=root/'state';world=root/'world.json';epoch='minimus-nightmare-boundary'
    initialize_tower(state,tower,world,epoch=epoch)
    prelude=[run_tower_pulse(state,tower,world,authorize=True,steps=100)['choice'] for _ in range(2)]
    captured=[]
    def observe(a,request):
        response=_run(a,request);captured.append((request,response));return response
    with patch.object(tp,'_run',observe):
        for i,choice in enumerate(('move_library','read','move_bedchamber','rest','sleep')):
            provider=SmallTowerSource(tower,world);s=provider.snapshot()
            assert choice in {o['key'] for o in s['offers']},(choice,s['offers'])
            for j in range(4):
                provider.pulse({'id':f'minimus-fixture-{i}-{j}','revision':s['revision'],'choice':choice if j==0 else None,'policyRef':f'research-fixture-{i}' if j==0 else None,'steps':1000});s=provider.snapshot()
                if not s['busy']:break
            assert not s['busy'] and not s['deceased']
            runtime=SixOrganRuntime.open(state);port=VirtualWorldEnvironmentPort(runtime,provider,authorized=True)
            _admit_events(runtime,provider,port);runtime.checkpoint()
            print('completed',choice,flush=True)
    nights=[(q,a) for q,a in captured if q['op']=='night'];assert len(nights)==1
    q,a=nights[0];assert _nonfactual(a['result'],'dreamed_not_lived') and _nonfactual(a['recall'],'dreamed_not_lived')
    runtime=SixOrganRuntime.open(state);brain=runtime._port.brain;store=brain.store;subject=TowerIpseity(brain)
    with closing(store.connect()) as db:
        history=verify_subject_history(db)
        reports=[json.loads(x[0]) for x in db.execute("SELECT value FROM meta WHERE key LIKE 'phantasmagorium:tower-event:%'")]
        dreams=[dict(x) for x in db.execute("SELECT id,kind,evidence_class,external FROM memories WHERE kind='dream_recollection'")]
    sleep=next(x for x in reports if x['source_operation']=='sleep')
    assert not any(sleep[k] for k in ('world_authority','factual_memory_eligible','motor_authority'))
    assert all(d['evidence_class']=='dreamed_not_lived' and d['external'] for d in dreams)
    snapshot=_snapshot(store.meta(STATE),epoch);assert snapshot['files']==a['files'] and snapshot['nights']==1
    provider=SmallTowerSource(tower,world);s=provider.snapshot();row=next(r for r in s['events'] if r['kind']=='completed' and r['operation']=='sleep');receipt=provider.event_receipt(row)
    before=store.digest();tick=brain.neural.tick;world_hash=digest(world.read_bytes())
    assert tp.sync_tower_phantasmagorium(store,provider,receipt,sleep['source_memory_id'],archive,subject=subject)==sleep
    try:tp.sync_tower_phantasmagorium(store,provider,receipt,'nonexistent-memory',archive,subject=subject)
    except PermissionError:pass
    else:raise AssertionError('mismatched source admitted')
    assert store.digest()==before and brain.neural.tick==tick
    report={'status':'reference_stage_pass','prelude':prelude,'actual_sleep':{'nightmare':a['result']['nightmare'],'recollection':a['recall']['has_recollection'],'echo':a['echo'],'seed':q['seed'],'neural_tick':tick,'waking_tick':store.tick,'owned_history_entries':len(history),'dream_memory_count':len(dreams),'continuity_files':len(snapshot['files']),'authority_flags_false':True,'exact_replay':True,'mismatched_source_rejected':True},'counterfactuals':[]}
    save(report)
    for seed in range(32):
        out=_run(archive,dict(q,seed=seed));r=out['result'];recall=out['recall'];echo=out['echo']
        assert _nonfactual(r,'dreamed_not_lived') and _nonfactual(recall,'dreamed_not_lived')
        assert type(r['nightmare']) is bool
        report['counterfactuals'].append({'seed':seed,'nightmare':r['nightmare'],'nightmare_kind':r['nightmare_kind'],'recollection':recall['has_recollection'],'echo':echo})
        save(report)
    assert store.digest()==before and brain.neural.tick==tick and digest(world.read_bytes())==world_hash
    report.update(status='reference_and_worker_controls_pass',canonical_state_unchanged_by_counterfactuals=True,native_integration_exercised=False,archive_unchanged=digest(archive.read_bytes())==DONOR_SHA256)
    save(report)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tower-source',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    def save(report):a.report.write_text(json.dumps(report,indent=2)+'\n')
    with tempfile.TemporaryDirectory(prefix='minimus-nightmare-') as tmp:run(Path(tmp),a.tower_source.resolve(),a.archive.resolve(),save)
