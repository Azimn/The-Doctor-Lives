"""End-to-end native cognitive life with real original physics and fresh host
processes. A deliberately fatigued original-world fixture creates a sleep
opportunity, not a selected policy or seeded goal. No action supplied to host.
"""
import argparse, pathlib, hashlib, hmac, json, os, random, sqlite3, subprocess, sys, shutil
from test_rt_n01 import envelope
from test_rt_n06 import frozen_copy, table
from test_tower_source_progress_native import assert_progress, run_progress_controls
from test_tower_experience import verify_lived_appraisals
from test_tower_life_outcomes import verify_life_outcomes, run_natural_life, verify_unprompted_private_activity
HERE=pathlib.Path(__file__).resolve().parent
KEY='33'*32

def verify_dream_lineage(db):
    """Resolve the actual recalled journal, independently of the current night."""
    journals = {key: json.loads(raw) for key, raw in table(
        db, "SELECT key,value FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%'")}
    recalls = 0
    for key, entry in journals.items():
        if entry["operation"] == "sleep":
            assert entry["recall_model"] == "undertow-v2-beta-v05"
            rng = random.Random(int(entry["source_sha256"][:15], 16) ^ 0xFEED)
            assert entry["recall_strength"] == round(rng.betavariate(2.3, 2.8), 4)
            assert entry["impact"] == round(min(1., .12 + .18 * (entry["rhythm"] == 2) + .7 * rng.random()), 4)
        mid = entry["recollection_memory_id"]
        if mid is None:
            assert all(entry[name] is None for name in (
                "recalled_night", "recalled_event_key", "recalled_source_memory_id",
                "recalled_cue_ids", "recalled_impact", "recalled_base_salience")), key
            continue
        # Recall must not reference a future acquisition or an unowned source.
        # Compare persisted memory ticks rather than journal key ordering.
        prior = journals[entry["recalled_event_key"]]
        source_tick = table(db, "SELECT created_tick FROM memories WHERE id=?",
                            (prior["source_memory_id"],))[0][0]
        current_tick = table(db, "SELECT created_tick FROM memories WHERE id=?",
                             (entry["source_memory_id"],))[0][0]
        recall_tick = table(db, "SELECT created_tick FROM memories WHERE id=?",
                            (mid,))[0][0]
        assert source_tick <= current_tick <= recall_tick, (key, source_tick, current_tick, recall_tick)
        assert table(db, "SELECT evidence_class,external FROM memories WHERE id=?",
                     (prior["source_memory_id"],)) == [("lived_runtime_memory", 0)], key
        assert prior["operation"] == "sleep"
        assert prior["night"] == entry["recalled_night"] <= entry["night"]
        assert entry["recalled_source_memory_id"] == prior["source_memory_id"]
        assert entry["recalled_cue_ids"] == prior["cue_ids"]
        assert entry["recalled_impact"] == prior["impact"], key
        # Impact is unsigned intensity, not a signed appraisal. The compact
        # donor arithmetic does not supply emotional polarity.
        assert type(entry["recalled_impact"]) in (int, float), key
        assert 0.0 <= entry["recalled_impact"] <= 1.0, key
        assert entry["factual_memory_eligible"] is False, key
        assert entry["world_authority"] is False, key
        assert entry["motor_authority"] is False, key
        assert len(prior["cue_ids"]) == 2
        for cue in set(prior["cue_ids"]):
            assert table(db, "SELECT evidence_class,external FROM memories WHERE id=?", (cue,)) == [
                ("lived_runtime_memory", 0)]
        record = table(db, "SELECT evidence_class,external,text,base_salience FROM memories WHERE id=?", (mid,))[0]
        assert record[:2] == ("dreamed_not_lived", 1)
        assert record[2] == "I recall a dream: " + prior["report"], key
        assert abs(record[3] - (0.35 + 0.30 * prior["impact"])) < 1e-9, key
        # SQLite JSON serializes floating-point values at limited precision.
        assert abs(entry["recalled_base_salience"] - record[3]) < 1e-12, key
        recalls += 1
    return recalls

def strip_owned_dream_tail(db, query, tick, audit):
    """Independently reconstruct the latest eligible recalled dream."""
    # SQLite may evaluate JOIN expressions before key predicates. Decode
    # only the relevant journal namespace, never unrelated meta values.
    journals={key:json.loads(raw) for key,raw in table(
        db,"SELECT key,value FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%'")}
    eligible=set()
    for entry in journals.values():
        if entry["operation"] != "sleep" or entry["recollection_memory_id"] is None:
            continue
        prior=journals[entry["recalled_event_key"]]
        if prior["operation"] == "sleep":
            eligible.add((entry["recollection_memory_id"],"I recall a dream: "+prior["report"]))
    candidates=table(db,"SELECT id,text FROM memories WHERE active=1 AND external=1 "
                     "AND kind='dream_recollection' AND evidence_class='dreamed_not_lived' "
                     "AND created_tick<? ORDER BY created_tick DESC,id DESC",(tick,))
    rows=[(mid,body) for mid,body in candidates if (mid,body) in eligible][:1]
    if rows:
        mid,body=rows[0]
        assert audit.get("dream_context")==dict(memory_id=mid,epistemic_status="dreamed_not_lived",role="appraisal_context"),audit
        tail=" "+body
        assert query.endswith(tail),(query,tail)
        return query[:-len(tail)]
    assert " I recall a dream: " not in query,query
    assert "dream_context" not in audit,audit
    return query

