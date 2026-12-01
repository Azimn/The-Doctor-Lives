"""Full P4 native candidate parity against exact pinned reference modules."""
import argparse, ctypes as C, hashlib, json, pathlib, random, subprocess, sys, tempfile
PINS={'recollection.py':'d27e1ae83866d0003ef7628092b861bb9b6c974a','phenomenology.py':'b7b3afea80187438bef3480bb114880751445599'}
HERE=pathlib.Path(__file__).resolve().parent

def verify(root):
    for name,pin in PINS.items():
        b=(root/'doctor_lives'/name).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==pin,name

def run(root,path):
    sys.path.insert(0,str(root));from mn_reconstruct_adapter import rec,bind,reconstruct_native,Input,Output,U,D,I,Z
    lib=bind(path);rng=random.Random(6409);bounds=[0.,.1,.399999,.4,.5,.749999,.75,1.];details_count=included=omitted=blended=generalized=0;causes={};vividness={}
    for i in range(512):
        traces=[]
        for j in range(1+i%4):
            details=[];states=[];representations=[]
            for k in range((i+3*j)%10):
                ident=['mirror','α','茶','z','a','é','c','d','e'][k];text=['I inspect the brass lamp.','I read the notebook.','I remember a blue mirror.','I see the garden.'][k%4];terms=(['mirror','notebook','garden','brass'][k%4],)
                if k==0 and i%3==0:
                    semantics=rec.TemporalSemantics('at 8 o’clock','in the evening');template='I inspected the mirror {temporal}.';text=template.format(temporal=semantics.exact_phrase);terms=('mirror','8');detail=rec.TraceDetail(ident,text,terms,semantics,template)
                else:detail=rec.TraceDetail(ident,text+'  茶' if k%5==0 else text,terms)
                rep=rec._make_subjective_detail_representation(detail_id=ident)
                if detail.temporal_semantics and i%2==0:
                    rep=rec._make_subjective_detail_representation(detail_id=ident,temporal_form=rec.SubjectiveTemporalForm.GENERALIZED,parent_representation_fingerprint=rep.representation_fingerprint,distortion_candidate_fingerprint='synthetic-test-lineage');generalized+=1
                v=[.5]*4 if i%7==0 else [rng.choice(bounds) if i%2 else rng.random() for _ in range(4)]
                details.append(detail);representations.append(rep);states.append(rec.TraceDetailState(ident,*v))
            quality=[.5]*3 if i%7==0 else [rng.choice(bounds) if i%2 else rng.random() for _ in range(3)]
            traces.append(rec.MemoryTrace(subject_id='pretorius',version=0,protected_evidence=(rec.ProtectedEvidenceRef(f'event-{i}-{j}','a'*64),),gist=' I recall a scene in my library. ',details=tuple(details),detail_states=tuple(states),subjective_representations=tuple(representations),strength=quality[0],accessibility=quality[1],familiarity=quality[2]))
        cue=['mirror notebook','garden brass','8 mirror','!','unknown term','茶 mirror'][i%6];episode=rec.RetrievalEpisode(f'episode-{i}','pretorius',i,cue,tuple(t.trace_id for t in traces),subject_state_digest='b'*64);config=rec.ReconstructionConfig(max_details=i%11,minimum_detail_score=bounds[i%len(bounds)]);rng.shuffle(traces)
        a=rec.reconstruct_recollection(traces,episode,config=config);b=reconstruct_native(traces,episode,lib,config);assert a==b,(i,a,b)
        details_count+=sum(len(t.details) for t in traces);included+=len(a.included_detail_refs);omitted+=len(a.omitted_detail_refs);blended+=a.blended
        for item in a.detail_omissions:causes[item.cause.value]=causes.get(item.cause.value,0)+1
        vividness[a.vividness.value]=vividness.get(a.vividness.value,0)+1
    r=Input(b'd',0,2,1,(D*7)(*[.5]*7));quality=(D*3)(.5,.5,.5);out=Output();sel=U();n=U();confidence=D();vivid=I();flags=I()
    def call():return lib.mn_rank(C.byref(r),1,quality,1,1,.5,C.byref(out),C.byref(sel),C.byref(n),C.byref(confidence),C.byref(vivid),C.byref(flags))
    assert call()==-1;r.common=1;r.v[0]=float('nan');assert call()==-1;r.v[0]=.5;r.trace=1;assert call()==-1;r.trace=0;assert call()==0
    need=Z();assert lib.mn_scene(None,None,0,8,None,0,C.byref(need))==-1;assert lib.mn_scene(None,None,0,0,None,0,C.byref(need))==-2 and need.value==1
    return dict(episodes=512,details=details_count,included=included,omitted=omitted,blended=blended,generalized_detail_inputs=generalized,omission_causes=causes,vividness=vividness,invalid_controls=4,buffer_sizing_control=1,library_bytes=path.stat().st_size)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=pathlib.Path);p.add_argument('--cc',default='gcc');p.add_argument('--output',type=pathlib.Path);a=p.parse_args();root=a.root.resolve();verify(root)
    with tempfile.TemporaryDirectory() as tmp:
        lib=pathlib.Path(tmp)/'mn.so';flags=['-std=c99','-O2','-Wall','-Wextra','-Werror','-ffp-contract=off','-fno-fast-math','-shared','-fPIC'];subprocess.run([a.cc,*flags,str(HERE/'mn_reconstruct.c'),'-lm','-o',str(lib)],check=True);report=run(root,lib);verify(root);report.update(compiler=subprocess.check_output([a.cc,'--version'],text=True).splitlines()[0],python=sys.version,flags=flags,pins=PINS);result=json.dumps(report,indent=2)+'\n';print(result,end='')
        if a.output:a.output.write_text(result)
