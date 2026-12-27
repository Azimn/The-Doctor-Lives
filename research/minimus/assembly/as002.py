"""AS-002: original-host Affectus, Conclave and Expression native participants.

No new durable cognitive state. Compose with AS-001's assembled() context.
The original host owns provenance, journal schema, sink and subject admission.
"""
from collections import deque
from contextlib import contextmanager, ExitStack
from dataclasses import replace
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import patch

PINS = {'weather_sensus.c':'9c39cc7ecf6e5a7b4d5a001a6c32a808078c423f',
        'conclave.c':'954757d633d82e3e4776a3c6cf3fd40cb62d4914',
        'conclave_expression.c':'4a13ec3af67d6c500dfd48bde16a16138267b7c9'}
HOST = {'canonical_affectus_weather.py':'174bd3acbee5aeaa598f5d25317b0bfcd00a42a2',
        'tower_affectus.py':'061bf9d3918a95533688c130d0930695ad2c5ce4',
        'conclave.py':'155bf9fcbd3a22c63b238c7166c9fd884016d5f1',
        'speech_emission.py':'5de59a67172b9c5b3b1d09ad323f81a0ffcc89b2'}
FLAGS = ['-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-fno-fast-math','-shared','-fPIC']

def blob(path):
    raw=path.read_bytes();return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def build(source,out,cc='gcc'):
    source,out=Path(source).resolve(),Path(out).resolve()
    if out==source or out in source.parents or source in out.parents:raise ValueError('overlapping source and build')
    for name,pin in PINS.items():
        if blob(source/'m3'/name)!=pin:raise ValueError('native source drift: '+name)
    out.mkdir(parents=True,exist_ok=False)
    files={}
    for name in PINS:
        target=out/(Path(name).stem+'.so')
        libs=['-lm'] if name=='weather_sensus.c' else ['-lsqlite3','-lcrypto'] if name=='conclave_expression.c' else []
        subprocess.run([cc,*FLAGS,str(source/'m3'/name),*libs,'-o',str(target)],check=True)
        files[target.name]=sha(target)
    manifest=dict(pins=PINS,flags=FLAGS,compiler=subprocess.check_output([cc,'--version'],text=True).splitlines()[0],files=files,adapter=sha(Path(__file__)))
    (out/'as002.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n');return manifest

def verify(root,library):
    root,library=Path(root),Path(library)
    for name,pin in HOST.items():
        if blob(root/'doctor_lives'/name)!=pin:raise ValueError('host source drift: '+name)
    manifest=json.loads((library/'as002.json').read_text())
    if manifest['pins']!=PINS or manifest['flags']!=FLAGS or manifest['adapter']!=sha(Path(__file__)) or set(manifest['files'])!={Path(p).stem+'.so' for p in PINS}:raise ValueError('invalid AS-002 build')
    for name,digest in manifest['files'].items():
        path=library/name
        if path.is_symlink() or sha(path)!=digest:raise ValueError('native binary drift: '+name)
    return manifest

D=C.c_double; U=C.c_uint32; I=C.c_int; L=C.c_int64; S=C.c_char_p
class RNG(C.Structure):_fields_=[('mt',U*624),('index',U),('cached',I),('cache',D)]
class Weather(C.Structure):_fields_=[('state',D*4),('sens',D*8),('opp',D*8),('traj',(D*4)*8),('count',U),('tick',L),('seq',C.c_uint64),('rng',RNG)]
class Driver(C.Structure):_fields_=[('kind',I),('magnitude',D)]
class Receipt(C.Structure):_fields_=[('magnitude',D),('sensitivity',D),('after',D*4),('kind',I)]
F=2240
class Draft(C.Structure):
    _fields_=[('id',C.c_char*42),('key',C.c_char*F),('proposition',C.c_char*F),('question',C.c_char*F),('scope',C.c_char*32),('cues',(C.c_char*F)*3),('observation',C.c_char*F),('suggestion',C.c_char*F),('trace',C.c_char*F),('cue_count',C.c_uint)]
KINDS=('world_verified','lived_acquired','reported','recalled','dreamed','imagined','divined','inferred')
METHODS=('agrippan-wheel','llullian-ars','brunian-memory','ficinian-temperament','geomantic-shield')

