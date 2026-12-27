"""Pinned donor, controlled verified Tower activities, then ordinary policy."""
import argparse
from contextlib import closing, nullcontext
import json, os, shutil, tempfile, uuid, zipfile
from pathlib import Path
from unittest.mock import patch
from test_tower_substitution import Bridge, Net, verify_kit, verify_source, inspect, compare_arrays, match_scores, digest, BrainStore, SmallTowerSource, run_tower_pulse
from test_host_controls import inventory, EXPECTED, NAME, ARMS
from doctor_lives.organs import SixOrganRuntime
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
from doctor_lives.small_tower import _admit_events
from doctor_lives.tower_ipseity import TowerIpseity, verify_subject_history
from doctor_lives.tower_phantasmagorium import sync_tower_phantasmagorium, retrieval_motifs, require_archive, CURSOR, LATEST_FANCY
from doctor_lives.lab_phantasmagorium import STATE, _snapshot, _run, _nonfactual
from doctor_lives.phantasmagorium_bridge import verify_archive, DONOR_SHA256


def donor_check(archive):
    verify_archive(archive)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        prefix='Phantasmagorium_v0.5/'
        m=json.loads(z.read(prefix+'RELEASE_MANIFEST.json'))
        for f in m['files']:
            b=z.read(prefix+f['path']);assert len(b)==f['bytes'] and digest(b)==f['sha256']
        assert len(m['files'])==m['file_count']==141
    return 141


def facade(archive):
    request={'pin':DONOR_SHA256,'files':{},'day':1,'seed':42,'cues':['I read a page of a book about the moon.'],'op':'fancy','scene':{'initial_scene':{'entities':[{'id':'book','kind':'book','properties':{'form':'bound volume'}},{'id':'page','kind':'page','properties':{'words':'The moon is cold.'}}],'relations':[]},'max_fragments':4}}
    f=_run(archive,request);assert f['result']['fragments'] and _nonfactual(f['result'],'hypothetical_only')
    request.update(files=f['files'],op='night',seed=123);n1=_run(archive,request)
    request.update(files=n1['files'],day=2,seed=333);n2=_run(archive,request)
    for n in (n1,n2):assert _nonfactual(n['result'],'dreamed_not_lived') and _nonfactual(n['recall'],'dreamed_not_lived')
    assert n2['result']['day']==2 and n2['result']['id']==n1['result']['id']+1 and 'dream_ecology/dream_journal.json' in n2['files']
    return {'fancy_fragments':len(f['result']['fragments']),'night_ids':[n1['result']['id'],n2['result']['id']],'recollections':[n1['recall']['has_recollection'],n2['recall']['has_recollection']]}


