"""Verify every actual imagination-bearing outcome in sustained native life.

The compact native candidate is not the full original Phantasmagorium.
These assertions verify the existing transport, source and ownership
contract without implying original donor dynamics or complete organ parity.
"""
import hashlib
import json
import sqlite3


def rows(db, sql, args=()):
    with sqlite3.connect(db) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args)]


def verify_outcome_account(db, pid, event, receipt, outcome, memory_id):
    """Audit exact provider text or the one source-bound silent projection."""
    projection = rows(db, "SELECT value FROM meta WHERE key=?",
                      ("small-tower:contact-provenance:"+pid,))
    if projection:
        assert event["kind"] == "completed" and event["operation"] == "converse"
        audit=json.loads(projection[0]["value"])
        kind=audit["projection"]
        assert receipt.first_person == "I exchanged a few words with Rosa Brandl."
        assert audit == dict(provider_text=receipt.first_person, source_sha256=event["sha256"],
                             event_id=receipt.event_id, memory_id=memory_id, projection=kind)
        withheld=rows(db,"SELECT value FROM meta WHERE key=?",("expression:tower-withheld:"+pid,))
        emission=rows(db,"SELECT state,sink_id,content FROM emissions WHERE delivery_key=?",
                      ("tower-conversation:"+pid,))
        if kind=="contact_without_local_speech":
            assert withheld and not emission
            assert outcome["outcome"] == outcome["text"] == "I encountered Rosa Brandl without speaking."
        else:
            assert kind=="written_opening_without_exchange_claim" and not withheld
            assert emission==[dict(state="acknowledged",sink_id="local-written-transcript",
                                   content="Rosa, what brings you to the tower today?")]
            assert outcome["outcome"] == outcome["text"] == "I wrote an opening addressed to Rosa Brandl."
        history = rows(db, "SELECT value FROM meta WHERE key=?",
                       ("ipseity:tower-history:acquisition:"+memory_id,))
        assert json.loads(history[0]["value"])["content"][0]["text"] == outcome["text"]
    else:
        assert outcome["outcome"] == outcome["text"] == receipt.first_person
        if event["kind"] == "completed" and event["operation"] == "converse":
            assert not rows(db,"SELECT value FROM meta WHERE key=?",("expression:tower-withheld:"+pid,))


