"""RT-N08: cold native ingress from authenticated external test sources.
Use actual developed RT-N06 founder; Python is test driver/original oracle only.
"""
import argparse
import contextlib
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from test_rt_n06 import sha, blob, PINS, table, original_rows, frozen_copy, envelope, decode, FIELDS

SCHEMA = """CREATE TABLE minimus_native_sources(
 source_id TEXT PRIMARY KEY NOT NULL,source_type TEXT NOT NULL
 CHECK(source_type IN ('visual','auditory')),key_hex TEXT NOT NULL CHECK(length(key_hex)=64))"""
def full_state(path):
    with contextlib.closing(sqlite3.connect(path)) as db:
        schema=db.execute("SELECT type,name,tbl_name,sql FROM sqlite_master ORDER BY type,name").fetchall()
        rows={}
        for typ,name,_,_ in schema:
            if typ=='table':
                rows[name]=db.execute('SELECT rowid,* FROM "'+name.replace('"','""')+'" ORDER BY rowid').fetchall()
        return schema,rows

def run(a):
    assert __debug__
    for p,h in PINS.items(): assert blob((a.root/'doctor_lives'/p).read_bytes())==h,p
    sys.path.insert(0,str(a.root))
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.neural import ACTIONS
    from doctor_lives.ingress import project_raw_ingress
    from doctor_lives.projection import ProjectionContext
    from doctor_lives.tower_ipseity import verify_subject_history
    from doctor_lives import store as original_store
    a.out.mkdir()
    env=dict(os.environ,PATH='/nonexistent');env.pop('MINIMUS_RT_FAULT',None)
    checks=[];pairs=[];resources=[]
    def check(name,condition):
        assert condition,name
        checks.append(name)
    def call(*args,exe=None,code=0,fault=None,binary=False,measure=None):
        e=dict(env)
        if fault:e['MINIMUS_RT_FAULT']=fault
        cmd=[str(exe or a.exe),*map(str,args)]
        if measure:cmd=['/usr/bin/time','-f','%M %e','-o',str(measure),*cmd]
        p=subprocess.run(cmd,env=e,capture_output=True,timeout=60)
        assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors='replace'))
        if measure:
            rss,wall=measure.read_text().split()
            resources.append(dict(case=measure.stem,peak_rss_kib=int(rss),wall_seconds=float(wall)))
        if code:return
        return p.stdout if binary else json.loads(p.stdout)
    founder=a.rt06/'founder'
    original_pack=(a.rt06/'founder.minp').read_bytes()
    pack=a.out/'founder.minp';pack.write_bytes(original_pack)
    original_source=(founder/'pretorius_recurrent.npz').read_bytes()
    source_db=a.rt06/'frozen.sqlite3'
    source_sha=sha(source_db.read_bytes())
    frozen=a.out/'registered-frozen.sqlite3'
    frozen_copy(source_db,frozen)
    keys={'eye-fixture':secrets.token_bytes(32),'ear-fixture':secrets.token_bytes(32)}
    types={'eye-fixture':'visual','ear-fixture':'auditory'}
    with sqlite3.connect(frozen) as db:
        db.execute(SCHEMA)
        db.executemany('INSERT INTO minimus_native_sources VALUES(?,?,?)',[(k,types[k],v.hex()) for k,v in keys.items()])
    frozen_sha=sha(frozen.read_bytes())
    def new(name,src=frozen):
        p=a.out/(name+'.sqlite3')
        call('init',p,src,pack,sha(original_pack))
        return p
    def packet(p,source,kind,event,raw,*,key=None,tick=None,token_override=None):
        state=call('inspect',p)
        digest=call('fingerprint',p)['state_sha256']
        t=state['waking_tick']+1 if tick is None else tick
        msg=('\n'.join(['MINIMUS:RT-N08:v1','pretorius',source,kind,event,str(t),str(state['state_revision']),state['checkpoint_sha256'],digest])+'\n').encode()+raw
        sign=hmac.new(key if key is not None else keys[source],msg,hashlib.sha256).hexdigest().encode()
        # Separate typed payload and source credential files, no caller-supplied registry.
        f=a.out/'packet.utf8';f.write_bytes(raw)
        token=a.out/'packet.token';token.write_bytes(sign if token_override is None else token_override)
        return ('sense',p,source,kind,event,str(t),f,token),sha(msg)
    def refuse(name,p,args):
        before=sha(p.read_bytes());logical=full_state(p)
        call(*args,code=2)
        check(name,sha(p.read_bytes())==before and full_state(p)==logical)
    for source,kind,event,stimulus in (
        ('eye-fixture','visual','card-one','a blue card on the table'),
        ('ear-fixture','auditory','sound-one','a bell outside the window'),
        ('eye-fixture','visual','card-unicode','café written on a card beside a 🧪')):
        # The independent fixture represents a real external adapter delivering
        # an observed local stimulus; not hardware/whole-world qualification.
        observed=a.out/(event+'.stimulus');observed.write_text(stimulus,encoding='utf-8')
        text=('I '+('see ' if kind=='visual' else 'hear ')+observed.read_text(encoding='utf-8')+'.')
        raw=text.encode()
        p=new(event)
        before=call('inspect',p)
        if event=='card-one':first_text=raw
        args,receipt_hash=packet(p,source,kind,event,raw)
        result=call(*args,measure=a.out/(event+'-resource.txt'))
        check(event+' one waking and neural tick, changed checkpoint',result['waking_tick']==before['waking_tick']+1 and result['neural_tick']==before['neural_tick']+1 and result['checkpoint_sha256']!=before['checkpoint_sha256'])
        inspect=call('sense-inspect',p,source,kind,event)
        canonical_source=f'laboratory-home:sensory:{kind}:{source}:{event}'
        check(event+' cold provenance inspection',inspect['source']==canonical_source and inspect['source_id']==source and inspect['source_type']==kind and inspect['source_event']==event and inspect['text']==text and inspect['authorization_receipt_sha256']==receipt_hash and inspect['event_id']==result['event_id'] and inspect['memory_id']==result['memory_id'] and inspect['checkpoint_sha256']==result['checkpoint_sha256'])
        refdir=a.out/('oracle-'+event);shutil.copytree(founder,refdir)
        ref=PretoriusBrain(refdir)
        projected=project_raw_ingress(dict(channel='world',percept=text,source=canonical_source,kind='observation'),context=ProjectionContext(subject_id='pretorius',tick=ref.store.tick,source_state_digest=ref.store.digest()),_laboratory_verified=True)
        assert projected.experience.text==text
        evt,mem=result['event_id'],result['memory_id']
        ts=table(p,'SELECT created_at FROM events WHERE id=?',(evt,))[0][0]
        mt=table(p,'SELECT recorded_utc,recorded_bmt_date,recorded_beat FROM memory_timecodes WHERE memory_id=?',(mem,))[0]
        ids=iter([evt,mem])
        with patch.object(original_store,'new_id',lambda prefix:next(ids)),patch.object(original_store,'utc_now',lambda:ts),patch.object(original_store,'engineer_time',lambda:SimpleNamespace(utc_iso=mt[0],bmt_date=mt[1],beat=mt[2])):
            expected=ref.ingest(projected.experience,projected_event=projected.event)
        assert expected['thought'] is None
        refrows=original_rows(refdir/'brain.sqlite3');natrows=original_rows(p)
        assert set(refrows)==set(natrows)
        for name in refrows:assert refrows[name]==natrows[name],(event,name)
        check(event+' original SQL rows',True)
        check(event+' original canonical digest',call('fingerprint',p)['state_sha256']==ref.store.digest())
        with contextlib.closing(sqlite3.connect(p)) as db:
            db.row_factory=sqlite3.Row
            hist=verify_subject_history(db)
            check(event+' owned Sensus history',len(hist)==8 and hist[-1]['content']==[dict(attribution='lived',external=False,mode='percept',organ='Sensus',source_refs=[mem,evt],text=text)])
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        native_pack=call('export',p,binary=True)
        m,nt,arrays=decode(native_pack);rm,rt,other=decode(envelope(ref.neural,original_source,ACTIONS))
        om,_,oa=decode(original_pack)
        assert nt==rt==before['neural_tick']+1 and m==om and m[104:]==rm[104:]
        errors={}
        for name in FIELDS:
            x=arrays[name].astype('float64');y=other[name].astype('float64')
            errors[name]=float(np.max(np.abs(x-y)))
            assert np.allclose(x,y,atol=2e-6,rtol=2e-5),(event,name,errors[name])
        check(event+' all original recurrent fields',True)
        check(event+' actual learning',not np.array_equal(arrays['w'],oa['w']) and not np.array_equal(arrays['elig'],oa['elig']))
        post=call('inspect',p)
        check(event+' original recurrent tendencies',all(np.isclose(post['abstract_tendencies'][k],expected['recurrent_action_tendencies'][k],atol=2e-6,rtol=2e-5) for k in ACTIONS))
        refuse(event+' exact duplicate admission refused',p,args)
        fresh,_=packet(p,source,kind,event,raw)
        refuse(event+' duplicate source event with fresh token refused',p,fresh)
        pairs.append(dict(case=event,errors=errors,checkpoint=result['checkpoint_sha256'],waking_tick=result['waking_tick'],neural_tick=nt))
    # Exact rollback state (all tables, schema, full checkpoint and custody).
    for fault in ('sensory-acquired','sensory-neural-written','sensory-receipt-written','sensory-before-commit','sensory-after-commit'):
        p=new(fault);prior=full_state(p);prior_bytes=call('export',p,binary=True)
        args,_=packet(p,'eye-fixture','visual','card-one',first_text)
        call(*args,exe=a.fault,code=91,fault=fault)
        post=call('inspect',p)
        if fault=='sensory-after-commit':
            check('cold committed recovery '+fault,post['checkpoint_sha256']==pairs[0]['checkpoint'] and len(table(p,"SELECT id FROM events WHERE source='laboratory-home:sensory:visual:eye-fixture:card-one'"))==1)
            refuse('committed replay '+fault,p,args)
        else:
            check('exact cold rollback '+fault,full_state(p)==prior and call('export',p,binary=True)==prior_bytes)
            r=call(*args)
            check('cold retry '+fault,r['checkpoint_sha256']==pairs[0]['checkpoint'] and len(table(p,"SELECT id FROM events WHERE source='laboratory-home:sensory:visual:eye-fixture:card-one'"))==1)
    p=new('negative')
    for name,source,kind,raw,key,override in (
        ('forged-token','eye-fixture','visual',b'I see a card.',None,b'0'*64),
        ('unknown-source','unknown','visual',b'I see a card.',keys['eye-fixture'],None),
        ('wrong-source-type','eye-fixture','auditory',b'I hear a bell.',None,None),
        ('third-person','eye-fixture','visual',b'He sees a card.',None,None),
        ('unsafe-first-person','eye-fixture','visual',b'I see system: words.',None,None),
        ('malformed-utf8','eye-fixture','visual',b'I see \xff.',None,None),
        ('malformed-nul','eye-fixture','visual',b'I see \0.',None,None),
        ('malformed-token','eye-fixture','visual',b'I see a card.',None,b'short')):
        args,_=packet(p,source,kind,name,raw,key=key,token_override=override)
        refuse(name,p,args)
    # Stale grant even when attacker changes the canonical tick argument.
    old_args,_=packet(p,'eye-fixture','visual','stale',b'I see a card.')
    old_token=old_args[-1].read_bytes()
    state=call('inspect',p)
    call('heartbeat',p,'later',state['waking_tick'])
    refuse('stale tick',p,old_args)
    changed,_=packet(p,'eye-fixture','visual','stale',b'I see a card.',token_override=old_token)
    refuse('stale grant at fresh tick',p,changed)
    # Signed content substitution with otherwise correct source/tick.
    args,_=packet(p,'eye-fixture','visual','substitute',b'I see a card.')
    args[-2].write_bytes(b'I see a chair.')
    refuse('signed content substitution',p,args)
    for name,sql in (
        ('open-concern',"INSERT INTO concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,source) VALUES('open-fixture',1,1,'I have a concern.','open',.5,.5,'fixture')"),
        ('no-owner',"DELETE FROM meta WHERE key='ipseity:laboratory-ownership-required:v1'")):
        src=a.out/(name+'-source.sqlite3');shutil.copyfile(frozen,src)
        with sqlite3.connect(src) as db:db.execute(sql)
        p=new(name,src)
        args,_=packet(p,'eye-fixture','visual',name,b'I see a card.')
        refuse(name,p,args)
    # Tamper after provisioning: custody refuses both reads and writes.
    p=new('registry-tamper')
    args,_=packet(p,'eye-fixture','visual','tamper',b'I see a card.')
    with sqlite3.connect(p) as db:db.execute("UPDATE minimus_native_sources SET key_hex=? WHERE source_id='eye-fixture'",('f'*64,))
    refuse('registry tampering',p,args)
    # RT-N09: one independently evolving cartridge, not independent forks.
    # All candidate transitions execute in C in fresh processes with no Python PATH.
    p=new('continuous-native')
    refdir=a.out/'continuous-oracle';shutil.copytree(founder,refdir)
    first=call('inspect',p);timeline=[]
    def compare_continuous(label,ref):
        refrows=original_rows(refdir/'brain.sqlite3');natrows=original_rows(p)
        assert refrows==natrows,(label,[k for k in refrows if refrows[k]!=natrows.get(k)])
        check(label+' canonical and auxiliary state',call('fingerprint',p)['state_sha256']==ref.store.digest())
        _,nt,arrays=decode(call('export',p,binary=True))
        _,rt,other=decode(envelope(ref.neural,original_source,ACTIONS))
        assert nt==rt
        errors={name:float(np.max(np.abs(arrays[name].astype('float64')-other[name].astype('float64')))) for name in FIELDS}
        for name in FIELDS:assert np.allclose(arrays[name],other[name],atol=2e-6,rtol=2e-5),(label,name,errors[name])
        check(label+' full recurrent continuity',True)
        with contextlib.closing(sqlite3.connect(p)) as db:
            db.row_factory=sqlite3.Row
            history=verify_subject_history(db)
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        timeline.append(dict(label=label,state=call('inspect',p),history_entries=len(history),errors=errors))
    prior_packet=None
    for i,(source,kind,text) in enumerate((
        ('eye-fixture','visual','I see a blue card on the table.'),
        ('ear-fixture','auditory','I hear a bell outside the window.'),
        ('eye-fixture','visual','I see the café card beside a 🧪.'))):
        label='continuous-'+str(i)
        ref=PretoriusBrain(refdir)
        state=call('inspect',p)
        # Distinct packet files preserve a stale packet across subsequent admissions.
        args,_=packet(p,source,kind,label,text.encode())
        content=a.out/(label+'.utf8');content.write_bytes(args[-2].read_bytes())
        tok=a.out/(label+'.token');tok.write_bytes(args[-1].read_bytes())
        args=(*args[:-2],content,tok)
        if prior_packet:refuse(label+' earlier source replay',p,prior_packet)
        result=call(*args);prior_packet=args
        canonical_source=f'laboratory-home:sensory:{kind}:{source}:{label}'
        projected=project_raw_ingress(dict(channel='world',percept=text,source=canonical_source,kind='observation'),context=ProjectionContext(subject_id='pretorius',tick=ref.store.tick,source_state_digest=ref.store.digest()),_laboratory_verified=True)
        evt,mem=result['event_id'],result['memory_id']
        ts=table(p,'SELECT created_at FROM events WHERE id=?',(evt,))[0][0]
        mt=table(p,'SELECT recorded_utc,recorded_bmt_date,recorded_beat FROM memory_timecodes WHERE memory_id=?',(mem,))[0]
        ids=iter([evt,mem])
        with patch.object(original_store,'new_id',lambda prefix:next(ids)),patch.object(original_store,'utc_now',lambda:ts),patch.object(original_store,'engineer_time',lambda:SimpleNamespace(utc_iso=mt[0],bmt_date=mt[1],beat=mt[2])):
            expected=ref.ingest(projected.experience,projected_event=projected.event)
        assert expected['thought'] is None
        compare_continuous(label+' sense',ref)
        assert result['neural_tick']==state['neural_tick']+1
        wake=result['waking_tick'];run_id='continuity-'+str(i)
        # One native invocation owns two distinct waking transactions. Crash
        # after the first commit on the middle interval, then retry cold.
        if i==1:
            call('wake-run',p,run_id,wake,2,exe=a.fault,code=91,fault='heartbeat-committed')
            check('mixed run partial commit survives restart',call('inspect',p)['waking_tick']==wake+1)
        run=call('wake-run',p,run_id,wake,2)
        assert run['completed']==2 and run['requested_end_tick']==wake+2
        ref=PretoriusBrain(refdir)
        assert ref.heartbeat(2)['thoughts']==[]
        compare_continuous(label+' two native waking ticks',ref)
        after=call('inspect',p)
        check(label+' waking does not step recurrent state',after['neural_tick']==result['neural_tick'] and after['checkpoint_sha256']==result['checkpoint_sha256'])
        old=full_state(p);call('wake-run',p,run_id,wake,2)
        check(label+' exact run retry preserves full state',full_state(p)==old)
    final=call('inspect',p)
    check('continuous one subject nine ticks three acquisitions',final['waking_tick']==first['waking_tick']+9 and final['neural_tick']==first['neural_tick']+3 and final['requests']==first['requests']+9 and final['structural_history_entries']==first['structural_history_entries']+3)
    before=full_state(p)
    call('wake-run',p,'invalid-count',final['waking_tick'],65,code=2)
    check('bounded scheduler rejects oversized run',full_state(p)==before)
    # Original heartbeat would deliberate at the second tick. Preserve only
    # the first quiet tick; refuse both initial continuation and exact retry.
    gated_src=a.out/'run-gate-source.sqlite3';shutil.copyfile(frozen,gated_src)
    with sqlite3.connect(gated_src) as db:
        db.execute("INSERT INTO commitments(id,created_tick,updated_tick,description,status,due_tick,importance,source) VALUES('rt-n09-gate',?,?,?,'open',?,.5,'research-control')",(first['waking_tick'],first['waking_tick'],'I must consider the unfinished matter.',first['waking_tick']+1))
    gated=new('run-gate',gated_src);start=call('inspect',gated)
    call('wake-run',gated,'gate',start['waking_tick'],2,code=2)
    check('scheduler stops at first unported thought',call('inspect',gated)['waking_tick']==start['waking_tick']+1)
    old=full_state(gated);call('wake-run',gated,'gate',start['waking_tick'],2,code=2)
    check('blocked scheduler retry does not duplicate tick',full_state(gated)==old)
    (a.out/'continuous-report.json').write_text(json.dumps(dict(status='pass',scope='mixed_native_quiet_lifecycle',timeline=timeline,final=final),indent=2)+'\n')
    # RT-N14: one developed owned individual, one native cartridge, actual
    # authenticated sensory acquisition alternating with deliberative waking.
    # Python provisions the frozen founder and runs the matched oracle only.
    from doctor_lives.tower_ipseity import TowerIpseity
    from doctor_lives.phenomenology import PhenomenalMode, SubjectiveSourceKind
    from doctor_lives import cognition as original_cognition, history as original_history
    refdir=a.out/'integrated-oracle';shutil.copytree(founder,refdir)
    ref=PretoriusBrain(refdir);start=ref.store.tick
    with sqlite3.connect(ref.store.path) as db:
        db.execute("INSERT INTO commitments(id,created_tick,updated_tick,description,status,due_tick,importance,source) VALUES('rt14-intention',?,?,?,'open',?,.9,'telos:native:rt14-origin')",(start,start,'read the book',start+2))
    subject=TowerIpseity(ref)
    event=subject.event('Telos','I still intend to read the book.',PhenomenalMode.INTENTION,('rt14-intention','rt14-origin'),attribution=SubjectiveSourceKind.SELF_OBSERVED)
    with ref.store.transaction() as db:subject.record(db,'laboratory-intention:rt14-intention',(event,),phase='intention')
    src=a.out/'integrated-frozen.sqlite3';frozen_copy(ref.store.path,src)
    with sqlite3.connect(src) as db:
        db.execute(SCHEMA)
        db.executemany('INSERT INTO minimus_native_sources VALUES(?,?,?)',[(k,types[k],v.hex()) for k,v in keys.items()])
    p=new('integrated-native',src)
    initial=call('inspect',p);mixed=[];prior_packet=None
    def compare_mixed(label):
        # Exact state for ordinary cognitive records; native thought audit
        # JSON serialization and checkpoint format intentionally differ.
        with contextlib.closing(sqlite3.connect(p)) as db,contextlib.closing(sqlite3.connect(ref.store.path)) as oracle:
            db.row_factory=oracle.row_factory=sqlite3.Row
            check(label+' exact owning history',verify_subject_history(db)==verify_subject_history(oracle))
            for sql0 in ('SELECT * FROM needs ORDER BY key','SELECT * FROM commitments ORDER BY id','SELECT * FROM memories ORDER BY id','SELECT * FROM events ORDER BY id'):
                assert [tuple(x) for x in db.execute(sql0)]==[tuple(x) for x in oracle.execute(sql0)],(label,sql0)
            check(label+' exact memories, events, needs and intentions',True)
            rows=list(db.execute("SELECT * FROM policy_decisions WHERE trigger='heartbeat' ORDER BY tick"))
            other=list(oracle.execute("SELECT * FROM policy_decisions WHERE trigger='heartbeat' ORDER BY tick"))
            assert len(rows)==len(other)
            for x0,y0 in zip(rows,other):
                for key in ('id','tick','selected_action','neural_tick','policy_version'):assert x0[key]==y0[key],(label,key)
                for key in ('candidate_record_ids_json','selected_record_ids_json'):assert json.loads(x0[key])==json.loads(y0[key]),(label,key)
                for key in ('base_action_scores_json','action_scores_json'):
                    xx,yy=json.loads(x0[key]),json.loads(y0[key])
                    assert set(xx)==set(yy)
                    for action in xx:assert np.isclose(xx[action],yy[action],atol=2e-6,rtol=2e-5),(label,key,action)
            check(label+' exact policy selection and matched scores',True)
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        _,nt,arrays=decode(call('export',p,binary=True))
        _,rt,other=decode(envelope(ref.neural,original_source,ACTIONS))
        assert nt==rt
        err={k:float(np.max(np.abs(arrays[k].astype('float64')-other[k].astype('float64')))) for k in FIELDS}
        for k in FIELDS:assert np.allclose(arrays[k],other[k],atol=2e-6,rtol=2e-5),(label,k,err[k])
        check(label+' full neural continuity',True)
        mixed.append(dict(label=label,state=call('inspect',p),errors=err))
    for i,(source,kind,text,count) in enumerate((
        ('eye-fixture','visual','I see a book on my table.',3),
        ('ear-fixture','auditory','I hear the bell near my study.',2))):
        label='integrated-'+str(i);args,_=packet(p,source,kind,label,text.encode())
        f=a.out/(label+'.utf8');f.write_bytes(args[-2].read_bytes())
        tok=a.out/(label+'.token');tok.write_bytes(args[-1].read_bytes())
        args=(*args[:-2],f,tok)
        if prior_packet:refuse(label+' old acquisition rejected after thought',p,prior_packet)
        result=call(*args);prior_packet=args
        canonical_source=f'laboratory-home:sensory:{kind}:{source}:{label}'
        projected=project_raw_ingress(dict(channel='world',percept=text,source=canonical_source,kind='observation'),context=ProjectionContext(subject_id='pretorius',tick=ref.store.tick,source_state_digest=ref.store.digest()),_laboratory_verified=True)
        evt,mem=result['event_id'],result['memory_id']
        ts=table(p,'SELECT created_at FROM events WHERE id=?',(evt,))[0][0]
        mt=table(p,'SELECT recorded_utc,recorded_bmt_date,recorded_beat FROM memory_timecodes WHERE memory_id=?',(mem,))[0]
        ids=iter([evt,mem])
        with patch.object(original_store,'new_id',lambda prefix:next(ids)),patch.object(original_store,'utc_now',lambda:ts),patch.object(original_store,'engineer_time',lambda:SimpleNamespace(utc_iso=mt[0],bmt_date=mt[1],beat=mt[2])):
            expected=ref.ingest(projected.experience,projected_event=projected.event)
        assert expected['thought'] is None
        compare_mixed(label+' authenticated acquisition')
        wake=result['waking_tick']
        if i==0:
            call('live-run',p,label,wake,count,exe=a.fault,code=91,fault='think-tick-before-commit')
            check('integrated quiet prefix survives native thought crash',call('inspect',p)['waking_tick']==wake+1)
        run=call('live-run',p,label,wake,count,measure=a.out/(label+'-live-resource.txt'))
        check(label+' original trigger count',run['quiet_ticks']==(1 if i==0 else 0) and run['deliberative_ticks']==2)
        # Match only nondeterministic original identifiers to the native rows.
        tids=iter(x[0] for x in table(p,"SELECT id FROM thoughts WHERE trigger='heartbeat' AND tick>? ORDER BY tick",(wake,)))
        pids=iter(x[0] for x in table(p,"SELECT id FROM policy_decisions WHERE trigger='heartbeat' AND tick>? ORDER BY tick",(wake,)))
        aids=iter(x[0] for x in table(p,"SELECT id FROM retrieval_audits WHERE query='' AND tick>? ORDER BY tick",(wake,)))
        byprefix={'thought':tids,'policy':pids}
        with patch.object(original_cognition,'new_id',lambda prefix:next(byprefix[prefix])),patch.object(original_history,'new_id',lambda prefix:next(aids)):
            expected=ref.heartbeat(count)
        assert len(expected['thoughts'])==2
        compare_mixed(label+' autonomous waking')
        before=full_state(p);check(label+' exact native run replay',call('live-run',p,label,wake,count)==run and full_state(p)==before)
    final=call('inspect',p)
    check('integrated seven waking ticks two experiences four thoughts',final['waking_tick']==initial['waking_tick']+7 and final['neural_tick']==initial['neural_tick']+2 and final['structural_history_entries']==initial['structural_history_entries']+6 and final['requests']==initial['requests']+7)
    check('integrated owned intention remains overdue, not falsely completed',table(p,"SELECT status FROM commitments WHERE id='rt14-intention'")==[('overdue',)])
    (a.out/'integrated-report.json').write_text(json.dumps(dict(status='pass',scope='mixed_authenticated_perception_and_native_deliberative_waking',timeline=mixed,final=final),indent=2)+'\n')
    check('frozen sources untouched',sha(source_db.read_bytes())==source_sha and sha(frozen.read_bytes())==frozen_sha and sha(pack.read_bytes())==sha(original_pack) and sha((founder/'pretorius_recurrent.npz').read_bytes())==sha(original_source))
    report=dict(status='pass',scope='authenticated_neutral_visual_auditory_ingress',pairs=pairs,checks=checks,resources=resources,executable_bytes=a.exe.stat().st_size,max_array_error=max(v for row in pairs for v in row['errors'].values()),peak_rss_kib=max(x['peak_rss_kib'] for x in resources))
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('pairs','checks')}|dict(matched_pairs=len(pairs),checks=len(checks))))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('exe','fault','root','rt06','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