def run(work,base,tower,archive,report_path):
    verify_kit();verify_source(tower);assert donor_check(archive)==141
    assert digest((base/'state'/NAME).read_bytes())==EXPECTED
    before=inventory(base);bridge=Bridge(work);report={'status':'incomplete','donor_sha256':DONOR_SHA256,'manifest_files':141,'facade':facade(archive),'phases':[]}
    def save():report_path.write_text(json.dumps(report,indent=2)+'\n')
    save()
    for arm in ARMS:shutil.copytree(base,work/arm)
    def perform(arm,index,fn):
        ids=(uuid.UUID(int=(index+70)*100000+j+1) for j in range(99999))
        with patch('uuid.uuid4',side_effect=lambda:next(ids)), (bridge.installed() if arm=='native' else nullcontext()):
            return fn(work/arm/'state',work/arm/'world.json')
    def activity(state,world,choice,index):
        provider=SmallTowerSource(tower,world);s=provider.snapshot();assert choice in {o['key'] for o in s['offers']},(choice,s['offers'])
        receipts=[]
        for j in range(4):
            req={'id':f'minimus-fixture-{index}-{j}','revision':s['revision'],'choice':choice if j==0 else None,'policyRef':f'research-fixture-{index}' if j==0 else None,'steps':1000}
            r=provider.pulse(req);receipts.append(r);s=provider.snapshot()
            if not s['busy']:break
        assert not s['busy'] and not s['deceased']
        runtime=SixOrganRuntime.open(state);port=VirtualWorldEnvironmentPort(runtime,provider,authorized=True)
        _admit_events(runtime,provider,port);runtime.checkpoint()
        return receipts
    def examine(arm):
        state=work/arm/'state';brain=SixOrganRuntime.open(state)._port.brain;store=brain.store
        with closing(store.connect()) as db:
            history=verify_subject_history(db)
            imagery=[{'key':e['key'],'phase':e['phase'],'content':e['content']} for e in history if e['phase']=='imagination']
            reports=[json.loads(x[0]) for x in db.execute("SELECT value FROM meta WHERE key LIKE 'phantasmagorium:tower-event:%' ORDER BY key")]
            dreams=[dict(x) for x in db.execute("SELECT id,text,source,kind,evidence_class,external FROM memories WHERE kind='dream_recollection' ORDER BY created_tick,id")]
        for r in reports:assert not any(r[k] for k in ('world_authority','factual_memory_eligible','motor_authority'))
        for d in dreams:assert d['evidence_class']=='dreamed_not_lived' and d['external'] and d['text'].startswith('I recall a dream: ')
        raw=store.meta(STATE);env=json.loads(raw) if raw else None
        if env:assert _snapshot(raw,'minimus-runtime-pilot')==env['payload']
        provider=SmallTowerSource(tower,work/arm/'world.json');s=provider.snapshot();observation='virtual-world:small-tower:'+s['epoch']+':observation:'+s['revision'][:48]
        motifs=retrieval_motifs(store,observation,subject=TowerIpseity(brain))
        return dict(reports=reports,imagery=imagery,dreams=dreams,envelope=env,motifs=motifs,history_count=len(history),waking_tick=store.tick)
    def check(label):
        a,b=(examine(arm) for arm in ARMS);assert a==b,('donor continuity differs',label)
        ref,actual=(Net.load(work/arm/'state'/NAME) for arm in ARMS)
        errors=compare_arrays(actual,ref);assert actual.rng.bit_generator.state==ref.rng.bit_generator.state
        env=a.pop('envelope');a['envelope_sha256']=env['sha256'] if env else None;a['nights']=env['payload']['nights'] if env else 0;a['continuity_files']=len(env['payload']['files']) if env else 0
        a.update(label=label,neural_tick=actual.tick,max_abs=errors,native_calls=dict(bridge.counts));report['phases'].append(a);save()
        print('matched',label,'donor reports',len(a['reports']),'nights',a['nights'],'motifs',len(a['motifs']),flush=True)
    for i,choice in enumerate(('move_library','read','move_bedchamber','rest','sleep')):
        a,b=(perform(arm,i,lambda s,w:activity(s,w,choice,i)) for arm in ARMS)
        assert a==b,(choice,a,b);check(choice)
    last=report['phases'][-1];assert {x['source_operation'] for x in last['reports']}=={'read','rest','sleep'} and last['nights']==1
    for arm in ARMS:
        state=work/arm/'state';provider=SmallTowerSource(tower,work/arm/'world.json');s=provider.snapshot();runtime=SixOrganRuntime.open(state);brain=runtime._port.brain;store=brain.store
        last_sleep=next(r for r in last['reports'] if r['source_operation']=='sleep')
        row=next(r for r in s['events'] if r['kind']=='completed' and r['operation']=='sleep');receipt=provider.event_receipt(row)
        old=store.digest();tick=brain.neural.tick
        assert sync_tower_phantasmagorium(store,provider,receipt,last_sleep['source_memory_id'],archive,subject=TowerIpseity(brain))==last_sleep
        assert store.digest()==old and brain.neural.tick==tick
        with patch.dict(os.environ,{'PRETORIUS_PHANTA_DONOR':''}):
            try:require_archive(store)
            except FileNotFoundError:pass
            else:raise AssertionError('missing activated donor accepted')
    bad=work/'changed.zip';bad.write_bytes(archive.read_bytes()+b'x')
    try:verify_archive(bad)
    except PermissionError:pass
    else:raise AssertionError('changed donor accepted')
    report['controls']={'exact_source_replay':True,'cold_reopen':True,'missing_activated_donor':True,'changed_donor':True};save()
    initial=inspect(work/'python'/'state');n=len(initial['policies'])
    def pulse(s,w):return run_tower_pulse(s,tower,w,authorize=True,steps=100,require_phantasmagorium=True)
    a,b=(perform(arm,5,pulse) for arm in ARMS);assert a==b
    pa,pb=(inspect(work/arm/'state') for arm in ARMS);assert len(pa['policies'])==len(pb['policies']) and len(pa['policies'])>n
    comparisons=[]
    for x,y in zip(pa['policies'][n:],pb['policies'][n:]):
        assert (x['trigger'],x['selected'])==(y['trigger'],y['selected'])
        comparisons.append({'trigger':x['trigger'],'selected':x['selected'],'base_error':match_scores(x['base'],y['base']),'score_error':match_scores(x['scores'],y['scores'])})
        if x['trigger']=='noesis_world_affordance':
            p,q=x['pressure']['phantasmagorium'],y['pressure']['phantasmagorium'];assert p==q and p['retrieval_cues'] and not any(p[k] for k in ('world_authority','motor_authority','lived_fact_authority'));report['selector_imagination']=p
    assert 'selector_imagination' in report
    check('ordinary_pulse');report.update(status='bounded_phantasmagorium_substitution_pass',ordinary_choice=a['choice'],policies=comparisons)
    assert inventory(base)==before;verify_kit();verify_source(tower);donor_check(archive);report['source_and_base_unchanged']=True;save()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--tower-source',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    archive=a.archive.resolve();os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)
    with tempfile.TemporaryDirectory(prefix='minimus-phanta-') as tmp:run(Path(tmp),a.base.resolve(),a.tower_source.resolve(),archive,a.report.resolve())
