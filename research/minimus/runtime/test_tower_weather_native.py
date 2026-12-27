"""Real original Tower outcomes through the existing native weather kernel.
Reference calls exact tower_affectus.advance; only canonical store/admission
and weather wrapper are fixtures. No autonomous selection is claimed."""
import argparse, ctypes as C, hashlib, importlib, json, math, pathlib, subprocess, sys, tempfile
from types import SimpleNamespace as NS
from unittest.mock import patch
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'m3'))
from test_weather_sensus import Weather, Driver, Receipt, D, L, I

def verify(root,relative,pin):
    raw=(root/relative).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==pin

def run(root,tower,lib):
    verify(root,'doctor_lives/tower_affectus.py','061bf9d3918a95533688c130d0930695ad2c5ce4')
    verify(root,'doctor_lives/data/affectus_donor/sensus_artificialis/affectus.py','0bd2394291efe9ff41fd59320ae00d37b3d7f007')
    verify(root,'doctor_lives/data/affectus_donor/sensus_artificialis/core.py','507cd9f75af04353b5e42d67fb60c147acff5ffb')
    sys.path.insert(0,str(root))
    from doctor_lives import tower_affectus as original
    from doctor_lives.small_tower import SmallTowerSource
    sys.path.insert(0,str(root/'doctor_lives/data/affectus_donor'))
    aff=importlib.import_module('sensus_artificialis.affectus')
    ref=aff.Affectus(aff.AffectusConfig(seed=1842))
    w=Weather();w.tick=-1;w.sens[:]=[1.]*8
    _,state,cache=ref._rng.getstate();w.rng.mt[:]=state[:-1];w.rng.index=state[-1];w.rng.cached=cache is not None;w.rng.cache=cache or 0.
    lib.map_drivers.argtypes=[C.c_char_p,C.c_char_p,C.c_char_p,I,D,C.POINTER(Driver)]
    lib.m3_weather_step.argtypes=[C.POINTER(Weather),L,C.POINTER(Driver),C.c_size_t,C.POINTER(Receipt)]
    lib.m3_weather_read.argtypes=[C.POINTER(Weather),C.POINTER(D),C.POINTER(C.c_char),C.POINTER(D),C.POINTER(D)]
    class Wrapper:
        @property
        def tick(self):return ref._last_tick
        def driver(self,kind,magnitude,source_ref):return aff.DriverEvent(kind,magnitude,source_ref)
        def step(self,tick,drivers,**kwargs):
            ref.step(tick,drivers);self.last=drivers;return None
    wrapper=Wrapper();counts={};max_error=0.;ticks=0
    def mapped(kind,operation,text,actor,valence):
        out=(Driver*2)();n=lib.map_drivers(kind.encode(),operation.encode(),text.encode(),actor,valence,out)
        assert 0<=n<=2
        return out,n
    def eq(a,b):
        nonlocal max_error
        assert math.isclose(a,b,abs_tol=1e-12,rel_tol=1e-12),(a,b)
        max_error=max(max_error,abs(a-b))
    def consume(p,r):
        nonlocal w,ref,ticks
        source='virtual-world:small-tower:'+r.world_epoch+':'+r.kind+':'+r.event_id
        runtime=NS(_port=NS(brain=NS(store=NS(get_memory=lambda mid:{'source':source,'text':r.first_person}))))
        with patch.object(original,'weather_for',return_value=wrapper):
            original.advance(runtime,p,r,'fixture_memory')
        out,n=mapped(r.kind,r.operation,r.first_person,int(r.actor is not None),r.social_valence)
        assert [(aff.DRIVER_KINDS[d.kind],d.magnitude) for d in out[:n]]==[(d.kind,d.magnitude) for d in wrapper.last]
        tick=wrapper.tick;receipts=(Receipt*n)()
        assert lib.m3_weather_step(C.byref(w),tick,out,n,receipts)==0
        for i,k in enumerate(aff.DIMS):eq(w.state[i],ref.state[k])
        for i,k in enumerate(aff.DRIVER_KINDS):
            eq(w.sens[i],ref.sensitivities[k]);eq(w.opp[i],ref.opponent_levels[k])
        snap=ref.snapshot()
        assert w.tick==tick and w.seq==snap['event_seq'] and w.count==len(snap['trajectory'])
        for i,frame in enumerate(snap['trajectory']):
            for j,k in enumerate(aff.DIMS):eq(w.traj[i][j],frame[k])
        _,state,cache=snap['rng_state'];assert list(w.rng.mt)==state[:-1] and w.rng.index==state[-1] and bool(w.rng.cached)==(cache is not None)
        if cache is not None:eq(w.rng.cache,cache)
        levels=(D*4)();directions=(C.c_char*4)();mod=(D*4)();confidence=D()
        assert lib.m3_weather_read(C.byref(w),levels,directions,mod,C.byref(confidence))==0
        felt=' '.join(f'{k}:{levels[i]:.2f}{directions[i].decode()}' for i,k in enumerate(aff.DIMS))
        assert felt==ref.emit_interoception(tick,'fixture').value
        m=ref.modulation();assert list(mod)==[m.salience_gain,m.exploration_bias,m.rehearsal_bias,m.decay_multiplier]
        assert confidence.value==ref.emit_interoception(tick,'fixture').confidence
        for i in range(n):
            actual=receipts[i];expected=ref.receipts[-n+i]
            eq(actual.magnitude,expected.magnitude);eq(actual.sensitivity,expected.sensitivity)
            for j,(_,value) in enumerate(expected.state_after):eq(actual.after[j],value)
            k=aff.DRIVER_KINDS[out[i].kind];counts[k]=counts.get(k,0)+1
        ticks+=1
        # Restore exact numerical state between source events, not a new subject.
        w=Weather.from_buffer_copy(bytes(w));ref=aff.Affectus.restore(json.loads(json.dumps(snap)),ref.config)
    with tempfile.TemporaryDirectory() as tmp:
        p=SmallTowerSource(tower,pathlib.Path(tmp)/'world.json');p.initialize('affectus-native-test')
        s=p.snapshot();consume(p,p.observe())
        for i,action in enumerate(['rest','move_library','read','move_bedchamber','sleep']):
            assert action in [o['key'] for o in s['offers']],(action,s['offers'])
            after=s['cursor'];pid='weather_policy_'+str(i)
            p.pulse({'id':'weather_req_'+str(i),'steps':1000,'revision':s['revision'],'choice':action,'policyRef':pid})
            s=p.snapshot(after);j=0
            while s['busy'] and j<10:
                j+=1;p.pulse({'id':f'weather_continue_{i}_{j}','steps':1000,'revision':s['revision'],'choice':None,'policyRef':None});s=p.snapshot(after)
            assert not s['busy']
            row=next(r for r in s['events'] if r['kind']=='completed' and r['policyRef']==pid)
            for event in s['events']:consume(p,p.event_receipt(event))
            consume(p,p.observe())
            assert row['operation']==('doctor_move' if action.startswith('move_') else action)
        assert counts['goal_progress']>=3 and counts['rest_density']>=2,counts
    # Explicit synthetic edge cases for drivers not guaranteed to occur in one life.
    for kind,op,text,actor,valence,expected in [
        ('observation','','I could not complete my intended activity.',0,0.,[(2,.6)]),
        ('observation','','I heard a reproach.',1,-.6,[(3,-.6)]),
        ('action','read','I read.',1,.25,[(1,.6),(3,.25)]),
        ('observation','','I am here.',0,0.,[])]:
        out,n=mapped(kind,op,text,actor,valence);assert [(d.kind,d.magnitude) for d in out[:n]]==expected
    for args in [(b'dream',b'',b'I dreamed.',0,0.),(b'observation',b'sleep',b'I see.',0,0.),(b'action',b'',b'I acted.',0,0.),(b'observation',b'',b'I see.',0,.5),(b'observation',b'',b'I see.',1,float('nan'))]:
        out=(Driver*2)();out[0].magnitude=99;assert lib.map_drivers(*args,out)==-1 and out[0].magnitude==99
    print(json.dumps(dict(genuine_weather_ticks=ticks,genuine_drivers=counts,max_abs_error=max_error,restore_per_tick=True,synthetic_mapping_controls=4,refusal_controls=5)))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--tower',type=pathlib.Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        wrapper=pathlib.Path(tmp)/'wrap.c';so=pathlib.Path(tmp)/'weather.so'
        wrapper.write_text('#include "tower_weather_drivers.h"\nint map_drivers(const char *k,const char *o,const char *t,int a,double v,M3WeatherDriver *out){return tower_weather_drivers(k,o,t,a,v,out);}\n')
        subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-fno-fast-math','-fPIC','-shared','-I',str(HERE),str(wrapper),str(HERE.parent/'m3/weather_sensus.c'),'-lm','-o',str(so)],check=True)
        run(a.root.resolve(),a.tower.resolve(),C.CDLL(str(so)))
