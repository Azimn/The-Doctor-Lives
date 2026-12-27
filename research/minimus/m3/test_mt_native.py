"""MT-N01 compares native kernels with exact pinned V1.0 reference functions."""
import argparse, ctypes as C, hashlib, itertools, json, pathlib, random, subprocess, sys, tempfile
PIN={'recollection.py':'d27e1ae83866d0003ef7628092b861bb9b6c974a','source_monitoring.py':'ccf9be7efbe8cfa7e49320a534a5a6f751f86768','phenomenology.py':'b7b3afea80187438bef3480bb114880751445599','tower_prospective.py':'7299a7ceed8e70cc1ae49170c25c9cb0573ed7f1'}
HERE=pathlib.Path(__file__).resolve().parent
F=C.c_double; I=C.c_int; U=C.c_uint32; L=C.c_int64; S=C.c_char_p; Z=C.c_size_t

def verify(root):
    for name,pin in PIN.items():
        b=(root/'doctor_lives'/name).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==pin,name

def run(root,libpath):
    sys.path.insert(0,str(root))
    from doctor_lives import recollection as rec, source_monitoring as sm, tower_prospective as tp
    lib=C.CDLL(str(libpath));lib.mt_detail.argtypes=[C.POINTER(F),Z,U,U,C.POINTER(F),C.POINTER(F),C.POINTER(I),C.POINTER(I)]
    lib.mt_source.argtypes=[C.POINTER(F),Z,C.POINTER(F),C.POINTER(I),C.POINTER(I),C.POINTER(I),C.POINTER(I),C.POINTER(F)]
    lib.mt_defer.argtypes=[I,S,S,I,I,I,I,I,L,I,I,L,S,I];lib.mt_pressure.argtypes=[F,F,C.POINTER(F)]
    rng=random.Random(581);bounds=[0.,.01,.399999999,.4,.400000001,.749999999,.75,.750000001,1.]
    score=F();overlap=F();temporal=I();association=I();max_detail=0.;max_source=0.;max_pressure=0.
    words=['apparatus','library','notebook','mirror','garden','hearth','clock','lamp']
    def trace(i,v,terms):
        return rec.MemoryTrace(subject_id='pretorius',version=0,protected_evidence=(rec.ProtectedEvidenceRef('test'+str(i),'a'*64),),gist='I remember an experience.',details=(rec.TraceDetail('d','I inspect the apparatus.',tuple(terms)),),detail_states=(rec.TraceDetailState('d',retention=v[3],accessibility=v[1],temporal_confidence=v[6],association_strength=v[5]),),strength=v[2],accessibility=v[0],familiarity=v[4])
    for i in range(2048):
        v=[rng.choice(bounds) if i%3==0 else rng.random() for _ in range(7)];terms=rng.sample(words,i%9);cue=set(rng.sample(words,(i//9)%9));t=trace(i,v,terms);d=t.details[0];state=t.detail_state('d')
        expected=rec._detail_metrics(d,cue,t);common=len(cue & (rec._tokens(d.text)|set(terms)))
        assert lib.mt_detail((F*7)(*v),7,common,len(cue),C.byref(score),C.byref(overlap),C.byref(temporal),C.byref(association))==0
        err=max(abs(score.value-expected[0]),abs(overlap.value-expected[1]));max_detail=max(max_detail,err);assert err<=1e-12
        assert ['uncertain','approximate','precise'][temporal.value]==rec._temporal_precision(state).value
        assert ['weak','moderate','strong'][association.value]==rec._contextual_association(state).value
    t=trace(9999,[.6]*7,['apparatus']);candidate=rec.reconstruct_recollection((t,),rec.RetrievalEpisode('e','pretorius',1,'apparatus',(t.trace_id,),subject_state_digest='b'*64))
    vectors=[[rng.random() if i%2 else rng.choice(bounds) for _ in range(16)] for i in range(4096)]
    vectors += [[0.]*16,[1.]*16]+[[float(i==j) for j in range(16)] for i in range(16)]
    # Directed clear profiles ensure all source labels are observed, without privileged truth.
    for indices in [(0,1,2,3,4,5,6,7,11),(0,5,7,12,11),(0,5,7,13,11),(8,9,1,5),(14,4,11,0),(15,1,5,8)]:vectors.append([float(j in indices) for j in range(16)])
    s=(F*6)();order=(I*6)();selected=I();certainty=I();reasons=I();margin=F();names=['lived','told','read','imagined','inferred','dreamed'];counts={k:0 for k in names+['unknown']}
    reason_map={'top_score_below_attribution_threshold':1,'winner_margin_below_attribution_threshold':2,'strong_competing_source':4,'clear_highest_supported_source':8}
    for v in vectors:
        d=sm.monitor_recollection_source(candidate=candidate,cues=sm.SourceMonitoringCues(*v));assert lib.mt_source((F*16)(*v),16,s,order,C.byref(selected),C.byref(certainty),C.byref(reasons),C.byref(margin))==0
        err=max([abs(margin.value-d.margin)]+[abs(s[names.index(x.source_kind.value)]-x.score) for x in d.contributions]);max_source=max(max_source,err);assert err<=1e-12
        assert [names[i] for i in order]==[x.source_kind.value for x in d.contributions]
        assert ('unknown' if selected.value<0 else names[selected.value])==d.selected_source.value
        assert ['low','moderate','high','very_high'][certainty.value]==d.certainty.value and reasons.value==sum(reason_map[x] for x in d.decision_basis)
        counts[d.selected_source.value]+=1
    actions='read work study inspect diary tea cook eat rest sleep tend prepare gather_fuel draw_water preserve'.split();assert set(actions)==tp.ACTIONS
    reasons_text=[None,'appetite_satisfied','last_observed_supply_not_low','recently_observed_unavailable','currently_unavailable','awaiting_observed_replenishment'];defers=[0]*6
    supply=[None,'I can see Stores shelf.','fuel is running low water is running low edible provisions are running low']
    observations=['','I can see Stores shelf. I can see Stove. I can see Kettle. I can see that my tea is running low.']
    def enc(x):return None if x is None else x.encode()
    # Full factorial of declared fixture dimensions. Recheck modes include explicit empty, explicit nonempty, fallback empty/nonempty.
    for a,room,local,hungry,store,gs,elapsed,ps,recheck,obs,feasible in itertools.product(actions,['garden','library'],[False,True],['I am at ease.','I am painfully hungry.','I could do with something to eat.'],supply,range(3),[0,99,100,101],range(3),range(4),observations,[False,True]):
        dest=room if local else 'kitchen';garden=None if gs==0 else {'offers':[a] if gs==2 else [],'elapsed':elapsed};prior=None if ps==0 else {'offers':[a] if ps==2 else [],'elapsed':elapsed,'observed_text':obs}
        if prior is not None:
            if recheck<2:prior['recheck_memory_ids']={a:['m'] if recheck else []}
            else:prior['replenishment_memory_ids']=['m'] if recheck==3 else []
        known={} if prior is None else {dest:prior};offers={a} if feasible else set();expected=tp.deferred_need(a,hungry,store,garden,room,offers) or tp.unavailable_activity(a,dest,room,offers,known)
        effective=int(recheck==1 or (recheck==3 and a=='tea'))
        x=lib.mt_defer(actions.index(a),enc(hungry),enc(store),room=='garden',local,feasible,gs!=0,gs==2,elapsed,ps!=0,ps==2,elapsed,enc(obs),effective)
        assert x>=0 and reasons_text[x]==expected,(a,expected,x,prior);defers[x]+=1
    for i in range(1024):
        old=tp.PRESSURE*rng.random();importance=rng.choice(bounds) if i%2 else rng.random();assert lib.mt_pressure(old,importance,C.byref(score))==0
        err=abs(score.value-min(tp.PRESSURE,old+tp.PRESSURE*importance));max_pressure=max(max_pressure,err);assert err<=1e-12
    invalid=0
    assert lib.mt_detail((F*7)(*[.5]*7),7,2,1,C.byref(score),C.byref(overlap),C.byref(temporal),C.byref(association))==-1;invalid+=1
    assert lib.mt_detail((F*7)(*[float('nan')]*7),7,0,0,C.byref(score),C.byref(overlap),C.byref(temporal),C.byref(association))==-1;invalid+=1
    assert lib.mt_source((F*16)(*[1.1]*16),16,s,order,C.byref(selected),C.byref(certainty),C.byref(reasons),C.byref(margin))==-1;invalid+=1
    assert lib.mt_source((F*16)(*[.5]*16),15,s,order,C.byref(selected),C.byref(certainty),C.byref(reasons),C.byref(margin))==-1;invalid+=1
    assert lib.mt_defer(99,b'',None,0,0,0,0,0,0,0,0,0,None,0)==-1;invalid+=1
    assert lib.mt_defer(0,b'',None,2,0,0,0,0,0,0,0,0,None,0)==-1;invalid+=1
    assert lib.mt_pressure(.066,.5,C.byref(score))==-1;invalid+=1
    return dict(detail_cases=2048,source_cases=len(vectors),source_counts=counts,deferral_cases=sum(defers),deferral_counts=dict(zip([str(x) for x in reasons_text],defers)),pressure_cases=1024,max_detail=max_detail,max_source=max_source,max_pressure=max_pressure,invalid=invalid,library_bytes=libpath.stat().st_size)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=pathlib.Path);p.add_argument('--cc',default='gcc');p.add_argument('--output',type=pathlib.Path);a=p.parse_args();root=a.root.resolve();verify(root)
    with tempfile.TemporaryDirectory() as tmp:
        lib=pathlib.Path(tmp)/'mt.so';flags=['-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror','-shared','-fPIC'];subprocess.run([a.cc,*flags,str(HERE/'mt_native.c'),'-lm','-o',str(lib)],check=True);result=run(root,lib);verify(root);result.update(compiler=subprocess.check_output([a.cc,'--version'],text=True).splitlines()[0],python=sys.version,flags=flags,pinned_blobs=PIN)
        report=json.dumps(result,indent=2)+'\n';print(report,end='');
        if a.output:a.output.write_text(report)