def ascii_text(value,limit):return type(value) is str and len(value)<=limit and value.isascii() and '\0' not in value

def _weather_patches(stack,library,counts):
    from doctor_lives import canonical_affectus_weather as host
    lib=C.CDLL(str(library/'weather_sensus.so'))
    lib.m3_weather_step.argtypes=[C.POINTER(Weather),L,C.POINTER(Driver),C.c_size_t,C.POINTER(Receipt)]
    lib.m3_weather_read.argtypes=[C.POINTER(Weather),C.POINTER(D),C.POINTER(C.c_char),C.POINTER(D),C.POINTER(D)]
    original_loader=host.load_reviewed_weather; installed=set()
    def loader(root):
        aff=original_loader(root)
        if aff in installed:return aff
        installed.add(aff);cls=aff.Affectus;dims=aff.DIMS;kinds=aff.DRIVER_KINDS
        old_step,old_emit,old_mod=cls.step,cls.emit_interoception,cls.modulation
        def supported(w):return replace(w.config,seed=0)==aff.AffectusConfig()
        def pack(w):
            native=Weather();native.state[:]=[w._state[k] for k in dims];native.sens[:]=[w._sensitivity[k] for k in kinds];native.opp[:]=[w._opponent[k] for k in kinds]
            native.count=len(w._trajectory);native.tick=w._last_tick;native.seq=w._event_seq
            for i,row in enumerate(w._trajectory):native.traj[i][:]=[row[k] for k in dims]
            version,internal,cache=w._rng.getstate()
            if version!=3:raise ValueError('unsupported weather RNG version')
            native.rng.mt[:]=internal[:-1];native.rng.index=internal[-1];native.rng.cached=cache is not None;native.rng.cache=0 if cache is None else cache
            return native
        def step(w,tick,drivers=()):
            # Explicit domain dispatch before mutation, not exception fallback.
            if not supported(w) or type(drivers) is not tuple or len(drivers)>64 or any(type(d) is not aff.DriverEvent or abs(d.magnitude)>1 for d in drivers):
                counts['weather_reference']+=1;return old_step(w,tick,drivers)
            if type(tick) is not int or tick<=w._last_tick or tick<0:raise ValueError('noncanonical weather tick')
            n=pack(w);ds=(Driver*len(drivers))(*(Driver(kinds.index(d.kind),d.magnitude) for d in drivers));rs=(Receipt*len(drivers))()
            if lib.m3_weather_step(C.byref(n),tick,ds,len(ds),rs)!=0:raise RuntimeError('native weather rejected canonical input')
            receipts=[aff.Receipt(tick,kinds[r.kind],r.magnitude,r.sensitivity,tuple(zip(dims,r.after))) for r in rs]
            rng=(3,tuple(n.rng.mt)+(n.rng.index,),n.rng.cache if n.rng.cached else None)
            # Publish only successful output to original transient donor object;
            # CanonicalWeather alone persists/authorizes it in BrainStore.
            w._rng.setstate(rng);w._state=dict(zip(dims,n.state));w._sensitivity=dict(zip(kinds,n.sens));w._opponent=dict(zip(kinds,n.opp))
            w._trajectory=deque((dict(zip(dims,n.traj[i])) for i in range(n.count)),maxlen=w.config.trajectory_window)
            w._last_tick=n.tick;w._event_seq=n.seq;w._receipts.extend(receipts)
            counts['weather_steps']+=1;counts['weather_drivers']+=len(rs)
        def read(w):
            n=pack(w);levels=(D*4)();directions=(C.c_char*4)();mod=(D*4)();confidence=D()
            if lib.m3_weather_read(C.byref(n),levels,directions,mod,C.byref(confidence))!=0:raise RuntimeError('native weather read rejected')
            counts['weather_views']+=1
            return ' '.join(f'{d}:{levels[i]:.2f}{directions[i].decode()}' for i,d in enumerate(dims)),confidence.value,tuple(mod)
        def emit(w,tick,event_id,source_ref='affectus:weather',attributions=()):
            if not supported(w):return old_emit(w,tick,event_id,source_ref,attributions)
            if any(not isinstance(a,aff.Attribution) for a in attributions):raise TypeError('attributions must be Attribution values')
            text,confidence,_=read(w)
            return aff.Percept(event_id=event_id,channel='interoception',evidence=aff.Evidence.INTEROCEPTIVE,source_ref=source_ref,tick=tick,attribute='affective-weather',value=text,confidence=confidence,attributions=tuple(attributions))
        def mod(w):return aff.Modulation(*read(w)[2]) if supported(w) else old_mod(w)
        stack.enter_context(patch.object(cls,'step',step));stack.enter_context(patch.object(cls,'emit_interoception',emit));stack.enter_context(patch.object(cls,'modulation',mod))
        return aff
    stack.enter_context(patch.object(host,'load_reviewed_weather',loader))

