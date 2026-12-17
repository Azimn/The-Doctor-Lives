"""Certified owned quiet waking: actual original founder, native cold continuation.
No physical action, deliberation, arbitrary admission or historical migration claim."""
import argparse, contextlib, hashlib, hmac, json, os, pathlib, shutil, sqlite3, subprocess, sys
from types import SimpleNamespace
import numpy as np
from test_rt_n01 import decode, FIELDS
from unittest.mock import patch
from test_rt_n01 import envelope
from test_rt_n06 import frozen_copy, original_rows, table

def run(a):
    sys.path.insert(0,str(a.root))
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.neural import ACTIONS
    from doctor_lives.tower_ipseity import TowerIpseity, LABORATORY_OWNERSHIP, verify_subject_history
    from doctor_lives import tower_ipseity as ip
    from doctor_lives.ingress import project_raw_ingress
    from doctor_lives.projection import ProjectionContext
    from doctor_lives import store as original_store
    a.out.mkdir()
    env=dict(os.environ,PATH="/nonexistent")
    # Reference qualification always exercises the unchanged baseline.
    env.pop("PRETORIUS_EXPERIMENTAL_CHARGE",None)
    env.pop("PRETORIUS_EXPERIMENTAL_SIGNIFICANCE",None)
    env.pop("PRETORIUS_EXPERIMENTAL_SPONTANEOUS",None)
    env.pop("PRETORIUS_EXPERIMENTAL_HABITUATION",None)
    env.pop("PRETORIUS_EXPERIMENTAL_IDENTITY_BALANCE",None)
    env.pop("PRETORIUS_EXPERIMENTAL_EMOTION_PALETTE",None)
    env.pop("PRETORIUS_RECOVERED_AFFECT_CURVE",None)
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    def call(*args,exe=None,code=0,fault=None,binary=False,resource=None,weather_pair=False,charge=False,spontaneous=False,habituation=False,balance=False,palette=False,recovered=False):
        e=dict(env)
        if charge:e["PRETORIUS_EXPERIMENTAL_CHARGE"]="1"
        if spontaneous:e["PRETORIUS_EXPERIMENTAL_SPONTANEOUS"]="1"
        if habituation:e["PRETORIUS_EXPERIMENTAL_HABITUATION"]="1"
        if balance:e["PRETORIUS_EXPERIMENTAL_IDENTITY_BALANCE"]="1"
        if palette:e["PRETORIUS_EXPERIMENTAL_EMOTION_PALETTE"]="1"
        if recovered:e["PRETORIUS_RECOVERED_AFFECT_CURVE"]="1"
        e.pop('MINIMUS_TEST_WEATHER_PAIR',None)
        if weather_pair:e['MINIMUS_TEST_WEATHER_PAIR']='1'
        if fault:e["MINIMUS_RT_FAULT"]=fault
        cmd=[str(exe or a.exe),*map(str,args)]
        if resource:cmd=["/usr/bin/time","-f","%M %e","-o",str(resource),*cmd]
        p=subprocess.run(cmd,env=e,capture_output=True,timeout=60)
        assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors="replace"))
        if code:return None
        return p.stdout if binary else json.loads(p.stdout)
    founder=a.out/"founder"
    brain=PretoriusBrain(founder)
    assert brain.neural.n==4096
    subject=TowerIpseity(brain)
    with brain.store.transaction() as db:
        brain.store.set_meta(LABORATORY_OWNERSHIP,"required",db)
        subject.initialize_owned_state(db)
        subject.admit_pinned_preawakening(db)
    assert len(subject.owned_memory_ids())==15
    brain.heartbeat(2)
    assert len(subject.verify_history())==19
    # Original generic due commitment is only a waking trigger, not an owned intention.
    brain.add_commitment("Review the experimental notes",due_tick=16)
    source=a.out/"frozen.sqlite3";frozen_copy(brain.store.path,source)
    pack=a.out/"start.minp";pack.write_bytes(envelope(brain.neural,brain.neural_path.read_bytes(),ACTIONS))
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE minimus_native_sources(source_id TEXT PRIMARY KEY NOT NULL,source_type TEXT NOT NULL,key_hex TEXT NOT NULL)")
        db.executemany("INSERT INTO minimus_native_sources VALUES(?,?,?)",[("eye","visual","11"*32),("ear","auditory","22"*32)])
    source_bytes=sha(source);pack_bytes=sha(pack)
    custody=call("certified-quiet-source-digest",source)["custody_sha256"]
    native=a.out/"native.sqlite3"
    call("init-certified-quiet",native,source,pack,pack_bytes,custody)
    initial=a.out/"initial.sqlite3";shutil.copyfile(native,initial)
    refdir=a.out/"reference";shutil.copytree(founder,refdir)
    ref=PretoriusBrain(refdir)
    with sqlite3.connect(ref.store.path) as db:
        db.execute("CREATE TABLE minimus_native_sources(source_id TEXT PRIMARY KEY NOT NULL,source_type TEXT NOT NULL,key_hex TEXT NOT NULL)")
        db.executemany("INSERT INTO minimus_native_sources VALUES(?,?,?)",[("eye","visual","11"*32),("ear","auditory","22"*32)])
    checks=[];resources=[]
    def check(name,result):
        assert result,name
        checks.append(name)
    for i in range(4):
        wake=ref.store.tick;resource=a.out/f"resource-{i}.txt"
        receipt=call("certified-heartbeat",native,f"quiet-{i}",wake,resource=resource)
        rss,wall=resource.read_text().split();resources.append(dict(rss_kib=int(rss),wall_seconds=float(wall)))
        check("actual native tick "+str(i),receipt["scope"]=="certified_quiet_waking_heartbeat" and receipt["waking_tick"]==wake+1 and not receipt["replayed"])
        with contextlib.closing(sqlite3.connect(native)) as db:
            db.row_factory=sqlite3.Row
            hist=verify_subject_history(db)
        key=hist[-1]["key"].removeprefix(ip.RECORD)
        with patch.object(ip,"new_id",return_value=key):
            result=ref.heartbeat(1)
        check("no forced thought "+str(i),not result["thoughts"])
        check("exact canonical state and history "+str(i),original_rows(native)==original_rows(ref.store.path))
        check("exact cold replay "+str(i),call("certified-heartbeat",native,f"quiet-{i}",wake)==dict(receipt,replayed=True))
        check("unchanged recurrent envelope "+str(i),call("certified-quiet-export",native,binary=True)==pack.read_bytes())
    # Continue the same individual through eight source-bound acquisitions.
    sensory_pairs=[];sensory_resources=[]
    from doctor_lives.neural import SCALAR_KEYS
    def packet(path,source_id,kind,event,text,override=None,appraisal=None,actor=None):
        state=call("certified-quiet-inspect",path)
        digest=call("certified-fingerprint",path)["state_sha256"]
        tick=state["waking_tick"]+1
        domain="MINIMUS:AS004:social:v1" if actor is not None else "MINIMUS:AS004:appraisal:v1" if appraisal is not None else "MINIMUS:AS004:sensory:v1"
        vector=json.dumps([float(appraisal.get(k,0.0)) for k in SCALAR_KEYS]).encode() if appraisal is not None else None
        message=("\n".join([domain,"pretorius",source_id,kind,event,str(tick),str(state["state_revision"]),state["checkpoint_sha256"],digest])+"\n").encode()+((actor+"\n").encode() if actor is not None else b"")+(vector+b"\n" if vector is not None else b"")+text.encode()
        sign=hmac.new(bytes.fromhex(("11" if source_id=="eye" else "22")*32),message,hashlib.sha256).hexdigest()
        payload=a.out/(event+".utf8");token=a.out/(event+".token")
        payload.write_bytes(text.encode());token.write_text(override or sign)
        if vector is not None:
            vf=a.out/(event+".scalars.json");vf.write_bytes(vector)
            if actor is not None:return ("certified-social",path,source_id,kind,event,tick,payload,vf,actor,token)
            return ("certified-appraise",path,source_id,kind,event,tick,payload,vf,token)
        return ("certified-sense",path,source_id,kind,event,tick,payload,token)
    stimuli=["I see Henry Frankenstein beside a blue flask.","I hear the clock tick.","I see a silver key.","I hear Henry discuss the experiment.","I see café written on a card.","I hear a quiet bell.","I see the creature beside a dark green bottle in the garden.","I hear the wooden door creak."]
    appraisals=[None,dict(valence=-.2,arousal=.15,threat=.1,control=-.1),None,dict(valence=.25,novelty=.2,achievement=.3,social=.15),None,dict(isolation=.2,authority=.2,autonomy=-.1,intimacy=.1),None,dict(valence=-.1,creation=.4,achievement=-.2,novelty=-.2)]
    family_activated=set();policy_errors=[]
    def audit_equal(actual,expected,path=""):
        if isinstance(expected,dict):
            assert set(actual)==set(expected),(path,set(actual),set(expected))
            for k in expected:audit_equal(actual[k],expected[k],path+"."+k)
        elif isinstance(expected,float):
            assert np.isclose(actual,expected,atol=2e-6,rtol=2e-5),(path,actual,expected)
            policy_errors.append(abs(actual-expected))
        else:assert actual==expected,(path,actual,expected)
    for i,text in enumerate(stimuli):
        source_id,kind=("eye","visual") if i%2==0 else ("ear","auditory")
        app=appraisals[i];event="experience-"+str(i);args=packet(native,source_id,kind,event,text,appraisal=app)
        before=call("certified-quiet-inspect",native)
        resource=a.out/(event+".resource")
        receipt=call(*args,resource=resource)
        rss,wall=resource.read_text().split();sensory_resources.append(dict(rss_kib=int(rss),wall_seconds=float(wall)))
        evt,mem=receipt["event_id"],receipt["memory_id"]
        projected=project_raw_ingress(dict(channel="world",percept=text,source=f"laboratory-home:sensory:{kind}:{source_id}:{event}",kind="observation",**(app or {})),context=ProjectionContext(subject_id="pretorius",tick=ref.store.tick,source_state_digest=ref.store.digest()),_laboratory_verified=True)
        ts=table(native,"SELECT created_at FROM events WHERE id=?",(evt,))[0][0]
        mt=table(native,"SELECT recorded_utc,recorded_bmt_date,recorded_beat FROM memory_timecodes WHERE memory_id=?",(mem,))[0]
        with contextlib.closing(sqlite3.connect(native)) as db:
            db.row_factory=sqlite3.Row;hist=verify_subject_history(db)
        state_key=hist[-1]["key"].removeprefix(ip.RECORD)
        ids=iter([evt,mem])
        with patch.object(original_store,"new_id",lambda prefix:next(ids)),patch.object(original_store,"utc_now",lambda:ts),patch.object(original_store,"engineer_time",lambda:SimpleNamespace(utc_iso=mt[0],bmt_date=mt[1],beat=mt[2])),patch.object(ip,"new_id",return_value=state_key):
            expected=ref.ingest(projected.experience,projected_event=projected.event)
        projection=receipt["policy_projection"]
        audit_equal(projection["base_action_scores"],expected["recurrent_action_tendencies"],"base")
        audit_equal(projection["action_scores"],expected["action_tendencies"],"adjusted")
        audit_equal(projection["state_pressure"],expected["state_pressure"],"audit")
        for family,vector in expected["state_pressure"]["families"].items():
            if any(value!=0 for value in vector.values()):family_activated.add(family)
        check(event+" contextual policy and provenance matched",True)
        check(event+" actual acquisition",receipt["scope"]==("certified_appraised_sensory_ingress" if app is not None else "certified_neutral_sensory_ingress") and expected["thought"] is None and receipt["neural_tick"]==before["neural_tick"]+1)
        nr,rr=original_rows(native),original_rows(ref.store.path)
        assert nr==rr,(event,[k for k in nr if nr[k]!=rr.get(k)])
        check(event+" exact canonical acquisition and state",True)
        if app is not None:
            vals=table(native,"SELECT base_salience FROM memories WHERE id=?",(mem,))[0][0]
            check(event+" appraised salience differs from neutral",vals>.4 or not any(app.get(k,0) for k in ("valence","arousal","novelty","threat")))
        check(event+" certified owned memory",mem in TowerIpseity(ref).owned_memory_ids() and hist[-2]["memory_binding"]["id"]==mem)
        _,nt,arrays=decode(call("certified-quiet-export",native,binary=True))
        _,rt,other=decode(envelope(ref.neural,brain.neural_path.read_bytes(),ACTIONS))
        errors={name:float(np.max(np.abs(arrays[name].astype("float64")-other[name].astype("float64")))) for name in FIELDS}
        check(event+" matched recurrent arrays",nt==rt and all(np.allclose(arrays[name],other[name],atol=2e-6,rtol=2e-5) for name in FIELDS))
        query=a.out/"cue.txt";query.write_text(text)
        ranked=call("policy-bridge",native,"--certified-retrieval",query,14)
        direct,activated=ref._ranked_memory_sets(14,query=text)
        check(event+" acquired memory available to certified retrieval",mem in ranked["owned_memory_ids"] and [x[0] for x in ranked["direct_memory_scores"]]==[row["id"] for _,row in direct] and [x[0] for x in ranked["ranked_memory_scores"]]==[row["id"] for _,row in activated])
        old=sha(native);call(*args,code=2);check(event+" duplicate rejected",sha(native)==old)
        sensory_pairs.append(dict(event=event,max_array_error=max(errors.values()),neural_tick=nt))
    from test_certified_situated import exercise as situated_exercise
    situated_exercise(a,native,refdir,"experience-7",stimuli[-1],call,check,sha,original_rows,table)
    invalid=a.out/"appraisal-invalid.sqlite3";shutil.copyfile(initial,invalid)
    for label,app in [("out-of-domain",{"creation":1.1})]:
        args=packet(invalid,"eye","visual",label,"I see a flask.",appraisal=app);old=sha(invalid)
        call(*args,code=2);check("appraisal refuses "+label,sha(invalid)==old)
    args=packet(invalid,"eye","visual","appraisal-tamper","I see a flask.",appraisal={"novelty":.2})
    args[-2].write_bytes(json.dumps([.1]*12).encode());old=sha(invalid)
    call(*args,code=2);check("appraisal scalar authentication",sha(invalid)==old)
    # Same learned individual crosses the overdue boundary. Its thoughts
    # must use the actual certified retrieval and update its own memories.
    from doctor_lives import cognition as oc, history as oh
    mixed=a.out/"learned-before-mixed.sqlite3";shutil.copyfile(native,mixed)
    mixed_source=a.out/"mixed-source.sqlite3";shutil.copyfile(mixed,mixed_source)
    mixed_start=ref.store.tick
    for i in range(2):
        wake=ref.store.tick
        rec=call("certified-heartbeat",native,f"learned-quiet-{i}",wake)
        with contextlib.closing(sqlite3.connect(native)) as db:
            db.row_factory=sqlite3.Row;hist=verify_subject_history(db)
        with patch.object(ip,"new_id",return_value=hist[-1]["key"].removeprefix(ip.RECORD)):
            expected=ref.heartbeat(1)
        check("learned quiet before due "+str(i),not expected["thoughts"] and rec["waking_tick"]==wake+1 and original_rows(native)==original_rows(ref.store.path))
    thought_resources=[];cross_digest_matches=[];representation_differences=[]
    learned=a.out/"learned-before-thought.sqlite3";shutil.copyfile(native,learned)
    learned_pack=call("certified-quiet-export",native,binary=True)
    for i in range(2):
        wake=ref.store.tick;before=call("certified-quiet-inspect",native)
        resource=a.out/f"thought-{i}.resource"
        result=call("certified-think-tick",native,f"thought-{i}",wake,resource=resource)
        rss,wall=resource.read_text().split();thought_resources.append(dict(rss_kib=int(rss),wall_seconds=float(wall)))
        with contextlib.closing(sqlite3.connect(native)) as db:
            db.row_factory=sqlite3.Row
            hist=verify_subject_history(db)
            pol=dict(db.execute("SELECT * FROM policy_decisions WHERE id=?",(result["policy_id"],)).fetchone())
            ra=dict(db.execute("SELECT * FROM retrieval_audits WHERE id=?",(result["retrieval_id"],)).fetchone())
        key=hist[-2]["key"].removeprefix(ip.RECORD)
        ids={"policy":result["policy_id"],"thought":result["thought_id"]}
        original_checkpoint_sha=ref._neural_checkpoint_sha256()
        with patch.object(ip,"new_id",return_value=key),patch.object(oc,"new_id",lambda prefix:ids[prefix]),patch.object(oh,"new_id",lambda prefix:result["retrieval_id"]),patch.object(oc,"utc_now",return_value=pol["created_at"]),patch.object(oh,"utc_now",return_value=ra["created_at"]):
            expected=ref.heartbeat(1)
        assert len(expected["thoughts"])==1
        th=expected["thoughts"][0]
        check("native owned thought "+str(i),result["scope"]=="certified_waking_deliberation" and th["selected_action"]==pol["selected_action"] and hist[-1]["content"][0]["text"]==th["text"])
        for field in ("base_action_scores","state_pressure","action_scores"):
            audit_equal(json.loads(pol[field+"_json"]),th[field],"thought."+field)
        with contextlib.closing(sqlite3.connect(ref.store.path)) as db:
            db.row_factory=sqlite3.Row
            ora=dict(db.execute("SELECT * FROM retrieval_audits WHERE id=?",(result["retrieval_id"],)).fetchone())
            check("thought history "+str(i),verify_subject_history(db)==hist)
        for field in ("config_json","direct_memory_ids_json","activated_memory_ids_json","path_contributions_json","ranked_memory_ids_json"):
            audit_equal(json.loads(ra[field]),json.loads(ora[field]),"retrieval."+field)
        # Raw original state digest hashes literal JSON bytes and format-specific
        # neural checkpoint digests. Preserve the failed cross-format equality
        # observation; do not treat semantic correspondence as identical bytes.
        check("retrieval leaves both states unchanged "+str(i),ra["state_digest_before"]==ra["state_digest_after"] and ora["state_digest_before"]==ora["state_digest_after"])
        cross=ra["state_digest_before"]==ora["state_digest_before"]
        cross_digest_matches.append(cross)
        check("initial raw digest matches; subsequent format divergence disclosed "+str(i),cross==(i==0))
        # Compare every original table and every logical field of the three
        # rows whose stored encodings differ. Only raw JSON formatting,
        # established numeric tolerance, checkpoint format hashes and
        # recorded cross-runtime digest difference may differ.
        nr,rr=original_rows(native),original_rows(ref.store.path)
        different=sorted(k for k in nr if nr[k]!=rr.get(k))
        check("no unrelated canonical table divergence "+str(i),set(nr)==set(rr) and set(different)<={"policy_decisions","thoughts","retrieval_audits"})
        representation_differences.append(dict(tick=wake+1,tables=different,native_digest=ra["state_digest_before"],reference_digest=ora["state_digest_before"]))
        with contextlib.closing(sqlite3.connect(native)) as nd,contextlib.closing(sqlite3.connect(ref.store.path)) as rd:
            nd.row_factory=rd.row_factory=sqlite3.Row
            for tab,rid in (("policy_decisions",result["policy_id"]),("thoughts",result["thought_id"]),("retrieval_audits",result["retrieval_id"])):
                arow=dict(nd.execute("SELECT * FROM "+tab+" WHERE id=?",(rid,)).fetchone())
                brow=dict(rd.execute("SELECT * FROM "+tab+" WHERE id=?",(rid,)).fetchone())
                assert set(arow)==set(brow)
                for field in arow:
                    if field.endswith("_json"):
                        audit_equal(json.loads(arow[field]),json.loads(brow[field]),tab+"."+field)
                    elif field=="neural_checkpoint_sha256":
                        check("checkpoint representation bindings "+str(i),arow[field]==before["checkpoint_sha256"] and brow[field]==original_checkpoint_sha)
                    elif field in ("state_digest_before","state_digest_after"):
                        assert arow[field]==ra[field] and brow[field]==ora[field]
                    else:assert arow[field]==brow[field],(tab,field,arow[field],brow[field])
        check("all persisted thought fields compared "+str(i),True)
        check("exact rehearsal and clock "+str(i),all(table(native,q)==table(ref.store.path,q) for q in ("SELECT * FROM needs ORDER BY key","SELECT * FROM commitments ORDER BY id","SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id")))
        post=call("certified-quiet-inspect",native)
        check("no fabricated neural step "+str(i),post["neural_tick"]==before["neural_tick"] and post["checkpoint_sha256"]==before["checkpoint_sha256"] and post["state_revision"]==before["state_revision"]+4)
        old=sha(native);check("exact thought retry "+str(i),call("certified-think-tick",native,f"thought-{i}",wake)==dict(result,replayed=True) and sha(native)==old)
    # The scheduler must make the same transition choices without host
    # selecting the branch, without a second store, and on one connection.
    mixed_resource=a.out/"mixed.resource"
    mixed_receipt=call("certified-live-run",mixed,"life",mixed_start,4,resource=mixed_resource)
    rss,wall=mixed_resource.read_text().split()
    mixed_resources=dict(rss_kib=int(rss),wall_seconds=float(wall))
    check("scheduler chooses two quiet then two thought ticks",mixed_receipt==dict(scope="certified_waking_lifecycle_run",completed=4,deliberative_ticks=2,quiet_ticks=2,requested_end_tick=mixed_start+4,motor_authority=False))
    check("scheduler preserves learned recurrent bytes",call("certified-quiet-export",mixed,binary=True)==learned_pack)
    for q in ("SELECT * FROM needs ORDER BY key","SELECT * FROM commitments ORDER BY id","SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id","SELECT tick,text,trigger,source_record_ids_json,action_tendencies_json FROM thoughts ORDER BY tick"):
        check("scheduler matches individual transitions "+q,table(mixed,q)==table(native,q))
    with contextlib.closing(sqlite3.connect(mixed)) as a0,contextlib.closing(sqlite3.connect(native)) as b0:
        a0.row_factory=b0.row_factory=sqlite3.Row
        h0,h1=verify_subject_history(a0),verify_subject_history(b0)
        check("scheduler exact history phases and ticks",[(x["phase"],x["tick"]) for x in h0]==[(x["phase"],x["tick"]) for x in h1])
        check("scheduler exact subjective state report and thought text",[[{k:v for k,v in item.items() if k!="source_refs"} for item in x["content"]] for x in h0]==[[{k:v for k,v in item.items() if k!="source_refs"} for item in x["content"]] for x in h1])
    old=sha(mixed);check("scheduler cold full replay",call("certified-live-run",mixed,"life",mixed_start,4)==mixed_receipt and sha(mixed)==old)
    check("scheduler wrong start refuses",call("certified-live-run",mixed,"life",mixed_start+1,4,code=2) is None and sha(mixed)==old)
    # Crash during the first thought after two committed quiet ticks.
    crash=a.out/"mixed-crash.sqlite3"
    # Use a preserved initial mixed copy created before execution below.
    shutil.copyfile(mixed_source,crash)
    call("certified-live-run",crash,"life",mixed_start,4,exe=a.fault,code=91,fault="think-tick-before-commit")
    check("scheduler preserves completed prefix",call("certified-quiet-inspect",crash)["waking_tick"]==mixed_start+2)
    check("scheduler resumes same prefix",call("certified-live-run",crash,"life",mixed_start,4)==mixed_receipt)
    check("scheduler exactly two thought rows after restart",len(table(crash,"SELECT id FROM thoughts WHERE trigger='heartbeat'"))==2)
    # Independent fault copies use the actual learned pre-deliberative state.
    for fault in ("think-tick-clock","think-tick-thought","think-tick-before-commit","think-tick-after-commit"):
        branch=a.out/(fault+".sqlite3");shutil.copyfile(learned,branch)
        before=call("certified-quiet-inspect",branch);rows=original_rows(branch)
        call("certified-think-tick",branch,"fault",before["waking_tick"],exe=a.fault,code=91,fault=fault)
        committed=fault=="think-tick-after-commit"
        post=call("certified-quiet-inspect",branch)
        check("thought crash clock "+fault,post["waking_tick"]==before["waking_tick"]+int(committed))
        if not committed:check("thought rollback rows "+fault,original_rows(branch)==rows)
        check("thought crash preserves learned image "+fault,call("certified-quiet-export",branch,binary=True)==learned_pack)
        replay=call("certified-think-tick",branch,"fault",before["waking_tick"])
        check("thought exact recovery "+fault,replay["replayed"]==committed and len(table(branch,"SELECT id FROM thoughts WHERE trigger='heartbeat'"))==1)
    initial_before=sha(initial);call("certified-think-tick",initial,"quiet",brain.store.tick,code=2)
    check("quiet thought trigger refused",sha(initial)==initial_before)
    # A real, sealed, quiet founder, before the existing due commitment.
    # The host chooses neither thought content nor the deliberative branch.
    idle=a.out/"spontaneous-idle.sqlite3";shutil.copyfile(initial,idle)
    idle_control=a.out/"spontaneous-control.sqlite3";shutil.copyfile(initial,idle_control)
    idle_crash=a.out/"spontaneous-crash.sqlite3";shutil.copyfile(initial,idle_crash)
    idle_state=call("certified-quiet-inspect",idle)
    start=idle_state["waking_tick"]
    due=table(idle,"SELECT min(due_tick) FROM commitments WHERE status='open' AND due_tick IS NOT NULL")[0][0]
    span=min(8,due-start) if due is not None else 8
    check("spontaneous test has quiet opportunity",span>=6)
    baseline=call("certified-live-run",idle_control,"idle",start,span)
    result=call("certified-live-run",idle,"idle",start,span,spontaneous=True)
    idle_thoughts=table(idle,"SELECT id,tick,text,source_record_ids_json FROM thoughts WHERE trigger='spontaneous' ORDER BY tick")
    check("idle baseline stays quiet",baseline["deliberative_ticks"]==0)
    check("spontaneous thought without external prompt",0<len(idle_thoughts)==result["deliberative_ticks"]<span)
    check("no original due-trigger thoughts in idle window",not table(idle,"SELECT id FROM thoughts WHERE trigger='heartbeat'"))
    check("spontaneous thought refractory interval",all(4<=b[1]-a0[1]<=6 for a0,b in zip(idle_thoughts,idle_thoughts[1:])))
    with contextlib.closing(sqlite3.connect(idle)) as conn:
        conn.row_factory=sqlite3.Row
        hist=verify_subject_history(conn)
    for tid,tick,text,refs in idle_thoughts:
        entries=[h for h in hist if h["phase"]=="private_thought" and h["content"][0]["source_refs"][0]==tid]
        check("spontaneous owned thought "+tid,len(entries)==1 and entries[0]["tick"]==tick and entries[0]["content"][0]["text"]==text and entries[0]["content"][0]["attribution"]=="self_observed")
        check("spontaneous thought has typed references "+tid,isinstance(json.loads(refs),list))
    check("idle thought leaves neural bytes untouched",call("certified-quiet-export",idle,binary=True)==call("certified-quiet-export",idle_control,binary=True))
    check("idle thought creates no sensed event or motor commitment",
          table(idle,"SELECT * FROM events ORDER BY id")==table(idle_control,"SELECT * FROM events ORDER BY id") and
          table(idle,"SELECT * FROM commitments ORDER BY id")==table(idle_control,"SELECT * FROM commitments ORDER BY id"))
    old=sha(idle)
    check("spontaneous full replay immutable",call("certified-live-run",idle,"idle",start,span,spontaneous=True)==result and sha(idle)==old)
    call("certified-live-run",idle_crash,"idle",start,span,exe=a.fault,code=91,fault="think-tick-before-commit",spontaneous=True)
    check("spontaneous fault preserves committed quiet prefix",call("certified-quiet-inspect",idle_crash)["waking_tick"]==idle_thoughts[0][1]-1)
    check("spontaneous resumes without duplicate thought",call("certified-live-run",idle_crash,"idle",start,span,spontaneous=True)==result and
          table(idle_crash,"SELECT tick,text,source_record_ids_json FROM thoughts WHERE trigger='spontaneous' ORDER BY tick")==[(r[1],r[2],r[3]) for r in idle_thoughts])
    print(json.dumps(dict(experimental_spontaneous_ticks=len(idle_thoughts),quiet_control_ticks=span,
                          spontaneous_ticks=[r[1] for r in idle_thoughts],
                          no_conversational_prompt=True,physical_cadence_qualified=False)),flush=True)
    # EC-R07: identical authenticated event, differentiated affect on/off.
    for label,app,need,direction in (
        ("pride",{"valence":.4,"achievement":.6},"competence",-1),
        ("fear",{"valence":-.2,"threat":.5},"continuity",1),
        ("fascination",{"valence":.2,"novelty":.6,"creation":.6},"curiosity",1),
        ("loneliness",{"isolation":.6},"affiliation",1)):
        values=[];payloads=[]
        for mode in (False,True,True):
            fork=a.out/("palette-"+label+"-"+str(len(values))+".sqlite3")
            shutil.copyfile(initial,fork)
            rec=call(*packet(fork,"eye","visual","palette-"+label,
                "I see a change in the room.",appraisal=app),palette=mode)
            values.append(table(fork,"SELECT actual FROM needs WHERE key=?",(need,))[0][0])
            payloads.append(json.loads(table(fork,"SELECT payload_json FROM events WHERE id=?",
                                    (rec["event_id"],))[0][0]))
        check("EC-R07 distinct owned need response "+label,direction*(values[1]-values[0])>0)
        check("EC-R07 restoration "+label,values[1]==values[2])
        check("EC-R07 raw event unchanged "+label,payloads[0]==payloads[1]==payloads[2])
        print(json.dumps(dict(experiment="EC-R07",emotion=label,need=need,
                              baseline=values[0],enabled=values[1])),flush=True)
    # Recovered V4 hysteresis: real sequential authenticated acquisition.
    curve_source=a.out/"recovered-curve-history.sqlite3";shutil.copyfile(initial,curve_source)
    for i in range(4):
        call(*packet(curve_source,"eye","visual","curve-fear-"+str(i),
            "I see a change in the room.",appraisal={"valence":-.2,"threat":.5}),palette=True)
    prior=table(curve_source,"SELECT actual FROM needs WHERE key='continuity'")[0][0]
    check("recovered V4 established pressure",prior>.55)
    curve_values=[];curve_payloads=[]
    for mode in (False,True,True):
        fork=a.out/("curve-recovery-"+str(len(curve_values))+".sqlite3")
        shutil.copyfile(curve_source,fork)
        rec=call(*packet(fork,"eye","visual","curve-relief","I see a change in the room.",
                appraisal={"valence":.6,"control":.6}),palette=True,recovered=mode)
        curve_values.append(table(fork,"SELECT actual FROM needs WHERE key='continuity'")[0][0])
        curve_payloads.append(json.loads(table(fork,"SELECT payload_json FROM events WHERE id=?",
                                   (rec["event_id"],))[0][0]))
    check("recovered V4 reversal resistance",curve_values[0]<curve_values[1]<prior)
    check("recovered V4 restoration",curve_values[1]==curve_values[2])
    check("recovered V4 immutable input",curve_payloads[0]==curve_payloads[1]==curve_payloads[2])
    print(json.dumps(dict(experiment="recovered-v4",prior=prior,actual=curve_values)),flush=True)
    # EC-R08: run the affect palette, charge, habituation, identity balance
    # and spontaneous Noesis on the same sealed individual, not separate demos.
    # The identical signed acquisition is replayed from the same founder in
    # the palette lesion. Restore the enabled trajectory from its own snapshot.
    ec08={}
    for label,palette in (("palette_lesion",False),("intact",True)):
        acquired=a.out/("ec-r08-"+label+"-acquired.sqlite3")
        shutil.copyfile(initial,acquired)
        app={"valence":.4,"achievement":.6}
        got=call(*packet(acquired,"eye","visual","ec-r08-pride",
            "I see the repaired apparatus working.",appraisal=app),palette=palette)
        mid=got["memory_id"]
        tick=call("certified-quiet-inspect",acquired)["waking_tick"]
        duration=min(7,due-tick) if due is not None else 7
        check("EC-R08 quiet window "+label,duration>=6)
        need=table(acquired,"SELECT actual FROM needs WHERE key='competence'")[0][0]
        event_payload=json.loads(table(acquired,"SELECT payload_json FROM events WHERE id=?",
                                       (got["event_id"],))[0][0])
        outcomes=[]
        for replica in range(2 if palette else 1):
            fork=a.out/("ec-r08-"+label+"-"+str(replica)+".sqlite3")
            shutil.copyfile(acquired,fork)
            resource=a.out/("ec-r08-"+label+"-"+str(replica)+".resource")
            receipt=call("certified-live-run",fork,"ec-r08-idle",tick,duration,
                         spontaneous=True,charge=True,habituation=True,
                         balance=True,palette=palette,resource=resource)
            rows=table(fork,"SELECT id,tick,text,source_record_ids_json FROM thoughts "
                            "WHERE trigger='spontaneous' ORDER BY tick")
            check("EC-R08 endogenous thought "+label,len(rows)==receipt["deliberative_ticks"] and bool(rows))
            check("EC-R08 no fabricated event "+label,table(fork,"SELECT * FROM events ORDER BY id")==
                  table(acquired,"SELECT * FROM events ORDER BY id"))
            check("EC-R08 no new commitment "+label,table(fork,"SELECT * FROM commitments ORDER BY id")==
                  table(acquired,"SELECT * FROM commitments ORDER BY id"))
            with contextlib.closing(sqlite3.connect(fork)) as conn:
                conn.row_factory=sqlite3.Row
                hist=verify_subject_history(conn)
            for tid,thought_tick,thought_text,refs in rows:
                check("EC-R08 owned thought "+tid,any(h["phase"]=="private_thought" and
                      h["tick"]==thought_tick and h["content"][0]["source_refs"][0]==tid and
                      h["content"][0]["text"]==thought_text for h in hist))
            outcomes.append(dict(thoughts=[(t,mid in json.loads(refs),text) for _,t,text,refs in rows],
                                 competence=table(fork,"SELECT actual FROM needs WHERE key='competence'")[0][0]))
            rss,wall=resource.read_text().split()
            print(json.dumps(dict(experiment="EC-R08",condition=label,replica=replica,
                                  rss_kib=int(rss),wall_seconds=float(wall))),flush=True)
        if palette:
            check("EC-R08 exact restored trajectory",outcomes[0]==outcomes[1])
        ec08[label]=dict(initial_competence=need,event_payload=event_payload,outcome=outcomes[0])
    check("EC-R08 authenticated stimulus unchanged",ec08["intact"]["event_payload"]==ec08["palette_lesion"]["event_payload"])
    check("EC-R08 palette affects actual need",ec08["intact"]["initial_competence"]<ec08["palette_lesion"]["initial_competence"])
    print(json.dumps(dict(experiment="EC-R08",conditions=ec08,
                          palette_changes_thought=ec08["intact"]["outcome"]["thoughts"]!=ec08["palette_lesion"]["outcome"]["thoughts"],
                          whole_life_causal_qualification=False)),flush=True)
    # EC-R04: combine real native emotional retrieval and unprompted thought.
    # Do not select the target memory or require a particular mental outcome.
    charged_idle=a.out/"charged-idle-source.sqlite3";shutil.copyfile(initial,charged_idle)
    acquisition=call(*packet(charged_idle,"eye","visual","charged-folio",
        "I see a blue folio with a torn cover.",appraisal={"valence":-.7,"arousal":.2}))
    check("EC-R04 acquisition is below immediate thought threshold",not acquisition["deliberation_performed"])
    target=acquisition["memory_id"]
    start_charge=call("certified-quiet-inspect",charged_idle)["waking_tick"]
    window=min(7,due-start_charge) if due is not None else 7
    check("EC-R04 quiet opportunity",window>=6)
    cq=a.out/"idle-charge-query.txt";cq.write_text("",encoding="utf-8")
    before_charge=sha(charged_idle)
    plain=dict(call("policy-bridge",charged_idle,"--certified-retrieval",cq,48)["direct_memory_scores"])
    boosted=dict(call("policy-bridge",charged_idle,"--certified-retrieval",cq,48,charge=True)["direct_memory_scores"])
    check("EC-R04 actual no-cue retrieval contribution",0.<boosted[target]-plain[target]<=.12)
    check("EC-R04 evaluation is read-only",sha(charged_idle)==before_charge)
    idle_results={}
    for label,charge,spont,habituation,balance in (
            ("quiet",False,False,False,False),("lesion",False,True,False,False),
            ("intact",True,True,False,False),("restored",True,True,False,False),
            ("habituation_only",False,True,True,False),("combined",True,True,True,False),
            ("combined_restore",True,True,True,False),
            ("balance_only",False,True,False,True),("balance_habituation",False,True,True,True),
            ("all",True,True,True,True),("all_restore",True,True,True,True)):
        fork=a.out/("ec-r04-"+label+".sqlite3");shutil.copyfile(charged_idle,fork)
        receipt=call("certified-live-run",fork,"emotion-idle",start_charge,window,
                     spontaneous=spont,charge=charge,habituation=habituation,balance=balance)
        rows=table(fork,"SELECT tick,source_record_ids_json,text FROM thoughts WHERE trigger='spontaneous' ORDER BY tick")
        check("EC-R04 no fabricated event "+label,table(fork,"SELECT * FROM events ORDER BY id")==
              table(charged_idle,"SELECT * FROM events ORDER BY id"))
        check("EC-R04 no heartbeat thought "+label,not table(fork,"SELECT id FROM thoughts WHERE trigger='heartbeat'"))
        check("EC-R04 observed thought count "+label,len(rows)==receipt["deliberative_ticks"])
        idle_results[label]=[(tick,target in json.loads(refs),text) for tick,refs,text in rows]
    check("EC-R04 quiet control",not idle_results["quiet"])
    check("EC-R04 spontaneous thought persists with charge lesioned",bool(idle_results["lesion"]))
    check("EC-R04 restoration",idle_results["intact"]==idle_results["restored"] and bool(idle_results["intact"]))
    check("EC-R05 combined restoration",idle_results["combined"]==idle_results["combined_restore"]
          and bool(idle_results["combined"]))
    check("EC-R06 combined restoration",idle_results["all"]==idle_results["all_restore"]
          and bool(idle_results["all"]))
    cq.write_text("homunculi",encoding="utf-8")
    cue_plain=call("policy-bridge",charged_idle,"--certified-retrieval",cq,48)
    cue_balanced=call("policy-bridge",charged_idle,"--certified-retrieval",cq,48,balance=True)
    check("EC-R06 explicit cue unchanged",cue_plain==cue_balanced)
    cq.write_text("",encoding="utf-8")
    balanced=dict(call("policy-bridge",charged_idle,"--certified-retrieval",cq,48,balance=True)["direct_memory_scores"])
    # The certified founder's canonical reconstructions are authenticated
    # without the legacy identity-root pin tag. Verify their actual IDs.
    historical={r[0] for r in table(charged_idle,
        "SELECT id FROM memories WHERE authored=1 AND external=0 "
        "AND evidence_class='reconstructed_preawakening_memory'")}
    deltas={k:plain[k]-balanced[k] for k in plain.keys()&balanced.keys()}
    check("EC-R06 owned historical priority reduced",
          any(k in historical and .399999<delta<.400001 for k,delta in deltas.items()))
    check("EC-R06 every changed score is owned historical or legacy pin",
          all(abs(delta)<1e-9 or k in historical or k in {r[0] for r in table(
              charged_idle,"SELECT id FROM memories WHERE EXISTS "
              "(SELECT 1 FROM json_each(tags_json) WHERE value='pinned')")}
              for k,delta in deltas.items()))
    check("EC-R06 new experience not penalized",plain[target]==balanced[target])
    check("EC-R06 read-only controls preserve sealed bytes",sha(charged_idle)==before_charge)
    print(json.dumps(dict(experiment="EC-R06",source_memory_id=target,
                          observed_thoughts={k:idle_results[k] for k in
                              ("combined","balance_only","balance_habituation","all","all_restore")},
                          charge_changes_thought=idle_results["balance_habituation"]!=idle_results["all"],
                          whole_life_causal_qualification=False)),flush=True)
    # Observe the actual committed thought, not just a rank score.
    print(json.dumps(dict(experiment="EC-R05",source_memory_id=target,
                          observed_thoughts=idle_results,
                          habituation_changes_thought=idle_results["intact"]!=idle_results["combined"],
                          combined_charge_changes_thought=idle_results["habituation_only"]!=idle_results["combined"],
                          whole_life_causal_qualification=False)),flush=True)
    print(json.dumps(dict(experiment="EC-R04",source_memory_id=target,
                          no_query_charge_delta=boosted[target]-plain[target],
                          observed_thoughts=idle_results,
                          selection_changed=idle_results["intact"]!=idle_results["lesion"],
                          whole_life_causal_qualification=False)),flush=True)
    # Original unconscious replay continues the very same learned and
    # deliberated individual; no waking tick or dream claim is manufactured.
    sleep_source=a.out/"pre-sleep.sqlite3";shutil.copyfile(native,sleep_source)
    pre_sleep=call("certified-quiet-inspect",native);before_pack=call("certified-quiet-export",native,binary=True)
    sleep_resource=a.out/"sleep.resource"
    receipt=call("certified-sleep",native,"night",pre_sleep["neural_tick"],8,resource=sleep_resource)
    rss,wall=sleep_resource.read_text().split();sleep_resources=dict(rss_kib=int(rss),wall_seconds=float(wall))
    native_replays=table(native,"SELECT id,created_at,trigger,record_ids_json,summary FROM sleep_fragments ORDER BY rowid")
    replay_ids=iter(r[0] for r in native_replays);replay_times=iter(r[1] for r in native_replays)
    with patch.object(oc,"new_id",lambda prefix:next(replay_ids)),patch.object(oc,"utc_now",lambda:next(replay_times)):
        expected=ref.sleep(8)
    check("same individual completes eight unconscious replays",receipt["fragments"]==expected["fragments"]==8 and receipt["experienced_dream"] is False and receipt["waking_tick"]==expected["store_tick"])
    original_replays=table(ref.store.path,"SELECT id,created_at,trigger,record_ids_json,summary FROM sleep_fragments ORDER BY rowid")
    check("sleep record count",len(native_replays)==len(original_replays)==8)
    for nr,rr in zip(native_replays,original_replays):
        check("exact replay source order and text "+nr[0],nr[:3]==rr[:3] and json.loads(nr[3])==json.loads(rr[3]) and nr[4]==rr[4])
    check("exact sleep rehearsal",table(native,"SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id")==table(ref.store.path,"SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id"))
    post_sleep=call("certified-quiet-inspect",native)
    check("sleep keeps waking clock and history unchanged",post_sleep["waking_tick"]==pre_sleep["waking_tick"] and post_sleep["structural_history_entries"]==pre_sleep["structural_history_entries"] and post_sleep["state_revision"]==pre_sleep["state_revision"]+16)
    _,nt,arrays_after=decode(call("certified-quiet-export",native,binary=True))
    _,rt,other=decode(envelope(ref.neural,brain.neural_path.read_bytes(),ACTIONS))
    sleep_error=max(float(np.max(np.abs(arrays_after[name].astype("float64")-other[name].astype("float64")))) for name in FIELDS)
    check("sleep matches all recurrent arrays",nt==rt==16 and all(np.allclose(arrays_after[name],other[name],atol=2e-6,rtol=2e-5) for name in FIELDS))
    check("sleep learning changes weights",not np.array_equal(arrays_after["w"],decode(before_pack)[2]["w"]))
    old=sha(native);check("sleep exact replay immutable",call("certified-sleep",native,"night",pre_sleep["neural_tick"],8)==dict(receipt,replayed=True) and sha(native)==old)
    for fault in ("sleep-pending","sleep-recurrent","sleep-rehearsed","sleep-before-commit","sleep-after-commit"):
        branch=a.out/(fault+".sqlite3");shutil.copyfile(sleep_source,branch)
        original=original_rows(branch)
        call("certified-sleep",branch,"night",pre_sleep["neural_tick"],8,exe=a.fault,code=91,fault=fault)
        committed=fault=="sleep-after-commit"
        check("sleep recovery clock "+fault,call("certified-quiet-inspect",branch)["neural_tick"]==pre_sleep["neural_tick"]+8*int(committed))
        if not committed:check("sleep batch rollback "+fault,original_rows(branch)==original)
        replay=call("certified-sleep",branch,"night",pre_sleep["neural_tick"],8)
        check("sleep exact recovery "+fault,replay["replayed"]==committed and len(table(branch,"SELECT id FROM sleep_fragments"))==8)
    # A source-authorized interpretive reflection after the same individual's
    # learned sleep. The stimulus is derived from an actually acquired memory.
    from doctor_lives import conclave as original_conclave
    from doctor_lives.lab_conclave_reflection import compile_readings
    reflect_mem,reflect_event,reflect_text=table(native,"SELECT m.id,e.id,m.text FROM memories m JOIN events e ON m.source_event_id=e.id WHERE m.source LIKE '%:experience-6'")[0]
    context="reflection:"+reflect_mem
    before_reflect=call("certified-quiet-inspect",native);reflect_source=a.out/"pre-reflection.sqlite3";shutil.copyfile(native,reflect_source)
    resource=a.out/"reflection.resource"
    rr=call("certified-reflect",native,reflect_mem,before_reflect["waking_tick"],resource=resource)
    rss,wall=resource.read_text().split();reflection_resources=dict(rss_kib=int(rss),wall_seconds=float(wall))
    with contextlib.closing(sqlite3.connect(native)) as db:
        db.row_factory=sqlite3.Row
        hist=verify_subject_history(db)
        rows=[dict(r) for r in db.execute("SELECT * FROM conclave_readings ORDER BY id")]
        pa=dict(db.execute("SELECT * FROM policy_decisions WHERE id=?",(rr["policy_id"],)).fetchone())
        ra=dict(db.execute("SELECT * FROM retrieval_audits WHERE id=?",(rr["retrieval_id"],)).fetchone())
    with patch.object(original_conclave,"engineer_time",lambda:SimpleNamespace(utc_iso=rows[0]["utc_time"],beat=rows[0]["beat_time"])):
        conclave=original_conclave.Conclave(ref.store,enabled=True)
        readings=conclave.interpret(original_conclave.Stimulus(reflect_event,"world_verified",context,reflect_text[:2000].strip()))
    query,packet_rows=compile_readings(readings)
    check("five original source-bound interpretive spokes",rr["reading_count"]==len(readings)==5 and all(r.truth_status=="neither" for r in readings))
    check("exact persisted interpretation rows",table(native,"SELECT * FROM conclave_readings ORDER BY id")==table(ref.store.path,"SELECT * FROM conclave_readings ORDER BY id"))
    check("all rival interpretations enter one owned context",query==ra["query"]==hist[-2]["content"][0]["text"] and all(r["considered"] for r in packet_rows))
    ids={"thought-context":hist[-2]["key"].removeprefix(ip.RECORD),"policy":rr["policy_id"],"thought":rr["thought_id"]}
    with patch.object(oc,"new_id",lambda prefix:ids[prefix]),patch.object(oh,"new_id",lambda prefix:rr["retrieval_id"]),patch.object(oc,"utc_now",return_value=pa["created_at"]),patch.object(oh,"utc_now",return_value=ra["created_at"]):
        expected=ref.think(context,decision_text=query)
    for field in ("base_action_scores","state_pressure","action_scores"):
        audit_equal(json.loads(pa[field+"_json"]),expected[field],"reflection."+field)
    check("reflected selected thought and memories",pa["selected_action"]==expected["selected_action"] and json.loads(pa["selected_record_ids_json"])==expected["source_record_ids"] and hist[-1]["content"][0]["text"]==expected["text"])
    with contextlib.closing(sqlite3.connect(ref.store.path)) as db:
        db.row_factory=sqlite3.Row
        oracle_audit=dict(db.execute("SELECT * FROM retrieval_audits WHERE id=?",(rr["retrieval_id"],)).fetchone())
        check("reflection exact owned history",hist==verify_subject_history(db))
    for field in ("config_json","direct_memory_ids_json","activated_memory_ids_json","path_contributions_json","ranked_memory_ids_json"):
        audit_equal(json.loads(ra[field]),json.loads(oracle_audit[field]),"reflection.retrieval."+field)
    check("reflection preserves own retrieval state",ra["state_digest_before"]==ra["state_digest_after"] and oracle_audit["state_digest_before"]==oracle_audit["state_digest_after"])
    check("reflection rehearsal without invented memory",table(native,"SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id")==table(ref.store.path,"SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id"))
    after_reflect=call("certified-quiet-inspect",native)
    check("reflection no new waking or neural tick",after_reflect["waking_tick"]==before_reflect["waking_tick"] and after_reflect["neural_tick"]==before_reflect["neural_tick"] and after_reflect["checkpoint_sha256"]==before_reflect["checkpoint_sha256"])
    old=sha(native);check("reflection exact source replay",call("certified-reflect",native,reflect_mem,before_reflect["waking_tick"])==dict(rr,replayed=True) and sha(native)==old)
    call("certified-reflect",native,"missing-memory",after_reflect["waking_tick"],code=2);check("reflection refuses unowned input",sha(native)==old)
    for fault in ("reflection-readings","reflection-context","reflection-before-commit","reflection-after-commit"):
        branch=a.out/(fault+".sqlite3");shutil.copyfile(reflect_source,branch);rows0=original_rows(branch)
        call("certified-reflect",branch,reflect_mem,before_reflect["waking_tick"],exe=a.fault,code=91,fault=fault)
        committed=fault=="reflection-after-commit"
        call("certified-quiet-inspect",branch)
        if not committed:check("reflection rollback "+fault,original_rows(branch)==rows0)
        replay=call("certified-reflect",branch,reflect_mem,before_reflect["waking_tick"])
        check("reflection exact recovery "+fault,replay["replayed"]==committed and len(table(branch,"SELECT id FROM conclave_readings"))==5)
    # Continue the SAME learned, deliberated, slept and reflected individual.
    # High appraisal can now trigger thought, open or reinforce a real concern,
    # and carry its effect into a later ordinary neutral acquisition.
    concern_source=a.out/"pre-concern.sqlite3";shutil.copyfile(native,concern_source)
    emotional_cases=[
        ("attention","I hear Henry discuss an unexpected experiment.",dict(valence=.85,arousal=.6),False),
        ("danger","I see danger near the apparatus.",dict(threat=.85,valence=-.4),True),
        ("reinforce","I see danger near the apparatus again.",dict(threat=.8,valence=-.2),True),
        ("continuation","I hear the bell.",None,False),
    ]
    social_source=None
    emotional_cases=[(*row,None) for row in emotional_cases]+[
        ("new-peer","I see Rosa Brandl bring a useful book.",dict(valence=.7,social=.5,novelty=.2),False,"Rosa Brandl"),
        ("trust-peer","I hear Rosa Brandl discuss a reliable experiment.",dict(valence=.5,social=.4),False,"Rosa Brandl"),
        ("distrust-peer","I hear Rosa Brandl threaten Henry Frankenstein.",dict(valence=-.8,threat=.9),True,"Rosa Brandl"),
        ("existing-peer","I hear Henry Frankenstein offer to collaborate.",dict(valence=.6,social=.5),False,"Henry Frankenstein"),
        ("recall-peer","I see Rosa Brandl near the library.",None,False,None),
    ]
    emotional_resources=[]
    for label,percept,app,changed,actor in emotional_cases:
        if label=="new-peer":
            social_source=a.out/"pre-social.sqlite3";shutil.copyfile(native,social_source)
        before=call("certified-quiet-inspect",native);resource=a.out/(label+".resource")
        args=packet(native,"eye","visual",label,percept,appraisal=app,actor=actor)
        got=call(*args,resource=resource);rss,wall=resource.read_text().split()
        emotional_resources.append(dict(rss_kib=int(rss),wall_seconds=float(wall)))
        evt,mem=got["event_id"],got["memory_id"];proj=got["policy_projection"]
        with contextlib.closing(sqlite3.connect(native)) as db:
            db.row_factory=sqlite3.Row;hist=verify_subject_history(db)
            policy=dict(db.execute("SELECT * FROM policy_decisions WHERE id=?",(proj["policy_id"],)).fetchone())
            audit=dict(db.execute("SELECT * FROM retrieval_audits WHERE id=?",(proj["retrieval_id"],)).fetchone())
        fresh=[e for e in hist if e["tick"]==got["waking_tick"]]
        state_ids=iter(e["key"].removeprefix(ip.RECORD) for e in fresh if e["phase"]=="state_line")
        ids=iter([evt,mem]);oc_ids={"policy":proj["policy_id"],"thought":proj["thought_id"],"thought-context":next(e["key"].removeprefix(ip.RECORD) for e in fresh if e["phase"]=="thought_context")}
        event_rows=table(native,"SELECT id,concern_id FROM concern_events WHERE tick=?",(got["waking_tick"],))
        if event_rows:oc_ids.update(concern_event=event_rows[0][0],concern=event_rows[0][1])
        if actor is not None:oc_ids["rel"]=table(native,"SELECT id FROM relationship_events WHERE source_event_id=?",(evt,))[0][0]
        ts=table(native,"SELECT created_at FROM events WHERE id=?",(evt,))[0][0]
        mt=table(native,"SELECT recorded_utc,recorded_bmt_date,recorded_beat FROM memory_timecodes WHERE memory_id=?",(mem,))[0]
        projected=project_raw_ingress(dict(channel="world",percept=percept,source="laboratory-home:sensory:visual:eye:"+label,kind="social" if actor else "observation",actor=actor,**(app or {})),context=ProjectionContext(subject_id="pretorius",tick=ref.store.tick,source_state_digest=ref.store.digest()),_laboratory_verified=True)
        with patch.object(original_store,"new_id",lambda prefix:next(ids)),patch.object(original_store,"utc_now",return_value=ts),patch.object(original_store,"engineer_time",lambda:SimpleNamespace(utc_iso=mt[0],bmt_date=mt[1],beat=mt[2])),patch.object(ip,"new_id",lambda prefix:next(state_ids)),patch.object(oc,"new_id",lambda prefix:oc_ids[prefix]),patch.object(oc,"utc_now",return_value=policy["created_at"]),patch.object(oh,"new_id",return_value=proj["retrieval_id"]),patch.object(oh,"utc_now",return_value=audit["created_at"]):
            expected=ref.ingest(projected.experience,projected_event=projected.event)
        th=expected["thought"]
        check(label+" immediate self-owned event thought",got["deliberation_performed"] and th is not None and proj["selected_action"]==th["selected_action"] and proj["selected_record_ids"]==th["source_record_ids"] and hist[-1]["content"][0]["text"]==th["text"])
        for field in ("base_action_scores","action_scores","state_pressure"):
            audit_equal(proj[field],th[field],label+"."+field)
        with contextlib.closing(sqlite3.connect(ref.store.path)) as db:
            db.row_factory=sqlite3.Row
            check(label+" exact protected history",hist==verify_subject_history(db))
            oracle=dict(db.execute("SELECT * FROM retrieval_audits WHERE id=?",(proj["retrieval_id"],)).fetchone())
        for field in ("config_json","direct_memory_ids_json","activated_memory_ids_json","path_contributions_json","ranked_memory_ids_json"):
            audit_equal(json.loads(audit[field]),json.loads(oracle[field]),label+"."+field)
        for q in ("SELECT * FROM relationships ORDER BY peer_id","SELECT * FROM relationship_events ORDER BY id","SELECT * FROM concerns ORDER BY id","SELECT * FROM concern_events ORDER BY id","SELECT * FROM needs ORDER BY key","SELECT id,rehearsal_count,last_rehearsed_tick,updated_tick FROM memories ORDER BY id"):
            check(label+" exact "+q,table(native,q)==table(ref.store.path,q))
        post=call("certified-quiet-inspect",native)
        check(label+" one recurrent tick and actual concern revision",post["neural_tick"]==before["neural_tick"]+1 and post["state_revision"]==before["state_revision"]+6+int(changed)+int(actor is not None))
        _,nt,arr=decode(call("certified-quiet-export",native,binary=True));_,rt,oracle_arr=decode(envelope(ref.neural,brain.neural_path.read_bytes(),ACTIONS))
        check(label+" matched recurrent state",nt==rt and all(np.allclose(arr[name],oracle_arr[name],atol=2e-6,rtol=2e-5) for name in FIELDS))
    # Exercise the shared ANIMUS-inspired charge in the actual native
    # retrieval path on genuine signed acquisitions above, not fixture
    # rows or an independent memory engine. Keep the sealed brain intact.
    charge_target=table(native,"SELECT id FROM memories WHERE source LIKE '%:danger'")[0][0]
    charge_before=sha(native)
    def charge_scores(query,enabled):
        qpath=a.out/"charge-query.txt";qpath.write_text(query,encoding="utf-8")
        result=call("policy-bridge",native,"--certified-retrieval",qpath,1300,charge=enabled)
        assert charge_target in result["owned_memory_ids"]
        assert result["motor_authority"] is False and result["admission_authority"] is False
        return dict(result["direct_memory_scores"])
    neutral=charge_scores("apparatus",False)
    enabled=charge_scores("apparatus",True)
    check("event charge actually raises authenticated owned retrieval",
          0.<enabled[charge_target]-neutral[charge_target]<=.30)
    no_match=charge_scores("zzqxnoassociation",False)
    check("event charge respects unrelated context",
          charge_scores("zzqxnoassociation",True)==no_match)
    spontaneous=charge_scores("",False)
    spontaneous_on=charge_scores("",True)
    check("event charge is available to no-query retrieval",
          0.<spontaneous_on[charge_target]-spontaneous[charge_target]<=.12)
    check("charge repeat and ablation restore exact baseline",
          charge_scores("apparatus",True)==enabled and charge_scores("apparatus",False)==neutral)
    check("charge scratch ranking preserves sealed brain bytes",sha(native)==charge_before)
    print(json.dumps(dict(authenticated_charge_delta=enabled[charge_target]-neutral[charge_target],
                          no_query_charge_delta=spontaneous_on[charge_target]-spontaneous[charge_target],
                          source_memory_id=charge_target,experimental=True,
                          whole_life_causal_qualification=False)),flush=True)
    concerns=table(native,"SELECT id,importance FROM concerns WHERE status='open'")
    check("original concern remains reinforced",len(concerns)==2 and any(np.isclose(row[1],.45+.2*.85+.05) for row in concerns))

    # A real local sink acknowledgement on the same learned certified
    # individual must enter the existing concern-triggered event thought.
    from doctor_lives.speech_emission import SpeechEmissionJournal, SpeechSinkAck
    hearing=a.out/"certified-hearing.sqlite3";shutil.copyfile(native,hearing)
    before=call("certified-quiet-inspect",hearing)
    speech_dir=a.out/"certified-hearing-sink";speech_dir.mkdir()
    key="concern-self-hearing";words="I am considering the danger near the apparatus."
    sink_path=speech_dir/"written.txt"
    def written_sink(text,delivery):
        assert delivery==key and text==words
        with sink_path.open("xb") as stream:
            stream.write(text.encode());stream.flush();os.fsync(stream.fileno())
        return SpeechSinkAck(key,"trusted-local-test-sink",hashlib.sha256(sink_path.read_bytes()).hexdigest())
    with SpeechEmissionJournal(speech_dir) as journal:
        journal.prepare(key,words,before_tick=before["waking_tick"],before_neural_tick=before["neural_tick"])
        journal.emit_once(key,written_sink)
        journal.prepare("prepared-only","Not delivered.",before_tick=before["waking_tick"],before_neural_tick=before["neural_tick"])
    journal_path=speech_dir/"speech_emission.sqlite3"
    digest=call("speech-source-digest",journal_path)["journal_sha256"]
    call("certified-speech-import",hearing,journal_path,digest)
    old=sha(hearing)
    call("certified-hear-ack",hearing,"prepared-only",code=2)
    check("certified hearing refuses unacknowledged speech",sha(hearing)==old)
    crash=a.out/"certified-hearing-crash.sqlite3";shutil.copyfile(hearing,crash)
    rows0=original_rows(crash)
    call("certified-hear-ack",crash,key,exe=a.fault,code=91,fault="event-thought-context")
    call("certified-quiet-inspect",crash)
    check("certified hearing thought rollback",original_rows(crash)==rows0)
    receipt=call("certified-hear-ack",hearing,key)
    after=call("certified-quiet-inspect",hearing)
    thought_id="thought_"+hashlib.sha256(receipt["event_id"].encode()).hexdigest()[:32]
    check("certified hearing triggers real concern deliberation",receipt["deliberation_performed"] and
          len(table(hearing,"SELECT id FROM thoughts WHERE id=? AND tick=? AND trigger='event'",(thought_id,receipt["waking_tick"])))==1)
    check("certified hearing exact cognitive clocks",after["waking_tick"]==before["waking_tick"]+1 and
          after["neural_tick"]==before["neural_tick"]+1 and after["state_revision"]==before["state_revision"]+6)
    check("certified hearing preserves unresolved concerns",table(hearing,"SELECT id,importance FROM concerns WHERE status='open'")==concerns)
    with contextlib.closing(sqlite3.connect(hearing)) as db:
        db.row_factory=sqlite3.Row;history=verify_subject_history(db)
        acquired=next(entry for entry in history if entry["key"].endswith(receipt["memory_id"]))
        check("certified hearing owned Expression acquisition",acquired["content"][0]["organ"]=="Expression" and
              acquired["content"][0]["attribution"]=="self_observed" and acquired["memory_binding"]["id"]==receipt["memory_id"])
    old=sha(hearing)
    check("certified hearing exact cold replay",call("certified-hear-ack",hearing,key)==dict(receipt,replayed=True) and sha(hearing)==old)
    recovered=call("certified-hear-ack",crash,key)
    check("certified hearing retry after interrupted thought",recovered["deliberation_performed"] and
          len(table(crash,"SELECT id FROM memories WHERE source=?",("local-emission:"+key,)))==1)
    rosa=table(native,"SELECT trust,reliability,affection,irritation,evidence_json FROM relationships WHERE peer_id='rosa_brandl'")[0]
    check("new social peer develops across distinct experiences",rosa[0]<.5 and rosa[1]>.5 and rosa[2]>0 and rosa[3]>0 and len(json.loads(rosa[4]))==3)
    check("third party mention does not bind relationship",len(table(native,"SELECT id FROM relationship_events WHERE peer_id='henry_frankenstein'"))==1)
    for fault in ("sensory-relationship","sensory-event-thought","sensory-before-commit","sensory-after-commit"):
        branch=a.out/("social-"+fault+".sqlite3");shutil.copyfile(social_source,branch)
        rows0=original_rows(branch);args=packet(branch,"eye","visual","social-"+fault,"I see Rosa Brandl offer help.",appraisal={"valence":.7,"social":.5},actor="Rosa Brandl")
        call(*args,exe=a.fault,code=91,fault=fault)
        committed=fault=="sensory-after-commit"
        call("certified-quiet-inspect",branch)
        if not committed:check("social rollback "+fault,original_rows(branch)==rows0)
        call(*args,code=2 if committed else 0)
        check("social exactly once "+fault,len(table(branch,"SELECT id FROM relationship_events WHERE peer_id='rosa_brandl'"))==1)
    branch=a.out/"social-tamper.sqlite3";shutil.copyfile(social_source,branch)
    args=packet(branch,"eye","visual","social-forged","I see Rosa Brandl offer help.",appraisal={"valence":.7},actor="Rosa Brandl")
    old=sha(branch);args=list(args);args[-2]="Henry Frankenstein"
    call(*args,code=2);check("actor identity is authenticated",sha(branch)==old)
    args=packet(branch,"eye","visual","social-invalid","I see Rosa Brandl.",appraisal={"valence":.7},actor="Rosa\nBrandl")
    call(*args,code=2);check("invalid actor refuses",sha(branch)==old)
    for fault in ("sensory-concern","event-thought-context","sensory-event-thought","sensory-before-commit","sensory-after-commit"):
        branch=a.out/("emotion-"+fault+".sqlite3");shutil.copyfile(concern_source,branch)
        rows0=original_rows(branch);before=call("certified-quiet-inspect",branch)
        args=packet(branch,"eye","visual","emotion-"+fault,"I see danger near the apparatus.",appraisal={"threat":.85,"valence":-.4})
        call(*args,exe=a.fault,code=91,fault=fault)
        committed=fault=="sensory-after-commit"
        check("emotional recovery clock "+fault,call("certified-quiet-inspect",branch)["neural_tick"]==before["neural_tick"]+int(committed))
        if not committed:check("emotional rollback "+fault,original_rows(branch)==rows0)
        call(*args,code=2 if committed else 0)
        check("emotional exactly once "+fault,len(table(branch,"SELECT id FROM concerns"))==1 and len(table(branch,"SELECT id FROM thoughts WHERE trigger='event'"))==1)
    # Start reviewed weather from the last authenticated perception, then
    # the ordinary acquisition path itself drives all subsequent updates.
    from doctor_lives.canonical_affectus_weather import load_reviewed_weather
    from doctor_lives.tower_affectus import felt_words
    from dataclasses import asdict
    donor=load_reviewed_weather(a.root/"doctor_lives/data/affectus_donor")
    weather_ref=donor.Affectus(donor.AffectusConfig(seed=1842))
    weather_db=a.out/"weather.sqlite3";shutil.copyfile(native,weather_db)
    weather_start=call("certified-quiet-inspect",weather_db)
    start_mem=table(weather_db,"SELECT id FROM memories WHERE source LIKE '%:recall-peer'")[0][0]
    old=sha(weather_db)
    call("certified-weather-start",weather_db,"missing-memory",weather_start["waking_tick"],code=2)
    check("weather refuses invented source",sha(weather_db)==old)
    weather_origin=a.out/"weather-origin.sqlite3";shutil.copyfile(weather_db,weather_origin)
    got=call("certified-weather-start",weather_db,start_mem,weather_start["waking_tick"])
    check("weather starts only from admitted current percept",got["weather_tick"]==1)
    weather_after_start=call("certified-quiet-inspect",weather_db)
    check("weather initialization keeps neural and waking continuity",weather_after_start["waking_tick"]==weather_start["waking_tick"] and weather_after_start["neural_tick"]==weather_start["neural_tick"] and weather_after_start["state_revision"]==weather_start["state_revision"]+3)
    old=sha(weather_db);call("certified-weather-start",weather_db,start_mem,weather_start["waking_tick"],code=2)
    check("weather cannot be reset or replayed",sha(weather_db)==old)
    weather_resources=[]
    # Separate native branch: actual signed auditory social acquisition,
    # not a synthetic row or a change to the donor comparison.
    dialogue_db=a.out/"expression-heard-moves.sqlite3"
    shutil.copyfile(social_source,dialogue_db)
    utterances=[("Rosa Brandl","I hear Rosa Brandl say: The flask is blue. Is it sealed?"),
                ("Henry Frankenstein","I hear Henry Frankenstein say: The flask is not blue. Is it sealed?"),
                ("Rosa Brandl","I hear Rosa Brandl say: \"Is it sealed?\" I do not know.")]
    # The pre-social snapshot already contains an open danger concern.
    # Use the earlier genuine pre-concern snapshot for the lexical contrast,
    # and retain the later snapshot as a positive concern-driven control.
    assert table(concern_source,"SELECT count(*) FROM concerns WHERE status='open'")==[(0,)]
    assert table(social_source,"SELECT count(*) FROM concerns WHERE status='open'")[0][0]>0
    for attention_source,cohort,expected in ((concern_source,"quiet",[True,False,False]),
                                   (social_source,"concern",[True,True,True])):
        attention=[]
        for label,body in (("question","I hear Rosa Brandl say: Is the flask sealed?"),
                           ("statement","I hear Rosa Brandl say: The flask is sealed."),
                           ("quoted",'I hear Rosa Brandl say: "Is the flask sealed?"')):
            branch=a.out/("expression-attention-"+cohort+"-"+label+".sqlite3")
            shutil.copyfile(attention_source,branch)
            attention_packet=packet(branch,"ear","auditory","expression-attention",body,appraisal={"social":.2},actor="Rosa Brandl")
            result=call(*attention_packet)
            attention.append(result["deliberation_performed"])
            if result["deliberation_performed"]:
                thought_id="thought_"+hashlib.sha256(result["event_id"].encode()).hexdigest()[:32]
                assert table(branch,"SELECT count(*) FROM thoughts WHERE id=? AND tick=? AND trigger='event'",(thought_id,result["waking_tick"]))==[(1,)]
            intents=table(branch,"SELECT value FROM meta WHERE key=?",("expression:event-intent:"+result["event_id"],))
            if label=="question":
                assert len(intents)==1
                intent=json.loads(intents[0][0])
                assert intent["actor"]=="Rosa Brandl" and intent["event_id"]==result["event_id"]
                assert intent["tick"]==result["waking_tick"] and intent["thought_id"]==thought_id
                action=table(branch,"SELECT selected_action FROM policy_decisions WHERE id=?",(intent["policy_id"],))[0][0]
                assert intent["intent"]==("consider_reply" if action in ("approach","cooperate") else "defer")
                assert intent["status"]=="unresolved"
                assert intent["memory_id"]==result["memory_id"]
                assert intent["content_sha256"]==hashlib.sha256(body.encode()).hexdigest()
                assert intent["source"]==table(branch,"SELECT source FROM memories WHERE id=?",(result["memory_id"],))[0][0]
                moves=json.loads(table(branch,"SELECT value FROM meta WHERE key=?",("expression:heard-moves:"+result["memory_id"],))[0][0])
                assert intent["question_spans"]==[m for m in moves["spans"] if m["flags"]&1]
                assert intent["question_spans"] and all(body.encode()[m["offset"]:m["offset"]+m["length"]].rstrip().endswith(b"?") for m in intent["question_spans"])
                before_intent_replay=sha(branch)
                call(*attention_packet,code=2)
                assert sha(branch)==before_intent_replay
                assert table(branch,"SELECT value FROM meta WHERE key=?",("expression:event-intent:"+result["event_id"],))==intents
            else:
                assert not intents
        assert attention==expected,(cohort,attention)
        check("Expression question attention "+cohort,True)
    def inspect_opportunity(actor):
        before=sha(dialogue_db)
        view=call("certified-expression-opportunity",dialogue_db,actor)
        assert before==sha(dialogue_db)
        assert view["actor"]==actor and view["scope"]=="question_inspection_only"
        assert view["delivery_authority"] is False
        return view["opportunity"]
    assert inspect_opportunity("Rosa Brandl") is None
    heard=[]
    for i,(speaker,body) in enumerate(utterances):
        args=packet(dialogue_db,"ear","auditory","expression-move-"+str(i),body,appraisal={"social":.2},actor=speaker)
        got=call(*args)
        mid=got["memory_id"]
        row=table(dialogue_db,"SELECT value FROM meta WHERE key=?",("expression:heard-moves:"+mid,))
        assert len(row)==1
        move=json.loads(row[0][0]);raw=body.encode()
        assert move["actor"]==speaker and move["event_id"]==got["event_id"] and move["memory_id"]==mid
        assert move["content_sha256"]==hashlib.sha256(raw).hexdigest()
        assert move["authority"]=="lexical_only" and move["status"]=="segmented"
        assert b"".join(raw[m["offset"]:m["offset"]+m["length"]] for m in move["spans"])==raw.removeprefix(f"I hear {speaker} say: ".encode())
        assert table(dialogue_db,"SELECT text FROM memories WHERE id=?",(mid,))==[(body,)]
        if i<2:assert any(m["flags"]&1 for m in move["spans"])
        else:assert any(m["flags"]&2 for m in move["spans"])
        heard.append(mid)
        before=sha(dialogue_db)
        call(*args,code=2)
        assert sha(dialogue_db)==before
    assert len(set(heard))==3
    # A quoted question does not replace either actor's pending opportunity.
    pending=table(dialogue_db,"SELECT key,value FROM meta WHERE key LIKE 'expression:event-intent:%' ORDER BY key")
    assert len(pending)==2
    prior={json.loads(v)["actor"]:(k,json.loads(v)) for k,v in pending}
    assert all(v["status"]=="unresolved" for k,v in prior.values())
    follow_body='I hear Rosa Brandl say: “It was sealed.” Is Edith’s flask empty?'
    follow=call(*packet(dialogue_db,"ear","auditory","expression-followup",follow_body,appraisal={"social":.2},actor="Rosa Brandl"))
    old_key,old_value=prior["Rosa Brandl"]
    closed=json.loads(table(dialogue_db,"SELECT value FROM meta WHERE key=?",(old_key,))[0][0])
    assert closed==dict(old_value,status="superseded",superseded_by=follow["event_id"],resolved_tick=follow["waking_tick"])
    other_key,other_value=prior["Henry Frankenstein"]
    assert json.loads(table(dialogue_db,"SELECT value FROM meta WHERE key=?",(other_key,))[0][0])==other_value
    current=json.loads(table(dialogue_db,"SELECT value FROM meta WHERE key=?",("expression:event-intent:"+follow["event_id"],))[0][0])
    assert current["status"]=="unresolved" and current["actor"]=="Rosa Brandl"
    spans=current["question_spans"]
    assert len(spans)==1 and spans[0]["flags"]==1
    raw=follow_body.encode()
    span=spans[0]
    assert raw[span["offset"]:span["offset"]+span["length"]].decode()=="Is Edith’s flask empty?"

    direct_body='I hear Rosa Brandl say: “It was sealed.” Have you seen Dr. Vale?'
    direct_args=packet(dialogue_db,"ear","auditory","expression-followup-title",direct_body,appraisal={"social":.2},actor="Rosa Brandl")
    direct=call(*direct_args)
    direct_key="expression:event-intent:"+direct["event_id"]
    next_intent=json.loads(table(dialogue_db,"SELECT value FROM meta WHERE key=?",(direct_key,))[0][0])
    assert next_intent["actor"]=="Rosa Brandl" and next_intent["status"]=="unresolved"
    assert len(next_intent["question_spans"])==1 and next_intent["question_spans"][0]["flags"]==1
    span=next_intent["question_spans"][0]
    assert direct_body.encode()[span["offset"]:span["offset"]+span["length"]].decode()=="Have you seen Dr. Vale?"
    assert json.loads(table(dialogue_db,"SELECT value FROM meta WHERE key=?",(other_key,))[0][0])==other_value
    before=sha(dialogue_db)
    call(*direct_args,code=2)
    assert sha(dialogue_db)==before
    check("Expression unquoted follow-up with title preserves independent speaker and replay custody",True)
    # The entry point runs in fresh processes on the same sealed cartridge.
    expected=lambda row:{key:row[key] for key in ("event_id","memory_id","policy_id","tick","intent","source","content_sha256")}
    rosa=inspect_opportunity("Rosa Brandl")
    henry=inspect_opportunity("Henry Frankenstein")
    assert rosa==dict(expected(next_intent),questions=["Have you seen Dr. Vale?"])
    assert henry==dict(expected(other_value),questions=[
        utterances[1][1].encode()[span["offset"]:span["offset"]+span["length"]].decode()
        for span in other_value["question_spans"]])
    assert inspect_opportunity("rosa brandl") is None
    assert inspect_opportunity("Edith Vale") is None
    assert inspect_opportunity("Rosa Brandl")==rosa
    records=dict(rosa=rosa,henry=henry,unknown=None,case_variant=None,empty_before_ingress=True,
                 unchanged_cartridge=True,delivery_authority=False)
    (a.out/"expression-opportunity.json").write_text(json.dumps(records,indent=2)+"\n")
    check("native question inspection reads only the selected actor after cold reopen",True)
    check("actor-specific question opportunity replacement preserves other speakers and historical custody",True)
    check("authenticated auditory dialogue moves preserve conflicting actor testimony and exact bytes",True)
    # A restart and unrelated genuine waking work must not silently consume
    # a visitor question. Identical words are not identical conversational acts.
    resume_db=a.out/"expression-resume.sqlite3"
    shutil.copyfile(dialogue_db,resume_db)
    def resume_view(speaker):
        before=sha(resume_db)
        view=call("certified-expression-opportunity",resume_db,speaker)
        assert sha(resume_db)==before and view["delivery_authority"] is False
        return view["opportunity"]
    original={speaker:resume_view(speaker) for speaker in ("Rosa Brandl","Henry Frankenstein")}
    before=call("certified-quiet-inspect",resume_db)["waking_tick"]
    initial_resume=sha(resume_db)
    call("certified-heartbeat",resume_db,"expression-resume-quiet-control",before,code=2)
    assert sha(resume_db)==initial_resume
    wakes=[]
    for i in range(3):
        step=call("certified-live-run",resume_db,f"expression-resume-wake-{i}",before+i,1)
        assert step["completed"]==1 and step["requested_end_tick"]==before+i+1
        assert step["quiet_ticks"]+step["deliberative_ticks"]==1 and not step["motor_authority"]
        wakes.append(step)
        assert {speaker:resume_view(speaker) for speaker in original}==original
    distractor=call(*packet(resume_db,"eye","visual","expression-resume-distractor",
                            "I see a folded newspaper on a table."))
    assert {speaker:resume_view(speaker) for speaker in original}==original
    prior_emissions=table(resume_db,"SELECT count(*) FROM events WHERE source LIKE 'local-emission:%'")
    same=call(*packet(resume_db,"ear","auditory","expression-resume-same-words",
                      "I hear Henry Frankenstein say: Have you seen Dr. Vale?",
                      appraisal={"social":.2},actor="Henry Frankenstein"))
    after={speaker:resume_view(speaker) for speaker in original}
    assert after["Rosa Brandl"]==original["Rosa Brandl"]
    assert after["Henry Frankenstein"]["event_id"]==same["event_id"]
    assert after["Henry Frankenstein"]["questions"]==after["Rosa Brandl"]["questions"]
    assert after["Henry Frankenstein"]["event_id"]!=after["Rosa Brandl"]["event_id"]
    assert table(resume_db,"SELECT count(*) FROM events WHERE source LIKE 'local-emission:%'")==prior_emissions
    (a.out/"expression-resume.json").write_text(json.dumps(dict(
        scope="certified_lab_operator_fixture",before=original,after=after,wakes=wakes, quiet_only_control_refused_without_mutation=True,
        intervening_visual_event=distractor["event_id"],new_local_emission_events=0,delivery_authority=False
    ),indent=2)+"\n")
    check("pending speaker questions survive cold native wakes and unrelated visual acquisition",True)
    check("identical wording from another speaker retains independent pending opportunities",True)
    wrapper_results={}
    for label,body,expected in (
      ("utf8","I hear Rosa Brandl say: Où est l’étui?","Où est l’étui?"),
      ("near_match","I hear a bell. Is Edith’s flask empty?","Is Edith’s flask empty?"),
    ):
        scratch=a.out/f"expression-wrapper-{label}.sqlite3"
        shutil.copyfile(dialogue_db,scratch)
        args=packet(scratch,"ear","auditory",f"expression-wrapper-{label}",body,
                    appraisal={"social":.2},actor="Rosa Brandl")
        receipt=call(*args)
        cold=sha(scratch)
        view=call("certified-expression-opportunity",scratch,"Rosa Brandl")
        assert sha(scratch)==cold and not view["delivery_authority"]
        assert view["opportunity"]["questions"]==[expected]
        assert view["opportunity"]["content_sha256"]==hashlib.sha256(body.encode()).hexdigest()
        assert table(scratch,"SELECT text FROM memories WHERE id=?",(receipt["memory_id"],))==[(body,)]
        row=json.loads(table(scratch,"SELECT value FROM meta WHERE key=?",("expression:heard-moves:"+receipt["memory_id"],))[0][0])
        at=len("I hear Rosa Brandl say: ".encode()) if label=="utf8" else 0
        assert row["spans"][0]["offset"]==at
        call(*args,code=2)
        assert sha(scratch)==cold
        wrapper_results[label]=dict(raw=body,view=view,spans=row["spans"])
        check("certified question wrapper "+label,True)
    (a.out/"expression-wrapper.json").write_text(json.dumps(wrapper_results,indent=2,ensure_ascii=False)+"\n")
    # Connect the actual written sink and certified self-hearing to a
    # cartridge with two pending questions. This is deliberately a host
    # supplied fixture reply, not native language realization.
    reply_results={}
    for label,words in (
      ("unrelated","I shall return to the apparatus."),
      ("addressed","Rosa, I cannot say whether I have seen Dr. Vale."),
      ("bound","Rosa, I cannot say whether I have seen Dr. Vale."),
      ("stale","Rosa, I cannot say whether I have seen Dr. Vale."),
    ):
        target=a.out/f"expression-reply-{label}.sqlite3"
        shutil.copyfile(resume_db,target)
        reply_dir=a.out/f"expression-reply-{label}"
        reply_dir.mkdir()
        transcript=reply_dir/"spoken.txt"
        delivery=f"visitor-reply-{label}"
        if label=="bound":
            delivery="lab-reply:"+after["Rosa Brandl"]["event_id"]
        elif label=="stale":
            delivery="lab-reply:"+prior["Rosa Brandl"][1]["event_id"]
        clocks=call("certified-quiet-inspect",target)
        def reply_sink(text,key):
            assert (text,key)==(words,delivery)
            with transcript.open("xb") as f:
                f.write(text.encode());f.flush();os.fsync(f.fileno())
            return SpeechSinkAck(key,"trusted-local-test-sink",hashlib.sha256(transcript.read_bytes()).hexdigest())
        with SpeechEmissionJournal(reply_dir) as journal:
            journal.prepare(delivery,words,before_tick=clocks["waking_tick"],before_neural_tick=clocks["neural_tick"])
            journal.emit_once(delivery,reply_sink)
        jpath=reply_dir/"speech_emission.sqlite3"
        digest=call("speech-source-digest",jpath)["journal_sha256"]
        call("certified-speech-import",target,jpath,digest)
        before_ack=sha(target)
        if label=="bound":
            call("certified-hear-ack",target,delivery,exe=a.fault,code=91,fault="hearing-before-commit")
            call("certified-quiet-inspect",target)
            assert sha(target)==before_ack
        received=call("certified-hear-ack",target,delivery)
        assert transcript.read_bytes()==words.encode()
        cold=sha(target)
        assert call("certified-hear-ack",target,delivery)==dict(received,replayed=True)
        heard=table(target,"SELECT id,text FROM memories WHERE source=?",("local-emission:"+delivery,))
        assert len(heard)==1 and heard[0][0]==received["memory_id"] and words in heard[0][1]
        still={actor:call("certified-expression-opportunity",target,actor)["opportunity"] for actor in after}
        assert sha(target)==cold
        closed=None
        if label=="bound":
            assert still==dict(after,**{"Rosa Brandl":None})
            closed=json.loads(table(target,"SELECT value FROM meta WHERE key=?",("expression:event-intent:"+after["Rosa Brandl"]["event_id"],))[0][0])
            assert closed["status"]=="linked_delivery" and closed["delivery_event_id"]==received["event_id"]
            assert closed["delivery_memory_id"]==received["memory_id"] and closed["delivery_key"]==delivery
            assert closed["delivery_sha256"]==hashlib.sha256(transcript.read_bytes()).hexdigest()
        else:
            assert still==after
        reply_results[label]=dict(durable_sink_text=words,delivery_key=delivery,
            cold_replay_exact=True,owned_hearing=received,pending=still,linked_delivery=closed)
        check("native written reply binding: "+label,True)
    (a.out/"expression-reply-receipt.json").write_text(json.dumps(reply_results,indent=2)+"\n")
    # Two identical recall prompts starting from different sourced visitor
    # questions must produce different words without mutating either state.
    recall_results={}
    for speaker,previous in (("Rosa Brandl","Have you seen Dr. Vale?"),
                             ("Henry Frankenstein","Is it sealed?"),
                             ("Edith Vale",None)):
        target=a.out/f"expression-recall-{speaker.split()[0]}.sqlite3"
        shutil.copyfile(dialogue_db,target)
        assert call("certified-lab-recall-reply",target,speaker)["proposal"] is None
        result=call(*packet(target,"ear","auditory",f"expression-recall-{speaker.split()[0]}",
                            f"I hear {speaker} say: What did I ask you before?",
                            appraisal={"social":.2},actor=speaker))
        saved=sha(target)
        got=call("certified-lab-recall-reply",target,speaker)
        assert not got["delivery_authority"] and sha(target)==saved
        if previous is None:
            assert got["proposal"] is None
        else:
            proposal=got["proposal"]
            assert proposal["text"]==f"You asked, “{previous}”"
            assert proposal["question_event_id"]==result["event_id"]
            assert proposal["delivery_key"]=="lab-reply:"+result["event_id"]
            assert proposal["source_event_id"]==({"Rosa Brandl":rosa,"Henry Frankenstein":henry}[speaker]["event_id"])
            for other in ("Rosa Brandl","Henry Frankenstein","Edith Vale"):
                if other!=speaker:
                    assert call("certified-lab-recall-reply",target,other)["proposal"] is None
        assert sha(target)==saved
        recall_results[speaker]=got
        check("native reply reflects only the requesting speaker's sourced prior question: "+speaker,True)
        if speaker=="Rosa Brandl":
            output=a.out/"expression-native-reply"
            output.mkdir()
            written=output/"spoken.txt"
            clocks=call("certified-quiet-inspect",target)
            key,words=proposal["delivery_key"],proposal["text"]
            def candidate_sink(text,delivery):
                assert (text,delivery)==(words,key)
                with written.open("xb") as f:
                    f.write(text.encode());f.flush();os.fsync(f.fileno())
                return SpeechSinkAck(key,"trusted-local-test-sink",hashlib.sha256(written.read_bytes()).hexdigest())
            with SpeechEmissionJournal(output) as journal:
                journal.prepare(key,words,before_tick=clocks["waking_tick"],before_neural_tick=clocks["neural_tick"])
                journal.emit_once(key,candidate_sink)
            jpath=output/"speech_emission.sqlite3"
            call("certified-speech-import",target,jpath,call("speech-source-digest",jpath)["journal_sha256"])
            ack=call("certified-hear-ack",target,key)
            frozen=sha(target)
            assert written.read_text()==words
            assert call("certified-hear-ack",target,key)==dict(ack,replayed=True)
            assert call("certified-expression-opportunity",target,"Rosa Brandl")["opportunity"] is None
            assert call("certified-expression-opportunity",target,"Henry Frankenstein")["opportunity"]==henry
            assert sha(target)==frozen
            recall_results["sink"]=dict(text=words,receipt=ack,immutable_retry=True)
            check("native sourced reply is delivered and linked on lab host authorization",True)
            # Same prompt on the same cartridge, but only Rosa has a matched
            # actual outgoing receipt. Henry must not see her correspondence.
            checks_repeat={}
            for actor in ("Rosa Brandl","Henry Frankenstein"):
                repeat=a.out/f"expression-repeat-{actor.split()[0]}.sqlite3"
                shutil.copyfile(target,repeat)
                ask=call(*packet(repeat,"ear","auditory",f"expression-repeat-{actor.split()[0]}",
                                 f"I hear {actor} say: What did you just say to me?",
                                 appraisal={"social":.2},actor=actor))
                pinned=sha(repeat)
                preview=call("certified-lab-recall-reply",repeat,actor)
                assert not preview["delivery_authority"] and sha(repeat)==pinned
                if actor=="Rosa Brandl":
                    assert preview["proposal"]==dict(question_event_id=ask["event_id"],
                        source_event_id=ack["event_id"],source_memory_id=ack["memory_id"],
                        delivery_key="lab-reply:"+ask["event_id"],text="I said, "+words)
                else:
                    assert preview["proposal"] is None
                checks_repeat[actor]=preview
                check("native reply recall honors the actual delivery recipient: "+actor,True)
            recall_results["delivered_recall"]=checks_repeat
    (a.out/"expression-recall-proposals.json").write_text(json.dumps(recall_results,indent=2)+"\n")
    # Exercise the separate operator-facing stdin entry point across cold
    # calls, rather than passing fixture packets straight to the native CLI.
    console_db=a.out/"expression-console.sqlite3"
    shutil.copyfile(social_source,console_db)
    console_key=a.out/"expression-console.key"
    console_key.write_bytes(bytes.fromhex("22"*32))
    console_key.chmod(0o600)
    def console(actor,words,key=console_key,*,db=console_db):
        return subprocess.run([sys.executable, str(a.console_script), "--db",str(db),
            "--exe",str(a.exe),"--actor",actor,"--source","ear","--keyfile",str(key)],
            input=(words+"\n").encode(),capture_output=True,timeout=60)
    input_turns=[("Rosa Brandl","Where is Edith’s flask?"),("Henry Frankenstein","Is the kettle cold?"),
                 ("Rosa Brandl","What did I ask you before?"),("Henry Frankenstein","What did I ask you before?"),
                 ("Rosa Brandl","I hear a bell."),("Edith Vale","What did I ask you before?")]
    console_rows=[]
    for actor,words in input_turns:
        p=console(actor,words)
        assert p.returncode==0,p.stderr.decode()
        row=json.loads(p.stdout)
        assert row["actor"]==actor and not row["delivery_authority"]
        text=table(console_db,"SELECT text FROM memories WHERE id=?",(row["ingress"]["memory_id"],))
        assert text==[(f"I hear {actor} say: {words}",)]
        console_rows.append(row)
    assert [r["proposal"]["text"] if r["proposal"] else None for r in console_rows]==[
        None,None,"You asked, “Where is Edith’s flask?”","You asked, “Is the kettle cold?”",None,None]
    wrong=a.out/"expression-console-unenrolled.key";wrong.write_bytes(b"?"*32);wrong.chmod(0o600)
    before=sha(console_db)
    assert console("Rosa Brandl","What did I ask you before?",wrong).returncode==2 and sha(console_db)==before
    assert console("Rosa Brandl","First.\nSecond.").returncode==2 and sha(console_db)==before
    (a.out/"expression-console-turns.json").write_text(json.dumps(console_rows,indent=2,ensure_ascii=False)+"\n")
    check("cold terminal turns use each visitor’s input and decline unrelated lines",True)
    check("terminal rejects unenrolled key and multiline input without mutation",True)
    # Approval stays separate from visitor intake. Both actors have pending
    # custody; a third actor has no sourced reply.
    chosen = console_rows[3]
    out = a.out / "explicit-terminal-delivery"
    def approve(actor, event, digest, directory=out, *, db=console_db):
        return subprocess.run([sys.executable, str(a.delivery_script),
            "--db", str(db), "--exe", str(a.exe), "--actor", actor,
            "--event", event, "--sha256", digest, "--output", str(directory)],
            capture_output=True, timeout=60)
    event, expected = chosen["proposal"]["question_event_id"], chosen["proposal_sha256"]
    prior = sha(console_db)
    for actor, event_id, digest in [
            ("Rosa Brandl", event, expected),
            ("Henry Frankenstein", "evt_"+"0"*32, expected),
            ("Henry Frankenstein", event, "0"*64)]:
        assert approve(actor, event_id, digest).returncode == 2
        assert not out.exists() and sha(console_db) == prior
    check("wrong actor, stale event and wrong text approval leave no output or mutation", True)
    rosa_pending = call("certified-expression-opportunity", console_db, "Rosa Brandl")
    assert rosa_pending["opportunity"] is not None
    result = approve("Henry Frankenstein", event, expected)
    assert result.returncode == 0, result.stderr.decode()
    approved = json.loads(result.stdout)
    assert (out/"spoken.txt").read_bytes() == chosen["proposal"]["text"].encode()
    assert call("certified-expression-opportunity", console_db, "Henry Frankenstein")["opportunity"] is None
    assert call("certified-expression-opportunity", console_db, "Rosa Brandl") == rosa_pending
    check("explicit terminal approval writes native bytes and closes only Henry custody", True)
    frozen, written = sha(console_db), sha(out/"spoken.txt")
    assert approve("Henry Frankenstein", event, expected).returncode == 2
    another = a.out / "duplicate-terminal-delivery"
    assert approve("Henry Frankenstein", event, expected, another).returncode == 2
    assert sha(console_db) == frozen and sha(out/"spoken.txt") == written and not another.exists()
    check("cold reapproval neither rewrites nor creates second output", True)
    (a.out/"expression-console-approved.json").write_text(json.dumps(approved, indent=2)+"\n")
    # One saved cartridge, an interleaved interruption, and two real local
    # deliveries. Each command is a newly started process.
    asks = {}
    for actor in ("Rosa Brandl", "Henry Frankenstein"):
        p = console(actor, "What did you just say to me?")
        assert p.returncode == 0, p.stderr.decode()
        asks[actor] = json.loads(p.stdout)
    rosa = asks["Rosa Brandl"]
    henry = asks["Henry Frankenstein"]
    assert rosa["proposal"] is None and rosa["proposal_sha256"] is None
    assert henry["proposal"]["source_event_id"] == approved["receipt"]["event_id"]
    assert henry["proposal"]["source_memory_id"] == approved["receipt"]["memory_id"]
    assert henry["proposal"]["text"] == "I said, " + (out/"spoken.txt").read_text()
    assert henry["proposal"]["question_event_id"] == henry["ingress"]["event_id"]
    check("cold identical follow-ups distinguish actual reply recipient after interruption", True)
    rosa_waiting = call("certified-expression-opportunity", console_db, "Rosa Brandl")
    assert rosa_waiting["opportunity"]["event_id"] == rosa["ingress"]["event_id"]
    repeat_out = a.out/"explicit-terminal-follow-up"
    p = approve("Henry Frankenstein", henry["proposal"]["question_event_id"],
                henry["proposal_sha256"], repeat_out)
    assert p.returncode == 0, p.stderr.decode()
    following = json.loads(p.stdout)
    assert (repeat_out/"spoken.txt").read_bytes() == henry["proposal"]["text"].encode()
    assert sha(out/"spoken.txt") == written
    assert following["receipt"]["event_id"] != approved["receipt"]["event_id"]
    assert table(console_db,"SELECT delivery_key FROM emissions ORDER BY rowid")==[(approved["delivery_key"],),(following["delivery_key"],)]
    assert call("certified-expression-opportunity", console_db, "Rosa Brandl") == rosa_waiting
    assert call("certified-expression-opportunity", console_db, "Henry Frankenstein")["opportunity"] is None
    check("second local delivery uses first spoken receipt without resolving wrong speaker", True)
    frozen = sha(console_db)
    second_journal = repeat_out/"speech_emission.sqlite3"
    journal_digest = call("speech-source-digest", second_journal)["journal_sha256"]
    call("certified-lab-file-import",console_db,second_journal,journal_digest,following["delivery_key"],code=2)
    assert sha(console_db)==frozen
    check("native lab import refuses a used receipt without rewriting the cartridge", True)
    report = dict(first_delivery=approved, first_text=(out/"spoken.txt").read_text(),
                  queries=[dict(actor=actor, question=asks[actor]["ingress"]["event_id"],
                                proposal=asks[actor]["proposal"]) for actor in asks],
                  follow_up_delivery=following, follow_up_text=(repeat_out/"spoken.txt").read_text(),
                  other_speaker_pending=rosa_waiting["opportunity"]["event_id"])
    (a.out/"expression-console-follow-up.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    # Each phrasing starts from matched evidence. Politeness and ASCII case
    # are allowed; quotation or asking what was said to somebody else is not.
    cases = [
        ("Henry Frankenstein", "Would you repeat what you just said to me?", "delivered"),
        ("Henry Frankenstein", "would you repeat what you just said to me?", "delivered"),
        ("Rosa Brandl", "Would you repeat what you just said to me?", None),
        ("Henry Frankenstein", "Would you repeat what you just said to Rosa?", None),
        ("Henry Frankenstein", "Rosa asked, “Would you repeat what you just said to me?”", None),
    ]
    variants = []
    for idx,(actor,line,expected_kind) in enumerate(cases):
        fork=a.out/f"expression-variant-{idx}.sqlite3"
        shutil.copyfile(console_db,fork)
        p=console(actor,line,db=fork)
        assert p.returncode==0,p.stderr.decode()
        proposal=json.loads(p.stdout)["proposal"]
        if expected_kind:
            assert proposal["source_event_id"]==following["receipt"]["event_id"]
            assert proposal["text"]==(repeat_out/"spoken.txt").read_text()
        else:
            assert proposal is None,(actor,line,proposal)
        variants.append(dict(actor=actor,line=line,proposal=proposal))
        check("bounded delivered callback wording: "+str(idx),True)
    own=a.out/"expression-variant-own.sqlite3"
    shutil.copyfile(social_source,own)
    p=console("Rosa Brandl","Where is Edith’s flask?",db=own)
    assert p.returncode==0,p.stderr.decode()
    prior_own=json.loads(p.stdout)["ingress"]["event_id"]
    p=console("Rosa Brandl","What was my previous question?",db=own)
    assert p.returncode==0,p.stderr.decode()
    proposal=json.loads(p.stdout)["proposal"]
    assert proposal["source_event_id"]==prior_own
    assert proposal["text"]=="You asked, “Where is Edith’s flask?”"
    variants.append(dict(actor="Rosa Brandl",line="What was my previous question?",proposal=proposal))
    check("bounded previous question wording uses the speaker's own question",True)
    (a.out/"expression-console-phrasing.json").write_text(json.dumps(variants,indent=2,ensure_ascii=False)+"\n")
    # Each accepted callback cites the newest actual receipt, not a cached
    # first reply. Presentation must stabilize without altering the receipt.
    fixed_text = (repeat_out/"spoken.txt").read_text()
    previous = following["receipt"]
    written_receipts = []
    for idx, ask in enumerate(("Would you repeat what you just said to me?",
                               "What did you just say to me?",
                               "Would you repeat what you just said to me?")):
        p = console("Henry Frankenstein", ask)
        assert p.returncode == 0, p.stderr.decode()
        row = json.loads(p.stdout)
        proposal = row["proposal"]
        assert proposal["source_event_id"] == previous["event_id"]
        assert proposal["source_memory_id"] == previous["memory_id"]
        assert proposal["text"] == fixed_text and fixed_text.startswith("I said, You asked")
        dest = a.out/f"expression-stable-delivery-{idx}"
        p = approve("Henry Frankenstein", proposal["question_event_id"], row["proposal_sha256"], dest)
        assert p.returncode == 0, p.stderr.decode()
        assert (dest/"spoken.txt").read_bytes() == fixed_text.encode()
        assert call("certified-expression-opportunity", console_db, "Rosa Brandl") == rosa_waiting
        previous = json.loads(p.stdout)["receipt"]
        written_receipts.append(dict(ask=ask, proposal=proposal, receipt=previous))
        check("delivered repetition preserves words and advances the source receipt: "+str(idx), True)
    assert table(console_db,"SELECT count(*) FROM emissions")==[(5,)]
    assert sha(out/"spoken.txt") == written and (repeat_out/"spoken.txt").read_text() == fixed_text
    (a.out/"expression-console-stable-repeat.json").write_text(json.dumps(
        dict(stable_text=fixed_text, initial_reply_receipt=following["receipt"], repeats=written_receipts,
             other_speaker_pending=rosa_waiting["opportunity"]["event_id"], preserved_receipts=5),
        indent=2,ensure_ascii=False)+"\n")
    # Paired evidence, not merely a positive speaker versus a silent control.
    # Both independently get callbacks on the same saved cartridge.
    paired_db = a.out/"expression-paired-conversation.sqlite3"
    shutil.copyfile(social_source, paired_db)
    speakers = {"Henry Frankenstein": "Is the kettle cold?",
                "Rosa Brandl": "Where is Edith’s flask?"}
    paired_log = []
    def paired_input(actor, line):
        r = console(actor, line, db=paired_db)
        assert r.returncode == 0, r.stderr.decode()
        row = json.loads(r.stdout)
        paired_log.append(dict(actor=actor, input=line, event_id=row["ingress"]["event_id"],
                               proposal=row["proposal"]))
        return row
    def paired_delivery(actor, row):
        proposal = row["proposal"]
        dest = a.out/f"expression-paired-output-{len(paired_log)}"
        r = approve(actor, proposal["question_event_id"], row["proposal_sha256"], dest, db=paired_db)
        assert r.returncode == 0, r.stderr.decode()
        result = json.loads(r.stdout)
        assert (dest/"spoken.txt").read_bytes() == proposal["text"].encode()
        paired_log[-1].update(written=(dest/"spoken.txt").read_text(), delivery=result)
        return result
    originals = {actor: paired_input(actor, words)["ingress"]["event_id"]
                 for actor,words in speakers.items()}
    first = {}
    for actor, words in speakers.items():
        row = paired_input(actor, "What was my previous question?")
        assert row["proposal"]["source_event_id"] == originals[actor]
        assert row["proposal"]["text"] == f"You asked, “{words}”"
        first[actor] = paired_delivery(actor, row)
        check("paired visitor gets actual local reply to their own first question: "+actor,True)
    for actor, words in speakers.items():
        row = paired_input(actor, "Would you repeat what you just said to me?")
        origin = first[actor]["receipt"]
        assert row["proposal"]["source_event_id"] == origin["event_id"]
        assert row["proposal"]["source_memory_id"] == origin["memory_id"]
        assert row["proposal"]["text"] == f"I said, You asked, “{words}”"
        paired_delivery(actor,row)
        check("paired visitor repeats only their own delivery after the other speaker: "+actor,True)
    assert table(paired_db,"SELECT delivery_key FROM emissions ORDER BY rowid")==[
        (row["delivery"]["delivery_key"],) for row in paired_log if "delivery" in row]
    assert all(call("certified-expression-opportunity",paired_db,actor)["opportunity"] is None
               for actor in speakers)
    check("shared cartridge retains all four paired reply receipts without leaving answered questions pending",True)
    (a.out/"expression-paired-conversation.json").write_text(json.dumps(
        paired_log,indent=2,ensure_ascii=False)+"\n")
    def compare_weather(path,mid,wt,actor,valence,*,reference=None,packet_override=None):
        model=reference if reference is not None else weather_ref
        source=table(path,"SELECT source FROM memories WHERE id=?",(mid,))[0][0]
        drivers=(donor.DriverEvent("social_feedback",valence,source),) if actor and valence else ()
        if packet_override is not None:drivers=tuple(donor.DriverEvent(kind,value,source) for kind,value in packet_override)
        model.step(wt,drivers)
        snap=model.snapshot()
        state=json.loads(table(path,"SELECT value FROM meta WHERE key='six_organ_canonical_weather_v1'")[0][0])
        assert state["schema"]=="pretorius.canonical-affectus-weather.native.v1"
        assert state["last_tick"]==wt and state["event_seq"]==snap["event_seq"]
        for name,keys in (("state",donor.DIMS),("sensitivity",donor.DRIVER_KINDS),("opponent",donor.DRIVER_KINDS)):
            np.testing.assert_allclose([float(v) for v in state[name]],[snap[name][k] for k in keys],rtol=0,atol=1e-12)
        np.testing.assert_allclose([[float(v) for v in row] for row in state["trajectory"]],[[row[k] for k in donor.DIMS] for row in snap["trajectory"]],rtol=0,atol=1e-12)
        assert state["rng_state"][:2]==snap["rng_state"][:2] and state["rng_state"][2] is None
        row=table(path,"SELECT waking_tick,memory_id,driver_json,report_json FROM minimus_affectus_events WHERE weather_tick=?",(wt,))[0]
        receipt=json.loads(row[2]);report=json.loads(row[3])
        assert row[0]==state["cursor"] and row[1]==mid and len(receipt)==len(drivers)
        if drivers:
            for actual,expected in zip(receipt,snap["receipts"][-len(drivers):]):
                assert actual==dict(kind=expected["driver_kind"],magnitude=expected["magnitude"],sensitivity=expected["sensitivity"],state_after=[v for _,v in expected["state_after"]])
        felt=model.emit_interoception(wt,"fixture")
        assert report["felt"]==felt.value and report["confidence"]==felt.confidence and report["modulation"]==list(asdict(model.modulation()).values())
        with contextlib.closing(sqlite3.connect(path)) as db:
            db.row_factory=sqlite3.Row;hist=verify_subject_history(db)
        entry=next(e for e in hist if e["key"]==ip.RECORD+"affect:"+mid)
        assert entry["phase"]=="affect" and entry["tick"]==state["cursor"]
        assert [x["text"] for x in entry["content"]]==list(felt_words(felt.value))
        assert all(x["organ"]=="Affectus" and x["mode"]=="feeling" and x["source_refs"]==[mid] and x["attribution"]=="unknown" for x in entry["content"])
        check("reviewed weather trajectory, RNG, receipt and felt history "+str(wt),True)
    compare_weather(weather_db,start_mem,1,None,0.)
    for i,valence in enumerate([.8]*6+[-.9]*4+[0.]*5+[.5]*3,2):
        actor="Rosa Brandl" if valence else None
        percept="I see Rosa Brandl offer a book." if valence>0 else "I hear Rosa Brandl reproach me." if valence<0 else "I hear the clock tick."
        before=call("certified-quiet-inspect",weather_db);resource=a.out/f"weather-{i}.resource"
        args=packet(weather_db,"eye","visual",f"weather-{i}",percept,appraisal={"valence":valence} if actor else None,actor=actor)
        prior_mod=weather_ref.modulation()
        got=call(*args,resource=resource);rss,wall=resource.read_text().split()
        audit=got["policy_projection"]["state_pressure"]["lab_experiment_weather"]
        audit_equal(audit,dict(modulation_consumed=["exploration_bias","decay_multiplier"],exploration_delta=.05*prior_mod.exploration_bias,relative_memory_retention=prior_mod.decay_multiplier,not_subject_visible=True),"weather.event")
        check("weather actually participates in event thought "+str(i),True)
        weather_resources.append(dict(rss_kib=int(rss),wall_seconds=float(wall)))
        compare_weather(weather_db,got["memory_id"],i,actor,valence)
        after=call("certified-quiet-inspect",weather_db)
        check("ordinary experience advances both weather and recurrent life "+str(i),after["waking_tick"]==before["waking_tick"]+1 and after["neural_tick"]==before["neural_tick"]+1 and after["state_revision"]==before["state_revision"]+8+int(actor is not None))
    # Actual original Noesis and retention wrapper on the exact owned state,
    # substituting only the verified recurrent prior.
    from doctor_lives.lab_six_organ_session import original_noesis_weather
    snapshot=a.out/"weather-oracle-snapshot.sqlite3";shutil.copyfile(weather_db,snapshot)
    query_mem=got["memory_id"]
    query=table(weather_db,"SELECT text FROM memories WHERE id=?",(query_mem,))[0][0]
    before_bytes=sha(weather_db)
    preview=call("certified-weather-preview",weather_db,query_mem)
    check("weather cognitive preview is read-only",sha(weather_db)==before_bytes)
    state=call("certified-quiet-inspect",weather_db)
    with patch.object(ref.store,"path",snapshot),patch.object(ref.neural,"action_scores",return_value=state["abstract_tendencies"]):
        organ=SimpleNamespace(_port=SimpleNamespace(brain=ref))
        for label,context in (("baseline",contextlib.nullcontext()),("coupled",original_noesis_weather(organ,weather_ref.modulation()))):
            with context:
                direct,ranked=ref._ranked_memory_sets(48,query=query,audit=False)
                base,scores,audit=ref._state_policy_scores(ranked,decision_text=query,direct_history_ranked=direct)
            result=preview[label]
            audit_equal(result["base_action_scores"],base,label+".weather.base")
            audit_equal(result["action_scores"],scores,label+".weather.scores")
            audit=json.loads(json.dumps(audit))
            audit_equal(result["state_pressure"],audit,label+".weather.audit")
            assert result["selected_action"]==max(scores,key=scores.get)
            for field,rows in (("direct_memory_scores",direct),("ranked_memory_scores",ranked)):
                expected=[(row["id"],score) for score,row in rows]
                got_scores=result[field]
                assert [row[0] for row in got_scores]==[row[0] for row in expected]
                np.testing.assert_allclose([row[1] for row in got_scores],[row[1] for row in expected],rtol=0,atol=2e-12)
            check("actual original weather policy and ranked retrieval "+label,True)
    check("weather changes actual policy and memory weighting",preview["coupled"]["action_scores"]!=preview["baseline"]["action_scores"] and preview["coupled"]["direct_memory_scores"]!=preview["baseline"]["direct_memory_scores"])
    check("bounded weather trajectory and durable receipt history",len(table(weather_db,"SELECT weather_tick FROM minimus_affectus_events"))==19 and len(json.loads(table(weather_db,"SELECT value FROM meta WHERE key='six_organ_canonical_weather_v1'")[0][0])["trajectory"])==8)
    for fault in ("weather-receipt","weather-admitted","weather-before-commit","weather-after-commit"):
        branch=a.out/("weather-start-"+fault+".sqlite3");shutil.copyfile(weather_origin,branch)
        rows0=original_rows(branch)
        call("certified-weather-start",branch,start_mem,weather_start["waking_tick"],exe=a.fault,code=91,fault=fault)
        committed=fault=="weather-after-commit"
        call("certified-quiet-inspect",branch)
        if not committed:check("weather initialization rollback "+fault,original_rows(branch)==rows0)
        call("certified-weather-start",branch,start_mem,weather_start["waking_tick"],code=2 if committed else 0)
        check("weather initialization exactly once "+fault,len(table(branch,"SELECT weather_tick FROM minimus_affectus_events"))==1)
    for fault in ("weather-receipt","weather-admitted","sensory-before-commit","sensory-after-commit"):
        branch=a.out/("weather-life-"+fault+".sqlite3");shutil.copyfile(weather_db,branch)
        rows0=original_rows(branch);args=packet(branch,"eye","visual","weather-life-"+fault,"I hear Rosa Brandl speak.",appraisal={"valence":.8},actor="Rosa Brandl")
        call(*args,exe=a.fault,code=91,fault=fault)
        committed=fault=="sensory-after-commit"
        call("certified-quiet-inspect",branch)
        if not committed:check("weather acquisition rollback "+fault,original_rows(branch)==rows0 and len(table(branch,"SELECT weather_tick FROM minimus_affectus_events"))==19)
        call(*args,code=2 if committed else 0)
        check("weather acquisition exactly once "+fault,len(table(branch,"SELECT weather_tick FROM minimus_affectus_events"))==20)
    # Exercise ordered multi-driver persistence in the same canonical writer,
    # using a controlled packet on a genuine admitted laboratory memory.
    # Production executable cannot select this synthetic test-only packet.
    pair=[("goal_progress",.6),("social_feedback",.25)]
    for label,fault in [("normal",None),("rollback","weather-receipt"),("after-commit","weather-after-commit")]:
        branch=a.out/("weather-pair-"+label+".sqlite3");shutil.copyfile(weather_origin,branch)
        old=sha(branch)
        args=("certified-weather-start",branch,start_mem,weather_start["waking_tick"])
        if fault:
            call(*args,exe=a.fault,weather_pair=True,fault=fault,code=91)
            call("certified-quiet-inspect",branch)
            if label=="rollback":
                check("ordered weather pair rolls back atomically",sha(branch)==old)
            else:
                call(*args,exe=a.fault,weather_pair=True,code=2)
        if label!="after-commit":call(*args,exe=a.fault,weather_pair=True)
        compare_weather(branch,start_mem,1,None,0.,reference=donor.Affectus(donor.AffectusConfig(seed=1842)),packet_override=pair)
        check("ordered weather pair exactly once "+label,len(table(branch,"SELECT weather_tick FROM minimus_affectus_events"))==1)
    branch=a.out/"weather-pair-production.sqlite3";shutil.copyfile(weather_origin,branch)
    call("certified-weather-start",branch,start_mem,weather_start["waking_tick"],weather_pair=True)
    compare_weather(branch,start_mem,1,None,0.,reference=donor.Affectus(donor.AffectusConfig(seed=1842)))
    check("production ignores synthetic weather pair switch",True)
    check("actual owned needs, history and relationship pressure",{"needs","history","relationships"}<=family_activated)
    check("learned weights changed",not np.array_equal(arrays["w"],decode(pack.read_bytes())[2]["w"]))
    before=sha(native);args=packet(native,"eye","visual","forged","I see a red flask.","0"*64);call(*args,code=2);check("forged sensory token refused",sha(native)==before)
    for fault in ("sensory-acquired","sensory-policy-projected","sensory-neural-written","sensory-before-commit","sensory-after-commit"):
        path=a.out/(fault+".sqlite3");shutil.copyfile(initial,path)
        args=packet(path,"eye","visual",fault,"I see a glass flask.")
        call(*args,exe=a.fault,code=91,fault=fault)
        committed=fault=="sensory-after-commit"
        check("sensory restart "+fault,call("certified-quiet-inspect",path)["neural_tick"]==int(committed))
        call(*args,code=2 if committed else 0)
        check("sensory exactly once "+fault,len(table(path,"SELECT id FROM events WHERE source=?",("laboratory-home:sensory:visual:eye:"+fault,)))==1)
    check("source unchanged",sha(source)==source_bytes and sha(pack)==pack_bytes)
    for fault in ("heartbeat-mutated","heartbeat-recorded","heartbeat-committed"):
        path=a.out/(fault+".sqlite3");shutil.copyfile(initial,path)
        call("certified-heartbeat",path,"fault",brain.store.tick,exe=a.fault,code=91,fault=fault)
        committed=fault=="heartbeat-committed"
        check("fault recovery "+fault,int(call("certified-quiet-inspect",path)["waking_tick"])==brain.store.tick+int(committed))
        check("fault retry "+fault,call("certified-heartbeat",path,"fault",brain.store.tick)["replayed"]==committed)
    for family,sql in [
        ("needs","UPDATE needs SET actual=.9 WHERE key='fatigue'"),
        ("relationships","UPDATE relationships SET trust=.999"),
        ("concerns","INSERT INTO concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,actor,source) VALUES('unowned',1,1,'forged','open',.9,.9,NULL,'fixture')"),
    ]:
        path=a.out/("tamper-"+family+".sqlite3");shutil.copyfile(source,path)
        with sqlite3.connect(path) as db:db.execute(sql)
        before=sha(path)
        call("certified-quiet-source-digest",path,code=2)
        check("unowned "+family+" refused",sha(path)==before)
    path=a.out/"wrong-custody.sqlite3"
    call("init-certified-quiet",path,source,pack,pack_bytes,"0"*64,code=2)
    check("wrong source custody leaves no published cartridge",not path.exists())
    for cmd,args in [
        ("heartbeat",("legacy",brain.store.tick)),
        ("think-tick",("unsupported",brain.store.tick)),
        ("live-run",("unsupported",brain.store.tick,1)),
    ]:
        before=sha(initial);call(cmd,initial,*args,code=2)
        check("unsupported path blocked "+cmd,sha(initial)==before)
    out=dict(matched_ticks=4,checks=checks,resources=resources,executable_bytes=a.exe.stat().st_size,
             scope="certified_owned_quiet_and_sensory",sensory_pairs=sensory_pairs,sensory_resources=sensory_resources,policy_max_error=max(policy_errors),policy_families=sorted(family_activated),thought_resources=thought_resources,matched_thoughts=2,mixed_resources=mixed_resources,sleep_resources=sleep_resources,sleep_error=sleep_error,reflection_resources=reflection_resources,emotional_resources=emotional_resources,weather_resources=weather_resources,cross_digest_matches=cross_digest_matches,representation_differences=representation_differences)
    (a.out/"report.json").write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","exe","fault","out"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    p.add_argument("--delivery-script",type=pathlib.Path,default=pathlib.Path(__file__).with_name("lab_deliver_reply.py"))
    p.add_argument("--console-script",type=pathlib.Path,default=pathlib.Path(__file__).with_name("lab_visitor_turn.py"))
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
