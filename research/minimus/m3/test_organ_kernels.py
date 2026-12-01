"""Bounded component parity; exact certified source definitions, not host admission."""
import argparse, ast, ctypes as C, hashlib, json, math, random, subprocess, tempfile
from collections import deque
from pathlib import Path

PINS = {'tower_corpus.py':'66b43de34581173e28933327f6660b817c47e236', 'tower_prospective.py':'7299a7ceed8e70cc1ae49170c25c9cb0573ed7f1', 'tower_sensus.py':'8554a9bb6b5d5df1f5216b5b7f5b250770b20193', 'dream_retention.py':'dffef284f2227bd2670a3a9b7878acff49e44842', 'store.py':'921391b1bd78a9bc5335d6dbf09050c293f41974'}
ROOMS = ['bedchamber','garden','kitchen','laboratory','library']

def oracle(root):
    env={'math':math,'deque':deque}
    names={'tower_corpus.py':{'fatigue_target'},'tower_prospective.py':{'first_step'},'tower_sensus.py':{'_line_spec'},'dream_retention.py':{'is_dream_recollection','dream_strength','dream_accessibility'},'store.py':{'clamp'}}
    for name,pin in PINS.items():
        raw=(root/'doctor_lives'/name).read_bytes()
        assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==pin,name
        tree=ast.parse(raw); nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names[name] or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='MIN_ACCESSIBILITY' for t in n.targets)]
        exec(compile(ast.Module(body=nodes,type_ignores=[]),name,'exec'),env)
    return env

def run(lib,ref):
    D=C.c_double; I=C.c_int; L=C.c_int64; U=C.c_uint32; S=C.c_char_p; PD=C.POINTER(D)
    lib.m3_fatigue.argtypes=[C.POINTER(S),C.c_size_t,I,D,PD,PD]
    lib.m3_first_step.argtypes=[C.POINTER(U),I,I]
    lib.m3_line_kind.argtypes=[S]
    lib.m3_dream_strength.argtypes=[I,L,L,L,L,D,PD,PD]
    rng=random.Random(1842); counts={}; errors=[]; x=D();y=D()
    def close(a,b):
        assert math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12),(a,b)
        errors.append(abs(a-b))
    phrases=['I am painfully hungry.','I could do with something to eat.','I feel worn out and find it hard to concentrate.','I am getting tired.','I feel uncomfortable.','I find the solitude wearing.','I long for something to occupy my mind.','I am in my laboratory.','I can make my way to my library.','I can see Stores shelf.','I see a book.','I heard a bell.','','I am getting tired','I feel worn out','I see','I can make my way to my ','Étrange','I am in my ','I heard ']
    kinds={'hunger':0,'fatigue':1,'comfort':2,'affiliation':3,'stimulation':4,'location':5,'adjacent_route':6,'appearance':7,'sound':8,'situated_context':9}
    lines=phrases+[''.join(rng.choices('I am getting tired. É',k=rng.randrange(80))) for _ in range(1000)]
    for s in lines: assert lib.m3_line_kind(s.encode())==kinds[ref['_line_spec'](s)[1]],s
    counts['sensus']=len(lines)
    sets=[[],[phrases[2]],[phrases[3]],[phrases[3],phrases[2]],[phrases[2],phrases[3]],[phrases[13]],[phrases[14]]]+[rng.choices(phrases,k=rng.randrange(10)) for _ in range(1000)]
    count=0
    for lines in sets:
        arr=(S*len(lines))(*(s.encode() for s in lines))
        for complete in (False,True):
            for felt in (-1.,0.,.05,.23,.55,.82,.95,1.,2.):
                b,t=ref['fatigue_target'](lines,complete=complete);x.value=y.value=99
                rc=lib.m3_fatigue(arr,len(lines),complete,felt,C.byref(x),C.byref(y));assert rc==['unknown','no_reported_fatigue','tired','worn_out'].index(b)
                if t is None:assert x.value==y.value==99
                else:close(x.value,t);close(y.value,ref['clamp'](felt+.65*(t-felt),.05,.95))
                count+=1
    counts['corpus']=count
    graphs=[[0]*5,[31]*5]+[[rng.randrange(32) for _ in range(5)] for _ in range(1024)]
    for masks in graphs:
        arr=(U*5)(*masks);g={r:{q for j,q in enumerate(ROOMS) if masks[i]&(1<<j)} for i,r in enumerate(ROOMS)}
        for i,r in enumerate(ROOMS):
            for j,q in enumerate(ROOMS):
                step=ref['first_step'](g,r,q);want=-1 if step is None else ROOMS.index(step[5:]);assert lib.m3_first_step(arr,i,j)==want
    counts['telos']=len(graphs)*25
    cases=[(1,0,t,0,-1,0.) for t in (23,24,25)]+[(rng.randrange(2),rng.randrange(500),rng.randrange(800),rng.randrange(30),rng.choice([-1,rng.randrange(900)]),rng.uniform(-.5,1.5)) for _ in range(10000)]
    for dream,created,now,n,last,sal in cases:
        row=dict(kind='dream_recollection' if dream else 'observation',evidence_class='dreamed_not_lived',created_tick=created,rehearsal_count=n,last_rehearsed_tick=None if last==-1 else last,base_salience=sal)
        assert lib.m3_dream_strength(dream,created,now,n,last,sal,C.byref(x),C.byref(y))==0
        close(x.value,ref['dream_strength'](row,now));a=ref['dream_accessibility'](row,now);close(y.value,a);assert (y.value==0)==(a==0)
    counts['mnemosyne']=len(cases)
    x.value=y.value=99;assert lib.m3_fatigue(None,1,1,.3,C.byref(x),C.byref(y))==-1 and x.value==y.value==99
    assert lib.m3_fatigue(None,0,1,float('nan'),C.byref(x),C.byref(y))==-1 and x.value==y.value==99
    assert lib.m3_first_step((U*5)(32,0,0,0,0),0,1)==-2
    assert lib.m3_first_step((U*5)(),-1,1)==-2
    assert lib.m3_line_kind(None)==-1
    assert lib.m3_dream_strength(1,-1,1,0,-1,.3,C.byref(x),C.byref(y))==-1 and x.value==y.value==99
    assert lib.m3_dream_strength(1,0,1,0,-1,float('inf'),C.byref(x),C.byref(y))==-1 and x.value==y.value==99
    return dict(cases=counts,total=sum(counts.values()),max_abs_error=max(errors),negative_controls=7)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--cc',default='cc');a=p.parse_args(); assert __debug__
    ref=oracle(a.root)
    with tempfile.TemporaryDirectory() as tmp:
        lib=Path(tmp)/'kernels.so';subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-fno-fast-math','-shared','-fPIC',str(Path(__file__).with_name('organ_kernels.c')),'-lm','-o',str(lib)],check=True)
        print(json.dumps(dict(compiler=a.cc,bytes=lib.stat().st_size,**run(C.CDLL(str(lib)),ref)),indent=2))
