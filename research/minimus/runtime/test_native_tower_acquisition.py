"""Authentic pinned-provider non-social receipt acquisition, same native brain.
External test harness selects the world activity; no native motor claim."""
import argparse, contextlib, hashlib, json, os, pathlib, shutil, sqlite3, subprocess, sys
from dataclasses import asdict
import numpy as np
from test_rt_n01 import decode, envelope, FIELDS
from test_rt_n06 import frozen_copy, table
HERE=pathlib.Path(__file__).resolve().parent
KEY='33'*32

def run(a):
    sys.path.insert(0,str(a.root))
    from doctor_lives.small_tower import initialize_tower, SmallTowerSource
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
    from doctor_lives.tower_ipseity import TowerIpseity, verify_subject_history
    from doctor_lives.neural import ACTIONS
    from doctor_lives.canonical_affectus_weather import load_reviewed_weather
    a.out.mkdir()
    epoch='minimus-tower-native'
    world=a.out/'world.json'; founder=a.out/'founder'
    initialize_tower(founder,a.tower,world,epoch=epoch)
    provider=SmallTowerSource(a.tower,world);provider.snapshot()
    runtime=SixOrganRuntime.open(founder);ref=runtime._port.brain
    port=VirtualWorldEnvironmentPort(runtime,provider,authorized=True)
    source=a.out/'source.sqlite3';frozen_copy(ref.store.path,source)
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE minimus_native_sources(source_id TEXT PRIMARY KEY NOT NULL,source_type TEXT NOT NULL,key_hex TEXT NOT NULL)")
        db.execute("INSERT INTO minimus_native_sources VALUES('small-tower','world',?)",(KEY,))
    pack=a.out/'start.minp';pack.write_bytes(envelope(ref.neural,ref.neural_path.read_bytes(),ACTIONS))
    native=a.out/'native.sqlite3'
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    def call(*args,exe=None,code=0,fault=None,binary=False):
        env=dict(os.environ,PATH='/nonexistent')
        env.pop('MINIMUS_TEST_WEATHER_PAIR',None)
        if fault:env['MINIMUS_RT_FAULT']=fault
        p=subprocess.run([str(exe or a.exe),*map(str,args)],env=env,capture_output=True,timeout=60)
        assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors='replace'))
        if code:return None
        return p.stdout if binary else json.loads(p.stdout)
    call('init-certified-quiet',native,source,pack,sha(pack),call('certified-quiet-source-digest',source)['custody_sha256'])
    initial=a.out/'initial.sqlite3';shutil.copyfile(native,initial)
    from test_tower_two_speaker import exercise as exercise_two_speaker
    exercise_two_speaker(initial,a.out/'named-correct-target',epoch,call,table,KEY,henry_fatigue=True,named=True)
    exercise_two_speaker(initial,a.out/'named-wrong-target',epoch,call,table,KEY,hunger=True,reported=True,named=True)
    exercise_two_speaker(initial,a.out/'interrupted-target',epoch,call,table,KEY,henry_fatigue=True,named=True,interrupted=True)
    exercise_two_speaker(initial,a.out/'two-speaker',epoch,call,table,KEY)
    exercise_two_speaker(initial,a.out/'henry-own-fatigue',epoch,call,table,KEY,henry_fatigue=True)
    exercise_two_speaker(initial,a.out/'henry-reported-fatigue',epoch,call,table,KEY,henry_fatigue=True,reported=True)
    exercise_two_speaker(initial,a.out/'rosa-reported-fatigue',epoch,call,table,KEY,reported=True)
    exercise_two_speaker(initial,a.out/'regulation-owned-fatigue',epoch,call,table,KEY,regulation=True)
    exercise_two_speaker(initial,a.out/'regulation-reported-fatigue',epoch,call,table,KEY,regulation=True,reported=True)
    for reported in (False, True):
        label='reported' if reported else 'owned'
        exercise_two_speaker(initial,a.out/('hunger-regulation-'+label),epoch,call,table,KEY,hunger=True,regulation=True,reported=reported)
        exercise_two_speaker(initial,a.out/('hunger-fallback-'+label),epoch,call,table,KEY,hunger=True,reported=reported)
    donor=load_reviewed_weather(a.root/'doctor_lives/data/affectus_donor')
    weather=donor.Affectus(donor.AffectusConfig(seed=1842))
    node_script="""const {TowerReadProvider}=require(process.argv[1]+'/tower_read_provider.js');
const {signReceipt}=require(process.argv[1]+'/tower_sign_receipt.js');
const fs=require('node:fs'),v=JSON.parse(fs.readFileSync(0,'utf8'));
const p=new TowerReadProvider(v.root,v.world,v.epoch);
console.log(JSON.stringify(signReceipt(p,v.receipt,v.state,v.digest,Buffer.from(v.key,'hex'))));"""
    serial=0
    def args_for(path,r,*,alter=None,refuse=False):
        nonlocal serial
        state=call('certified-quiet-inspect',path)
        receipt=asdict(r);receipt.update(alter or {})
        payload=dict(root=str(a.tower),world=str(world),epoch=epoch,receipt=receipt,state=state,
                     digest=call('certified-fingerprint',path)['state_sha256'],key=KEY)
        p=subprocess.run(['node','-e',node_script,str(HERE/'tower_provider')],input=json.dumps(payload),text=True,capture_output=True,timeout=60)
        if refuse:assert p.returncode!=0;return None
        assert p.returncode==0,p.stderr
        out=json.loads(p.stdout);serial+=1
        text=a.out/f'percept-{serial}.txt';token=a.out/f'token-{serial}.txt'
        text.write_bytes(out['text'].encode());token.write_text(out['token'])
        return ('certified-tower-sense',path,out['epoch'],out['kind'],out['event'],out['tick'],out['operation'],text,token)
    def verify_history(path,mid,organ):
        with contextlib.closing(sqlite3.connect(path)) as db:
            db.row_factory=sqlite3.Row
            entries=verify_subject_history(db)
        h=next(x for x in entries if x['key']=='ipseity:tower-history:acquisition:'+mid)
        assert h['memory_binding']['id']==mid and h['content'][0]['organ']==organ and h['content'][0]['attribution']=='lived'
        assert any(x['key']=='ipseity:tower-history:affect:'+mid for x in entries)
    transitions=0;max_error=0.
    def consume(r):
        nonlocal transitions,max_error
        assert provider.verify_receipt(r) and r.actor is None
        args=args_for(native,r)
        before=call('certified-quiet-inspect',native)
        result=call(*args)
        assert result['scope']=='certified_tower_receipt_ingress' and not result['motor_authority']
        assert result['waking_tick']==before['waking_tick']+1 and result['neural_tick']==before['neural_tick']+1
        mid=result['memory_id'];source='virtual-world:small-tower:'+epoch+':'+r.kind+':'+r.event_id
        m=table(native,'SELECT kind,source,text,evidence_class,external FROM memories WHERE id=?',(mid,))[0]
        assert tuple(m)==('virtual_world_observation',source,r.first_person,'lived_runtime_memory',0)
        verify_history(native,mid,'Corpus' if r.kind=='action' else 'Sensus')
        admitted=port._admit(r,kind=r.kind)
        refmem=ref.store.get_memory(admitted.memory_id)
        assert refmem['kind']==m[0] and refmem['source']==m[1] and refmem['text']==m[2]
        assert admitted.memory_id in TowerIpseity(ref).owned_memory_ids()
        _,nt,arrays=decode(call('certified-quiet-export',native,binary=True))
        _,rt,other=decode(envelope(ref.neural,ref.neural_path.read_bytes(),ACTIONS))
        assert nt==rt
        for name in FIELDS:
            np.testing.assert_allclose(arrays[name],other[name],rtol=2e-5,atol=2e-6)
            max_error=max(max_error,float(np.max(np.abs(arrays[name].astype('float64')-other[name].astype('float64')))))
        # Original donor dynamics for the exact witnessed activity.
        drivers=[]
        if r.kind=='action':
            if r.operation in ('rest','sleep'):drivers.append(donor.DriverEvent('rest_density',.8 if r.operation=='sleep' else .45,source))
            else:drivers.append(donor.DriverEvent('goal_progress',.2 if r.operation=='doctor_move' else .6,source))
        elif r.first_person=='I could not complete my intended activity.':drivers.append(donor.DriverEvent('goal_impediment',.6,source))
        transitions+=1;weather.step(transitions,tuple(drivers))
        snap=weather.snapshot()
        state=json.loads(table(native,"SELECT value FROM meta WHERE key='six_organ_canonical_weather_v1'")[0][0])
        assert state['last_tick']==transitions and state['event_seq']==snap['event_seq']
        for name,keys in [('state',donor.DIMS),('sensitivity',donor.DRIVER_KINDS),('opponent',donor.DRIVER_KINDS)]:
            np.testing.assert_allclose([float(v) for v in state[name]],[snap[name][k] for k in keys],rtol=0,atol=1e-12)
        row=table(native,'SELECT driver_json,report_json FROM minimus_affectus_events WHERE memory_id=?',(mid,))[0]
        assert len(json.loads(row[0]))==len(drivers)
        assert json.loads(row[1])['felt']==weather.emit_interoception(transitions,'fixture').value
        # Even a newly signed duplicate is refused without a new acquisition.
        old=sha(native);call(*args,code=2);call(*args_for(native,r),code=2);assert sha(native)==old
    first=provider.observe()
    args_for(native,first,alter={'first_person':'I invented a flask.'},refuse=True)
    args_for(native,first,alter={'world_epoch':'foreign'},refuse=True)
    for fault in ('weather-receipt','sensory-before-commit','sensory-after-commit'):
        path=a.out/(fault+'.sqlite3');shutil.copyfile(initial,path)
        old=sha(path);args=args_for(path,first)
        call(*args,exe=a.fault,fault=fault,code=91)
        call('certified-quiet-inspect',path)
        committed=fault=='sensory-after-commit'
        if not committed:assert sha(path)==old
        call(*args,code=2 if committed else 0)
        assert len(table(path,'SELECT id FROM memories WHERE source LIKE ?',('virtual-world:small-tower:'+epoch+':%',)))==1
    consume(first)
    s=provider.snapshot()
    action=next(o['key'] for o in s['offers'] if o['key'].startswith('move_'))
    after=s['cursor'];pid='test_external_policy'
    provider.pulse({'id':'test_movement','steps':1000,'revision':s['revision'],'choice':action,'policyRef':pid})
    s=provider.snapshot(after);n=0
    while s['busy'] and n<10:
        n+=1;provider.pulse({'id':f'test_continue_{n}','steps':1000,'revision':s['revision'],'choice':None,'policyRef':None});s=provider.snapshot(after)
    row=next(e for e in s['events'] if e['kind']=='completed' and e['policyRef']==pid)
    r=provider.event_receipt(row)
    assert r.operation=='doctor_move'
    args_for(native,r,alter={'operation':'sleep'},refuse=True)
    args_for(native,first,refuse=True)
    consume(r);consume(provider.observe())
    # Test actual owned choice on the same learned native cartridge.
    from doctor_lives.tower_regulation import appraisal
    import hmac
    choice_script=node_script.replace('{signReceipt}','{signOffers}').replace('signReceipt(p,v.receipt,v.state,v.digest,','signOffers(p,v.state,v.digest,')
    def choice_args(path,label,alter=None):
        state=call('certified-quiet-inspect',path)
        digest=call('certified-fingerprint',path)['state_sha256']
        p=subprocess.run(['node','-e',choice_script,str(HERE/'tower_provider')],input=json.dumps(dict(root=str(a.tower),world=str(world),epoch=epoch,state=state,digest=digest,key=KEY)),text=True,capture_output=True,timeout=60)
        assert p.returncode==0,p.stderr
        out=json.loads(p.stdout)
        if alter is not None:
            values=json.loads(out['packet']);alter(values)
            out['packet']=json.dumps(values,separators=(',',':'))
            msg='\n'.join(['MINIMUS:AS004:tower-situated:v1','pretorius',epoch,'observation',out['revision'],str(state['waking_tick']),str(state['state_revision']),state['checkpoint_sha256'],digest,out['packet']])
            out['token']=hmac.new(bytes.fromhex(KEY),msg.encode(),hashlib.sha256).hexdigest()
        f=a.out/(label+'.offers.json');t=a.out/(label+'.offers.token')
        f.write_text(out['packet'],encoding='utf-8');t.write_text(out['token'])
        return ('certified-tower-situated',path,epoch,'observation',out['revision'],f,t)
    start=a.out/'choice-start.sqlite3';shutil.copyfile(native,start)
    args=choice_args(native,'native-choice')
    before=call('certified-quiet-inspect',native);world_before=sha(world)
    got=call(*args);post=call('certified-quiet-inspect',native)
    assert not got['motor_authority'] and sha(world)==world_before
    offers=json.loads(args[-2].read_text())
    snapshot=provider.snapshot()
    assert args[4]==snapshot['revision']
    assert [(o['key'],o['text']) for o in offers]==[(o['key'],o['text']) for o in snapshot['offers']]
    obs=provider.observe().first_person
    prior=[r[0] for r in table(start,"SELECT text FROM memories WHERE active=1 AND external=0 AND evidence_class='lived_runtime_memory' AND substr(source,1,length(?))=? ORDER BY created_tick DESC,id DESC LIMIT 128",('virtual-world:small-tower:'+epoch+':observation:',)*2)]
    expected=appraisal([obs],offers,prior)
    audit=got['appraisal'];rows=audit['offer_appraisals'];direct=audit['shared_direct_memory_scores']
    assert audit['tower_revision']==snapshot['revision']
    assert set(rows)=={o['key'] for o in offers}
    for key,row in rows.items():
        assert row['regulatory']==expected.get(key,0.)
        fam=row['state_pressure']['families'];t=row['tendency']
        pressure=max(-.05,min(.05,max(fam['commitments'][t],fam['commitments']['persist'])+fam['history'][t]+fam['relationships'][t]+fam['concerns'][t]))
        assert row['state_pressure']['history_retrieval_ids']==[mid for mid,_ in direct]
        assert np.isclose(row['base'],.20*audit['abstract_action_scores'][t],atol=1e-12)
        assert np.isclose(got['action_scores'][key],row['base']+row['regulatory']+pressure,atol=1e-12)
    assert got['selected_action']==max(sorted(rows),key=got['action_scores'].get)
    assert post['waking_tick']==before['waking_tick'] and post['neural_tick']==before['neural_tick'] and post['state_revision']==before['state_revision']+5
    with contextlib.closing(sqlite3.connect(native)) as db:
        db.row_factory=sqlite3.Row;h=verify_subject_history(db)[-1]
    assert h['phase']=='decision' and h['content'][0]['text']=='I intend to '+rows[got['selected_action']]['text'][8:]
    assert call('certified-tower-situated-inspect',native,epoch,'observation',args[4])==got
    old=sha(native);call(*args,code=2);call(*choice_args(native,'duplicate-choice'),code=2);assert sha(native)==old
    for label in ('situated-abstract','situated-decision','situated-after-commit'):
        path=a.out/(label+'.sqlite3');shutil.copyfile(start,path);old=sha(path)
        ar=choice_args(path,label)
        call(*ar,exe=a.fault,fault=label,code=91)
        call('certified-quiet-inspect',path)
        if label!='situated-after-commit':
            assert sha(path)==old
            call(*ar)
        else:call(*ar,code=2)
        assert call('certified-tower-situated-inspect',path,epoch,'observation',ar[4])['selected_action']==got['selected_action']
    path=a.out/'altered-choice.sqlite3';shutil.copyfile(start,path)
    ar=choice_args(path,'nonzero-regulation',lambda values:values[0].update(regulatory=.19))
    old=sha(path);call(*ar,code=2);assert sha(path)==old
    ar=choice_args(path,'tamper');ar[-2].write_text(ar[-2].read_text()+' ')
    call(*ar,code=2);assert sha(path)==old
    # Execute the native decision, never an externally chosen activity.
    # Test host dispatches exactly the persisted policy; original provider
    # owns physics and its idempotent request. No production host claim.
    pid=got['policy_id'];selected=got['selected_action'];rid='telos_tower_'+pid
    def commitment(path):
        return table(path,"SELECT status,source,description,outcome FROM commitments WHERE id=?",(rid,))[0]
    assert commitment(native)[0]=='open' and commitment(native)[1]=='telos:native:tower:'+pid
    assert commitment(native)[2]==rows[selected]['text'][8:].rstrip('.')
    # Verify open intention is reacquired through the actual native policy.
    q=a.out/'intention-query.txt';q.write_text(rows[selected]['text'])
    lookup=call('policy-bridge',native,'--certified-retrieval',q,14)
    assert lookup['ownership_required'] and rid in lookup['owned_intention_ids']
    for label in ('situated-abstract','situated-decision','situated-after-commit'):
        assert commitment(a.out/(label+'.sqlite3'))[0]=='open'
    s=provider.snapshot();assert s['revision']==audit['tower_revision']
    assert selected in [o['key'] for o in s['offers']]
    after=s['cursor']
    req=dict(id='native_'+pid,steps=1000,revision=s['revision'],choice=selected,policyRef=pid)
    provider.pulse(req)
    s=provider.snapshot(after);n=0
    while s['busy'] and n<10:
        n+=1;provider.pulse(dict(id='native_resume_'+str(n),steps=1000,revision=s['revision'],choice=None,policyRef=None));s=provider.snapshot(after)
    assert not s['busy']
    event=next(e for e in s['events'] if e['kind']=='completed' and e['policyRef']==pid)
    r=provider.event_receipt(event)
    assert provider.verify_receipt(r)
    # Use the independently verified JS event (including exact policy ref)
    # for the signature, not a host-supplied guessed operation or origin.
    outcome_script="""const {TowerReadProvider}=require(process.argv[1]+'/tower_read_provider.js');
const {signOutcome}=require(process.argv[1]+'/tower_sign_receipt.js');
const fs=require('node:fs'),v=JSON.parse(fs.readFileSync(0,'utf8'));
const p=new TowerReadProvider(v.root,v.world,v.epoch);
const event=p.snapshot(v.sequence-1).events.find(e=>e.sequence===v.sequence);
if(v.alter)Object.assign(event,v.alter);
console.log(JSON.stringify(signOutcome(p,event,v.state,v.digest,Buffer.from(v.key,'hex'))));"""
    def outcome_args(path,label,alter=None,refuse=False):
        state=call('certified-quiet-inspect',path)
        digest=call('certified-fingerprint',path)['state_sha256']
        p=subprocess.run(['node','-e',outcome_script,str(HERE/'tower_provider')],input=json.dumps(dict(root=str(a.tower),world=str(world),epoch=epoch,state=state,digest=digest,key=KEY,sequence=event['sequence'],alter=alter)),text=True,capture_output=True,timeout=60)
        if refuse:assert p.returncode!=0;return
        assert p.returncode==0,p.stderr
        o=json.loads(p.stdout);f=a.out/(label+'.outcome.txt');t=a.out/(label+'.outcome.token')
        f.write_text(o['text'],encoding='utf-8');t.write_text(o['token'])
        return ('certified-tower-outcome',path,o['epoch'],o['kind'],o['event'],o['tick'],o['operation'],f,t,o['policy'],o['source_hash'])
    assert commitment(native)[0]=='open'
    outcome_args(native,'bad-origin',{'policy_ref':'forged'},True)
    outcome_args(native,'bad-hash',{'sha256':'0'*64},True)
    args=outcome_args(native,'actual-outcome')
    old=sha(native)
    wrong=list(args);wrong[-2]='other_policy';call(*wrong,code=2);assert sha(native)==old
    for fault in ('tower-outcome-closed','sensory-before-commit','sensory-after-commit'):
        path=a.out/(fault+'-outcome.sqlite3');shutil.copyfile(native,path);old=sha(path)
        ar=outcome_args(path,fault+'-outcome')
        call(*ar,exe=a.fault,fault=fault,code=91)
        call('certified-quiet-inspect',path)
        if fault!='sensory-after-commit':
            assert sha(path)==old and commitment(path)[0]=='open'
            call(*ar)
        else:call(*ar,code=2)
        assert commitment(path)[0]=='kept'
    result=call(*args)
    assert result['scope']=='certified_tower_outcome_ingress' and result['intention_closed']
    # A particular outcome need not have lexical overlap with its originating goal.
    # The retrieval preview above verifies reacquisition independently of overlap.
    assert commitment(native)[0]=='kept' and commitment(native)[3]==r.first_person
    full=json.loads(table(native,"SELECT value FROM meta WHERE key=?",('small-tower:native-verified-outcome:'+pid,))[0][0])
    assert full['memory_id']==result['memory_id'] and full['event_id']==r.event_id
    verify_history(native,result['memory_id'],'Corpus')
    old=sha(native);call(*args,code=2);call(*outcome_args(native,'fresh-duplicate'),code=2);assert sha(native)==old
    print(json.dumps(dict(native_selected_activity=selected,native_intentions_reserved=1,verified_native_intentions_closed=1,outcome_crash_controls=3,host_refusals=2,native_motor_scheduler=False)))
    print(json.dumps(dict(native_tower_choices=1,feasible_offers=len(offers),selected=got['selected_action'],regulation_comparisons=len(offers),choice_crash_controls=3,motor_authority=False)))
    print(json.dumps(dict(authentic_tower_acquisitions=transitions,neural_max_abs_error=max_error,weather_ticks=transitions,crash_controls=3,host_refusals=4,motor_authority=False)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','tower','exe','fault','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
