"""Compare native recall against actual pinned donor nights; no native composition claim."""
import argparse, ctypes as C, hashlib, json, pathlib, random, subprocess, sys, tempfile, zipfile
PIN='31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'
HERE=pathlib.Path(__file__).resolve().parent
L=C.c_int64; D=C.c_double; I=C.c_int

def run(root,lib):
    sys.path.insert(0,str(root))
    from phantasmagorium import Phantasmagorium
    lib.ph_recall_index.argtypes=[C.POINTER(L),C.POINTER(D),C.POINTER(I),C.c_size_t,C.c_uint,D,D]
    lib.ph_recall_text.argtypes=[C.c_char_p,C.c_char_p,C.c_size_t]
    def choose(rows,recent,threshold,draw):
        n=len(rows);a=(L*n)(*(r.get('day',-1) for r in rows));b=(D*n)(*(r.get('recall_strength',0) for r in rows));c=(I*n)(*(r.get('engine')=='Undertow v2' for r in rows))
        return lib.ph_recall_index(a,b,c,n,recent,threshold,draw)
    def text(report):
        out=C.create_string_buffer(2820);rc=lib.ph_recall_text(report.encode() if report is not None else None,out,len(out));assert rc==(report is not None);return out.value.decode()
    cases=none=older=0;nights=0;restarts=0;example=None
    with tempfile.TemporaryDirectory() as t:
        for stream in range(2):
            folder=pathlib.Path(t)/str(stream);organ=Phantasmagorium(folder,character_id='pretorius')
            cues=['I read a historical folio in my library.','I inspected an instrument on my laboratory bench.','I prepared tea beside the hearth.','I walked along my garden path.']
            for day in range(1,25):
                organ.observe(text=cues[(day+stream)%len(cues)],day=day,authorized=True,provenance='firsthand')
                seed=int(hashlib.sha256(f'{stream}:{day}'.encode()).hexdigest()[:15],16)
                dream=organ.night(day=day,seed=seed);assert dream['epistemic_status']=='dreamed_not_lived' and dream['factual_memory_eligible'] is False
                nights+=1
                for recent in (1,7,90):
                    for threshold in (0.,.25,.75,1.):
                        for recall_seed in (0,1,seed,2**63-1):
                            rows=organ.dreamer.dreams
                            ix=choose(rows,recent,threshold,random.Random(recall_seed).random());assert ix>=-1
                            report=rows[ix]['report'] if ix>=0 else None
                            expected=organ.recollect(seed=recall_seed,recent_nights=recent,threshold=threshold)
                            assert text(report)==expected['text'] and (ix>=0)==expected['has_recollection']
                            assert expected['epistemic_status']=='dreamed_not_lived' and expected['world_fact_authority'] is False and expected['tool_authority'] is False
                            cases+=1;none+=ix<0;older+=ix>=0 and rows[ix]['day']<day
                            if report and example is None:example=expected['text']
                organ.tick(quiet=False);before=organ.recollect(seed=seed)
                organ=Phantasmagorium(folder,character_id='pretorius');assert organ.recollect(seed=seed)==before;restarts+=1
    # Stable ties, bounds, exact-threshold selection and Unicode truncation.
    rows=[dict(day=2,recall_strength=.25,engine='Undertow v2'),dict(day=2,recall_strength=.25,engine='Undertow v2'),dict(day=3,recall_strength=1,engine='other')]
    assert choose(rows,1,.25,0)==0 and choose(rows,2,.25,.999)==1 and choose(rows,7,.26,0)==-1
    assert text('é🌙'*400)=='I recall a dream: '+('é🌙'*350)
    for recent,threshold,draw in [(0,0,0),(91,0,0),(7,-1,0),(7,0,1),(7,float('nan'),0)]:assert choose(rows,recent,threshold,draw)==-2
    out=C.create_string_buffer(b'unchanged',32);assert lib.ph_recall_text(b'\xff',out,len(out))==-1 and out.value==b'unchanged'
    assert lib.ph_recall_text(b'a'*100,out,len(out))==-1 and out.value==b'unchanged'
    return dict(donor_nights=nights,recall_comparisons=cases,no_recollection=none,older_dream=older,donor_reopen_boundaries=restarts,invalid_controls=7,example=example,native_composition=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=pathlib.Path);p.add_argument('--cc',default='gcc');a=p.parse_args();assert hashlib.sha256(a.archive.read_bytes()).hexdigest()==PIN
    with tempfile.TemporaryDirectory() as t:
        root=pathlib.Path(t);so=root/'recall.so'
        with zipfile.ZipFile(a.archive) as z:z.extractall(root)
        root=root/'Phantasmagorium_v0.5';manifest=json.loads((root/'RELEASE_MANIFEST.json').read_text());assert len(manifest['files'])==141
        for row in manifest['files']:
            b=(root/row['path']).read_bytes();assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256']
        subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-fno-fast-math','-shared','-fPIC',str(HERE/'ph_recall_native.c'),'-lm','-o',str(so)],check=True)
        print(json.dumps(run(root,C.CDLL(str(so))),indent=2))
