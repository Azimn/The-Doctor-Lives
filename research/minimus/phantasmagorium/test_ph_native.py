"""PH-N01 parity harness. Requires the separately supplied pinned donor archive."""
import argparse, ctypes as C, hashlib, json, math, pathlib, random, statistics, subprocess, sys, tempfile, time, zipfile

PIN='31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'
HERE=pathlib.Path(__file__).resolve().parent
U32=C.c_uint32; U16=C.c_uint16; I64=C.c_int64; F64=C.c_double
class Field(C.Structure):
    _fields_=[('phase',F64*6),('pressure',F64),('coupling',F64),('ticks',C.c_uint64),('quiet',C.c_uint64)]

def verify(root):
    manifest=json.loads((root/'RELEASE_MANIFEST.json').read_text())
    assert len(manifest['files'])==141
    for row in manifest['files']:
        b=(root/row['path']).read_bytes()
        assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']

def run(root, libpath):
    sys.path.insert(0,str(root))
    from phantasmagorium.dynamics import OscillatoryField
    from phantasmagorium.weirdness import CorrespondenceGraph
    from phantasmagorium.nightmares import NightmareField, NightmarePolicy
    lib=C.CDLL(str(libpath))
    lib.ph_step.argtypes=[C.POINTER(Field),C.c_int,U32]
    lib.ph_snapshot.argtypes=[C.POINTER(Field),C.POINTER(F64),C.POINTER(C.c_int)]
    lib.ph_distances.argtypes=[U32,C.POINTER(U32),C.POINTER(U32),U32,C.POINTER(U16),C.c_size_t]
    lib.ph_shared.argtypes=[U32,C.POINTER(U16),C.c_size_t,U32,U32,C.POINTER(U32),C.c_size_t]
    lib.ph_night_branch.argtypes=[I64,C.POINTER(I64),C.c_size_t,I64,C.c_int,U32,F64,F64,F64,C.POINTER(F64),F64,F64,C.POINTER(C.c_int)]
    def fromdict(d): return Field((F64*6)(*d['phases']),d['pressure'],d['coupling'],d['ticks'],d['quiet_ticks'])
    def todict(s):return dict(phases=list(s.phase),pressure=s.pressure,coupling=s.coupling,ticks=s.ticks,quiet_ticks=s.quiet)
    max_phase=max_pressure=0.; ticks=ops=restarts=0
    for seed in range(25):
        rng=random.Random(seed)
        original=OscillatoryField() if seed==0 else OscillatoryField(tuple(rng.random()*math.tau for _ in range(6)),rng.random(),100,seed,rng.random()*2)
        s=fromdict(original.serialize())
        for i in range(200+(seed==0)):
            quiet=bool(rng.randrange(2)); steps=rng.randrange(1,20) if i<200 else 10000
            expected=original.step(quiet=quiet,steps=steps)
            assert lib.ph_step(C.byref(s),quiet,steps)==0
            coherence=F64();mode=C.c_int();assert lib.ph_snapshot(C.byref(s),C.byref(coherence),C.byref(mode))==0
            phase=max(abs(math.remainder(a-b,math.tau)) for a,b in zip(s.phase,original.phases))
            pressure=abs(s.pressure-original.pressure); max_phase=max(max_phase,phase);max_pressure=max(max_pressure,pressure)
            assert phase<=1e-8 and pressure<=1e-12,(seed,i,phase,pressure)
            actual=dict(mode='quiescent' if mode.value else 'engaged',coherence=round(coherence.value,6),pressure=round(s.pressure,6),ticks=s.ticks,quiet_ticks=s.quiet)
            assert actual==expected,(seed,i,actual,expected)
            ticks+=steps;ops+=1
            if (i+1)%25==0:
                original=OscillatoryField.restore(json.loads(json.dumps(original.serialize())))
                d=json.loads(json.dumps(todict(s))); s=fromdict(d); assert todict(s)==d; restarts+=1
    # Actual original donor graph; cache derived exclusively from original adjacency.
    g=CorrespondenceGraph(); ids=sorted(g.nodes); index={x:i for i,x in enumerate(ids)}; n=len(ids); offsets=[0]; cols=[]
    for node in ids:
        cols.extend(index[x] for x in sorted(g.adj[node])); offsets.append(len(cols))
    row=(U32*(n+1))(*offsets);col=(U32*len(cols))(*cols);dist=(U16*(n*n))(); shared=(U32*n)()
    def build():assert lib.ph_distances(n,row,col,len(cols),dist,n*n)==0
    build()
    def lookup(a,b):
        v=dist[index[a]*n+index[b]]; return None if v==65535 else v
    for a in ids:
        for b in ids:assert lookup(a,b)==g.distance(a,b),(a,b)
    triggers=sorted(g.triggers); expected_sets={}
    for a in triggers:
        for b in triggers:
            na,nb=g.triggers[a],g.triggers[b]; ia,ib=index[na],index[nb]
            k=lib.ph_shared(n,dist,n*n,ia,ib,shared,n); assert k>=0
            expected=[v for v in ids if (da:=g.distance(na,v)) is not None and (db:=g.distance(nb,v)) is not None and 1<=da<=2 and 1<=db<=2]
            assert [ids[shared[i]] for i in range(k)]==expected
            expected_sets[(a,b)]=k
    # Only replace distance function; original composition and Random calls are untouched.
    fast=CorrespondenceGraph();fast.distance=lookup
    compound=single=0; fixtures=[]
    for seed in range(512):
        rng=random.Random(seed^0x2234);cues=rng.sample(triggers,1+seed%5);fixtures.append((seed,cues))
        x=g.correspond(cues,random.Random(seed));y=fast.correspond(cues,random.Random(seed))
        assert x==y,(seed,x,y);compound+=x['type']=='compound';single+=x['type']=='single'
    pair_fixture=[(ids[i%n],ids[(i*37+11)%n]) for i in range(1024)]
    timings=[]
    for i in range(6):
        t=time.perf_counter();build();cold=time.perf_counter()-t
        if i%2: order=[('cached',lookup),('baseline',g.distance)]
        else:order=[('baseline',g.distance),('cached',lookup)]
        result={'build_s':cold}
        for label,fn in order:
            t=time.perf_counter();values=[fn(a,b) for a,b in pair_fixture];result[label+'_s']=time.perf_counter()-t
            assert len(values)==1024
        timings.append(result)
    # Original NightmareField.apply chooses branches on independent Random streams.
    branches=[0,0,0];post_count=0;classified=0
    for seed in range(4096):
        rng=random.Random(seed^0x79);day=100+seed%101;scary=sorted(rng.sample(range(day-6,day+1),seed%4));last=day-rng.randrange(1,21) if seed%5 else -1
        pol=NightmarePolicy(enabled=seed%13!=0,turn_probability=rng.random(),direct_baseline_probability=rng.random(),post_scary_probabilities=tuple(rng.random() for _ in range(3)),cooldown_nights=1+seed%15,dampening=(0.,.2,.5,1.)[seed%4])
        field=NightmareField(pol);field.scary_days=scary;field.events=[] if last<0 else [{'day':last}]
        enabled=seed%17!=0;scenes=['I was in a library.','The lamp shone beside the notebook.','I closed the book.'];ingredients=dict(place='library',person='a visitor',object='notebook',symbol='lamp',motif='book')
        _,expected=field.apply(day=day,seed=seed,scenes=scenes,ingredients=ingredients,enabled=enabled)
        post=C.c_int();actual=lib.ph_night_branch(day,(I64*len(scary))(*scary),len(scary),last,enabled and pol.enabled,pol.cooldown_nights,pol.dampening,pol.direct_baseline_probability,pol.turn_probability,(F64*3)(*pol.post_scary_probabilities),random.Random(seed^0x0F2A47).random(),random.Random(seed^0x7A13).random(),C.byref(post))
        target=0 if expected['selected'] is None else (1 if expected['selected'].startswith('direct:') else 2)
        assert actual==target and post.value==(-1 if field._post_scary_index(day) is None else field._post_scary_index(day)),(seed,actual,target,post.value)
        branches[actual]+=1;post_count+=post.value>=0;classified+=expected['classified']
    invalid=0
    for s,quiet,steps in [(fromdict(OscillatoryField().serialize()),2,1),(fromdict(OscillatoryField().serialize()),1,0),(fromdict(OscillatoryField().serialize()),1,10001),(Field((F64*6)(float('nan'),0,0,0,0,0),0,.24,0,0),1,1),(Field((F64*6)(0,0,0,0,0,0),0,.24,0,1),1,1),(Field((F64*6)(0,0,0,0,0,0),0,.24,2**64-1,0),1,1)]:
        before=bytes(s);assert lib.ph_step(C.byref(s),quiet,steps)==-1 and bytes(s)==before;invalid+=1
    assert lib.ph_distances(n,row,col,len(cols),dist,n*n-1)==-1;invalid+=1
    bad=(U32*len(cols))(*cols);bad[0]=n;assert lib.ph_distances(n,row,bad,len(cols),dist,n*n)==-1;invalid+=1
    assert lib.ph_shared(n,dist,n*n,n,0,shared,n)==-1;invalid+=1
    assert lib.ph_night_branch(1,None,0,-1,1,7,float('nan'),.03,.15,(F64*3)(.4,.25,.15),.1,.1,C.byref(C.c_int()))==-1;invalid+=1
    assert lib.ph_night_branch(1,(I64*2)(0,0),2,-1,1,7,1,.03,.15,(F64*3)(.4,.25,.15),.1,.1,C.byref(C.c_int()))==-1;invalid+=1
    return dict(oscillator_ops=ops,oscillator_ticks=ticks,restore_boundaries=restarts,max_phase=max_phase,max_pressure=max_pressure,graph_nodes=n,graph_directed_edges=len(cols),all_pair_distances=n*n,trigger_pair_shared_sets=len(expected_sets),correspondences=512,compound=compound,single=single,nightmare_cases=4096,nightmare_branches=branches,post_scary=post_count,oracle_classified=classified,invalid=invalid,cache_bytes=C.sizeof(dist),queue_bytes=n*C.sizeof(U32),field_bytes=C.sizeof(Field),library_bytes=libpath.stat().st_size,timing_runs=timings[1:],timing_median={key:statistics.median(r[key] for r in timings[1:]) for key in timings[0]})

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('archive',type=pathlib.Path);ap.add_argument('--cc',default='gcc');ap.add_argument('--output',type=pathlib.Path);args=ap.parse_args()
    assert hashlib.sha256(args.archive.read_bytes()).hexdigest()==PIN
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp);lib=tmp/'native.so';root=tmp/'Phantasmagorium_v0.5'
        with zipfile.ZipFile(args.archive) as z:z.extractall(tmp)
        verify(root);flags=['-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror','-shared','-fPIC'];subprocess.run([args.cc,*flags,str(HERE/'ph_native.c'),'-lm','-o',str(lib)],check=True)
        result=run(root,lib);verify(root);result.update(compiler=subprocess.check_output([args.cc,'--version'],text=True).splitlines()[0],python=sys.version,flags=flags,donor_manifest_verified=141)
        s=json.dumps(result,indent=2)+'\n';print(s,end='');
        if args.output:args.output.write_text(s)