def verify_life_outcomes(db, provider, epoch, choices):
    prefix = "virtual-world:small-tower:" + epoch + ":"
    outcomes = rows(db, """
        SELECT p.id,p.selected_action,c.id AS commitment_id,c.status,c.outcome,
               m.id AS mid,m.text,m.source,m.created_tick,m.external,m.evidence_class,
               v.value AS proof
        FROM policy_decisions p
        JOIN commitments c ON c.source='telos:native:tower:'||p.id
        JOIN meta v ON v.key='small-tower:native-verified-outcome:'||p.id
        JOIN memories m ON m.id=json_extract(v.value,'$.memory_id')
        WHERE p.trigger='native_situated_source_choice' AND c.status IN ('kept','broken')
    """)
    by_policy = {r["id"]: r for r in outcomes}
    actual = [e for e in provider.snapshot()["events"]
              if e["kind"] in ("completed", "action_failed") and e["policyRef"]]
    assert len(actual) == len(by_policy) == len(choices)
    reports = rows(db, "SELECT key,value FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%'")
    by_source = {}
    for row in reports:
        report = json.loads(row["value"])
        assert report["source_memory_id"] not in by_source
        by_source[report["source_memory_id"]] = (row["key"], report)
    nights = 0
    recalls = 0
    hypotheticals = 0
    seen_reports = set()
    seen_policies = set()
    actual_choices = []
    for event in actual:
        pid = event["policyRef"]
        assert pid not in seen_policies
        seen_policies.add(pid)
        outcome = by_policy[pid]
        actual_choices.append(outcome["selected_action"])
        receipt = provider.event_receipt(event)
        assert provider.verify_receipt(receipt)
        source = prefix + receipt.kind + ":" + receipt.event_id
        assert outcome["source"] == source
        verify_outcome_account(db, pid, event, receipt, outcome, outcome["mid"])
        assert (outcome["external"], outcome["evidence_class"]) == (0, "lived_runtime_memory")
        assert json.loads(outcome["proof"])["source_sha256"] == event["sha256"]
        success = event["kind"] == "completed"
        assert outcome["status"] == ("kept" if success else "broken")
        op = event["operation"]
        mid = outcome["mid"]
        if not success or op not in ("sleep", "rest", "read"):
            assert mid not in by_source, (op, mid)
            continue
        assert mid in by_source, (op, mid)
        key, report = by_source[mid]
        seen_reports.add(mid)
        digest = hashlib.sha256(source.encode()).hexdigest()
        assert key == "phantasmagorium:minimus-event:" + digest
        assert report["source_sha256"] == digest
        assert report["operation"] == op
        assert report["version"] == "minimus-compact-native-v1"
        assert report["report"].startswith("I ")
        assert 0 <= report["recall_strength"] <= 1
        assert report["rhythm"] in (0, 1, 2)
        assert report["factual_memory_eligible"] is False
        assert report["world_authority"] is False
        assert report["motor_authority"] is False
        for cue in report["cue_ids"]:
            memory = rows(db, """
                SELECT source,created_tick,external,evidence_class FROM memories WHERE id=?
            """, (cue,))
            assert len(memory) == 1
            memory = memory[0]
            assert memory["source"].startswith(prefix)
            assert memory["created_tick"] <= outcome["created_tick"]
            assert memory["created_tick"] < outcome["created_tick"] or cue == mid
            assert memory["external"] == 0 and memory["evidence_class"] == "lived_runtime_memory"
        if op == "sleep":
            nights += 1
            assert report["night"] == nights
            assert report["epistemic_status"] == "dreamed_not_lived"
            recall = report["recollection_memory_id"]
            if recall:
                recalls += 1
                assert 1 <= report["recalled_night"] <= nights
                memory = rows(db, """
                    SELECT m.kind,m.text,m.source,m.external,m.evidence_class,m.created_tick,
                           h.value AS history
                    FROM memories m JOIN meta h ON h.key=?
                    WHERE m.id=?
                """, ("ipseity:tower-history:imagination:" + digest, recall))
                assert len(memory) == 1
                memory = memory[0]
                assert memory["kind"] == "dream_recollection"
                assert memory["external"] == 1 and memory["evidence_class"] == "dreamed_not_lived"
                assert memory["text"].startswith("I recall a dream:")
                assert memory["source"] == "phantasmagorium:dream-recollection:" + digest
                assert memory["created_tick"] == outcome["created_tick"]
                history = json.loads(memory["history"])
                assert history["phase"] == "imagination"
                assert history["memory_binding"]["id"] == recall
                assert history["content"][0]["attribution"] == "dreamed"
                recalled_key = report["recalled_event_key"]
                journal = rows(db, "SELECT value FROM meta WHERE key=?", (recalled_key,))
                assert len(journal) == 1
                recalled = json.loads(journal[0]["value"])
                assert recalled["operation"] == "sleep"
                assert recalled["night"] == report["recalled_night"]
                assert recalled["source_memory_id"] == report["recalled_source_memory_id"]
                assert recalled["epistemic_status"] == "dreamed_not_lived"
                assert recalled["factual_memory_eligible"] is False
                assert history["content"][0]["source_refs"] == [recalled_key, recall]
                assert history["content"][0]["text"] == memory["text"]
                assert history["content"][0]["external"] is True
            else:
                assert report["recalled_night"] is None
        else:
            hypotheticals += 1
            assert report["night"] == nights
            assert report["epistemic_status"] == "hypothetical_only"
            assert report["recollection_memory_id"] is None
            assert report["recalled_night"] is None
            history = rows(db, "SELECT value FROM meta WHERE key=?",
                           ("ipseity:tower-history:imagination:" + digest,))
            assert len(history) == 1
            content = json.loads(history[0]["value"])["content"][0]
            assert content["attribution"] == "imagined"
            assert content["source_refs"] == [key]
            assert content["text"] == report["report"]
            assert content["external"] is True
    assert actual_choices == choices, (actual_choices, choices)
    assert seen_reports == set(by_source), (seen_reports, set(by_source))
    return dict(verified_sleep=nights, native_dreams=nights, dream_recollections=recalls,
                hypothetical_events=hypotheticals, native_composition=True,
                compact_candidate_only=True, verified_terminal_outcomes=len(actual))


