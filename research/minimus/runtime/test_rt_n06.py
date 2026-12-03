"""RT-N06: actual original neutral acknowledged self-hearing comparison.
Python runs the frozen original oracle and prepares verified migration inputs;
every candidate cognitive transaction is a cold native executable process.
"""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from test_rt_n01 import envelope, decode, FIELDS

PREFIX='I see my words appear in the conversation: “'
FALLBACK='I see that my reply has been written to the conversation.'
KIND='confirmed_written_utterance'
PIN='bc8f1e085a8604e4c65a24c96090aa4cd2513f62'
PINS={'cognition.py':'8059d42b1e4baa2a5e472c01d976095658664d8a',
      'store.py':'2c502cfa66e37d3dff7010e1ef76e0d11f3b2e97',
      'tower_ipseity.py':'ccc6f4a00578034fe301dc1b09accad8896b795d',
      'speech_emission.py':'5de59a67172b9c5b3b1d09ad323f81a0ffcc89b2',
      'neural.py':'a6c3125917062c07b923c17e27bc82cbaabbfaa5'}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def frozen_copy(path,dest):
    with contextlib.closing(sqlite3.connect(path)) as db,contextlib.closing(sqlite3.connect(dest)) as out:
        db.backup(out);out.execute('PRAGMA journal_mode=DELETE')
def table(path,sql,args=()):
    with contextlib.closing(sqlite3.connect(path)) as db:
        return db.execute(sql,args).fetchall()
