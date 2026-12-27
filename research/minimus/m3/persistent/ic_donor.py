"""IC-002 worker-local bindings; preserve the original pinned worker and its scratch snapshot."""
import ctypes as C, importlib, random
from pathlib import Path
from ph_fancy_adapter import bind, NativeRandom, free_fancy_native

class Field(C.Structure):
    _fields_=[('phase',C.c_double*6),('pressure',C.c_double),('coupling',C.c_double),('ticks',C.c_uint64),('quiet',C.c_uint64)]

def install(work):
    work=Path(work);fancy=bind(work/'ph_fancy_native.so');dyn=C.CDLL(str(work/'ph_native.so'))
    dyn.ph_step.argtypes=[C.POINTER(Field),C.c_int,C.c_uint32]
    counts=dict(rng=0,oscillator=0,fancy=0,rng_fallback=0)
    from phantasmagorium import organ,dynamics
    original=random.Random
    def make_rng(seed=None):
        if type(seed) is int and 0<=seed<2**63:
            counts['rng']+=1;return NativeRandom(fancy,seed)
        counts['rng_fallback']+=1;return original(seed)
    class Proxy:
        Random=staticmethod(make_rng)
        def __getattr__(self,k):return getattr(random,k)
    names=['phantasmagorium.organ','phantasmagorium.nightmares','phantasmagorium.weirdness','undertow.ecology','undertow.weather','undertow.core','undertow.cipher','undertow.contagion','undertow.v2','undertow.dreams','undertow.private_workbench','undertow.rhythm','undertow.symbols','undertow.autobiography','undertow.ruptures','imagination_engine.reverie']
    for name in names:
        module=importlib.import_module(name)
        if getattr(module,'random',None) is random:module.random=Proxy()
    def step(self,*,quiet,steps=1):
        if type(quiet) is not bool or type(steps) is not int or not 1<=steps<=10000:raise ValueError('invalid field step')
        s=Field((C.c_double*6)(*self.phases),self.pressure,self.coupling,self.ticks,self.quiet_ticks)
        if dyn.ph_step(C.byref(s),quiet,steps):raise RuntimeError('native oscillator rejected')
        self.phases=tuple(s.phase);self.pressure=s.pressure;self.ticks=s.ticks;self.quiet_ticks=s.quiet;counts['oscillator']+=steps
        return self.snapshot()
    dynamics.OscillatoryField.step=step
    def ff(req):
        counts['fancy']+=1;return free_fancy_native(req,fancy)
    organ.free_fancy=ff
    return counts
