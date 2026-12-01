"""Matched native five-spoke and speech-journal controls; scratch only."""
import argparse, ctypes as C, hashlib, importlib.util, json, pathlib, random, sqlite3, subprocess, sys, tempfile, types
from dataclasses import asdict
from datetime import datetime, timezone
PINS={'conclave.py':'155bf9fcbd3a22c63b238c7166c9fd884016d5f1','speech_emission.py':'5de59a67172b9c5b3b1d09ad323f81a0ffcc89b2'}
FIELD=4096
class Draft(C.Structure):
    _fields_=[('key',C.c_char*FIELD),('proposition',C.c_char*FIELD),('question',C.c_char*FIELD),('scope',C.c_char*64),('cues',(C.c_char*FIELD)*3),('observation',C.c_char*FIELD),('suggestion',C.c_char*FIELD),('trace',C.c_char*FIELD),('count',C.c_int)]

def load(root):
    folder=root/'doctor_lives'
    for name,pin in PINS.items():
        b=(folder/name).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==pin
    pkg=types.ModuleType('ce_reference');pkg.__path__=[str(folder)];sys.modules[pkg.__name__]=pkg
    # Only the unused BrainStore constructor dependency is stubbed. All spoke functions and speech journal are original.
    store=types.ModuleType('ce_reference.store');store.BrainStore=type('UnusedBrainStore',(),{});sys.modules[store.__name__]=store
    def module(name):
        spec=importlib.util.spec_from_file_location('ce_reference.'+name,folder/(name+'.py'));m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m
    clock=module('engineer_time');co=module('conclave');sp=module('speech_emission');stamp=clock.engineer_time(datetime(2026,11,30,12,0,tzinfo=timezone.utc));sp.engineer_time=lambda:stamp
    return co,sp,stamp

def setup(lib):
    S=C.c_char_p;L=C.c_int64
    lib.m3_spoke.argtypes=[C.c_int,S,S,S,C.POINTER(Draft)]
    lib.m3_truth.argtypes=[C.c_int,C.c_int]
    lib.m3_speech_prepare.argtypes=[S,S,S,L,L]
    lib.m3_speech_begin.argtypes=[S,S,C.POINTER(C.c_char),C.POINTER(C.c_char)]
    lib.m3_speech_ack.argtypes=[S,S,S,S,S,S,S,S]
    return lib

def child(libpath,path,key,sink,mode):
    lib=setup(C.CDLL(str(libpath)));text=C.create_string_buffer(FIELD);sha=C.create_string_buffer(65)
    rc=lib.m3_speech_begin(str(path).encode(),key.encode(),text,sha)
    if rc==1:
        if mode!='before':
            with open(sink,'ab') as f:f.write(text.value+b'\n');f.flush();__import__('os').fsync(f.fileno())
        if mode in ('before','after'):__import__('os')._exit(91)
    print(rc)