def verify_unprompted_private_activity(db, choices):
    """Observe the existing no-conversation Tower path, not a new scheduler.

    The harness supplies no conversational prompt or selected activity.
    Situated-context thought is distinct from a motor intention. This
    verifies real persisted private cognition, not free mind wandering.
    """
    decisions = rows(db, """
        SELECT p.id,p.tick,p.state_pressure_json,t.id AS intention_id,
               t.text AS intention_text
        FROM policy_decisions p JOIN thoughts t
          ON t.generated_by='native_situated_source_choice:'||p.id
        WHERE p.trigger='native_situated_source_choice'
          AND t.trigger=p.trigger AND t.tick=p.tick
        ORDER BY p.tick,p.id
    """)
    assert len(decisions) == len(choices)
    private_ids = set()
    with_memory = 0
    for decision in decisions:
        audit = json.loads(decision["state_pressure_json"])
        assert decision["intention_text"].startswith("I intend to ")
        internal = rows(db, """
            SELECT t.id,t.text,t.source_record_ids_json,t.tick
            FROM thoughts t JOIN policy_decisions p
              ON t.generated_by='neural_policy:'||p.id
            WHERE p.id=? AND p.trigger='situated-context'
              AND t.trigger=p.trigger AND t.tick=p.tick
        """, (audit["abstract_policy_id"],))
        assert len(internal) == 1, (decision["id"], internal)
        thought = internal[0]
        assert thought["id"] != decision["intention_id"]
        assert thought["id"] not in private_ids
        assert thought["tick"] == decision["tick"]
        assert thought["text"].startswith("I ")
        private_ids.add(thought["id"])
        refs = json.loads(thought["source_record_ids_json"])
        assert isinstance(refs, list)
        with_memory += bool(refs)
        # Check the exact existing protected private_thought entry, not
        # merely a generated string or an intention mislabeled as thought.
        history = rows(db, """
            SELECT value FROM meta WHERE key=?
        """, ("ipseity:tower-history:thought:" + thought["id"],))
        assert len(history) == 1, (thought["id"], history)
        entry = json.loads(history[0]["value"])
        assert entry["phase"] == "private_thought"
        assert entry["tick"] == thought["tick"]
        content = entry["content"][0]
        assert content["source_refs"][0] == thought["id"]
        assert content["source_refs"][1] == audit["abstract_policy_id"]
        assert content["text"] == thought["text"]
        assert content["mode"] == "internal_thought"
        assert content["attribution"] == "self_observed"
        assert content["external"] is False
    return dict(no_conversational_prompt=True,
                private_situated_thoughts=len(private_ids),
                private_thoughts_with_source_records=with_memory,
                spontaneous_no_cue_thoughts_measured=False)


def run_natural_life(a, db, provider, epoch, native, host, assert_progress, verify_appraisals):
    """Unmodified original founder world; observe ordinary autonomous life."""
    initial = provider.observe().first_person
    choices = []
    seen = set()
    kept = broken = 0
    for _ in range(a.cycles):
        step = host()
        assert step["terminal"] and step["policy"] not in seen
        assert step["completed"] != step["failed"]
        seen.add(step["policy"])
        choices.append(step["selected"])
        kept += int(step["completed"])
        broken += int(step["failed"])
        assert native("certified-tower-progress", db, epoch, "-")["pending"] is None
    assert_progress(native, db, provider, epoch)
    verify_appraisals(db, provider, epoch)
    metrics = verify_life_outcomes(db, provider, epoch, choices)
    metrics.update(verify_unprompted_private_activity(db, choices))
    final = provider.observe().first_person
    print(json.dumps(dict(
        autonomous_completed_activities=kept, autonomous_failed_activities=broken,
        choices=choices, distinct_activities=len(set(choices)), host_processes=a.cycles,
        initial_fatigue_fixture=False, initial_perception=initial,
        final_perception=final, **metrics,
    )))