def verify_assembly(db,native):
    """Count actual native participants, not claimed organ completion."""
    with sqlite3.connect(db) as conn:
        tables={r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    reads=table(db,"SELECT json_extract(value,'$.memory_id') FROM meta "
                   "WHERE key LIKE 'small-tower:native-verified-outcome:%' "
                   "AND json_extract(value,'$.operation')='read' AND json_extract(value,'$.status')='kept'")
    for (mid,) in reads:
        context="reflection:"+mid
        assert table(db,"SELECT count(*) FROM conclave_readings WHERE context_key=?",(context,))[0][0]>0
        assert table(db,"SELECT count(*) FROM thoughts WHERE trigger=?",(context,))[0][0]==1
    conversations=table(db,"SELECT id FROM policy_decisions WHERE trigger='native_situated_source_choice' AND selected_action='converse'")
    for (pid,) in conversations:
        key="tower-conversation:"+pid
        assert "emissions" in tables
        assert native("certified-speech-status",db,key)["state"]=="acknowledged"
        content,digest,sink,utc=table(db,"SELECT content,content_sha256,sink_id,emitted_utc FROM emissions WHERE delivery_key=?",(key,))[0]
        prior=table(db,"SELECT EXISTS(SELECT 1 FROM emissions p JOIN emissions c ON c.delivery_key=? JOIN memories m ON m.source='local-emission:'||p.delivery_key JOIN events e ON e.id=m.source_event_id JOIN minimus_native_requests r ON r.id='tower-expression:'||substr(p.delivery_key,length('tower-conversation:')+1) WHERE p.state='acknowledged' AND p.sink_id='local-written-transcript' AND p.before_tick<c.before_tick AND p.delivery_key LIKE 'tower-conversation:%' AND m.active=1 AND m.external=0 AND m.kind='confirmed_written_utterance' AND m.evidence_class='lived_runtime_memory' AND m.created_tick=p.before_tick+1 AND e.tick=m.created_tick AND e.source=m.source AND e.kind=m.kind AND e.external=0 AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text AND r.prior_tick=p.before_neural_tick AND r.final_tick=p.before_neural_tick+1 AND m.text=?||p.content||? AND p.content=?)",(key,"I see my words appear in the conversation: “","”","Good day. What brings you to the tower today?"))[0][0]
        observation=table(db,"SELECT m.text FROM policy_decisions p JOIN memories m ON m.id=json_extract(p.state_pressure_json,'$.observation_memory_id') WHERE p.id=?",(pid,))[0][0]
        hungry=any(cue in observation for cue in ("I am painfully hungry.","I could do with something to eat."))
        if "I feel worn out" in observation or "I am getting tired." in observation:
            fatigue="I am rather tired at present" if "I feel worn out" in observation else "I am getting rather tired"
            expected="Good day. "+fatigue+(", and could do with something to eat." if hungry else ".")
        elif hungry:
            expected="Good day. "+("I am quite hungry at present." if "I am painfully hungry." in observation else "I could do with something to eat.")
        else:
            expected="Good day. I am glad to have another opportunity to talk." if prior else "Good day. What brings you to the tower today?"
        intent, raw=table(db,"SELECT value, json_extract(value,'$.intent') FROM meta WHERE key=?",("expression:tower-intent:"+pid,))[0]
        audit=json.loads(intent)
        assert audit["public"] is True and audit["content_sha256"]==digest
        assert audit["lifecycle_version"]==1 and audit["status"]=="resolved"
        assert audit["delivery_key"]==key
        clocks=table(db,"SELECT before_tick,before_neural_tick FROM emissions WHERE delivery_key=?",(key,))[0]
        assert (audit["prepared_tick"],audit["prepared_neural_tick"])==clocks
        assert audit["resolved_tick"]==clocks[0]+1
        assert audit["observation_memory_id"]==table(db,"SELECT json_extract(state_pressure_json,'$.observation_memory_id') FROM policy_decisions WHERE id=?",(pid,))[0][0]
        # Verify source rather than trusting the expressive report's wording.
        if raw=="experience_report":
            assert prior and not hungry and "I feel worn out" not in observation and "I am getting tired." not in observation
            reports={"read":"Good day. I have done some reading recently.",
                     "tend":"Good day. I have tended the garden patch recently.",
                     "gather_fuel":"Good day. I have gathered wood for the hearth recently.",
                     "draw_water":"Good day. I have drawn water recently."}
            expected=reports[audit["operation"]]
            mid=audit["activity_memory_id"]
            evidence=table(db,"SELECT m.created_tick,m.source,m.external,m.evidence_class,m.text,e.tick,e.source,e.external,e.evidence_class,json_extract(e.payload_json,'$.text') FROM memories m JOIN events e ON e.id=m.source_event_id WHERE m.id=?",(mid,))
            assert len(evidence)==1
            mt,ms,mx,mc,body,et,es,ex,ec,event_text=evidence[0]
            assert mt==et and ms==es and mx==ex==0 and mc==ec=="lived_runtime_memory" and body==event_text
            assert audit["prior_public_tick"]<mt<table(db,"SELECT tick FROM policy_decisions WHERE id=?",(pid,))[0][0]
            assert ms.startswith("virtual-world:small-tower:") and ":action:L" in ms
            proofs=table(db,"SELECT value FROM meta WHERE key LIKE 'small-tower:native-verified-outcome:%' AND json_extract(value,'$.memory_id')=?",(mid,))
            assert len(proofs)==1
            proof=json.loads(proofs[0][0])
            assert proof["operation"]==audit["operation"] and proof["status"]=="kept"
            assert proof["source_sha256"][:32]==ms[-32:]
        elif raw in ("uncertainty_reply","grounded_condition_reply"):
            expected="I heard your question, but I cannot give you a reliable answer." if raw=="uncertainty_reply" else "Yes, I am tired."
            if raw=="grounded_condition_reply":
                condition=audit.get("reply_condition",1)
                assert condition in (1,2,3)
                if condition==2:
                    expected="Yes, I am hungry."
                    assert any(". "+cue+" " in ". "+observation.strip()+" " for cue in ("I am painfully hungry.","I could do with something to eat."))
                    questions=("Are you hungry?","Do you need food?")
                elif condition==3:
                    expected="No, I am not tired."
                    assert ". I am not tired. " in ". "+observation.strip()+" "
                    questions=("Are you tired?","Are you worn out?")
                else:
                    assert "I feel worn out" in observation or "I am getting tired." in observation
                    questions=("Are you tired?","Are you worn out?")
                heard=table(db,"SELECT text FROM memories WHERE id=?",(audit["reply_candidate"]["memory_id"],))[0][0]
                assert heard in {"I hear "+audit["reply_candidate"]["actor"]+" say: "+question for question in questions}
            assert audit["activity_memory_id"] is None and audit["operation"] is None
            candidate=audit["reply_candidate"]
            incoming=json.loads(table(db,"SELECT value FROM meta WHERE key=?",("expression:event-intent:"+candidate["event_id"],))[0][0])
            assert incoming["status"]=="responded" and incoming["intent"]=="consider_reply"
            for field in ("actor","memory_id","content_sha256","event_id"):
                assert incoming[field]==candidate[field]
            assert incoming["reply_delivery_key"]==key
            assert incoming["resolved_tick"]==audit["resolved_tick"]
            assert incoming["reply_memory_id"]==audit["self_heard_memory_id"]
            assert incoming["reply_event_id"]==audit["self_heard_event_id"]
            assert candidate["memory_id"]==table(db,"SELECT json_extract(state_pressure_json,'$.social_context.memory_id') FROM policy_decisions WHERE id=?",(pid,))[0][0]
        else:
            assert audit["activity_memory_id"] is None and audit["operation"] is None
            assert raw==("condition_report" if hungry or "I feel worn out" in observation or "I am getting tired." in observation else "greeting" if prior else "question")
        assert content==expected,(key,content,prior,observation)
        assert sink=="local-written-transcript" and utc
        transcript=pathlib.Path(str(db)+".written-transcript")/(pid+".txt")
        assert transcript.read_bytes()==content.encode("utf-8")
        assert hashlib.sha256(transcript.read_bytes()).hexdigest()==digest
        memories=table(db,"SELECT id,text FROM memories WHERE source=? AND kind='confirmed_written_utterance' AND external=0",("local-emission:"+key,))
        assert len(memories)==1 and content in memories[0][1]
        assert audit["self_heard_memory_id"]==memories[0][0]
        assert table(db,"SELECT source_event_id,created_tick FROM memories WHERE id=?",(memories[0][0],))==[(audit["self_heard_event_id"],audit["resolved_tick"])]
        entry=json.loads(table(db,"SELECT value FROM meta WHERE key=?",("ipseity:tower-history:acquisition:"+memories[0][0],))[0][0])
        assert entry["content"][0]["organ"]=="Expression" and entry["content"][0]["mode"]=="self_perception"
        assert entry["memory_binding"]["id"]==memories[0][0]
    print(json.dumps(dict(assembly_conclave_read_completions=len(reads),
                          assembly_expression_prepared=len(conversations),
                          assembly_expression_acknowledged=len(conversations))),flush=True)
    return len(reads),len(conversations)

def verify_native_p5_p6(db):
    """Check actual finalized, selected recollection and protected successors."""
    rows = table(db, """SELECT p.id,t.id,p.state_pressure_json,t.text,
        json_extract(p.state_pressure_json,'$.mnemosyne_p5')
        FROM policy_decisions p JOIN thoughts t ON t.generated_by='neural_policy:'||p.id
        WHERE json_type(p.state_pressure_json,'$.mnemosyne_p4')='object'
        ORDER BY p.tick,p.id""")
    assert rows, "No actual P4 candidate reached P5/P6"
    traces = {}
    for pid, tid, raw, thought, p5raw in rows:
        audit = json.loads(raw)
        p4, p5, p6 = (audit[k] for k in ("mnemosyne_p4","mnemosyne_p5","mnemosyne_p6"))
        assert p5["awareness"] == "conscious" and p5["finalized_text"] in thought, pid
        assert p5["subjective_source"] in ("lived","told","read","imagined","inferred","dreamed","unknown"), pid
        assert not p5["world_fact_created"] and not p6["world_fact_created"], pid
        hist = table(db,"SELECT value FROM meta WHERE key=?",("ipseity:tower-history:thought:"+tid,))
        assert len(hist)==1,pid
        line = json.loads(hist[0][0])["content"][1]
        assert line["mode"]=="recollection" and line["organ"]=="Mnemosyne",pid
        assert line["text"]==p5["finalized_text"] and line["attribution"]==p5["subjective_source"],pid
        assert line["source_refs"]==[p4["memory_id"],p4["source_event_id"],p5["candidate_sha256"],hashlib.sha256(p5raw.encode()).hexdigest(),p6["successor"]],pid
        assert p5["candidate_sha256"]==p6["candidate_sha256"],pid
        prev = traces.get(p4["memory_id"])
        old = prev["quality"] if prev else [.6,.6,.5]
        assert p6["version"]==(prev["version"]+1 if prev else 1),pid
        if prev:
            assert p6["parent"]==prev["successor"],pid
        for before, after, cap in zip(old,p6["quality"],[.02,.04,.03]):
            assert before <= after <= before+cap+1e-12,pid
        traces[p4["memory_id"]] = p6
    print(json.dumps(dict(native_p5_admissions=len(rows),native_p6_successors=len(rows),
                          native_p6_distinct_lineages=len(traces),full_organ_qualified=False)),flush=True)

def verify_native_p4(db):
    """Verify actual policy-selected, older source-linked reconstructed thoughts."""
    rows=table(db,"SELECT p.id,p.tick,p.selected_record_ids_json,p.state_pressure_json,t.text "
               "FROM policy_decisions p JOIN thoughts t ON t.generated_by='neural_policy:'||p.id "
               "WHERE json_type(p.state_pressure_json,'$.mnemosyne_p4')='object'")
    for pid,tick,selected,raw,thought in rows:
        audit=json.loads(raw)["mnemosyne_p4"]
        mid=audit["memory_id"]
        selected_ids=json.loads(selected)
        slot=audit["selected_slot"]
        assert 0<=slot<min(4,len(selected_ids)) and selected_ids[slot]==mid,pid
        source=table(db,"SELECT created_tick,external,evidence_class,source_event_id FROM memories WHERE id=?",(mid,))
        assert len(source)==1 and source[0][0]<tick and source[0][1:]==(0,"lived_runtime_memory",audit["source_event_id"]),pid
        assert audit["candidate_text"] in thought and audit["world_fact_created"] is False,pid
        assert audit["source_monitoring"]=="not_finalized" and 1<=audit["included_count"]<=3,pid
        bindings=table(db,"SELECT value FROM meta WHERE key=?",("ipseity:tower-history:acquisition:"+mid,))
        assert len(bindings)==1 and json.loads(bindings[0][0])["memory_binding"]["fingerprint"]==audit["protected_fingerprint"],pid
    if not rows:
        # Keep the acceptance assertion. Publish selection/eligibility evidence
        # without dumping private thought text or modifying the sealed database.
        diagnostics=table(db,"""SELECT p.id,p.tick,CAST(j.key AS INTEGER),m.id,
            m.created_tick,m.active,m.external,m.evidence_class,c.autobiographical_class,
            c.material_category,e.id,e.evidence_class,e.external,
            coalesce(e.source=m.source AND e.kind=m.kind AND json_extract(e.payload_json,'$.text')=m.text,0),
            EXISTS(SELECT 1 FROM meta h WHERE h.key='ipseity:tower-history:acquisition:'||m.id)
            FROM policy_decisions p,json_each(p.selected_record_ids_json) j
            LEFT JOIN memories m ON m.id=j.value
            LEFT JOIN memory_classifications c ON c.memory_id=m.id
            LEFT JOIN events e ON e.id=m.source_event_id
            WHERE p.trigger='situated-context' ORDER BY p.tick,p.id,CAST(j.key AS INTEGER)""")
        print(json.dumps(dict(p4_selection_diagnostic_columns=[
            "policy","waking_tick","selected_slot","memory","memory_tick","active","external",
            "evidence_class","classification","material_category","event","event_class",
            "event_external","event_matches","protected_history_present"],
            p4_selection_diagnostics=diagnostics)),flush=True)
        ranked=table(db,"""SELECT p.id,p.tick,count(j.value),
             sum(CASE WHEN m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory'
                           AND m.created_tick<p.tick THEN 1 ELSE 0 END),
             min(CASE WHEN m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory'
                           AND m.created_tick<p.tick THEN CAST(j.key AS INTEGER) END)
             FROM policy_decisions p,json_each(p.candidate_record_ids_json) j
             LEFT JOIN memories m ON m.id=j.value WHERE p.trigger='situated-context'
             GROUP BY p.id,p.tick ORDER BY p.tick,p.id""")
        print(json.dumps(dict(p4_ranked_candidate_columns=["policy","tick","ranked_candidates",
              "older_lived_candidates","best_older_lived_rank_zero_based"],
              p4_ranked_candidate_summary=ranked)),flush=True)
    assert rows,"No authentic earlier selected memory activated P4"
    print(json.dumps(dict(native_p4_thoughts=len(rows),distinct_protected_sources=len({json.loads(r[3])["mnemosyne_p4"]["memory_id"] for r in rows}),full_organ_qualified=False)),flush=True)

def main(a):
    sys.path.insert(0,str(a.root))
    from doctor_lives.small_tower import initialize_tower, SmallTowerSource
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.neural import ACTIONS
    from doctor_lives.tower_ipseity import verify_subject_history
    a.out.mkdir()
    epoch='minimus-autonomous-life';world=a.out/'world.json';founder=a.out/'founder'
    initialize_tower(founder,a.tower,world,epoch=epoch)
    runtime=SixOrganRuntime.open(founder);brain=runtime._port.brain
    # A reviewed physical starting-condition manipulation, not a fake event.
    # The original provider continues all activity physics and receipt creation.
    js="""const path=require('node:path');const root=process.argv[1],file=process.argv[2];
const S=require(path.join(root,'src/store'));const H=require(path.join(root,'src/history'));
const s=S.load(file,H.externalIdentity(path.join(root,'identity.json')),H.readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
if(s.activity||s.location!=='bedchamber')throw Error('unexpected founder');
s.needs.energy=12;s.needs.hunger=18;S.save(file,s);"""
    if not a.natural or a.expression_assembly:
        subprocess.run(['node','-e',js,str(a.tower),str(world)],check=True)
    provider=SmallTowerSource(a.tower,world);snap=provider.snapshot()
    if not a.natural or a.expression_assembly:
        assert any(o['key']=='sleep' for o in snap['offers']),snap
        assert 'I feel worn out' in provider.observe().first_person
    source=a.out/'source.sqlite3';frozen_copy(brain.store.path,source)
    with sqlite3.connect(source) as db:
        db.execute("CREATE TABLE minimus_native_sources(source_id TEXT PRIMARY KEY NOT NULL,source_type TEXT NOT NULL,key_hex TEXT NOT NULL)")
        db.execute("INSERT INTO minimus_native_sources VALUES('small-tower','world',?)",(KEY,))
        if os.environ.get("MINIMUS_TEST_AUTHORED_VISITOR")=="1":
            import secrets
            visitor_key=secrets.token_hex(32)
            db.execute("INSERT INTO minimus_native_sources VALUES('local-visitor','authored-visitor',?)",(visitor_key,))
            visitor_key_path=a.out/'visitor.key'
            visitor_key_path.write_text(visitor_key)
            visitor_key_path.chmod(0o600)
    pack=a.out/'start.minp';pack.write_bytes(envelope(brain.neural,brain.neural_path.read_bytes(),ACTIONS))
    db=a.out/'native.sqlite3';key=a.out/'source.key';key.write_text(KEY);key.chmod(0o600)
    def native(*args,dream_association=None,dream_impact_lesion=False):
        env=dict(os.environ)
        if dream_association is None:
            env.pop("PRETORIUS_EXPERIMENTAL_DREAM_ASSOCIATION",None)
        else:
            env["PRETORIUS_EXPERIMENTAL_DREAM_ASSOCIATION"]="1" if dream_association else "0"
        env["PRETORIUS_EXPERIMENTAL_DREAM_IMPACT_LESION"]="1" if dream_impact_lesion else "0"
        p=subprocess.run([str(a.exe),*map(str,args)],env=env,capture_output=True,text=True,timeout=120)
        assert p.returncode==0,(args,p.stderr)
        return json.loads(p.stdout)
    native('init-certified-quiet',db,source,pack,hashlib.sha256(pack.read_bytes()).hexdigest(),native('certified-quiet-source-digest',source)['custody_sha256'])
    def host(mode='cycle', exe=None, expect_failure=False):
        p=subprocess.run(['node',str(HERE/'tower_provider/tower_lifecycle.js'),str(a.tower),str(world),epoch,str(db),str(exe or a.exe),str(key),mode],capture_output=True,text=True,timeout=180)
        if expect_failure:
            assert p.returncode!=0,(mode,p.stdout,p.stderr)
            return p
        assert p.returncode==0,(mode,p.stdout,p.stderr)
        return json.loads(p.stdout)
    if a.prospective_life:
        os.environ["PRETORIUS_EXPERIMENTAL_PROSPECTIVE"]="1"
        choices=[]
        # Split reservation and physical dispatch across actual process
        # restarts; replay the reservation and prove no second intention.
        seen=set()
        interruptions=0
        resumed_after_deferral=set()
        deferred_seen=set()
        failed_goals=set()
        retried_failed_goals=set()
        completed_failed_goals=set()
        failure_policy=None
        def alter_bed(restore):
            # The same physical impairment as the existing failed-sleep arm.
            # No cognitive row, policy or receipt is fabricated or selected by the test.
            action="""const path=require('node:path');const root=process.argv[1],file=process.argv[2];
const S=require(path.join(root,'src/store')),H=require(path.join(root,'src/history'));
const s=S.load(file,H.externalIdentity(path.join(root,'identity.json')),H.readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
if(process.argv[3]==='restore'){
  if(s.activity)throw Error('cannot restore bed before terminal failure');
  delete s.worldLosses.bed;
}else{
  if(s.activity?.kind!=='sleep')throw Error('linked sleep not in progress');
  if(s.worldLosses.bed>s.clock.centibeats)throw Error('bed already impaired');
  s.worldLosses.bed=s.clock.centibeats+10000000;
}
S.save(file,s);"""
            subprocess.run(['node','-e',action,str(a.tower),str(world),'restore' if restore else 'impair'],check=True)
        def open_goals():
            return {r[0] for r in table(db,"SELECT id FROM commitments WHERE source LIKE 'telos:native:tower-prospective:%' AND status='open'")}
        for _ in range(a.cycles):
            prior=open_goals()
            reserved=host("reserve")
            pending=reserved["pending"]
            pid=pending["policy"]
            assert pid not in seen
            seen.add(pid)
            (raw,)=table(db,"SELECT state_pressure_json FROM policy_decisions WHERE id=?",(pid,))[0]
            policy_audit=json.loads(raw)
            p=policy_audit["prospective_goals"]
            assert set(p["active_ids"])==prior
            choice=pending["choice"]
            new_id="telos_prospective_"+pid
            new_expected={new_id} if choice in p["candidates"] and not p["links"][choice] else set()
            after_reserve=open_goals()
            assert after_reserve==prior|new_expected
            replay_before=hashlib.sha256(db.read_bytes()).hexdigest()
            replay=host("reserve")
            assert replay["pending"]==pending
            assert hashlib.sha256(db.read_bytes()).hexdigest()==replay_before
            assert open_goals()==after_reserve
            # Observe actual deferred and resumed goals rather than assuming
            # a new process or a nonzero appraisal establishes resumption.
            deferred_seen.update(p["deferred_owned_goals"])
            resumed_after_deferral.update(set(p["links"][choice]) & deferred_seen)
            retried_failed_goals.update(set(p["links"][choice]) & failed_goals)
            # Intervene once, only after Noesis independently selects a
            # sleep that serves an already owned prospective intention.
            intervene=(a.prospective_linked_failure and failure_policy is None
                       and choice=="sleep" and bool(p["links"][choice]))
            if intervene:
                failed_goals=set(p["links"][choice])
                assert failed_goals<=prior
                dispatched=host("dispatch")
                assert dispatched["pending"]==pending and provider.snapshot()["busy"]
                alter_bed(False)
            step=host()
            assert step["terminal"] and step["completed"]!=step["failed"]
            if intervene:
                assert step["failed"] and not step["completed"]
                failure_policy=pid
                actual=next(e for e in provider.snapshot()["events"]
                            if e["kind"]=="action_failed" and e["policyRef"]==pid)
                assert actual["operation"]=="sleep"
                receipt=provider.event_receipt(actual)
                assert provider.verify_receipt(receipt) and receipt.kind=="observation"
                assert table(db,"SELECT status FROM commitments WHERE id=?",(pending["commitment_id"],))==[("broken",)]
                assert failed_goals<=open_goals()
                assert all(not table(db,"SELECT value FROM meta WHERE key=?",("telos:tower-prospective-completion:"+rid,)) for rid in failed_goals)
                assert native("certified-tower-status",db,epoch)["pending"] is None
                alter_bed(True)
                print(json.dumps(dict(linked_physical_failure=pid,retained_goals=sorted(failed_goals),
                                      original_provider_receipt_verified=True,bed_restored=True)),flush=True)
            assert step["policy"]==pid and step["selected"]==choice
            expected_closed=set()
            if step["completed"] and not choice.startswith("move_"):
                for rid in p["links"][choice]:
                    goal=json.loads(table(db,"SELECT value FROM meta WHERE key=?",("telos:tower-prospective:"+rid,))[0][0])
                    if (goal["room"],goal["target"])==(p["room"],choice):
                        expected_closed.add(rid)
            assert open_goals()==after_reserve-expected_closed,(pid,choice,after_reserve,expected_closed,open_goals())
            completed_failed_goals.update(expected_closed & failed_goals)
            interruptions+=bool(prior-expected_closed)
            choices.append(choice)
            print(json.dumps(dict(prospective_cycle=len(choices),policy=pid,choice=choice,
                                  opened=sorted(new_expected),closed=sorted(expected_closed),
                                  deferred=p["deferred_owned_goals"],remaining=sorted(open_goals()),
                                  retry_policy_ids=p["retry_policy_ids"],links=p["links"],
                                  prospective_scores=p["scores"],
                                  final_scores={key:item["final_score"] for key,item in policy_audit["offer_appraisals"].items()})),flush=True)
        os.environ.pop("PRETORIUS_EXPERIMENTAL_PROSPECTIVE",None)
        assert_progress(native,db,provider,epoch)
        verify_life_outcomes(db,provider,epoch,choices)
        verify_lived_appraisals(db,provider,epoch)
        with sqlite3.connect(db) as conn:
            conn.row_factory=sqlite3.Row
            history=verify_subject_history(conn)
        goals=table(db,"SELECT c.id,c.status,c.description,g.value FROM commitments c JOIN meta g ON g.key='telos:tower-prospective:'||c.id WHERE c.source LIKE 'telos:native:tower-prospective:%'")
        assert goals,("No native prospective intention originated",choices)
        events={e["policyRef"]:e for e in provider.snapshot()["events"] if e["kind"]=="completed" and e["policyRef"]}
        closed=0
        for rid,status,description,raw in goals:
            goal=json.loads(raw)
            assert goal["prior_policy_id"] in events and events[goal["prior_policy_id"]]["operation"]==goal["target"]
            assert goal["origin_policy_id"] in events and events[goal["origin_policy_id"]]["operation"]=="doctor_move"
            receipt=provider.event_receipt(events[goal["prior_policy_id"]])
            assert provider.verify_receipt(receipt)
            mid=goal["prior_memory_id"]
            evidence=table(db,"SELECT source,text,external,evidence_class FROM memories WHERE id=?",(mid,))[0]
            assert evidence==("virtual-world:small-tower:"+epoch+":action:"+receipt.event_id,receipt.first_person,0,"lived_runtime_memory")
            origin_choice,origin_audit=table(db,"SELECT selected_action,state_pressure_json FROM policy_decisions WHERE id=?",(goal["origin_policy_id"],))[0]
            assert origin_choice=="move_"+goal["room"]
            sealed=json.loads(origin_audit)["prospective_goals"]["candidates"][origin_choice]
            assert all(goal[k]==sealed[k] for k in ("epoch","room","target","prior_policy_id","prior_memory_id","importance","appraisal"))
            entry=json.loads(table(db,"SELECT value FROM meta WHERE key=?",("ipseity:tower-history:prospective:"+rid,))[0][0])
            assert entry["content"][0]["text"]=="I intend to "+description+"."
            assert entry["content"][0]["organ"]=="Telos"
            if status=="kept":
                completion=json.loads(table(db,"SELECT value FROM meta WHERE key=?",("telos:tower-prospective-completion:"+rid,))[0][0])
                assert completion["origin_policy_id"] in events
                assert events[completion["origin_policy_id"]]["operation"]==goal["target"]
                receipt=provider.event_receipt(events[completion["origin_policy_id"]])
                assert provider.verify_receipt(receipt)
                outcome=table(db,"SELECT outcome FROM commitments WHERE id=?",(rid,))[0][0]
                assert outcome==receipt.first_person
                assert table(db,"SELECT source_event_id,text FROM memories WHERE id=?",(completion["source_memory_id"],))[0]==(completion["source_event_id"],receipt.first_person)
                closed+=1
            else:
                assert status=="open"
        # Reconstruct commitment lifetime independently from persisted rows.
        # Each host() invocation is a fresh process against the same cartridge.
        goal_by_id={rid:json.loads(raw) for rid,_,_,raw in goals}
        lifetime={rid:(created,updated,status) for rid,created,updated,status in table(db,
            "SELECT id,created_tick,updated_tick,status FROM commitments WHERE source LIKE 'telos:native:tower-prospective:%'")}
        linked=deferred=persisted=0
        # Independently derive retry eligibility from the original provider's
        # actual signed terminal outcomes, plus the recorded goal links.
        terminals={e["policyRef"]:e for e in provider.snapshot()["events"]
                   if e["kind"] in ("completed","action_failed") and e["policyRef"]}
        latest_linked_attempt={}
        for pid,tick,choice,raw in table(db,"SELECT id,tick,selected_action,state_pressure_json FROM policy_decisions WHERE trigger='native_situated_source_choice' ORDER BY tick,id"):
            audit=json.loads(raw)
            p=audit["prospective_goals"]
            expected_active={rid for rid,(created,updated,status) in lifetime.items()
                             if created<tick and (status=="open" or updated>=tick)}
            assert set(p["active_ids"])==expected_active,(pid,p,expected_active)
            assert len(expected_active)<=3
            persisted+=bool(expected_active)
            assert set(p["deferred_owned_goals"])<=expected_active
            assert set(p["scores"])==set(p["links"])==set(audit["offer_appraisals"])
            expected_retry={}
            for key,ids in p["links"].items():
                assert len(ids)==len(set(ids))
                assert set(ids)<=expected_active-set(p["deferred_owned_goals"])
                for rid in ids:
                    previous=latest_linked_attempt.get(rid)
                    if previous and previous[1]=="action_failed":
                        expected_retry[rid]=previous[0]
                assert abs(p["scores"][key]-min(.065,sum(
                    .065 if rid in expected_retry else .065*goal_by_id[rid]["importance"]
                    for rid in ids)))<1e-13
                if ids:
                    linked+=1
                if key==choice and not ids and key in p["candidates"]:
                    assert "telos_prospective_"+pid in goal_by_id
                # Deferred commitments cannot leak into the local commitment family.
                local=audit["offer_appraisals"][key]["state_pressure"]
                assert not (set(local.get("source_ids",{}).get("commitments",[])) & set(p["deferred_owned_goals"]))
            assert p["retry_policy_ids"]==expected_retry,(pid,p["retry_policy_ids"],expected_retry)
            terminal=terminals.get(pid)
            if terminal and not choice.startswith("move_"):
                for rid in p["links"][choice]:
                    if (goal_by_id[rid]["room"],goal_by_id[rid]["target"])==(p["room"],choice):
                        receipt=provider.event_receipt(terminal)
                        assert provider.verify_receipt(receipt) and terminal["operation"]==choice
                        latest_linked_attempt[rid]=(pid,terminal["kind"])
            deferred+=len(p["deferred_owned_goals"])
        assert persisted>0 and linked>0,("No owned goal affected later appraisal",choices,goals)
        assert closed>0,("No verified prospective completion",choices,goals)
        if a.prospective_linked_failure:
            assert failure_policy and failed_goals,"No naturally selected linked sleep was impaired"
            # A lack of spontaneous retry or closure is a measured negative
            # result, not permission to force a choice or invent a receipt.
            print(json.dumps(dict(linked_failure_policy=failure_policy,failed_goals=sorted(failed_goals),
                                  retried_failed_goals=sorted(retried_failed_goals),
                                  completed_failed_goals=sorted(completed_failed_goals),
                                  full_failed_goal_recovery_qualified=failed_goals==completed_failed_goals)),flush=True)
            assert completed_failed_goals==failed_goals,"The restored goal must actually recover and close"
        print(json.dumps(dict(native_prospective_origins=len(goals),closed=closed,linked_offers=linked,deferred=deferred,persisted_decisions=persisted,choices=choices,history_entries=len(history),
                              cold_reservation_replays=len(choices),unrelated_or_interrupted_outcomes=interruptions,
                              deferred_goal_count=len(deferred_seen),resumed_after_deferral=len(resumed_after_deferral),
                              full_deferral_resumption_qualified=bool(resumed_after_deferral))),flush=True)
        return
    if a.conclave_parity:
        from doctor_lives.conclave import Stimulus, METHODS
        os.environ.pop("PRETORIUS_EXPERIMENTAL_SITUATED_CONCLAVE",None)
        os.environ.pop("PRETORIUS_EXPERIMENTAL_WAKING_FANCY",None)
        for _ in range(a.cycles):
            step=host()
            assert step["terminal"]
        os.environ.pop("PRETORIUS_EXPERIMENTAL_SITUATED_CONCLAVE",None)
        count=0
        interpreted=0
        for pid,raw in table(db,"SELECT id,state_pressure_json FROM policy_decisions WHERE trigger='native_situated_source_choice'"):
            audit=json.loads(raw)
            mid=audit["observation_memory_id"]
            event,observation=table(db,"SELECT source_event_id,text FROM memories WHERE id=?",(mid,))[0]
            context="tower:"+hashlib.sha256(event.encode()).hexdigest()[:32]
            stimulus=Stimulus(event,"world_verified",context,observation)
            expected=[]
            for tradition,method in METHODS.items():
                draft=method(stimulus)
                if draft is None:
                    continue
                rid="conclave:"+hashlib.sha256("|".join((event,context,"world_verified",observation,tradition)).encode()).hexdigest()[:32]
                expected.append((rid,tradition,draft.proposition_key,draft.proposition,draft.question,draft.claim_scope,list(draft.memory_cues)))
            expected.sort(key=lambda r:r[0])
            actual=table(db,"SELECT id,tradition_id,proposition_key,proposition,question,claim_scope,memory_cues_json FROM conclave_readings WHERE context_key=? ORDER BY id",(context,))
            assert [(*r[:6],json.loads(r[6])) for r in actual]==expected,(context,actual,expected)
            cues=list(dict.fromkeys(cue for r in expected for cue in r[6]))[:12]
            abstract=audit["abstract_policy_id"]
            state=json.loads(table(db,"SELECT state_pressure_json FROM policy_decisions WHERE id=?",(abstract,))[0][0])
            entry=json.loads(table(db,"SELECT value FROM meta WHERE key=?",(state["ipseity_context"]["key"],))[0][0])
            query=entry["content"][0]["text"]
            suffix="".join(" I associate this impression with "+cue.rstrip(".")+"." for cue in cues)
            interpretation=""
            budget=1200
            for r in sorted(expected,key=lambda r:(r[1],r[0]))[:5]:
                pair=" I consider this possible interpretation: "+r[3]+" I ask myself: "+r[4]
                size=len(pair.encode("utf-8"))
                if size<=budget:
                    interpretation+=pair
                    budget-=size
            # Both default organs contribute to the same owned query. Strip only
            # the independently reconstructed, earlier waking-fancy report.
            tick=table(db,"SELECT created_tick FROM memories WHERE id=?",(mid,))[0][0]
            fancy=table(db,"SELECT json_extract(j.value,'$.report') FROM (SELECT key,value FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%' AND json_valid(value) LIMIT -1) j JOIN memories m ON m.id=json_extract(j.value,'$.source_memory_id') WHERE json_extract(j.value,'$.operation') IN ('read','rest') AND m.created_tick<? ORDER BY m.created_tick DESC,m.id DESC LIMIT 1",(tick,))
            conclave_query=strip_owned_dream_tail(db,query,tick,audit)
            if fancy:
                tail=" "+fancy[0][0]
                assert conclave_query.endswith(tail),(context,query,tail)
                conclave_query=conclave_query[:-len(tail)]
            else:
                assert "I imagine those impressions" not in query
            assert conclave_query.endswith(interpretation+suffix),(context,query,interpretation,cues)
            if interpretation:
                interpreted+=1
            else:
                assert " I consider this possible interpretation: " not in query
            if not cues:
                assert " I associate this impression with " not in query
            assert hashlib.sha256(query.encode()).hexdigest()==state["raw_decision_text_sha256"]
            count+=1
        assert count==a.cycles
        assert interpreted>0,"No actual Conclave interpretation entered situated Noesis"
        assert_progress(native,db,provider,epoch)
        print(json.dumps(dict(v1_situated_conclave_contexts=count,interpreted_contexts=interpreted,exact_donor_readings=True,
                              exact_cue_order=True,actual_owned_decision_query=True,
                              improved_behavior_not_yet_established=True)),flush=True)
        return
    if a.waking_fancy:
        os.environ["PRETORIUS_EXPERIMENTAL_SITUATED_CONCLAVE"]="0"
        os.environ.pop("PRETORIUS_EXPERIMENTAL_WAKING_FANCY",None)
        used=0
        for _ in range(a.cycles):
            step=host()
            assert step["terminal"]
            audit=json.loads(table(db,"SELECT state_pressure_json FROM policy_decisions WHERE id=?",(step["policy"],))[0][0])
            mid=audit["observation_memory_id"]
            tick=table(db,"SELECT created_tick FROM memories WHERE id=?",(mid,))[0][0]
            candidates=table(db,"SELECT json_extract(j.value,'$.report') FROM (SELECT key,value FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%' AND json_valid(value) LIMIT -1) j JOIN memories m ON m.id=json_extract(j.value,'$.source_memory_id') WHERE json_extract(j.value,'$.operation') IN ('read','rest') AND m.created_tick<? ORDER BY m.created_tick DESC,m.id DESC LIMIT 1",(tick,))
            state=json.loads(table(db,"SELECT state_pressure_json FROM policy_decisions WHERE id=?",(audit["abstract_policy_id"],))[0][0])
            entry=json.loads(table(db,"SELECT value FROM meta WHERE key=?",(state["ipseity_context"]["key"],))[0][0])
            query=entry["content"][0]["text"]
            fancy_query=strip_owned_dream_tail(db,query,tick,audit)
            if candidates:
                assert fancy_query.endswith(" "+candidates[0][0]),(query,candidates)
                used+=1
            else:
                assert "I imagine those impressions" not in query
            assert hashlib.sha256(query.encode()).hexdigest()==state["raw_decision_text_sha256"]
        assert used>0,"No waking fancy reached a subsequent decision"
        assert_progress(native,db,provider,epoch)
        print(json.dumps(dict(waking_fancy_owned_contexts=used,compact_only=True,behavioral_superiority=False)))
        return
    if a.expression_assembly and os.environ.get("MINIMUS_MATCHED_CYCLE3")=="1":
        prior=[host()["selected"] for _ in range(2)]
        before=provider.snapshot()
        raw_before=hashlib.sha256(db.read_bytes()).hexdigest()
        native_before=native("certified-fingerprint",db)
        if os.environ.get("MINIMUS_MATCHED_VISITOR")=="1":
            visitor_setup="""const path=require('node:path');const root=process.argv[1],file=process.argv[2];
const S=require(path.join(root,'src/store')),H=require(path.join(root,'src/history'));
const s=S.load(file,H.externalIdentity(path.join(root,'identity.json')),H.readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
if(s.activity||s.dead)throw Error('unexpected busy/deceased world');
const p=s.people.visitor_01;
p.present=true;p.room=s.location;p.arrivalTick=s.clock.centibeats;
p.manuallyIntroduced=false;p.targetRoom=null;p.travelRemaining=0;p.lastVisitDay=s.clock.day;
S.save(file,s);"""
            subprocess.run(['node','-e',visitor_setup,str(a.tower),str(world)],check=True)
        after=provider.snapshot()
        assert native("certified-fingerprint",db)==native_before
        assert hashlib.sha256(db.read_bytes()).hexdigest()==raw_before
        assert before["events"]==after["events"]
        offers=sorted(o["key"] for o in after["offers"])
        if os.environ.get("MINIMUS_MATCHED_VISITOR")=="1":
            assert "converse" in offers,offers
        else:
            assert "converse" not in offers,offers
        if os.environ.get("MINIMUS_TEST_FREE_AUTHORED_SEED")=="1":
            assert not native("certified-tower-progress",db,epoch,"observation:"+after["revision"][:48])["seen"]
            print(json.dumps(dict(prior_choices=prior, physical_offers=offers, snapshot=provider.observe().first_person, frozen_fingerprint=native_before["state_sha256"], physical_history_unchanged=True, source_epoch=epoch)),flush=True)
            return
        obs=host("observe")
        assert obs["observed_only"] and obs["pending"] is None
        fingerprint=native("certified-fingerprint",db)["state_sha256"]
        immutable=hashlib.sha256(db.read_bytes()).hexdigest()
        world_hash=hashlib.sha256(world.read_bytes()).hexdigest()
        choices={}
        for label,p4,attention_lesion,projection_lesion,identity_off,rehearsal_off in (
            ("off",0,0,0,0,0),("full",1,0,0,0,0),("identity_only",1,0,0,0,1),
            ("rehearsal_only",1,0,0,1,0),("both_removed",1,0,0,1,1),
            ("sham",1,0,0,0,0),("restored",1,0,0,0,0)):
            path=a.out/label;path.mkdir()
            d,w=path/"native.sqlite3",path/"world.json"
            frozen_copy(db,d);shutil.copyfile(world,w)
            for suffix in (".snapshots",".events"):
                folder=world.with_name(world.name+suffix)
                if folder.is_dir():shutil.copytree(folder,w.with_name(w.name+suffix))
            assert native("certified-fingerprint",d)["state_sha256"]==fingerprint
            assert hashlib.sha256(w.read_bytes()).hexdigest()==world_hash
            env=dict(os.environ,PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4=str(p4),
                PRETORIUS_EXPERIMENTAL_CONTEXT_ATTENTION_LESION=str(attention_lesion),
                PRETORIUS_EXPERIMENTAL_P4_PROJECTION_LESION=str(projection_lesion),
                MINIMUS_TEST_IDENTITY_FACTOR_OFF=str(identity_off),MINIMUS_TEST_REHEARSAL_FACTOR_OFF=str(rehearsal_off))
            proc=subprocess.run(["node",str(HERE/"tower_provider/tower_lifecycle.js"),str(a.tower),str(w),epoch,str(d),str(a.exe),str(key),"reserve"],env=env,capture_output=True,text=True,timeout=180)
            assert proc.returncode==0,proc.stderr
            r=json.loads(proc.stdout);assert not r["admitted"] and r["pending"]
            policy=r["pending"]["policy"]
            audit=json.loads(table(d,"select state_pressure_json from policy_decisions where id=?",(policy,))[0][0])
            mid=audit["observation_memory_id"]
            event,text=table(d,"select source_event_id,text from memories where id=?",(mid,))[0]
            assert table(db,"select source_event_id,text from memories where id=?",(mid,))==[(event,text)]
            ap=audit["offer_appraisals"]
            choices[label]=dict(arm_flags=[p4,attention_lesion,projection_lesion,identity_off,rehearsal_off],choice=r["pending"]["choice"],observation_memory=mid,observation_hash=hashlib.sha256(text.encode()).hexdigest(),scores={k:v["final_score"] for k,v in ap.items()},history={k:v["state_pressure"]["families"]["history"] for k,v in ap.items()})
            choices[label]["retrieval"]={k:v for k,v in audit["shared_direct_memory_scores"]}
            choices[label]["ranking"]=sorted(ap,key=lambda k:(-ap[k]["final_score"],k))
            assert choices[label]["ranking"][0]==r["pending"]["choice"]
            if os.environ.get("MINIMUS_TEST_EARLY_DELIVERY")=="1":
                def dispatch():
                    run=subprocess.run(["node",str(HERE/"tower_provider/tower_lifecycle.js"),
                        str(a.tower),str(w),epoch,str(d),str(a.exe),str(key),"dispatch"],
                        env=env,capture_output=True,text=True,timeout=180)
                    assert run.returncode==0,(label,run.stderr)
                    out=json.loads(run.stdout)
                    if out.get("dispatched_only"):
                        assert out["pending"]==r["pending"]
                        assert out["pulse_receipt"]["requestId"]=="native_"+policy
                    else:
                        assert out.get("recovered") and out["terminal"]
                        assert out["policy"]==policy and out["selected"]==r["pending"]["choice"]
                    return out
                pulse=dispatch()["pulse_receipt"]
                assert pulse["replayed"] is False
                sink=d.with_name(d.name+".written-transcript")
                def record():
                    if not table(d,"select 1 from sqlite_master where type='table' and name='emissions'"):
                        return []
                    return table(d,"select delivery_key,content,state,sink_id from emissions where delivery_key=?",
                                 ("tower-conversation:"+policy,))
                rows=record()
                files=sorted(sink.glob("*.txt")) if sink.exists() else []
                if r["pending"]["choice"]=="converse":
                    assert len(files)==1 and len(rows)==1
                    delivery,content,state,receiver=rows[0]
                    assert files[0].read_text()==content and state=="acknowledged"
                    assert receiver=="local-written-transcript"
                    owned=table(d,"select text,external,evidence_class from memories where source=?",
                                ("local-emission:"+delivery,))
                    assert len(owned)==1 and content in owned[0][0]
                    assert owned[0][1:]==(0,"lived_runtime_memory")
                    transcript=content
                else:
                    assert not files and not rows
                    transcript=None
                before_repeat=native("certified-fingerprint",d)
                def cadence():
                    q=subprocess.run([str(a.exe),"certified-tower-cadence",str(d),epoch],
                                     env=env,check=True,capture_output=True,text=True,timeout=120)
                    return json.loads(q.stdout)
                cadence_before=cadence()
                replay=dispatch()
                assert cadence()==cadence_before
                if replay.get("dispatched_only"):
                    q=replay["pulse_receipt"]
                    assert q["replayed"] is True and q["cursor"]==pulse["cursor"]
                    assert native("certified-fingerprint",d)==before_repeat
                else:
                    assert replay["completed"]!=replay["failed"]
                if rows:
                    assert table(d,"select text,external,evidence_class from memories where source=?",
                                 ("local-emission:"+rows[0][0],))==owned
                assert record()==rows
                if rows and os.environ.get("MINIMUS_TEST_VISITOR_LEXICAL")=="1":
                    heard=table(d,"select id,source_event_id,text from memories where text like ?",
                                ("I heard Rosa Brandl say, %",))
                    assert len(heard)==1,(label,heard)
                    mid,evt,body=heard[0]
                    found=table(d,"select value from meta where key=?",("expression:heard-moves:"+mid,))
                    expected=os.environ.get("MINIMUS_TEST_VISITOR_LEXICAL_EXPECT")=="1"
                    assert bool(found)==expected,(label,body,found)
                    if found:
                        move=json.loads(found[0][0]);raw=body.encode()
                        assert move["actor"]=="Rosa Brandl" and move["event_id"]==evt
                        assert move["content_sha256"]==hashlib.sha256(raw).hexdigest()
                        assert move["authority"]=="lexical_only"
                        assert move["spans"] and not any(x["flags"]&1 for x in move["spans"])
                        assert b"".join(raw[x["offset"]:x["offset"]+x["length"]] for x in move["spans"])==raw
                    assert not table(d,"select value from meta where key=?",("expression:event-intent:"+evt,))
                    choices[label]["generated_visitor_evidence"]={"text":body,"lexically_indexed":bool(found),
                         "no_incoming_question":True,"source_event_id":evt}
                assert (sorted(sink.glob("*.txt")) if sink.exists() else [])==files
                choices[label]["dispatch"]={"same_reserved_action":True,"written_transcript":transcript,
                     "acknowledged":bool(rows),"owned_self_hearing":bool(rows),
                     "cold_restart_duplicated_no_pulse_or_delivery":True,
                     "cold_restart_mode":"reconciled_terminal" if replay.get("recovered") else "replayed_pending"}
                if rows and label in ("off","identity_only") and os.environ.get("MINIMUS_TEST_SECOND_VISIT")=="1":
                    pairs={}
                    common=native("certified-fingerprint",d)["state_sha256"]
                    common_world=hashlib.sha256(w.read_bytes()).hexdigest()
                    arms=[]
                    for tag,retrieve,topic in (("off",0,0),("on",1,0),("topic",1,1),("topic-no-heard",0,1)):
                        mirror=path/("same-input-"+tag);mirror.mkdir()
                        db_copy,world_copy=mirror/d.name,mirror/w.name
                        frozen_copy(d,db_copy);shutil.copyfile(w,world_copy)
                        for suffix in (".snapshots",".events"):
                            old=w.with_name(w.name+suffix)
                            if old.is_dir():shutil.copytree(old,world_copy.with_name(world_copy.name+suffix))
                        sink_copy=mirror/sink.name
                        shutil.copytree(sink,sink_copy)
                        assert native("certified-fingerprint",db_copy)["state_sha256"]==common
                        assert hashlib.sha256(world_copy.read_bytes()).hexdigest()==common_world
                        arms.append((tag,retrieve,topic,db_copy,world_copy,sink_copy))
                    for tag,retrieve,topic,second_db,second_world,second_sink in arms:
                        pair_env=dict(env,MINIMUS_EXPERIMENT_PREFER_HEARD_CONTEXT=str(retrieve),
                            MINIMUS_EXPERIMENT_TOWER_TOPICAL_REPLY=str(topic))
                        branch=SmallTowerSource(a.tower,second_world)
                        later=[]
                        initial_actor_event=choices[label]["generated_visitor_evidence"]["source_event_id"]
                        for i in range(12):
                            snap=branch.snapshot()
                            proc2=subprocess.run(["node",str(HERE/"tower_provider/tower_lifecycle.js"),
                                str(a.tower),str(second_world),epoch,str(second_db),str(a.exe),str(key),"cycle"],
                                env=pair_env,capture_output=True,text=True,timeout=180)
                            assert proc2.returncode==0,(label,i,proc2.stderr)
                            cur=json.loads(proc2.stdout)
                            assert cur["terminal"] and cur["completed"]!=cur["failed"]
                            pid2=cur["policy"]
                            row=table(second_db,"select state_pressure_json from policy_decisions where id=?",(pid2,))
                            assert len(row)==1
                            ctx=json.loads(row[0][0])
                            follow=dict(wake=i+1,choice=cur["selected"],completed=cur["completed"],
                                converse_offered=any(o["key"]=="converse" for o in snap["offers"]),
                                social_context=ctx.get("social_context"))
                            if cur["selected"]=="converse":
                                key2="tower-conversation:"+pid2
                                got=table(second_db,"select content,state,sink_id from emissions where delivery_key=?",(key2,))
                                assert len(got)==1 and got[0][1:]==("acknowledged","local-written-transcript")
                                line=got[0][0]
                                assert (second_sink/(pid2+".txt")).read_text()==line
                                audit2=json.loads(table(second_db,"select value from meta where key=?",
                                                ("expression:tower-intent:"+pid2,))[0][0])
                                follow.update(exact_written=line,intent=audit2.get("intent"),
                                              reply_candidate=audit2.get("reply_candidate"),
                                              original_visitor_event=initial_actor_event)
                                latest=table(second_db,"select text from memories where source=?",("local-emission:"+key2,))
                                assert len(latest)==1 and line in latest[0][0]
                            later.append(follow)
                            if cur["selected"]=="converse":
                                break
                        if tag=="topic" and os.environ.get("MINIMUS_TEST_REJOINDER_NEXT")=="1":
                            initial=later[-1]
                            assert initial["choice"]=="converse" and initial["intent"]=="attributed_rejoinder"
                            records=table(second_db,"select value from meta where key=?",("expression:tower-intent:"+pid2,))
                            assert len(records)==1
                            witness=json.loads(records[0][0])["grounded_visitor"]
                            assert witness["event_id"]==initial_actor_event and witness["authority"]=="lexical_only"
                            assert witness["statement_truth_verified"] is False
                            initial["receipt_evidence"]=witness
                            # Match the exact acknowledged topical state before testing repetition.
                            f3=native("certified-fingerprint",second_db)["state_sha256"]
                            w3=hashlib.sha256(second_world.read_bytes()).hexdigest()
                            continuations={}
                            for label3,mask,quiet in (("unfiltered",0,0),("guarded",1,0),("quiet",1,1)):
                                fork=second_db.parent/("same-delivered-"+label3);fork.mkdir()
                                further_db,further_world=fork/second_db.name,fork/second_world.name
                                further_sink=fork/second_sink.name
                                frozen_copy(second_db,further_db);shutil.copyfile(second_world,further_world)
                                for suffix in (".snapshots",".events"):
                                    old=second_world.with_name(second_world.name+suffix)
                                    if old.is_dir():shutil.copytree(old,further_world.with_name(further_world.name+suffix))
                                shutil.copytree(second_sink,further_sink)
                                assert native("certified-fingerprint",further_db)["state_sha256"]==f3
                                assert hashlib.sha256(further_world.read_bytes()).hexdigest()==w3
                                further_env=dict(pair_env,MINIMUS_EXPERIMENT_TOWER_REJOINDER_DEDUP=str(mask),
                                                 MINIMUS_EXPERIMENT_TOWER_QUIET_REPEAT=str(quiet))
                                after=[]
                                for _ in range(4):
                                    proc3=subprocess.run(["node",str(HERE/"tower_provider/tower_lifecycle.js"),
                                        str(a.tower),str(further_world),epoch,str(further_db),str(a.exe),str(key),"cycle"],
                                        env=further_env,capture_output=True,text=True,timeout=180)
                                    assert proc3.returncode==0,proc3.stderr
                                    step=json.loads(proc3.stdout)
                                    assert step["terminal"] and step["completed"]!=step["failed"]
                                    follow3={"choice":step["selected"],"completed":step["completed"]}
                                    if step["selected"]=="converse":
                                        pid3=step["policy"]
                                        got=table(further_db,"select content,state,sink_id from emissions where delivery_key=?",("tower-conversation:"+pid3,))
                                        if quiet:
                                            assert step["completed"] and not got
                                            assert not (further_sink/(pid3+".txt")).exists()
                                            assert not table(further_db,"select id from memories where source=?",("local-emission:tower-conversation:"+pid3,))
                                            marker=table(further_db,"select value from meta where key=?",("expression:tower-withheld:"+pid3,))
                                            preview=native("certified-tower-expression-preview",further_db,epoch,pid3)
                                            assert marker==[("already_acknowledged_testimony",)]
                                            assert preview=={"state":"withheld","reason":"already_acknowledged_testimony"}
                                            follow3.update(withheld=preview["reason"],emission=False,self_heard=False)
                                            after.append(follow3)
                                            continue
                                        assert len(got)==1 and got[0][1:]==("acknowledged","local-written-transcript")
                                        assert (further_sink/(pid3+".txt")).read_text()==got[0][0]
                                        held=json.loads(table(further_db,"select value from meta where key=?",("expression:tower-intent:"+pid3,))[0][0])
                                        packet=json.loads(table(further_db,"select state_pressure_json from policy_decisions where id=?",(pid3,))[0][0])
                                        ctx3=packet.get("social_context")
                                        selected3=table(further_db,"select text,source_event_id,created_tick from memories where id=?",(ctx3["memory_id"],)) if ctx3 else []
                                        follow3.update(text=got[0][0],intent=held["intent"],prior_public_tick=held["prior_public_tick"],
                                            selected_context=selected3,receipt_evidence=held.get("grounded_visitor"),same_bytes_as_rejoinder=got[0][0]==initial["exact_written"])
                                    after.append(follow3)
                                continuations[label3]=after
                            initial["after_public_rejoinder"]=continuations["unfiltered"]
                            initial["after_public_rejoinder_dedup"]=continuations["guarded"]
                            initial["after_public_rejoinder_quiet"]=continuations["quiet"]
                            initial["post_delivery_matched"]={"fingerprint":f3,"world":w3}
                        pairs[tag]=later
                    choices[label]["paired_continuation"]={"frozen_fingerprint":common,"frozen_world":common_world,"arms":pairs}

        for row in choices.values():
            assert row["observation_memory"]==choices["off"]["observation_memory"]
            assert row["scores"].keys()==choices["off"]["scores"].keys()
        for label in ("sham","restored"):
            assert choices[label]==choices["full"]
        assert hashlib.sha256(db.read_bytes()).hexdigest()==immutable
        assert hashlib.sha256(world.read_bytes()).hexdigest()==world_hash
        print(json.dumps(dict(prior_choices=prior,physical_offers=offers,observation_event=obs["observation_event_id"],frozen_fingerprint=fingerprint,frozen_world=world_hash,arms=choices),indent=2))
        return
    if a.expression_assembly:
        assert not a.fail_sleep and not a.progress_controls
        conversation=None
        choices=[]
        # First let the verified fatigue fixture exercise sleep, recall and
        # reading. This is the same cartridge and physical world throughout.
        for _ in range(a.cycles//2):
            step=host()
            assert step["terminal"] and step["completed"]!=step["failed"]
            choices.append(step["selected"])
            if verify_assembly(db,native)[0] and verify_dream_lineage(db):
                break
        assert verify_assembly(db,native)[0] and verify_dream_lineage(db),("Missing initial sleep/read coverage",choices)
        # Introduce a controlled physical encounter AFTER the first phase.
        # This changes only world conditions, not the native brain, the
        # clock, prior events, pulse ledger, or its choice of action.
        # The original provider offers a co-present caller; all ordinary
        # alternative actions remain available. No speech or event is seeded.
        physical_before=provider.snapshot()
        assert not physical_before["busy"] and not physical_before["deceased"]
        fingerprint=native("certified-fingerprint",db)
        cadence=native("certified-tower-cadence",db,epoch)
        visitor_js="""const path=require('node:path');const root=process.argv[1],file=process.argv[2];
const S=require(path.join(root,'src/store')),H=require(path.join(root,'src/history'));
const s=S.load(file,H.externalIdentity(path.join(root,'identity.json')),H.readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
if(s.activity||s.dead)throw Error('unexpected busy/deceased world');
const p=s.people.visitor_01;
p.present=true;p.room=s.location;p.arrivalTick=s.clock.centibeats;
p.manuallyIntroduced=false;p.targetRoom=null;p.travelRemaining=0;p.lastVisitDay=s.clock.day;
s.needs.energy=78;s.needs.hunger=18;s.needs.company=0;
S.save(file,s);"""
        subprocess.run(['node','-e',visitor_js,str(a.tower),str(world)],check=True)
        assert native("certified-fingerprint",db)==fingerprint
        assert native("certified-tower-cadence",db,epoch)==cadence
        assert provider.snapshot()["events"]==physical_before["events"]
        assert any(o["key"]=="converse" for o in provider.snapshot()["offers"])
        print(json.dumps(dict(assembly_fixture="staged_physical_visitor_after_native_sleep_and_read",
                              prior_choices=choices,canonical_state_unchanged=True,
                              physical_history_unchanged=True)),flush=True)
        for _ in range(a.cycles-len(choices)):
            step=host()
            assert step["terminal"] and step["completed"]!=step["failed"]
            choices.append(step["selected"])
            if step["selected"]=="converse":
                conversation=step
                break
        assert conversation is not None,"Native selector never used the real conversation opportunity"
        pid=conversation["policy"]
        assert verify_assembly(db,native)[1]>=1
        preview=native("certified-tower-expression-preview",db,epoch,pid)
        assert preview["state"]=="acknowledged"
        before=hashlib.sha256(db.read_bytes()).hexdigest()
        msg="\n".join(("MINIMUS:tower-written-sink:v1",epoch,pid,preview["key"],
                       preview["digest"],"local-written-transcript"))
        token=a.out/"ack-token";token.write_text("0"*64)
        denied=subprocess.run([str(a.exe),"certified-tower-expression-ack",str(db),epoch,pid,str(token)],
                              capture_output=True,text=True,timeout=120)
        assert denied.returncode!=0 and hashlib.sha256(db.read_bytes()).hexdigest()==before
        token.write_text(hmac.new(bytes.fromhex(KEY),msg.encode(),hashlib.sha256).hexdigest())
        again=native("certified-tower-expression-ack",db,epoch,pid,token)
        assert again["replayed"] and hashlib.sha256(db.read_bytes()).hexdigest()==before
        resolved=json.loads(table(db,"SELECT value FROM meta WHERE key=?",("expression:tower-intent:"+pid,))[0][0])
        assert resolved["status"]=="resolved" and resolved["self_heard_memory_id"]==again["memory_id"]
        assert again["memory_id"] in native("policy-bridge",db,"--certified-retrieval")["owned_memory_ids"]
        request=table(db,"SELECT prior_tick,final_tick FROM minimus_native_requests WHERE id=?",("tower-expression:"+pid,))
        assert len(request)==1 and request[0][1]==request[0][0]+1
        print(json.dumps(dict(expression_actual_delivery=True,forged_ack_refused=True,
                              cold_ack_replay_immutable=True,owned_self_perception=True)),flush=True)
        # Continue this exact cartridge and world, not a separately prepared
        # dream/reading fixture. No new goals or selected actions supplied.
        # Require actual sleep recall and Conclave reading on the same lifetime.
        for _ in range(a.cycles-len(choices)):
            reads,spoken=verify_assembly(db,native)
            if reads and spoken and verify_dream_lineage(db):
                break
            step=host()
            assert step["terminal"] and step["completed"]!=step["failed"]
            choices.append(step["selected"])
        reads,spoken=verify_assembly(db,native)
        recalls=verify_dream_lineage(db)
        assert reads and spoken and recalls,("Incomplete ten-organ trajectory",choices,reads,spoken,recalls)
        assert_progress(native,db,provider,epoch)
        verify_lived_appraisals(db,provider,epoch)
        life=verify_life_outcomes(db,provider,epoch,choices)
        private=verify_unprompted_private_activity(db,choices)
        with sqlite3.connect(db) as conn:
            conn.row_factory=sqlite3.Row
            history=verify_subject_history(conn)
            checkpoint=conn.execute("SELECT neural_tick,initial_tick,generation FROM minimus_native_checkpoint").fetchone()
            receipts=conn.execute("SELECT count(*),max(generation) FROM minimus_native_requests").fetchone()
        assert checkpoint[0]>checkpoint[1] and receipts[0]==receipts[1]==checkpoint[2]
        organs={item.get("organ") for entry in history for item in entry["content"]}
        assert {"Sensus","Corpus","Affectus","Noesis","Expression","Phantasmagorium"}<=organs,organs
        print(json.dumps(dict(ten_organ_assembly_exercised=True,one_cartridge=True,
                              choices=choices,conclave_reads=reads,expression_deliveries=spoken,
                              owned_dream_recalls=recalls,history_entries=len(history),
                              neural_steps=checkpoint[0]-checkpoint[1],**life,**private)),flush=True)
        return
    if a.natural:
        assert not a.fail_sleep and not a.progress_controls
        run_natural_life(a,db,provider,epoch,native,host,assert_progress,verify_lived_appraisals)
        if a.mnemosyne_p4:verify_native_p4(db)
        if a.mnemosyne_p5_p6:verify_native_p5_p6(db)
        # Independent arithmetic over the original verified save, not the
        # host's signed aggregate or event cursor.
        ledger_js="""const path=require('node:path');const root=process.argv[1],file=process.argv[2];
const S=require(path.join(root,'src/store')),H=require(path.join(root,'src/history'));
const s=S.load(file,H.externalIdentity(path.join(root,'identity.json')),H.readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
const records=Object.values(s.doctorWorld.requests);
console.log(JSON.stringify(records.map(x=>x.result)));"""
        records=json.loads(subprocess.check_output(["node","-e",ledger_js,str(a.tower),str(world)],text=True))
        expected={"count":len(records),"elapsed":sum(r["elapsed"] for r in records)}
        cadence=native("certified-tower-cadence",db,epoch)
        assert {k:cadence[k] for k in expected}==expected and expected["count"]>=a.cycles
        assert cadence["motor_authority"] is False
        assert len(cadence["chain"])==64
        # Independently reconstruct the original ledger prefix before every dispatch.
        prefixes={};elapsed=0
        for i,r in enumerate(records):
            if r["requestId"].startswith("native_"):
                prefixes[r["requestId"][7:]]=(i,elapsed)
            elapsed+=r["elapsed"]
        policies=table(db,"SELECT id,state_pressure_json FROM policy_decisions WHERE trigger='native_situated_source_choice'")
        route_checks=0;positive=0
        for pid,raw in policies:
            supply=json.loads(raw)["remembered_supply"]
            count,total=prefixes[pid]
            assert supply["cadence_count"]==(count or None)
            assert supply["cadence_elapsed"]==(total if count else None)
            if count:
                assert len(supply["cadence_chain"])==64
            garden=supply["last_garden_policy_id"]
            if garden is not None and count and prefixes[garden][0]:
                assert supply["route_cadence_implemented"] is True
                assert supply["route_elapsed_lower_bound"]==total-prefixes[garden][1]
                route_checks+=1;positive+=supply["route_elapsed_lower_bound"]>0
            else:
                assert supply["route_elapsed_lower_bound"]==0
        assert route_checks>0 and positive>0
        verify_assembly(db,native)
        recalls=verify_dream_lineage(db)
        print(json.dumps(dict(verified_dream_lineage=recalls)))
        print(json.dumps(dict(physical_receipt_count=cadence["count"],verified_elapsed_pulses=cadence["elapsed"],
                              physical_duration_matches_original=True,physical_duration_used_for_policy=True,
                              actual_route_cadence_comparisons=route_checks,positive_route_elapsed=positive)))
        return
    first=host('reserve');p=first['pending']
    assert p['choice']=='sleep',p
    assert provider.snapshot()['revision']==snap['revision']
    assert_progress(native,db,provider,epoch)
    assert native('certified-tower-status',db,epoch)['pending']==p
    # Fresh host process dispatches the exact same persisted reservation.
    second=host('dispatch');assert second['pending']==p
    assert second['pulse_receipt']['replayed'] is False
    dispatched_world=provider.snapshot()
    cadence_before=native('certified-tower-cadence',db,epoch)
    replay=host('dispatch');assert replay['pending']==p
    assert native('certified-tower-cadence',db,epoch)==cadence_before
    assert cadence_before['count']==1 and cadence_before['elapsed']==second['pulse_receipt']['elapsed']
    replay_receipt=dict(replay['pulse_receipt'])
    assert replay_receipt.pop('replayed') is True
    first_receipt=dict(second['pulse_receipt']);first_receipt.pop('replayed')
    assert replay_receipt==first_receipt,(first_receipt,replay_receipt)
    replayed_world=provider.snapshot()
    assert replayed_world['revision']==dispatched_world['revision']
    assert replayed_world['cursor']==dispatched_world['cursor']
    assert replayed_world['events']==dispatched_world['events']
    assert native('certified-tower-status',db,epoch)['pending']==p
    print(json.dumps(dict(original_pulse_replay_exact=True,duplicate_physical_advance=False,elapsed=first_receipt['elapsed'])))
    if a.progress_controls:
        assert a.fault is not None and not a.fail_sleep
        run_progress_controls(a,native,host,db,provider,epoch,KEY,p)
        return
    if a.fail_sleep:
        # The original provider, not the test, emits a real policy-linked
        # failure when a previously started sleep loses its physical bed.
        assert provider.snapshot()['busy']
        impairment="""const path=require('node:path');const root=process.argv[1],file=process.argv[2];
const S=require(path.join(root,'src/store'));const H=require(path.join(root,'src/history'));
const s=S.load(file,H.externalIdentity(path.join(root,'identity.json')),H.readCanon(path.join(root,'canon/Pretorius_v12_450_Events_Complete.jsonl')));
if(s.activity?.kind!=='sleep')throw Error('sleep not in progress');
s.worldLosses.bed=s.clock.centibeats+10000000;S.save(file,s);"""
        subprocess.run(['node','-e',impairment,str(a.tower),str(world)],check=True)
        done=host()
        assert done['terminal'] and done['failed'] and not done['completed'] and done['policy']==p['policy']
        assert native('certified-tower-status',db,epoch)['pending'] is None
        assert table(db,"SELECT status FROM commitments WHERE id=?",(p['commitment_id'],))[0][0]=='broken'
        actual=next(e for e in provider.snapshot()['events'] if e['kind']=='action_failed' and e['policyRef']==p['policy'])
        r=provider.event_receipt(actual);assert provider.verify_receipt(r) and r.kind=='observation'
        assert table(db,"SELECT count(*) FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%'")[0][0]==0
        memory=table(db,"SELECT id FROM memories WHERE source=?",('virtual-world:small-tower:'+epoch+':observation:'+r.event_id,))[0][0]
        drivers=json.loads(table(db,"SELECT driver_json FROM minimus_affectus_events WHERE memory_id=?",(memory,))[0][0])
        assert [d['kind'] for d in drivers]==['goal_impediment']
        assert_progress(native,db,provider,epoch)
        # Replan from real post-failure conditions, not a retry of the old goal.
        again=host('reserve');assert again['pending']['policy']!=p['policy']
        verify_lived_appraisals(db,provider,epoch)
        print(json.dumps(dict(native_failed_sleep=1,broken_commitment=1,goal_impediment=1,dreams_after_failed_sleep=0,replanned=1,physical_impairment_fixture=True)))
        return
    # A fresh process resumes/reconciles the actual completion without policy input.
    previous_dream_affect=os.environ.get('PRETORIUS_EXPERIMENTAL_DREAM_AFFECT')
    os.environ['PRETORIUS_EXPERIMENTAL_DREAM_AFFECT']='1'
    try:
        done=host()
    finally:
        if previous_dream_affect is None:
            os.environ.pop('PRETORIUS_EXPERIMENTAL_DREAM_AFFECT',None)
        else:
            os.environ['PRETORIUS_EXPERIMENTAL_DREAM_AFFECT']=previous_dream_affect
    assert done['completed'] and done['policy']==p['policy'] and done['selected']=='sleep'
    assert native('certified-tower-status',db,epoch)['pending'] is None
    assert table(db,"SELECT status FROM commitments WHERE id=?",(p['commitment_id'],))[0][0]=='kept'
    assert_progress(native,db,provider,epoch)
    source_events=provider.snapshot()['events']
    actual=next(e for e in source_events if e['kind']=='completed' and e['operation']=='sleep' and e['policyRef']==p['policy'])
    report_rows=table(db,"SELECT value FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%'")
    assert len(report_rows)==1
    report=json.loads(report_rows[0][0]);assert report['operation']=='sleep' and report['night']==1
    assert report['epistemic_status']=='dreamed_not_lived' and not report['factual_memory_eligible'] and not report['world_authority'] and not report['motor_authority']
    source_memory=table(db,"SELECT source,evidence_class FROM memories WHERE id=?",(report['source_memory_id'],))[0]
    receipt=provider.event_receipt(actual);assert provider.verify_receipt(receipt)
    assert source_memory[0]=='virtual-world:small-tower:'+epoch+':action:'+receipt.event_id
    assert source_memory[1]=='lived_runtime_memory'
    recollected=bool(report['recollection_memory_id'])
    drivers=json.loads(table(db,'SELECT driver_json FROM minimus_affectus_events WHERE memory_id=?', (report['source_memory_id'],))[0][0])
    assert [d['kind'] for d in drivers]==(['rest_density','novelty'] if recollected else ['rest_density']),drivers
    if recollected:
        novelty=drivers[-1]
        assert novelty['dream_memory_id']==report['recollection_memory_id']
        assert abs(novelty['magnitude']-report['recalled_impact'])<1e-9
        before_affect=drivers[-2]['state_after'];after_affect=novelty['state_after']
        assert all(before_affect[k]==after_affect[k] for k in (0,2,3))
        assert after_affect[1]>before_affect[1]
        # A recalled dream must not introduce a second affect update on replay.
        affect_rows_before = table(db, 'SELECT * FROM minimus_affectus_events WHERE memory_id=?', (report['source_memory_id'],))
        assert len(affect_rows_before) == 1, affect_rows_before
        native('certified-tower-status', db, epoch)
        assert table(db, 'SELECT * FROM minimus_affectus_events WHERE memory_id=?', (report['source_memory_id'],)) == affect_rows_before
        print(json.dumps(dict(dream_affect_driver=novelty,rest_driver=drivers[-2],epistemic_status='dreamed_not_lived')),flush=True)
        mid=report['recollection_memory_id'];r=table(db,"SELECT kind,evidence_class,external,text FROM memories WHERE id=?",(mid,))[0]
        assert r[:3]==('dream_recollection','dreamed_not_lived',1) and r[3].startswith('I recall a dream: ')
        q=a.out/'dream-query.txt';q.write_text(r[3])
        preview=native('policy-bridge',db,'--certified-retrieval',q,48,dream_association=False)
        assert mid in preview['owned_memory_ids']
        # Selective scratch-only lesion: preserve the same authenticated
        # recollection and query, remove its impact-derived weight only.
        impact_before=hashlib.sha256(db.read_bytes()).hexdigest()
        lesion=native('policy-bridge',db,'--certified-retrieval',q,48,dream_association=False,dream_impact_lesion=True)
        sham=native('policy-bridge',db,'--certified-retrieval',q,48,dream_association=False)
        restored_impact=native('policy-bridge',db,'--certified-retrieval',q,48,dream_association=False)
        assert preview==sham==restored_impact
        score0=dict(lesion['direct_memory_scores'])
        score1=dict(preview['direct_memory_scores'])
        assert mid in score0 and mid in score1
        assert score1[mid]>score0[mid], (score1[mid],score0[mid])
        assert score1.keys() == score0.keys(), ("Impact lesion changed candidate membership", score1.keys()-score0.keys(), score0.keys()-score1.keys())
        assert all(abs(score1[k]-score0[k])<1e-9 for k in score1 if k!=mid)
        assert len(lesion["direct_memory_scores"]) == len(score0), "Duplicate lesion candidates"
        assert len(preview["direct_memory_scores"]) == len(score1), "Duplicate intact candidates"
        assert hashlib.sha256(db.read_bytes()).hexdigest()==impact_before
        print(json.dumps(dict(experiment='dream-impact-retrieval-lesion',recall=mid,
                              intact_score=score1[mid],lesion_score=score0[mid],
                              ranked_changed=[row[0] for row in preview['ranked_memory_scores']]!=[row[0] for row in lesion['ranked_memory_scores']],
                              behavioral_qualification=False)),flush=True)
        # Real recalled dream from the native completion, not a seeded answer.
        # Compare the exact same sealed cartridge, then restore the feature.
        before=hashlib.sha256(db.read_bytes()).hexdigest()
        q.write_text("",encoding="utf-8")
        baseline=native("policy-bridge",db,"--certified-retrieval",q,48,dream_association=False)
        intact=native("policy-bridge",db,"--certified-retrieval",q,48)
        restored=native("policy-bridge",db,"--certified-retrieval",q,48,dream_association=True)
        assert intact==restored
        assert baseline==native("policy-bridge",db,"--certified-retrieval",q,48,dream_association=False)
        import math
        for control in (baseline, intact, restored):
            rows = control["direct_memory_scores"]
            ids = [row[0] for row in rows]
            assert len(ids) == len(set(ids)), ("Duplicate direct memory candidates", ids)
            assert all(math.isfinite(row[1]) for row in rows), rows
            assert all(math.isfinite(row[1]) for row in control["ranked_memory_scores"])
        a0 = dict(baseline["direct_memory_scores"])
        a1 = dict(intact["direct_memory_scores"])
        cues=set(report["recalled_cue_ids"])
        delta={k:a1[k]-a0[k] for k in a0.keys()&a1.keys()}
        assert any(0<delta.get(k,0)<=.100000001 for k in cues),delta
        assert all(abs(v)<1e-9 or (k in cues and 0<v<=.100000001) for k,v in delta.items())
        # A lesion must not silently remove candidates from the comparison.
        assert a0.keys() == a1.keys(), (a0.keys()-a1.keys(), a1.keys()-a0.keys())
        assert mid in a0 and cues <= a0.keys(), (mid, cues, a0.keys())
        assert abs(delta[mid])<1e-9
        # Ranking must reflect the same scored population, without duplicates.
        for preview in (baseline, intact, restored):
            ranked = preview["ranked_memory_scores"]
            ids = [row[0] for row in ranked]
            assert len(ids) == len(set(ids)), ids
            assert set(ids) <= dict(preview["direct_memory_scores"]).keys(), ids
        q.write_text("zzqxnoassociation",encoding="utf-8")
        assert native("policy-bridge",db,"--certified-retrieval",q,48,dream_association=False)==native(
            "policy-bridge",db,"--certified-retrieval",q,48,dream_association=True)
        assert hashlib.sha256(db.read_bytes()).hexdigest()==before
        print(json.dumps(dict(experiment="BQ-07-association",recall=mid,
                              cue_deltas={k:delta.get(k) for k in cues},
                              ranking_changed=[x[0] for x in baseline["ranked_memory_scores"]]!=[x[0] for x in intact["ranked_memory_scores"]],
                              behavioral_qualification=False)),flush=True)
        with sqlite3.connect(db) as conn:
            conn.row_factory=sqlite3.Row
            h=verify_subject_history(conn)
        assert any(e['phase']=='imagination' and e['content'][0]['attribution']=='dreamed' for e in h)
        # Compare actual autonomous reservations on frozen matched brain/world
        # pairs. Keep dream narrative and impact intact; lesion ONLY weighting.
        # Do not require a different winner: a null behavioral result is valid.
        before_db=hashlib.sha256(db.read_bytes()).hexdigest()
        before_world=hashlib.sha256(world.read_bytes()).hexdigest()
        # Match the actual cognitive input, not just the physical snapshot.
        # Native acquisition allocates random event and memory identifiers.
        # Conclave's original Llull/Bruno/geomancy methods use that event ID
        # as a seed, so acquiring separately after a fork changes the query
        # independently of the dream lesion. Acquire once through the real
        # provider, then fork BEFORE interpretation, deliberation or choice.
        def copy_pair(source_db,source_world,directory):
            directory.mkdir()
            dest_db=directory/"native.sqlite3"
            dest_world=directory/"world.json"
            frozen_copy(source_db,dest_db)
            shutil.copyfile(source_world,dest_world)
            for suffix in (".snapshots",".events"):
                sidecar=source_world.with_name(source_world.name+suffix)
                if sidecar.is_dir():
                    shutil.copytree(sidecar,dest_world.with_name(dest_world.name+suffix))
            return dest_db,dest_world
        def run_pair(db_path,world_path,mode,env):
            proc=subprocess.run(["node",str(HERE/"tower_provider/tower_lifecycle.js"),
                                 str(a.tower),str(world_path),epoch,str(db_path),
                                 str(a.exe),str(key),mode],env=env,
                                capture_output=True,text=True,timeout=180)
            assert proc.returncode==0,(mode,proc.stderr)
            return json.loads(proc.stdout)
        common_env=dict(os.environ)
        common_env.pop("PRETORIUS_EXPERIMENTAL_DREAM_ASSOCIATION",None)
        common_env.pop("PRETORIUS_EXPERIMENTAL_DREAM_IMPACT_LESION",None)
        common_env["PRETORIUS_EXPERIMENTAL_DREAM_RETRIEVAL_LESION"]="0"
        common_env["PRETORIUS_EXPERIMENTAL_DREAM_ATTENTION_LESION"]="0"
        seed_db,seed_world=copy_pair(db,world,a.out/"dream-decision-matched-input")
        previous_choices=table(seed_db,"SELECT id FROM policy_decisions WHERE trigger='native_situated_source_choice' ORDER BY id")
        observed=run_pair(seed_db,seed_world,"observe",common_env)
        assert observed["observed_only"] and observed["pending"] is None
        assert native("certified-tower-status",seed_db,epoch)["pending"] is None
        assert table(seed_db,"SELECT id FROM policy_decisions WHERE trigger='native_situated_source_choice' ORDER BY id")==previous_choices
        observation_source="virtual-world:small-tower:"+epoch+":observation:"+observed["observation_event_id"]
        ((matched_memory,matched_event,matched_text),)=table(seed_db,"SELECT id,source_event_id,text FROM memories WHERE source=? AND kind='virtual_world_observation' AND external=0",(observation_source,))
        seed_sha=hashlib.sha256(seed_db.read_bytes()).hexdigest()
        seed_world_sha=hashlib.sha256(seed_world.read_bytes()).hexdigest()
        seed_fingerprint=native("certified-fingerprint",seed_db)["state_sha256"]
        replay=run_pair(seed_db,seed_world,"observe",common_env)
        assert replay==dict(observed,admitted=[]),replay
        assert hashlib.sha256(seed_db.read_bytes()).hexdigest()==seed_sha
        assert hashlib.sha256(seed_world.read_bytes()).hexdigest()==seed_world_sha
        decisions={}
        matched_queries={}
        shared_populations={}
        for label in ("intact","lesion","attention_lesion","sham","restored"):
            copy_db,copy_world=copy_pair(seed_db,seed_world,a.out/("dream-decision-"+label))
            assert native("certified-fingerprint",copy_db)["state_sha256"]==seed_fingerprint
            assert hashlib.sha256(copy_world.read_bytes()).hexdigest()==seed_world_sha
            env=dict(common_env)
            env["PRETORIUS_EXPERIMENTAL_DREAM_RETRIEVAL_LESION"]="1" if label=="lesion" else "0"
            env["PRETORIUS_EXPERIMENTAL_DREAM_ATTENTION_LESION"]="1" if label=="attention_lesion" else "0"
            proc=subprocess.run(["node",str(HERE/"tower_provider/tower_lifecycle.js"),
                                 str(a.tower),str(copy_world),epoch,str(copy_db),
                                 str(a.exe),str(key),"reserve"],env=env,
                                capture_output=True,text=True,timeout=180)
            assert proc.returncode==0,(label,proc.stderr)
            reservation=json.loads(proc.stdout)
            assert reservation["admitted"]==[],(label,reservation)
            pending=reservation["pending"]
            raw,=table(copy_db,"SELECT state_pressure_json FROM policy_decisions WHERE id=?",
                       (pending["policy"],))[0]
            audit=json.loads(raw)
            assert audit["observation_memory_id"]==matched_memory,(label,audit["observation_memory_id"])
            assert table(copy_db,"SELECT source_event_id,text FROM memories WHERE id=?",(matched_memory,))==[(matched_event,matched_text)]
            abstract=json.loads(table(copy_db,"SELECT state_pressure_json FROM policy_decisions WHERE id=?",(audit["abstract_policy_id"],))[0][0])
            query_entry=json.loads(table(copy_db,"SELECT value FROM meta WHERE key=?",(abstract["ipseity_context"]["key"],))[0][0])
            query_text=query_entry["content"][0]["text"]
            assert hashlib.sha256(query_text.encode()).hexdigest()==abstract["raw_decision_text_sha256"]
            matched_queries[label]=query_text
            shared_populations[label]=dict(audit["shared_direct_memory_scores"])
            decisions[label]=dict(choice=pending["choice"],
                offers={k:v["final_score"] for k,v in audit["offer_appraisals"].items()},
                shared={k:v for k,v in audit["shared_direct_memory_scores"] if k in cues},
                history={k:dict(
                    admitted=sorted(set(v["state_pressure"]["source_ids"]["history"]) & cues),
                    pressure=v["state_pressure"]["families"]["history"][v["tendency"]],
                    raw_pressure=v["state_pressure"]["unclipped_families"]["history"][v["tendency"]],
                    specific=v["specific_pressure"],
                    attention=v["dream_attention_pressure"],
                    attention_memory=v["dream_attention_memory_id"],
                    tendency=v["tendency"])
                    for k,v in audit["offer_appraisals"].items()})
            # Every admitted history weight must come from the frozen shared
            # retrieval, not an independently reconstructed or stale ranking.
            shared_rows=audit["shared_direct_memory_scores"]
            shared_scores=dict(shared_rows)
            assert len(shared_scores)==len(shared_rows), shared_rows
            for offer_key,offer in audit["offer_appraisals"].items():
                state=offer["state_pressure"]
                attention=offer["dream_attention_pressure"]
                attention_id=offer["dream_attention_memory_id"]
                assert 0<=attention<=.010000001,(label,offer_key,attention)
                assert (attention_id is None)==(attention==0),(label,offer_key,attention_id)
                if attention_id is not None:
                    assert attention_id in state["source_ids"]["history"],(label,offer_key,attention_id)
                    # The selected cue must be a lived memory and share an
                    # actual action word, not just the shared narrative.
                    cue_text,external,evidence,tags=table(copy_db,"SELECT text,external,evidence_class,tags_json FROM memories WHERE id=?",(attention_id,))[0]
                    assert external==0 and evidence=="lived_runtime_memory"
                    import re
                    stop=set("the and that this with from into have has for are was were not but you your our their they its can may will would should about than then".split())
                    words=lambda text:set(re.findall(r"[a-z0-9']{3,}",text.lower()))-stop
                    assert (words(cue_text)|set().union(*(words(tag) for tag in json.loads(tags) if isinstance(tag,str))))&words(offer["text"][8:]),(cue_text,tags,offer["text"])
                if label in ("lesion","attention_lesion"):
                    assert attention==0 and attention_id is None
                prospective=audit.get("prospective_goals",{}).get("scores",{}).get(offer_key,0.)
                total=sum(offer[k] for k in ("base","regulatory","specific_pressure","developmental_pressure","procedural_pressure","dream_attention_pressure"))+prospective
                assert math.isclose(total,offer["final_score"],abs_tol=1e-12,rel_tol=1e-12),(label,offer_key,total,offer["final_score"])
                input_rows=state["history_input_scores"]
                inputs=dict(input_rows)
                assert len(inputs)==len(input_rows), input_rows
                assert set(inputs)==set(state["source_ids"]["history"])
                assert all(abs(score-shared_scores[mid])<1e-12
                           for mid,score in inputs.items()), (label,inputs,shared_scores)
            # The reserved action must be the actual deterministic score winner.
            # This is not a requirement that a lesion change the winner.
            assert pending["choice"] == min(decisions[label]["offers"],
                key=lambda k: (-decisions[label]["offers"][k], k)), decisions[label]
            assert all(math.isfinite(v["pressure"]) and math.isfinite(v["raw_pressure"])
                       for v in decisions[label]["history"].values()), decisions[label]
            # Continue each independently reserved action through the real
            # provider in a fresh process. No externally selected action.
            executed=subprocess.run(["node",str(HERE/"tower_provider/tower_lifecycle.js"),
                                     str(a.tower),str(copy_world),epoch,str(copy_db),
                                     str(a.exe),str(key),"dispatch"],env=env,
                                    capture_output=True,text=True,timeout=180)
            assert executed.returncode==0,(label,executed.stderr)
            dispatch=json.loads(executed.stdout)
            assert dispatch["pending"]==pending
            assert dispatch["dispatched_only"] is True
            assert dispatch["pulse_receipt"]["requestId"]=="native_"+pending["policy"]
            assert dispatch["pulse_receipt"]["elapsed"]>0
            decisions[label]["dispatched_choice"]=pending["choice"]
            decisions[label]["dispatch_verified"]=True
        # Sham and restoration must reproduce the complete numerical result,
        # not merely the winning action. Ignore newly allocated receipt IDs.
        for label in ("lesion","sham","restored"):
            assert matched_queries[label]==matched_queries["intact"],(label,matched_queries[label],matched_queries["intact"])
        for label in ("sham","restored"):
            assert decisions[label]==decisions["intact"],(label,decisions[label],decisions["intact"])
            assert shared_populations[label]==shared_populations["intact"],(label,shared_populations[label],shared_populations["intact"])
        assert hashlib.sha256(seed_db.read_bytes()).hexdigest()==seed_sha
        assert hashlib.sha256(seed_world.read_bytes()).hexdigest()==seed_world_sha
        assert any(v["attention"]>0 for v in decisions["intact"]["history"].values()), decisions
        assert matched_queries["attention_lesion"]==matched_queries["intact"]
        assert shared_populations["attention_lesion"]==shared_populations["intact"]
        for k,h in decisions["intact"]["history"].items():
            assert decisions["attention_lesion"]["history"][k]==dict(h,attention=0.,attention_memory=None)
            assert math.isclose(decisions["intact"]["offers"][k]-decisions["attention_lesion"]["offers"][k],h["attention"],abs_tol=1e-12,rel_tol=1e-12)
        print(json.dumps(dict(experiment="dream-attention-only-action-lesion",retrieval_unchanged=True,exact_score_delta=True,winner_changed=decisions["intact"]["choice"]!=decisions["attention_lesion"]["choice"],behavioral_qualification=False)),flush=True)
        assert hashlib.sha256(db.read_bytes()).hexdigest()==before_db
        assert hashlib.sha256(world.read_bytes()).hexdigest()==before_world
        for label in ("lesion","sham","restored"):
            assert decisions[label]["offers"].keys()==decisions["intact"]["offers"].keys()
        # IDs are freshly allocated at acquisition; compare stable offer keys
        # and pre-existing cue IDs, not newly minted receipt identifiers.
        print(json.dumps(dict(experiment="dream-weighting-autonomous-reservation",
            matched_original_state=True,weighting_only_lesion=True,
            matched_observation_memory=matched_memory,matched_observation_event=matched_event,
            matched_query_sha256=hashlib.sha256(matched_queries["intact"].encode()).hexdigest(),
            exact_sham_restoration=True,decisions=decisions,
            history_admission_changed=any(decisions["intact"]["history"][k]["admitted"] !=
                decisions["lesion"]["history"][k]["admitted"] for k in decisions["intact"]["offers"]),
            history_pressure_changed=any(abs(decisions["intact"]["history"][k]["pressure"] -
                decisions["lesion"]["history"][k]["pressure"])>1e-9 for k in decisions["intact"]["offers"]),
            candidate_attention_changed=any(abs(decisions["intact"]["history"][k]["attention"]-decisions["lesion"]["history"][k]["attention"])>1e-9 for k in decisions["intact"]["offers"]),
            winner_changed=decisions["intact"]["choice"]!=decisions["lesion"]["choice"],
            sham_winner_agrees=decisions["intact"]["choice"]==decisions["sham"]["choice"],
            restored_winner_agrees=decisions["intact"]["choice"]==decisions["restored"]["choice"],
            behavioral_qualification=False)),flush=True)
    # A further independently selected waking activity uses the same cartridge.
    again=host();assert again['completed'] and again['policy']!=p['policy']
    assert native('certified-tower-status',db,epoch)['pending'] is None
    assert table(db,"SELECT count(*) FROM commitments WHERE source LIKE 'telos:native:tower:%' AND status='kept'")[0][0]==2
    assert table(db,"SELECT count(*) FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%' AND json_extract(value,'$.operation')='sleep'")[0][0]>=1
    choices=[p['choice'],again['selected']];policies={p['policy'],again['policy']}
    for _ in range(a.cycles-2):
        step=host();assert step['terminal'] and step['policy'] not in policies
        policies.add(step['policy']);choices.append(step['selected'])
        assert native('certified-tower-status',db,epoch)['pending'] is None
    kept=table(db,"SELECT count(*) FROM commitments WHERE source LIKE 'telos:native:tower:%' AND status='kept'")[0][0]
    broken=table(db,"SELECT count(*) FROM commitments WHERE source LIKE 'telos:native:tower:%' AND status='broken'")[0][0]
    assert kept+broken==a.cycles
    assert_progress(native,db,provider,epoch)
    verify_lived_appraisals(db,provider,epoch)
    metrics=verify_life_outcomes(db,provider,epoch,choices)
    verify_assembly(db,native)
    print(json.dumps(dict(verified_dream_lineage=verify_dream_lineage(db))))
    print(json.dumps(dict(autonomous_completed_activities=kept,autonomous_failed_activities=broken,choices=choices,first_choice=p['choice'],second_choice=again['selected'],first_sleep_recollection=recollected,initial_dispatch_replay_checked=True,initial_fatigue_fixture=True,**metrics)))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','tower','exe','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
    p.add_argument('--fail-sleep',action='store_true')
    p.add_argument('--natural',action='store_true')
    p.add_argument('--mnemosyne-p4',action='store_true')
    p.add_argument('--mnemosyne-p5-p6',action='store_true')
    p.add_argument('--expression-assembly',action='store_true')
    p.add_argument('--prospective-life',action='store_true')
    p.add_argument('--prospective-linked-failure',action='store_true')
    p.add_argument('--waking-fancy',action='store_true')
    p.add_argument('--conclave-parity',action='store_true')
    p.add_argument('--progress-controls',action='store_true')
    p.add_argument('--fault',type=pathlib.Path)
    p.add_argument('--cycles',type=int,default=2,choices=range(2,41))
    a=p.parse_args()
    if a.mnemosyne_p5_p6:
        a.mnemosyne_p4=True
        os.environ['PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5']='1'
        os.environ['PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6']='1'
    if a.mnemosyne_p4:
        if not a.natural:p.error('--mnemosyne-p4 requires --natural')
        os.environ['PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4']='1'
    if a.prospective_linked_failure and not a.prospective_life:p.error('--prospective-linked-failure requires --prospective-life')
    for k in ('root','tower','exe','out'):setattr(a,k,getattr(a,k).resolve())
    if a.fault is not None: a.fault=a.fault.resolve()
    main(a)