def _conclave_patches(stack,library,counts):
    from doctor_lives import conclave as co
    if tuple(co.METHODS)!=METHODS or set(co.KINDS)!=set(KINDS):raise ValueError('Conclave vocabulary drift')
    lib=C.CDLL(str(library/'conclave.so'));lib.m3_conclave.argtypes=[I,I,S,S,S,C.c_size_t,C.POINTER(Draft)];lib.m3_conclave_truth.argtypes=[U];lib.m3_conclave_truth.restype=S
    def spoke(index,method):
        def draft(s):
            s.validate();raw=s.text.encode('utf8');out=Draft();rc=lib.m3_conclave(index,KINDS.index(s.source_kind),s.source_event_id.encode(),s.context_key.encode(),raw,len(raw),C.byref(out));counts['spokes'][method]+=1
            if rc==0:return None
            if rc!=1 or out.cue_count>3:raise RuntimeError('native Conclave draft rejected')
            expected='conclave:'+hashlib.sha256('|'.join((s.source_event_id,s.context_key,s.source_kind,s.text,method)).encode()).hexdigest()[:32]
            if out.id.decode()!=expected:raise RuntimeError('native reading identity drift')
            counts['drafts'][method]+=1
            return co.Draft(out.key.decode(),out.proposition.decode(),out.question.decode(),out.scope.decode(),tuple(out.cues[k].value.decode() for k in range(out.cue_count)),(out.observation.decode(),) if out.observation else (),(out.suggestion.decode(),) if out.suggestion else (),out.trace.decode())
        return draft
    def truth(db,rid):
        evidence={r[0] for r in db.execute('SELECT DISTINCT direction FROM conclave_support WHERE reading_id=?',(rid,))};v=lib.m3_conclave_truth(int('for' in evidence)+2*int('against' in evidence))
        if v is None:raise RuntimeError('native Conclave support rejected')
        counts['truth']+=1;return v.decode()
    stack.enter_context(patch.dict(co.METHODS,{m:spoke(i,m) for i,m in enumerate(METHODS)}))
    stack.enter_context(patch.object(co.Conclave,'_truth',staticmethod(truth)))

