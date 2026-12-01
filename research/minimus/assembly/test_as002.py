"""Four matched ordinary opportunities and original local-turn speech controls."""
import argparse, contextlib, datetime, json, os, pathlib, shutil, sqlite3, subprocess, sys, uuid
from unittest.mock import patch
import as002
HERE=pathlib.Path(__file__).resolve().parent
ARMS=('reference','native')
CASES=('ascii','unicode','bad_ack','lost_ack')
TEXT={k:('I recall the caf\u00e9.' if k=='unicode' else 'I shall consider the matter.') for k in CASES}

def setup(a):
    sys.path[:0]=[str(a.root/'pinned-ipseity'/'src'),str(a.root),str(a.assembly)]
    os.environ['PRETORIUS_PHANTA_DONOR']=str(a.archive)
    from build import verify_build
    import ic_integrated as ic
    verify_build(a.assembly);as002.verify(a.root,a.library);ic.verify(a.root,a.archive)

def inspect(work):
    from doctor_lives.canonical_affectus_weather import _META,CanonicalWeather
    from doctor_lives.tower_ipseity import verify_subject_history
    with contextlib.closing(sqlite3.connect(work/'state'/'brain.sqlite3')) as db:
        db.row_factory=sqlite3.Row;db.execute('PRAGMA query_only=ON');assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        weather=CanonicalWeather._decode(db.execute('SELECT value FROM meta WHERE key=?',(_META,)).fetchone()[0])
        receipts=[tuple(r) for r in db.execute("SELECT key,value FROM meta WHERE key LIKE 'affectus:tower-event:%' ORDER BY key")]
        readings=[{k:r[k] for k in r.keys() if k not in ('utc_time','beat_time')} for r in db.execute('SELECT * FROM conclave_readings ORDER BY id')]
        history=verify_subject_history(db)
        speech=[dict(r) for r in db.execute("SELECT id,text,source,source_event_id,created_tick,evidence_class,external FROM memories WHERE source LIKE 'local-emission:%' ORDER BY id")]
        return dict(weather=weather,receipts=receipts,readings=readings,affect=[e['content'] for e in history if e['phase']=='affect'],expression=[e['content'] for e in history if any(x['organ']=='Expression' and x['mode']=='self_perception' for x in e['content'])],speech=speech)

def worker(a):
    setup(a);import runtime
    native=a.worker=='native'
    if not a.case:
        with as002.installed(a.root,a.library) if native else contextlib.nullcontext({}) as extra:r=runtime.worker(a.root,a.archive,a.work,a.index,a.worker)
        return dict(result=r,extra=extra,organs=inspect(a.work))
    from doctor_lives.ipseity_local import local_turn,PendingSubjectDelivery
    from doctor_lives import speech_emission as sp
    from doctor_lives.engineer_time import engineer_time
    before=inspect(a.work);calls=dict(sink=0,renderer=0);stamp=engineer_time(datetime.datetime(2026,12,1,14,tzinfo=datetime.timezone.utc))
    def render(subject):calls['renderer']+=1;assert subject;return TEXT[a.case]
    def sink(text,key):
        calls['sink']+=1;assert not a.resume
        with (a.work/'sink.txt').open('ab') as f:f.write(text.encode()+b'\n');f.flush();os.fsync(f.fileno())
        if a.case=='lost_ack':raise OSError('controlled lost ACK')
        return sp.SpeechSinkAck(key,'scratch-file','0'*64 if a.case=='bad_ack' else sp.digest(text))
    ids=(uuid.UUID(int=99900000+n) for n in range(99999))
    with contextlib.ExitStack() as s:
        s.enter_context(patch('uuid.uuid4',side_effect=lambda:next(ids)));s.enter_context(patch.object(sp,'engineer_time',lambda:stamp))
        prior=s.enter_context(runtime.assembled()) if native else {};extra=s.enter_context(as002.installed(a.root,a.library)) if native else {}
        if a.resume and a.case in ('ascii','unicode'):
            with sp.SpeechEmissionJournal(a.work/'state') as j:
                key=j._db.execute('SELECT delivery_key FROM emissions').fetchone()[0];assert j.emit_once(key,sink).text==TEXT[a.case]
            try:local_turn(a.work/'state',resume=True,renderer=render,emit=sink,now_ms=1000000000,governed=False)
            except PendingSubjectDelivery:pass
            else:raise AssertionError('completed turn replayed')
            outcome='ack_replay'
        else:
            try:
                reply=local_turn(a.work/'state',user_text=None if a.resume else 'What are you thinking about?',resume=a.resume,renderer=render,emit=sink,now_ms=1000000000,governed=False)
                assert not a.resume and a.case in ('ascii','unicode') and reply==TEXT[a.case];outcome='acknowledged'
            except sp.SpeechEmissionUncertain:assert a.case in ('bad_ack','lost_ack');outcome='uncertain'
            except OSError as e:assert a.case=='lost_ack' and not a.resume and str(e)=='controlled lost ACK';outcome='uncertain'
        with sp.SpeechEmissionJournal(a.work/'state') as j:rows=[list(r) for r in j._db.execute('SELECT * FROM emissions ORDER BY delivery_key')]
        after=inspect(a.work);assert len(rows)==1 and rows[0][1]==TEXT[a.case];good=a.case in ('ascii','unicode');assert rows[0][3]==('acknowledged' if good else 'emitting')
        assert len(after['speech'])==len(after['expression'])==int(good);assert (a.work/'sink.txt').read_bytes()==TEXT[a.case].encode()+b'\n';assert calls==dict(sink=0,renderer=0) if a.resume else calls==dict(sink=1,renderer=1)
        if a.resume:assert before==after
        return dict(outcome=outcome,rows=rows,speech=after['speech'],expression=after['expression'],calls=calls,prior=prior,extra=extra)

