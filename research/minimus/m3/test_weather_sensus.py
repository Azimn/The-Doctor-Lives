"""Compare native kernels with exact reviewed donor source. No host authority."""
import argparse, ctypes as C, hashlib, importlib, json, math, random, subprocess, sys
from pathlib import Path
PINS={'affectus.py':'0bd2394291efe9ff41fd59320ae00d37b3d7f007','core.py':'507cd9f75af04353b5e42d67fb60c147acff5ffb'}
D=C.c_double; U=C.c_uint32; I=C.c_int; L=C.c_int64; PD=C.POINTER(D); PU=C.POINTER(U)
class RNG(C.Structure):_fields_=[('mt',U*624),('index',U),('cached',I),('cache',D)]
class Weather(C.Structure):_fields_=[('state',D*4),('sens',D*8),('opp',D*8),('traj',(D*4)*8),('count',U),('tick',L),('seq',C.c_uint64),('rng',RNG)]
class Driver(C.Structure):_fields_=[('kind',I),('magnitude',D)]
class Receipt(C.Structure):_fields_=[('magnitude',D),('sensitivity',D),('after',D*4),('kind',I)]
def run(lib,aff,core):
    lib.m3_weather_step.argtypes=[C.POINTER(Weather),L,C.POINTER(Driver),C.c_size_t,C.POINTER(Receipt)]
    lib.m3_weather_read.argtypes=[C.POINTER(Weather),PD,C.POINTER(C.c_char),PD,PD]
    lib.m3_similarity.argtypes=[PU,C.c_size_t,PU,C.c_size_t,PD]
    lib.m3_identity.argtypes=[PD,C.c_size_t,D,D]
    lib.m3_conflict.argtypes=[PU,C.POINTER(I),PD,C.c_size_t,D]
    rng=random.Random(1842);dims=aff.DIMS;kinds=aff.DRIVER_KINDS;maximum=0.;total=0;receipts=0;restarts=0
    def eq(a,b):
        nonlocal maximum
        assert math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12),(a,b)
        maximum=max(maximum,abs(a-b))
    for seed in range(16):
        ref=aff.Affectus(aff.AffectusConfig(seed=seed));w=Weather();w.tick=-1;w.sens[:]=[1.]*8
        _,state,cache=ref._rng.getstate();w.rng.mt[:]=state[:-1];w.rng.index=state[-1];w.rng.cached=cache is not None;w.rng.cache=cache or 0.
        # Test importing an existing cached Gaussian, not only empty-cache founders.
        if seed%2:
            ref._rng.gauss(0,.004);_,state,cache=ref._rng.getstate();w.rng.mt[:]=state[:-1];w.rng.index=state[-1];w.rng.cached=1;w.rng.cache=cache
        for tick in range(1,257):
            events=[] if tick%64>=48 else [(seed%8,(-1.)**seed)] if tick%64<16 else [(rng.randrange(8),rng.uniform(-1,1)) for _ in range(rng.randrange(5))]
            drivers=(Driver*len(events))(*(Driver(k,m) for k,m in events));out=(Receipt*len(events))();ref.step(tick,tuple(aff.DriverEvent(kinds[k],m,'fixture') for k,m in events))
            assert lib.m3_weather_step(C.byref(w),tick,drivers,len(events),out)==0
            for i,d in enumerate(dims):eq(w.state[i],ref.state[d])
            for i,k in enumerate(kinds):eq(w.sens[i],ref.sensitivities[k]);eq(w.opp[i],ref.opponent_levels[k])
            snap=ref.snapshot();assert w.count==len(snap['trajectory']) and w.seq==snap['event_seq'] and w.tick==tick
            for i,frame in enumerate(snap['trajectory']):
                for j,d in enumerate(dims):eq(w.traj[i][j],frame[d])
            version,state,cache=snap['rng_state'];assert version==3 and list(w.rng.mt)==state[:-1] and w.rng.index==state[-1] and bool(w.rng.cached)==(cache is not None)
            if cache is not None:eq(w.rng.cache,cache)
            for i,e in enumerate(events):
                a=out[i];b=ref.receipts[-len(events)+i];assert a.kind==e[0] and a.magnitude==b.magnitude;eq(a.sensitivity,b.sensitivity)
                for j,(_,v) in enumerate(b.state_after):eq(a.after[j],v)
                receipts+=1
            levels=(D*4)();directions=(C.c_char*4)();mod=(D*4)();confidence=D();assert lib.m3_weather_read(C.byref(w),levels,directions,mod,C.byref(confidence))==0
            text=' '.join(f'{d}:{levels[i]:.2f}{directions[i].decode()}' for i,d in enumerate(dims));p=ref.emit_interoception(tick,'fixture');assert text==p.value,(text,p.value);assert confidence.value==p.confidence
            m=ref.modulation();assert list(mod)==[m.salience_gain,m.exploration_bias,m.rehearsal_bias,m.decay_multiplier]
            total+=1
            if tick in (63,127,191):w=Weather.from_buffer_copy(bytes(w));ref=aff.Affectus.restore(json.loads(json.dumps(snap)),ref.config);restarts+=1
    scenes=0;groups=0;comparisons=0;vetoes=0;uncertain=0;ambiguous=0;matched=0
    cfg=core.SensusConfig(expected_channels=('vision','hearing','spatial','interoception'))
    for trial in range(32):
        binder=core.Sensus(cfg)
        for tick in range(40):
            prior=[f for f in binder.recent_object_files if tick-f.last_seen_tick<=cfg.recent_window];items=[]
            for i in range(rng.randrange(15)):
                features=tuple(('feature',str(v)) for v in rng.choices(range(12),k=rng.randrange(6)))
                items.append(core.Percept(f'e{i:02d}',rng.choice(cfg.expected_channels),rng.choice(list(core.Evidence)),f's{i}',tick,rng.choice(('color','shape','sound')),str(rng.randrange(4)),rng.choice((0.,.59,.60,.61,1.)),rng.choice(('', 'a','b','c')),features))
            scene=binder.step(tick,tuple(items));claimed=set()
            for obj in scene.objects:
                ids=sorted({int(v)+1 for p in obj.claims for _,v in p.features});a=(U*len(ids))(*ids);pool=[p for p in prior if p.object_id not in claimed];scores=[]
                for p in pool:
                    other=sorted({int(v)+1 for _,v in p.features});b=(U*len(other))(*other);s=D();assert lib.m3_similarity(a,len(ids),b,len(other),C.byref(s))==0;assert s.value==round(core._similarity(tuple(('feature',str(v-1)) for v in ids),p.features),6);scores.append(s.value);comparisons+=1
                scorearr=(D*len(scores))(*scores);got=lib.m3_identity(scorearr,len(scores),cfg.match_threshold,cfg.ambiguity_margin)
                status='matched' if got>=0 else 'ambiguous' if got==-2 else 'new';assert status==obj.identity_status
                if got>=0:assert pool[got].object_id==obj.object_id;claimed.add(obj.object_id);matched+=1
                elif got==-2:ambiguous+=1
                candidates=sorted(((p.object_id,s) for p,s in zip(pool,scores) if s>0),key=lambda x:(-x[1],x[0]));assert candidates==[(c.object_id,c.similarity) for c in obj.identity_candidates]
                for attr in {c.attribute for c in obj.claims}:
                    claims=[c for c in obj.claims if c.attribute==attr];n=len(claims);values=(U*n)(*(int(c.value)+1 for c in claims));obs=(I*n)(*(c.evidence==core.Evidence.OBSERVED for c in claims));conf=(D*n)(*(c.confidence for c in claims));got=lib.m3_conflict(values,obs,conf,n,cfg.conflict_confidence)
                    expected=next((c.status for c in scene.conflicts if c.object_id==obj.object_id and c.attribute==attr),None);assert got=={None:0,'uncertain':1,'vetoed':2}[expected];vetoes+=got==2;uncertain+=got==1
                groups+=1
            scenes+=1
    # Invalid request must not mutate state or receipt output.
    before=bytes(w);out=(Receipt*1)();out[0].magnitude=99
    for tick,kind,mag in [(w.tick,0,.5),(w.tick+1,8,.5),(w.tick+1,0,float('nan')),(w.tick+1,0,1.1)]:
        assert lib.m3_weather_step(C.byref(w),tick,(Driver*1)(Driver(kind,mag)),1,out)==-1 and bytes(w)==before and out[0].magnitude==99
    s=D(99);assert lib.m3_similarity((U*2)(1,1),2,None,0,C.byref(s))==-1 and s.value==99
    assert lib.m3_identity((D*1)(float('nan')),1,.6,.15)==-3
    assert lib.m3_conflict((U*1)(1),(I*1)(2),(D*1)(.8),1,.6)==-1
    return dict(weather_ticks=total,receipts=receipts,restarts=restarts,max_abs_error=maximum,sensus_scenes=scenes,object_groups=groups,similarity_comparisons=comparisons,matched=matched,ambiguous=ambiguous,vetoes=vetoes,uncertain=uncertain,negative_controls=7,weather_state_bytes=C.sizeof(Weather))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args();assert __debug__;folder=a.root/'doctor_lives/data/affectus_donor/sensus_artificialis'
    def verify():
        for name,pin in PINS.items():
            raw=(folder/name).read_bytes();assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==pin
    verify();sys.path.insert(0,str(folder.parent));aff=importlib.import_module('sensus_artificialis.affectus');core=importlib.import_module('sensus_artificialis.core');lib=Path(__file__).with_name('weather_'+a.cc+'.so');subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-fno-fast-math','-shared','-fPIC',str(Path(__file__).with_name('weather_sensus.c')),'-lm','-o',str(lib)],check=True);report=run(C.CDLL(str(lib)),aff,core);verify();print(json.dumps(dict(compiler=a.cc,library_bytes=lib.stat().st_size,**report),indent=2))