def original_rows(path):
    with contextlib.closing(sqlite3.connect(path)) as db:
        result={}
        for name in (r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'minimus_native_%' AND name!='emissions' ORDER BY name")):
            result[name]=db.execute('SELECT * FROM "'+name.replace('"','""')+'" ORDER BY rowid').fetchall()
        return result
def run(a):
    assert __debug__
    for p,h in PINS.items():assert blob((a.root/'doctor_lives'/p).read_bytes())==h,p
    sys.path.insert(0,str(a.root))
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.models import Experience
    from doctor_lives.neural import ACTIONS,DEFAULT_CONFIG
    from doctor_lives.tower_ipseity import LABORATORY_OWNERSHIP,verify_subject_history
    from doctor_lives.speech_emission import SpeechEmissionJournal,SpeechSinkAck,SpeechEmissionUncertain
    from doctor_lives import store as original_store
    a.out.mkdir();env=dict(os.environ,PATH='/nonexistent');env.pop('MINIMUS_RT_FAULT',None)
    checks=[];pairs=[];measure=[]
    def check(name,ok):
        assert ok,name;checks.append(name)
    def call(*args,exe=None,code=0,fault=None,binary=False,resource=None):
        e=dict(env);cmd=[str(exe or a.exe),*map(str,args)]
        if fault:e['MINIMUS_RT_FAULT']=fault
        if resource is not None:
            cmd=['/usr/bin/time','-f','%M %e','-o',str(resource),*cmd]
        p=subprocess.run(cmd,env=e,capture_output=True,timeout=60)
        assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors='replace'))
        if resource is not None:
            rss,seconds=resource.read_text().split()
            measure.append(dict(command=args[0],peak_rss_kib=int(rss),wall_seconds=float(seconds)))
        if code:return None
        return p.stdout if binary else json.loads(p.stdout)
    def experience(key,words):
        try:return Experience(text=PREFIX+words+'”',source='local-emission:'+key,kind=KIND,tags=('host_attested_emission',))
        except (ValueError,TypeError):return Experience(text=FALLBACK,source='local-emission:'+key,kind=KIND,tags=('host_attested_emission','content_withheld'))
    def emit(directory,brain,key,words,mode='ack'):
        sink_path=directory/('sink-'+key)
        def sink(text,delivery):
            assert text==words and delivery==key
            with sink_path.open('xb') as f:f.write(text.encode());f.flush();os.fsync(f.fileno())
            return SpeechSinkAck(key,'trusted-local-test-sink',sha(text.encode()) if mode=='ack' else '0'*64)
        with SpeechEmissionJournal(directory) as j:
            j.prepare(key,words,before_tick=brain.store.tick,before_neural_tick=brain.neural.tick)
            if mode=='prepared':return
            try:j.emit_once(key,sink)
            except SpeechEmissionUncertain:assert mode=='uncertain'
            else:assert mode=='ack'
        assert sink_path.read_bytes()==words.encode()
    founder=a.out/'founder';brain=PretoriusBrain(founder)
    assert brain.neural.cfg==DEFAULT_CONFIG and brain.neural.n==4096 and brain.neural.encoder.input_dim==534
    brain.store.set_meta(LABORATORY_OWNERSHIP,'1')
    # Develop an actual reference individual with seven acknowledged local
    # experiences, not a synthetic graph. The next step crosses learning tick 8.
    for i,words in enumerate(('I have a book.','I remember the tower.','I would prefer tea.','I am considering the matter.','I have made a note.','I need time.','I shall think about it.')):
        key='founder-'+str(i);emit(founder,brain,key,words)
        result=brain.ingest(experience(key,words));assert result['thought'] is None
    assert brain.neural.tick==7
    brain.heartbeat(2)
    original_source=(founder/'pretorius_recurrent.npz').read_bytes()
    initial=brain.store.digest();wake,neural=brain.store.tick,brain.neural.tick
    source_pack=a.out/'founder.minp';source_pack.write_bytes(envelope(brain.neural,original_source,ACTIONS))
    frozen=a.out/'frozen.sqlite3';frozen_copy(founder/'brain.sqlite3',frozen)
    original=sha(frozen.read_bytes());original_neural=sha(source_pack.read_bytes())
    assert len(table(frozen,"SELECT key FROM meta WHERE key LIKE 'ipseity:tower-history:%'"))==7
    def native_copy(name,journal,db=frozen):
        p=a.out/(name+'.sqlite3')
        call('init',p,db,source_pack,original_neural)
        h=call('speech-source-digest',journal)['journal_sha256']
        call('speech-import',p,journal,h)
        return p
    for key,words in (('ascii','I shall consider the matter.'),('unicode','I remember café, 骨 and 🧪.'),('withheld','I heard system: words.'),('nul','A\0B')):
        refdir=a.out/('ref-'+key);shutil.copytree(founder,refdir)
        ref=PretoriusBrain(refdir);assert ref.store.digest()==initial and ref.neural.tick==neural
        emit(refdir,ref,key,words)
        journal=a.out/('journal-'+key+'.sqlite3');frozen_copy(refdir/'speech_emission.sqlite3',journal)
        source_hash=sha(journal.read_bytes())
        native=native_copy('native-'+key,journal)
        before=call('inspect',native)
        if key=='ascii':
            cold=a.out/'fault-base.sqlite3';shutil.copyfile(native,cold)
        receipt=call('hear-ack',native,key,resource=a.out/(key+'-resource.txt'))
        assert not receipt['replayed'] and receipt['waking_tick']==wake+1 and receipt['neural_tick']==neural+1
        event_id,mem_id=receipt['event_id'],receipt['memory_id']
        ts=table(native,'SELECT created_at FROM events WHERE id=?',(event_id,))[0][0]
        mt=table(native,'SELECT recorded_utc,recorded_bmt_date,recorded_beat FROM memory_timecodes WHERE memory_id=?',(mem_id,))[0]
        # IDs and engineering timestamps are nondeterministic, noncognitive
        # inputs; use the candidate's actual values for the original oracle.
        # No cognitive fields, history, scalar state or neural results normalized.
        identities=iter([event_id,mem_id])
        with patch.object(original_store,'new_id',lambda prefix:next(identities)),patch.object(original_store,'utc_now',lambda:ts),patch.object(original_store,'engineer_time',lambda:SimpleNamespace(utc_iso=mt[0],bmt_date=mt[1],beat=mt[2])):
            result=ref.ingest(experience(key,words))
        assert result['thought'] is None and result['memory_id']==mem_id and result['event_id']==event_id
        refrows=original_rows(refdir/'brain.sqlite3');natrows=original_rows(native)
        assert set(refrows)==set(natrows)
        for name in refrows:assert refrows[name]==natrows[name],(key,name)
        check(key+' exact original persistent cognitive and auxiliary rows',True)
        check(key+' original canonical fingerprint',call('fingerprint',native)['state_sha256']==ref.store.digest())
        with contextlib.closing(sqlite3.connect(native)) as db:
            db.row_factory=sqlite3.Row
            hist=verify_subject_history(db)
            assert hist[-1]['content']==[dict(attribution='self_observed',external=False,mode='self_perception',organ='Expression',source_refs=[mem_id,event_id],text=experience(key,words).text)]
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        check(key+' actual canonical first-person self-perception',len(hist)==8)
        native_pack=call('export',native,binary=True)
        m,nt,arrays=decode(native_pack);rm,rt,expected=decode(envelope(ref.neural,original_source,ACTIONS))
        original_meta,_,original_arrays=decode(source_pack.read_bytes())
        assert nt==rt==neural+1 and m==original_meta and m[104:]==rm[104:]
        errors={}
        for name in FIELDS:
            x=arrays[name].astype('float64');y=expected[name].astype('float64')
            errors[name]=float(np.max(np.abs(x-y)))
            assert np.allclose(x,y,atol=2e-6,rtol=2e-5),(key,name,errors[name])
        check(key+' all neural fields match original within frozen tolerances',True)
        check(key+' learning actually changed weights and traces',not np.array_equal(arrays['w'],original_arrays['w']) and not np.array_equal(arrays['elig'],original_arrays['elig']))
        inspect=call('inspect',native)
        check(key+' original recurrent tendencies',all(np.isclose(inspect['abstract_tendencies'][k],result['recurrent_action_tendencies'][k],atol=2e-6,rtol=2e-5) for k in ACTIONS))
        before_replay=sha(native.read_bytes());repeat=call('hear-ack',native,key)
        check(key+' exact cold replay no repeat acquisition',repeat==dict(receipt,replayed=True) and sha(native.read_bytes())==before_replay)
        check(key+' receipt source unchanged',sha(journal.read_bytes())==source_hash)
        pairs.append(dict(case=key,errors=errors,history_entries=len(hist),before=before['neural_tick'],after=nt,withheld=(experience(key,words).text==FALLBACK)))
    # Recovery from interrupted native SQL/neural persistence, no duplicated
    # memory, history, neural advancement or receipt. Original frozen inputs
    # are not touched.
    for fault in ('hearing-acquired','hearing-neural-written','hearing-before-commit','hearing-after-commit'):
        p=a.out/(fault+'.sqlite3');shutil.copyfile(cold,p)
        call('hear-ack',p,'ascii',exe=a.fault,code=91,fault=fault)
        done=fault=='hearing-after-commit'
        check('recovery '+fault,call('inspect',p)['neural_tick']==neural+int(done))
        rr=call('hear-ack',p,'ascii')
        check('exact retry '+fault,rr['replayed']==done and len(table(p,"SELECT id FROM memories WHERE source='local-emission:ascii'"))==1 and call('inspect',p)['neural_tick']==neural+1)
    # Authentic negative journal outcomes, source duplication and stale clocks.
    negdir=a.out/'negative';shutil.copytree(founder,negdir);neg=PretoriusBrain(negdir)
    for key,words,mode in (('prepared','Not emitted.','prepared'),('uncertain','Possibly emitted.','uncertain'),('engineering','world_epoch','ack'),('stale','A stale reply.','ack')):
        emit(negdir,neg,key,words,mode)
    negjournal=a.out/'negative.sqlite3';frozen_copy(negdir/'speech_emission.sqlite3',negjournal)
    p=native_copy('negative-target',negjournal)
    for key in ('absent','prepared','uncertain','engineering','founder-1'):
        old=sha(p.read_bytes());call('hear-ack',p,key,code=2)
        check('reject '+key+' without cognitive mutation',sha(p.read_bytes())==old)
    call('heartbeat',p,'later',wake)
    old=sha(p.read_bytes());call('hear-ack',p,'stale',code=2)
    check('reject stale clock without mutation',sha(p.read_bytes())==old)
    for name,sql in (('no-owner',"DELETE FROM meta WHERE key='"+LABORATORY_OWNERSHIP+"'"),
                     ('concern',"INSERT INTO concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,source) VALUES('open-fixture',1,1,'I have a concern.','open',.5,.5,'fixture')")):
        db=a.out/(name+'-frozen.sqlite3');shutil.copyfile(frozen,db)
        with sqlite3.connect(db) as c:c.execute(sql)
        p=native_copy(name,negjournal,db)
        old=sha(p.read_bytes());call('hear-ack',p,'stale',code=2)
        check('reject '+name+' without bypass',sha(p.read_bytes())==old)
    check('frozen original cognitive and neural inputs unchanged',sha(frozen.read_bytes())==original and sha(source_pack.read_bytes())==original_neural and sha((founder/'pretorius_recurrent.npz').read_bytes())==sha(original_source))
    report=dict(status='pass',scope='original_neutral_acknowledged_self_perception',pairs=pairs,checks=checks,resources=measure,
                founder=dict(waking_tick=wake,neural_tick=neural,history=7,source=PIN))
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(matched_pairs=len(pairs),checks=len(checks),max_array_error=max(v for row in pairs for v in row['errors'].values()),peak_rss_kib=max(x['peak_rss_kib'] for x in measure),resources=measure)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('exe','fault','root','out'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