def run(a):
    setup(a);from trial import compare,arrays,inventory,stable
    import individual_continuity as lc
    from doctor_lives.canonical_background import revoke
    from doctor_lives.small_tower import verify_source
    a.out.mkdir();base=a.out/'base';base.mkdir();initial=lc.worker(a.root,a.archive,base,'init');inv=inventory(base);results=[];speech=[]
    def call(arm,work,i,case=None,resume=False):
        cmd=[sys.executable,str(HERE/'test_as002.py'),'--root',str(a.root),'--archive',str(a.archive),'--assembly',str(a.assembly),'--library',str(a.library),'--worker',arm,'--work',str(work),'--index',str(i)]
        if case:cmd+=['--case',case]
        if resume:cmd+=['--resume']
        p=subprocess.run(cmd,capture_output=True,text=True,timeout=180);label=f'{i:02}-{case or "pulse"}-{arm}-{int(resume)}';(a.out/(label+'.stderr')).write_text(p.stderr)
        if p.returncode:raise RuntimeError(label+'\n'+p.stderr)
        row=json.loads(p.stdout);(a.out/(label+'.json')).write_bytes(stable(row));return row
    prev=None
    for i in range(1,5):
        stage=a.out/f'pair-{i:02}';stage.mkdir();pair={}
        for arm in ARMS:shutil.copytree(prev/arm if prev else base,stage/arm);pair[arm]=call(arm,stage/arm,i)
        x,y=(pair[k] for k in ARMS);r,t=x['result'],y['result'];err=compare({k:v for k,v in r.items() if k not in ('calls','activation')},{k:v for k,v in t.items() if k not in ('calls','activation')});assert x['organs']==y['organs'],'weather, Conclave or owned state differs';ae=arrays(stage);assert inventory(base)==inv and not r['state']['deceased']
        row=dict(index=i,choice=r['choice'],error=err,arrays=ae,extra=y['extra'],prior=t['calls'],weather_tick=y['organs']['weather']['snapshot']['last_tick'],readings=len(y['organs']['readings']),history=len(t['state']['history']));results.append(row);print('pair',i,row['choice'],row['extra'],flush=True);prev=stage
    frozen={k:inventory(prev/k) for k in ARMS}
    for case in CASES:
        target=a.out/case;target.mkdir();first={};again={}
        for arm in ARMS:
            work=target/arm;shutil.copytree(prev/arm,work);revoke(work/'state',lc.LEASE,authorized=True);first[arm]=call(arm,work,5,case);again[arm]=call(arm,work,6,case,True)
        for pair in (first,again):
            x,y=(pair[k] for k in ARMS);assert {k:v for k,v in x.items() if k not in ('prior','extra')}=={k:v for k,v in y.items() if k not in ('prior','extra')},(case,x,y)
        speech.append(dict(case=case,first=first['native'],reopen=again['native'],arrays=arrays(target)));print('speech',case,first['native']['outcome'],again['native']['outcome'],flush=True)
    assert frozen=={k:inventory(prev/k) for k in ARMS} and inventory(base)==inv
    setup(a);verify_source(a.root/'pinned-tower');(a.out/'report.json').write_bytes(stable(dict(status='pass',initial=initial,pairs=results,speech=speech,base_unchanged=True,endpoints_unchanged=True)))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','archive','assembly','library'):p.add_argument('--'+k,type=pathlib.Path,required=True)
    p.add_argument('--out',type=pathlib.Path);p.add_argument('--worker',choices=ARMS);p.add_argument('--work',type=pathlib.Path);p.add_argument('--index',type=int);p.add_argument('--case',choices=CASES);p.add_argument('--resume',action='store_true');a=p.parse_args()
    for k in ('root','archive','assembly','library','out','work'):
        v=getattr(a,k)
        if v is not None:setattr(a,k,v.resolve())
    if a.worker:print(json.dumps(worker(a),allow_nan=False))
    else:run(a)