def _speech_patches(stack,library,counts):
    from doctor_lives import speech_emission as sp
    cls=sp.SpeechEmissionJournal;lib=C.CDLL(str(library/'conclave_expression.so'))
    lib.m3_speech_prepare.argtypes=[S,S,S,L,L];lib.m3_speech_begin.argtypes=[S,S,C.POINTER(C.c_char),C.POINTER(C.c_char)];lib.m3_speech_ack.argtypes=[S,S,S,S,S,S,S,S]
    old_prepare,old_emit=cls.prepare,cls.emit_once
    def path(j):
        rows=j._db.execute('PRAGMA database_list').fetchall();return os.fsencode(next(r[2] for r in rows if r[1]=='main'))
    def prepare(j,key,text,*,before_tick,before_neural_tick):
        if not (ascii_text(key,2000) and key and ascii_text(text,4000) and text.strip() and type(before_tick) is int and type(before_neural_tick) is int and 0<=before_tick<2**63 and 0<=before_neural_tick<2**63):
            counts['speech_reference_prepare']+=1;return old_prepare(j,key,text,before_tick=before_tick,before_neural_tick=before_neural_tick)
        row=j._row(key)
        if row is not None and row[0]!=text:raise sp.SpeechEmissionUncertain('Different output for a committed turn')
        if lib.m3_speech_prepare(path(j),key.encode(),text.encode(),before_tick,before_neural_tick)!=0:raise sp.SpeechEmissionUncertain('Native speech preparation rejected')
        counts['speech_prepare']+=1;return text
    def emit(j,key,sink):
        row=j._row(key)
        if row is None or not (ascii_text(key,2000) and key and ascii_text(row[0],4000) and row[0].strip()):
            counts['speech_reference_emit']+=1;return old_emit(j,key,sink)
        text,checksum,state,sink_id,before_tick,before_neural_tick,utc,bmt,beat=row
        # Do not hand a sink any bytes unless C committed prepared -> emitting.
        buf=C.create_string_buffer(4096);hashbuf=C.create_string_buffer(65);rc=lib.m3_speech_begin(path(j),key.encode(),buf,hashbuf)
        if rc not in (1,3) or buf.value.decode()!=text or hashbuf.value.decode()!=checksum:raise sp.SpeechEmissionUncertain('Native emission uncertain; never replay')
        counts['speech_begin']+=int(rc==1);counts['speech_replay']+=int(rc==3)
        if rc==1:
            ack=sink(text,key)
            if type(ack) is not sp.SpeechSinkAck or ack.delivery_key!=key or ack.content_sha256!=checksum or type(ack.sink_id) is not str or not ack.sink_id.strip() or len(ack.sink_id)>80:raise sp.SpeechEmissionUncertain('Output sink failed to attest exactly the emitted text')
            sink_id=ack.sink_id;stamp=sp.engineer_time();utc,bmt,beat=stamp.utc_iso,stamp.bmt_date,stamp.beat
            if all(ascii_text(x,80) and x.strip() for x in (sink_id,utc,bmt,beat)):
                if lib.m3_speech_ack(path(j),key.encode(),ack.delivery_key.encode(),checksum.encode(),sink_id.encode(),utc.encode(),bmt.encode(),beat.encode())!=0:raise sp.SpeechEmissionUncertain('Native speech acknowledgment uncertain')
                counts['speech_ack']+=1
            else:
                # Valid original sink metadata outside C's ASCII domain.
                changed=j._db.execute("UPDATE emissions SET state='acknowledged',sink_id=?,emitted_utc=?,emitted_bmt_date=?,emitted_beat=? WHERE delivery_key=? AND state='emitting'",(sink_id,utc,bmt,beat,key))
                if changed.rowcount!=1:raise sp.SpeechEmissionUncertain('Speech acknowledgment lost')
                counts['speech_reference_ack']+=1
        else:
            # Reload the original durable acknowledged receipt (possible concurrent ACK).
            row=j._row(key)
            if row is None or row[:3]!=(text,checksum,'acknowledged'):raise sp.SpeechEmissionUncertain('Acknowledged speech differs')
            sink_id,before_tick,before_neural_tick,utc,bmt,beat=row[3:]
        return sp.SpeechEmissionReceipt(key,sink_id,checksum,text,before_tick,before_neural_tick,utc,bmt,beat)
    stack.enter_context(patch.object(cls,'prepare',prepare));stack.enter_context(patch.object(cls,'emit_once',emit))

@contextmanager
def installed(root,library):
    """Nest inside AS-001 assembled(); native errors never silently fall back."""
    library=Path(library).resolve();verify(root,library)
    counts=dict(weather_steps=0,weather_drivers=0,weather_views=0,weather_reference=0,spokes=dict.fromkeys(METHODS,0),drafts=dict.fromkeys(METHODS,0),truth=0,speech_prepare=0,speech_begin=0,speech_ack=0,speech_replay=0,speech_reference_prepare=0,speech_reference_emit=0,speech_reference_ack=0)
    with ExitStack() as stack:
        _weather_patches(stack,library,counts);_conclave_patches(stack,library,counts);_speech_patches(stack,library,counts);yield counts

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--src',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args();print(json.dumps(build(a.src,a.out,a.cc),indent=2))
