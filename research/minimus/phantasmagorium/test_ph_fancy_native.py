"""Exact donor Free Fancy and random-stream comparison. Requires private donor archive."""
import argparse, copy, ctypes as C, hashlib, json, pathlib, random, statistics, subprocess, sys, tempfile, time, tracemalloc, zipfile
PIN='31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'
HERE=pathlib.Path(__file__).resolve().parent

def verify(root):
    manifest=json.loads((root/'RELEASE_MANIFEST.json').read_text());assert len(manifest['files'])==141
    for row in manifest['files']:
        b=(root/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],row['path']

def run(root,libpath):
    sys.path.insert(0,str(root));from ph_fancy_adapter import NativeRandom, bind, recipes, free_fancy_native, fancy, State
    from imagination_engine.core import ImaginationError
    lib=bind(libpath);seedgen=random.Random(12902);seeds=[0,1,2**32-1,2**32,2**63-1]+[seedgen.randrange(2**63) for _ in range(251)];restores=0
    for seed in seeds:
        a=random.Random(seed);b=NativeRandom(lib,seed);assert a.getstate()==b.getstate()
        for i in range(128):
            k=[0,1,7,31,32,33,53,64,65,129][(i//4)%10];n=[1,2,3,7,16,31,2**32,2**65+1][(i//4)%8]
            if i%4==0:assert a.random()==b.random()
            elif i%4==1:assert a.getrandbits(k)==b.getrandbits(k)
            elif i%4==2:assert a.randrange(n)==b.randrange(n)
            else:
                x=list(range(i%19));y=x.copy();a.shuffle(x);b.shuffle(y);assert x==y
            assert a.getstate()==b.getstate(),(seed,i)
            if i==63:
                state=a.getstate();a=random.Random(0);a.setstate(state);old=b.getstate();b=NativeRandom(lib,0);b.setstate(old);assert a.getstate()==b.getstate();restores+=1
    labels=['library','brass','tea','mirror','長い名前','lámpara','a     b','a_b','α β','abcdefghijklmno pqrstuvwxyz','abcdefghijklmnopqrstuvwxyz','___','  room  ','quartz','red','gold']
    def fixture(i,n):
        ids=[f'{j:03d} '+labels[(j+i)%len(labels)] for j in range(n)]
        entities=[{'id':name,'kind':'object','properties':{'description':'silver clock in the library','old':j,'imagined_quality':'old quality'}} for j,name in enumerate(ids)]
        relations=[{'source':ids[0],'type':'near','target':ids[-1]}] if n>1 else []
        if i%23==0 and n:entities[0]['properties']['long']='x'*8200
        return {'initial_scene':{'entities':entities,'relations':relations},'seed':seeds[i%256],'max_fragments':1+i%32,'use_correspondences':bool(i%2)}
    raw_cases=0;correspondences=0;emitted=0;rejected=0
    for i in range(256):
        req=fixture(i,i%24);before=copy.deepcopy(req);a=fancy.free_fancy(req);b=free_fancy_native(req,lib);assert req==before and a==b,(i,a['diagnostics'],b['diagnostics']);emitted+=len(a['fragments']);rejected+=a['diagnostics']['rejected'];correspondences+=sum(f['fancy_kind']=='fictional_correspondence' for f in a['fragments'])
        if i<128:
            ids=sorted(e['id'] for e in req['initial_scene']['entities']);extra=bool(i%2 and ids);raw=[];n=len(ids)
            for t,target in enumerate(ids):
                for s,source in enumerate(ids):
                    if s==t:continue
                    for k,(_,phrase) in enumerate(fancy.TEMPLATES):
                        if fancy._short_motif(f'a {fancy._label(target)} {phrase} {fancy._label(source)}'):raw.append((t*n+s)*4+k)
                for k,(_,_,phrase) in enumerate(fancy.SOLO):
                    if fancy._short_motif(f'a {fancy._label(target)} {phrase}'):raw.append((t*n+t)*4+k)
            if extra:raw.append(2**32-1)
            rr=random.Random(req['seed']);rr.shuffle(raw);nr=NativeRandom(lib,req['seed']);order,count=recipes(nr,ids,extra);assert order==raw[:512] and count==len(raw) and rr.getstate()==nr.getstate();raw_cases+=1
    for i,n in enumerate([32,64,128],start=257):
        req=fixture(i,n);a=fancy.free_fancy(req);b=free_fancy_native(req,lib);assert a==b
    invalid=0
    for seed in [-1,2**63,True]:
        try:NativeRandom(lib,seed)
        except ValueError:invalid+=1
        else:raise AssertionError('seed accepted')
    nr=NativeRandom(lib,0);s=nr.getstate()
    for state in [(3,(0,)*625,None),(3,s[1][:-1]+(625,),None),(2,s[1],None)]:
        try:nr.setstate(state)
        except ValueError:invalid+=1
        else:raise AssertionError('bad state accepted')
        assert nr.getstate()==s
    for q in [{}, {'initial_scene':{'entities':[]},'seed':-1},{'initial_scene':{'entities':[]},'max_fragments':0},{'initial_scene':{'entities':[]},'use_correspondences':1}]:
        for f in [fancy.free_fancy,lambda x:free_fancy_native(x,lib)]:
            try:f(q)
            except ImaginationError:pass
            else:raise AssertionError('invalid request accepted')
        invalid+=1
    measurements={}
    for n in [16,64]:
        q={'initial_scene':{'entities':[{'id':f'entity_{j:03d}','kind':'object','properties':{}} for j in range(n)],'relations':[]},'seed':42,'max_fragments':8,'use_correspondences':False}
        funcs={'original':lambda:fancy.free_fancy(q),'native':lambda:free_fancy_native(q,lib)};samples={k:[] for k in funcs};peaks={k:[] for k in funcs}
        for i in range(6):
            for k in (['original','native'] if i%2==0 else ['native','original']):
                start=time.perf_counter();result=funcs[k]();elapsed=time.perf_counter()-start
                if i:samples[k].append(elapsed)
                tracemalloc.start();result2=funcs[k]();_,peak=tracemalloc.get_traced_memory();tracemalloc.stop();assert result==result2
                if i:peaks[k].append(peak)
        measurements[str(n)]={'seconds':samples,'python_peak_bytes':peaks,'wall_median':{k:statistics.median(v) for k,v in samples.items()},'python_peak_median':{k:statistics.median(v) for k,v in peaks.items()},'native_pool_upper_bytes':4*(4*n*n),'native_rng_bytes':C.sizeof(State),'native_output_bytes':512*4,'native_label_lengths_stack_upper_bytes':512*C.sizeof(C.c_size_t)}
    return dict(seeds=len(seeds),rng_operations=len(seeds)*128,restore_boundaries=restores,full_fancy_cases=259,raw_order_cases=raw_cases,emitted=emitted,rejected=rejected,correspondence_fragments=correspondences,invalid=invalid,library_bytes=libpath.stat().st_size,measurements=measurements)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=pathlib.Path);p.add_argument('--cc',default='gcc');p.add_argument('--output',type=pathlib.Path);a=p.parse_args();assert hashlib.sha256(a.archive.read_bytes()).hexdigest()==PIN
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp);lib=tmp/'native.so';root=tmp/'Phantasmagorium_v0.5'
        with zipfile.ZipFile(a.archive) as z:z.extractall(tmp)
        verify(root);flags=['-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror','-shared','-fPIC'];subprocess.run([a.cc,*flags,str(HERE/'ph_fancy_native.c'),'-o',str(lib)],check=True)
        result=run(root,lib);verify(root);result.update(compiler=subprocess.check_output([a.cc,'--version'],text=True).splitlines()[0],python=sys.version,flags=flags,verified_files=141)
        report=json.dumps(result,indent=2)+'\n';print(report,end='')
        if a.output:a.output.write_text(report)