def run(libpath,root):
    co,sp,stamp=load(root);lib=setup(C.CDLL(str(libpath)));r=random.Random(1842)
    words='raven bird wind flame fire candle river rain water stone soil garden sun moon saturn venus mars mercury jupiter air cold light music night sleep song sound warmth unknown glass book lab x abc'.split()
    texts=['???','123','raven Raven unknown unknown','SUN garden','moon moon rain','a','A bcd four','a'*2000,'a '*999+'b','  \tmoon\n','wind, air; cold','night sleep music']+[' '.join(r.choices(words,k=r.randrange(1,45))) for _ in range(1200)]
    generated=0;nulls=0;counts=[0]*5;judges=set();loci=set();relations=set()
    for i,text in enumerate(texts):
        event=f'event-{i}';ctx=f'context:{r.randrange(80)}';stim=co.Stimulus(event,'imagined',ctx,text);stim.validate()
        for j,method in enumerate(co.METHODS.values()):
            d=Draft();ref=method(stim);rc=lib.m3_spoke(j,event.encode(),ctx.encode(),text.encode(),C.byref(d));counts[j]+=1
            if ref is None:assert rc==0;nulls+=1;continue
            assert rc==1,(j,i,rc)
            got=dict(proposition_key=d.key.decode(),proposition=d.proposition.decode(),question=d.question.decode(),claim_scope=d.scope.decode(),memory_cues=tuple(d.cues[k].value.decode() for k in range(d.count)),possible_observations=(d.observation.decode(),) if d.observation else (),action_suggestions=(d.suggestion.decode(),) if d.suggestion else (),method_trace=d.trace.decode())
            assert got==asdict(ref),(j,i,got,asdict(ref));generated+=1
            if j==4:judges.add(got['memory_cues'][0])
            if j==2:loci.add(got['memory_cues'][1])
            if j==1:relations.add(got['proposition_key'].split(':')[-1])
    d=Draft();C.memset(C.byref(d),7,C.sizeof(d));old=bytes(d)
    for method,event,ctx,text in [(5,b'a',b'b',b'c'),(0,b'!',b'b',b'c'),(0,b'a',b'b',b' '),(0,b'a',b'b',b'a'*2001),(0,b'a',b'b','café'.encode())]:
        assert lib.m3_spoke(method,event,ctx,text,C.byref(d))==-3 and bytes(d)==old
    # Exact original truth function, using actual SQLite rows.
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE conclave_support(reading_id,direction)')
        for a,b in [(0,0),(1,0),(0,1),(1,1)]:
            db.execute('DELETE FROM conclave_support');db.executemany('INSERT INTO conclave_support VALUES(?,?)',[('x',v) for flag,v in [(a,'for'),(b,'against')] if flag]);assert ['neither','supported','rejected','both'][lib.m3_truth(a,b)]==co.Conclave._truth(db,'x')
    assert lib.m3_truth(2,0)==-3
    def rows(p):
        with sqlite3.connect(p) as db:return db.execute('SELECT * FROM emissions ORDER BY delivery_key').fetchall()
    with tempfile.TemporaryDirectory() as td:
        td=pathlib.Path(td);a=td/'a';b=td/'b';ja=sp.SpeechEmissionJournal(a);jb=sp.SpeechEmissionJournal(b);jb.close();pa=a/'speech_emission.sqlite3';pb=b/'speech_emission.sqlite3';bp=str(pb).encode();out=C.create_string_buffer(FIELD);sha=C.create_string_buffer(65);controls=[]
        def begin(k):return lib.m3_speech_begin(bp,k.encode(),out,sha)
        def prep(k,t):return lib.m3_speech_prepare(bp,k.encode(),t.encode(),4,7)
        def ack(k,ak,h,s='file'):return lib.m3_speech_ack(bp,k.encode(),ak.encode(),h.encode(),s.encode(),stamp.utc_iso.encode(),stamp.bmt_date.encode(),stamp.beat.encode())
        def reject(fn):
            try:fn()
            except sp.SpeechEmissionUncertain:return
            raise AssertionError('reference did not reject')
        count=0
        for i in range(128):
            k=f'turn-{i}';t=f'I consider the {r.choice(words)}. {i}';ja.prepare(k,t,before_tick=4,before_neural_tick=7);assert prep(k,t)==0 and rows(pa)==rows(pb);assert prep(k,t)==0 and prep(k,t+'!')==-2;reject(lambda:ja.prepare(k,t+'!',before_tick=4,before_neural_tick=7));assert begin(k)==1 and out.value.decode()==t and sha.value.decode()==sp.digest(t)
            # Genuine scratch-file output before ACK on both arms.
            def sink(text,key):
                (a/'sink').write_text(text);return sp.SpeechSinkAck(key,'file',sp.digest(text))
            (b/'sink').write_text(out.value.decode());rec=ja.emit_once(k,sink);assert ack(k,k,sha.value.decode())==0 and rows(pa)==rows(pb);assert begin(k)==3 and out.value.decode()==rec.text;assert (a/'sink').read_bytes()==(b/'sink').read_bytes();count+=1
        controls+=['matched_prepare','identical_retry','conflicting_retry','acknowledged_replay','actual_file_sink']
        assert begin('missing')==-2;reject(lambda:ja.emit_once('missing',lambda *_:None));controls+=['missing_record']
        for tag,bad in [('digest','0'*64),('key','wrong'),('sink',' ')]:
            k='bad-'+tag;ja.prepare(k,'I think.',before_tick=4,before_neural_tick=7);assert prep(k,'I think.')==0 and begin(k)==1
            h=bad if tag=='digest' else sha.value.decode();ak=bad if tag=='key' else k;sid=bad if tag=='sink' else 'file'
            reject(lambda:ja.emit_once(k,lambda *_:sp.SpeechSinkAck(ak,sid,h)));assert ack(k,ak,h,sid)==-2 and rows(pa)==rows(pb) and begin(k)==-2;controls.append('bad_'+tag)
        ja.close()
        for mode in ['before','after']:
            k='crash-'+mode;sinkpath=td/(mode+'.txt');assert prep(k,'I resume my work.')==0
            p=subprocess.run([sys.executable,__file__,'--child',str(libpath),str(pb),k,str(sinkpath),mode],timeout=15);assert p.returncode==91 and begin(k)==-2;assert sinkpath.exists()==(mode=='after');controls.append('death_'+mode+'_sink')
        k='race';assert prep(k,'I shall proceed.')==0;args=[sys.executable,__file__,'--child',str(libpath),str(pb),k,str(td/'race.txt'),'race'];p=subprocess.Popen(args,stdout=subprocess.PIPE);q=subprocess.Popen(args,stdout=subprocess.PIPE);result=sorted([int(p.communicate(timeout=15)[0]),int(q.communicate(timeout=15)[0])]);assert result==[-2,1] and (td/'race.txt').read_text()=='I shall proceed.\n';controls+=['competing_begins']
        assert prep('tamper','I remember.')==0
        with sqlite3.connect(pb) as db:db.execute("UPDATE emissions SET content='different' WHERE delivery_key='tamper'")
        assert begin('tamper')==-2;controls+=['tamper_rejected']
        assert prep('unsupported','café')==-3 and prep('blank',' \t')==-3;controls+=['unsupported_input','blank_rejected']
        with sqlite3.connect(pb) as db:assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        controls+=['cold_integrity']
    return dict(spoke_cases=sum(counts),cases_per_spoke=counts,generated=generated,nulls=nulls,judge_names=len(judges),loci=len(loci),relations=len(relations),support_cases=4,invalid_spoke_controls=6,speech_matched_turns=count,speech_controls=controls,library_bytes=libpath.stat().st_size)
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--child':child(*sys.argv[2:]);sys.exit(0)
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args();assert __debug__
    with tempfile.TemporaryDirectory() as td:
        lib=pathlib.Path(td)/'ce.so';subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(pathlib.Path(__file__).with_name('conclave_expression.c')),'-lcrypto','-lsqlite3','-o',str(lib)],check=True);print(json.dumps(dict(compiler=a.cc,**run(lib,a.root)),indent=2))
