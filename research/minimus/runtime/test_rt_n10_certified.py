"""Certified ownership and retrieval against actual pinned original methods.
Includes contextual query and limit controls. Optional developed snapshot supplied by operator."""
import argparse, hashlib, json, math, os, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path
from contextlib import closing

def run(a):
    sys.path.insert(0,str(a.root))
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.store import BrainStore
    from doctor_lives.tower_ipseity import TowerIpseity, ownership_required, LABORATORY_OWNERSHIP, STATE_INIT, MEMORY_PLANE
    from doctor_lives.phenomenology import PhenomenalMode, SubjectiveSourceKind
    from doctor_lives.first_person_governance import subject_line_form
    assert __debug__
    pins={'cognition.py':'5d905717a71ec3b403461e8ed667f7b05301e772','tower_ipseity.py':'e062da66c0970d4a10230fd07ce306d8bac8e2d0','history.py':'859f7b6d64511e9acf870bac21a5745e3bcf3b95','first_person_governance.py':'9a744cbc78d64585f1cb1344787cefd442a1cfe2'}
    for name,digest in pins.items():
        data=(a.root/'doctor_lives'/name).read_bytes()
        assert hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()==digest,name
    a.out.mkdir()
    reports=[]
    def make(path):
        brain=PretoriusBrain.__new__(PretoriusBrain);brain.store=BrainStore(path);return brain
    def call(path,query=None,limit=48):
        args=[str(a.exe),'policy-bridge',str(path),'--certified-retrieval']
        if query is not None or limit!=48:
            qpath=a.out/'query.bin';qpath.write_bytes((query or '').encode())
            args.extend([str(qpath),str(limit)])
        return subprocess.run(args,env=dict(os.environ,PATH='/nonexistent'),capture_output=True,text=True,timeout=60)
    def compare(name,brain,query=None,limit=48):
        before=brain.store.digest();owned=sorted(TowerIpseity(brain).owned_memory_ids()) if ownership_required(brain) else []
        expected=[[[r['id'],score] for score,r in rows] for rows in brain._ranked_memory_sets(limit,query=query,audit=False)]
        p=call(brain.store.path,query,limit);assert p.returncode==0,(name,p.stderr)
        actual=json.loads(p.stdout);assert actual['owned_memory_ids']==owned,(name,actual['owned_memory_ids'],owned)
        maxerr=0.
        for seq,exp in zip((actual['direct_memory_scores'],actual['ranked_memory_scores']),expected):
            assert [x[0] for x in seq]==[x[0] for x in exp],(name,seq,exp)
            for (_,x),(_,y) in zip(seq,exp):
                maxerr=max(maxerr,abs(x-y));assert math.isclose(x,y,rel_tol=0,abs_tol=2e-15),(name,x,y)
        assert before==brain.store.digest() and call(brain.store.path,query,limit).stdout==p.stdout
        reports.append(dict(case=name,query=query,limit=limit,owned=owned,direct=expected[0],activated=expected[1],max_error=maxerr))
        print(json.dumps(dict(case=name,owned=len(owned),direct=len(expected[0]),activated=len(expected[1]),max_error=maxerr)),flush=True)
    def fixture(name,bound,typed,expired=False,large=False):
        brain=make(a.out/(name+'.sqlite3'));subject=TowerIpseity(brain)
        tick=2**60 if large else (200 if expired else 20)
        with brain.store.transaction() as db:
            brain.store.set_meta('tick',tick,db)
            if bound:
                brain.store.set_meta(LABORATORY_OWNERSHIP,'fixture',db)
                brain.store.set_meta(STATE_INIT,'fixture-empty-concerns',db)
            for mid,text,kind in [('a','flask','experience'),('b','middle','dream_recollection' if expired or large else 'experience'),('c','target','experience')]:
                text=('I '+text) if typed else text
                dream=kind=='dream_recollection';wanted=bound and (mid!='b' or expired or large)
                evidence='dreamed_not_lived' if dream else 'lived_runtime_memory'
                source='phantasmagorium:dream-recollection:'+mid if dream else 'laboratory-home:fixture:'+mid
                created=tick-800 if dream and expired else tick-8
                updated=tick-2 if mid=='b' else tick-1
                if dream and expired:updated=created
                event=brain.store.event(db,created,kind,source,{'text':text},evidence,False,.8) if wanted and typed and not dream else None
                db.execute('INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(mid,created,updated,kind,text,source,evidence,int(dream),.8,1,.4,2 if dream and large else 0,tick-3 if dream and large else None,'[]',1,event))
                if bound:brain.store.set_meta(MEMORY_PLANE+mid,json.dumps({'plane':'owned' if wanted else 'evidence','diary_fragment':False}),db)
                if wanted and subject_line_form(text):
                    if dream:
                        ev=subject.event('Phantasmagorium',text,PhenomenalMode.RECOLLECTION,('dream-'+mid,mid),attribution=SubjectiveSourceKind.DREAMED,external=True,digest='0'*64,tick=tick)
                        subject.record(db,'imagination:'+mid,(ev,),phase='imagination',tick=tick,memory_id=mid)
                    else:
                        ev=subject.event('Sensus',text,PhenomenalMode.PERCEPT,(mid,event),attribution=SubjectiveSourceKind.LIVED,digest='0'*64,tick=tick)
                        subject.record(db,'acquisition:'+mid,(ev,),phase='acquisition',tick=tick,memory_id=mid)
            db.executemany('INSERT INTO history_nodes VALUES(?,?,?,?,?,?)',[(f'n{x}',x,'fixture',1.,x,'{}') for x in 'abc'])
            db.executemany('INSERT INTO history_edges VALUES(?,?,?,?,?,?)',[('e1','na','nb',1.,'fixture','{}'),('e2','nb','nc',1.,'fixture','{}')])
        return brain
    for name,bound,typed,expired,large in [('unbound',False,False,False,False),('declarations-only',True,False,False,False),('owned-transit',True,True,False,False),('inaccessible-owned-transit',True,True,True,False),('large-tick-dream',True,True,False,True)]:
        compare(name,fixture(name,bound,typed,expired,large))
    # Actual certified query tokenization, matching-only seeds and unclamped
    # positive result limits. Preserve the old no-query cases above.
    context=fixture('context',False,False)
    with context.store.transaction() as db:
        db.execute("UPDATE memories SET text=?,tags_json=? WHERE id='a'",("flask \x00 KELVIN abcİ café",json.dumps(["silver key","BLUE","KELVIN"])))
        db.execute("UPDATE memories SET text=?,tags_json=? WHERE id='b'",("middle blue",json.dumps(["flask","silver"])))
        db.execute("UPDATE memories SET text=?,tags_json=? WHERE id='c'",("target after \x00 flask",json.dumps(["a b","café"])))
        db.execute("UPDATE history_edges SET weight=-.8 WHERE edge_id='e2'")
    for i,(query,limit) in enumerate([
        ("flask",48), ("no matching seed",48), ("the and",48), ("",48),
        ("blue blue silver",48), ("silver key",48), ("KELVIN abcİ café",48),
        ("I have this account in mind, without claiming I witnessed it: “KELVIN abcİ café”",48),
        ("target\x00flask",48), ("flask",0), ("flask",-3), ("flask",1),
        ("flask",1300), ("flask",2), ("blue",3),
    ]):
        compare(f"context-{i}",context,query,limit)
    owned=fixture('context-owned',True,True,True)
    for i,(query,limit) in enumerate([("flask",48),("middle",48),("target",1),("absent",48)]):
        compare(f"context-owned-{i}",owned,query,limit)
    archive=fixture('context-archive',False,False)
    with archive.store.transaction() as db:
        db.executemany("INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(f"archive-{i:04d}",1,2,"experience",f"flask archive item {i}","fixture","lived_runtime_memory",0,.8,1,.4,0,None,"[]",1,None) for i in range(1300)])
    compare("context-archive-full",archive,"flask",1300)
    if a.baseline:
        # Same frozen archive, same compiler configuration, same command.
        # The new contextual/full-result arm is reported separately.
        timings=[]
        qpath=a.out/"benchmark-query.bin";qpath.write_bytes(b"flask")
        for name,exe,args in [
            ("previous-no-query",a.baseline,[]),
            ("current-no-query",a.exe,[]),
            ("current-context-full",a.exe,[str(qpath),"1300"]),
        ]:
            for repeat in range(3):
                resource=a.out/"resource.txt"
                command=["/usr/bin/time","-f","%M %e","-o",str(resource),str(exe),
                         "policy-bridge",str(archive.store.path),"--certified-retrieval",*args]
                result=subprocess.run(command,env=dict(os.environ,PATH="/nonexistent"),capture_output=True,check=True)
                rss,wall=resource.read_text().split()
                timings.append(dict(arm=name,repeat=repeat,rss_kib=int(rss),wall_seconds=float(wall),
                                    result_bytes=len(result.stdout),sha256=hashlib.sha256(result.stdout).hexdigest(),
                                    executable_bytes=exe.stat().st_size))
        assert len({x["sha256"] for x in timings if x["arm"]!="current-context-full"})==1
        assert len({x["sha256"] for x in timings if x["arm"]=="current-context-full"})==1
        (a.out/"resources.json").write_text(json.dumps(timings,indent=2)+"\n")
        print(json.dumps({"resource_comparison":timings}),flush=True)
    # Invalid query bytes fail closed and do not change the original.
    bad=a.out/"bad-query.bin";bad.write_bytes(b"\xff")
    before=context.store.digest()
    assert subprocess.run([str(a.exe),"policy-bridge",str(context.store.path),"--certified-retrieval",str(bad),"48"],capture_output=True).returncode==2
    assert before==context.store.digest()
    for mode in ('text','event','plane'):
        brain=fixture('tamper-'+mode,True,True)
        with brain.store.transaction() as db:
            if mode=='text':db.execute("UPDATE memories SET text='I recall a forgery.' WHERE id='a'")
            elif mode=='event':db.execute("UPDATE events SET source='forged' WHERE id=(SELECT source_event_id FROM memories WHERE id='a')")
            else:brain.store.set_meta(MEMORY_PLANE+'a',json.dumps({'plane':'evidence'}),db)
        compare('tamper-'+mode,brain)
    brain=fixture('tamper-history',True,True)
    with brain.store.transaction() as db:
        key,raw=db.execute("SELECT key,value FROM meta WHERE key LIKE 'ipseity:tower-history:%' ORDER BY json_extract(value,'$.sequence') LIMIT 1").fetchone()
        entry=json.loads(raw);entry['sha256']='0'*64;brain.store.set_meta(key,json.dumps(entry),db)
    cold=make(brain.store.path);before=cold.store.digest()
    try:cold._ranked_memory_sets(48,audit=False)
    except PermissionError:pass
    else:raise AssertionError('cold original accepted altered history')
    assert call(cold.store.path).returncode==2 and cold.store.digest()==before
    print('PASS cold history refusal',flush=True)
    if a.developed:
        p=a.out/'developed.sqlite3'
        with closing(sqlite3.connect(a.developed.as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(p)) as dst:src.backup(dst)
        compare('developed',make(p))
    (a.out/'report.json').write_text(json.dumps(reports,indent=2)+'\n')
    print(json.dumps(dict(matched_pairs=len(reports),cold_history_refused=True,max_error=max(r['max_error'] for r in reports),scope='certified_contextual_retrieval_and_legacy_no_query')),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','exe','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--developed',type=Path)
    p.add_argument('--baseline',type=Path)
    a=p.parse_args()
    for k,v in vars(a).items():
        if v is not None:setattr(a,k,v.resolve())
    run(a)
