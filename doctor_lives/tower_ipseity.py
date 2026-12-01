"""The owning first-person subject in ordinary canonical Tower cognition.

Uses the original PhenomenalEvent / SubjectFrame capabilities, one BrainStore
and one existing recurrent selector. The history is an ordered admission
record in the canonical store, not another biography or independent mind.
Only natural-language SubjectFrame contents cross the conscious boundary;
lineage, proof and latent appraisals remain engineer-only.
"""
from contextlib import closing, contextmanager
from hashlib import sha256
import json
import os
import re
from .models import SubjectFrame, SubjectRendererCapability
from .phenomenology import (PhenomenalEvent, PhenomenalMode, AwarenessLevel,
    PrivacyState, ObjectiveProvenance, SubjectiveSourceAttribution,
    SubjectiveSourceKind, CertaintyBand, assert_subject_text_safe)
from .first_person_governance import first_person_line, require_subject_line, subject_line_form, legacy_first_person_line
from .store import new_id

HEAD = "ipseity:tower-history-head:v1"
# Restricts future cognition; never grants source, motor or historical authority.
LABORATORY_OWNERSHIP = "ipseity:laboratory-ownership-required:v1"
RECORD = "ipseity:tower-history:"
TAIL = "ipseity:tower-history-tail-key:v1"
DELIBERATION = "ipseity:deliberation:v1:"
MEMORY_PLANE = "ipseity:memory-plane:v1:"
STATE_INIT = "ipseity:owned-state-initialized:v1"
CANON_INIT = "ipseity:preawakening-admissions:v1"
VERSION = "tower-owning-subject-v1"
_FIRST = re.compile(r"^(I\b|My\b|Me\b|Mine\b)",re.I)


def _stable(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))


def _digest(value):
    return sha256(_stable(value).encode()).hexdigest()


def _read(db,key):
    row=db.execute("SELECT value FROM meta WHERE key=?",(key,)).fetchone()
    return row["value"] if row else None


def ownership_required(brain):
    return (brain.store.meta("small-tower:world-binding-v1") is not None
            or brain.store.meta(LABORATORY_OWNERSHIP) is not None)


def _checked_entry(raw, key):
    entry=json.loads(raw)
    payload={k:v for k,v in entry.items() if k!="sha256"}
    if (entry["subject"]!="pretorius" or entry["key"]!=key
            or entry["sha256"]!=_digest(payload)):
        raise PermissionError("Broken first-person history continuity")
    for item in entry["content"]:
        text = item["text"]
        if entry.get("form_version") == 2:
            valid = subject_line_form(text, diary_fragment=item.get("diary_fragment") is True)
        elif "form_version" not in entry:
            # Verify old entries under their original grammar without rewriting them.
            valid = bool(_FIRST.match(text) and legacy_first_person_line(text) == text)
        else:
            valid = False
        if not valid:
            raise PermissionError("Non-subject content in history")
    return entry


def verify_subject_history(db):
    """Full audit in one caller-held SQLite snapshot. Never repairs evidence."""
    rows=db.execute("SELECT key,value FROM meta WHERE key LIKE ?",(RECORD+"%",)).fetchall()
    entries=sorted((_checked_entry(row[1],row[0]) for row in rows),key=lambda e:e["sequence"])
    previous=None
    for sequence,entry in enumerate(entries,1):
        if entry["sequence"]!=sequence or entry["previous_sha256"]!=previous:
            raise PermissionError("Broken first-person history continuity")
        previous=entry["sha256"]
    head=json.loads(_read(db,HEAD) or '{"sequence":0,"sha256":null}')
    if head!={"sequence":len(entries),"sha256":previous}:
        raise PermissionError("First-person history head mismatch")
    tail=_read(db,TAIL)
    if tail is not None and (not entries or tail!=entries[-1]["key"]):
        raise PermissionError("First-person history tail mismatch")
    return entries


class TowerIpseity:
    def __init__(self, brain):
        self.brain=brain
        self.store=brain.store

    def event(self, organ, text, mode, refs=(), *, attribution=SubjectiveSourceKind.UNKNOWN,
              external=False, digest=None, tick=None):
        if not subject_line_form(text):
            raise PermissionError("Conscious Tower experience must be natural first-person text")
        assert_subject_text_safe(text)
        if first_person_line(text)!=text:
            raise PermissionError("Unsafe or altered first-person experience")
        return (organ, PhenomenalEvent(
            tick=self.store.tick if tick is None else tick,subject_id="pretorius",mode=mode,
            awareness=AwarenessLevel.CONSCIOUS,canonical_first_person=text,
            privacy=PrivacyState.PRIVATE,projection_rule_version=VERSION,
            source_state_digest=digest or self.store.digest(),
            objective_provenance=ObjectiveProvenance(
                evidence_class="owned_subject_projection",source=organ,external=external,
                record_ids=tuple(refs)),
            subjective_source=SubjectiveSourceAttribution(attribution,CertaintyBand.MODERATE),
            source_state_refs=tuple(refs)))

    @staticmethod
    def frame(events):
        if any(e.subject_id!="pretorius" for _,e in events):
            raise PermissionError("Only the one Pretorius subject may enter awareness")
        return SubjectFrame.from_events(e for _,e in events)

    def record(self, db, key, events, *, phase, tick=None, memory_id=None):
        """Atomic ordered admission. Replayed source keys never add experience twice."""
        events=tuple(events)
        frame=self.frame(events)
        lines=SubjectRendererCapability.read(frame)
        content=[{"organ":organ,"text":text,"mode":e.mode.value,
                  "attribution":e.subjective_source.kind.value,
                  "source_refs":list(e.source_state_refs),"external":e.objective_provenance.external}
                 for (organ,e),text in zip(events,lines)]
        if key.startswith("recollection:"):
            # Only the active Mnemosyne reflection may admit its selected cue.
            # Raw record/admit_private calls and read-only retrieval cannot mint
            # this handoff. Consume it even if validation or recording fails.
            grant=getattr(self.brain,"_pending_recollection_admission",None)
            self.brain._pending_recollection_admission=None
            expected=(key,phase,content,self.store.tick,self.store.digest(),self.brain.neural.tick)
            if (grant is None or grant!=expected or (tick is not None and tick!=self.store.tick)
                    or _read(db,RECORD+key) is not None):
                raise PermissionError("No fresh one-use selected recollection admission")
        binding = None
        if memory_id is not None:
            binding = self._bind_memory(db, key, phase, content, memory_id)
        return self._append(db, key, content, phase=phase, tick=tick, binding=binding)

    def _append(self, db, key, content, *, phase, tick=None, binding=None):
        previous=self.verify_tail(db)
        key=RECORD+key
        prior=_read(db,key)
        if prior:
            old=_checked_entry(prior,key)
            if (old["content"]!=content or old["phase"]!=phase
                    or (old.get("form_version") == 2 and old.get("memory_binding") != binding)):
                raise PermissionError("Conflicting first-person history replay")
            return old
        payload={"subject":"pretorius","form_version":2,"sequence":previous["sequence"]+1,
                 "previous_sha256":previous["sha256"],"key":key,
                 "phase":phase,"tick":self.store.tick if tick is None else tick,"content":content}
        if binding is not None:
            payload["memory_binding"] = binding
        entry=dict(payload,sha256=_digest(payload))
        self.store.set_meta(key,_stable(entry),db)
        self.store.set_meta(HEAD,_stable({"sequence":entry["sequence"],"sha256":entry["sha256"]}),db)
        self.store.set_meta(TAIL,key,db)
        self.store.bump_state_version(db)
        # An uncommitted append may update the tentative index. Every read
        # compares the committed head and file identity; rollback invalidates it.
        cached = getattr(self.brain, "_owned_set_index", None)
        if cached is not None and cached[0] == self._verification_identity() and cached[1] == previous["sha256"]:
            self.brain._owned_set_index = (cached[0], entry["sha256"],
                                           cached[2] + [entry])
        return entry

    @staticmethod
    def _memory_fingerprint(row):
        return _digest({k: row[k] for k in ("id", "text", "source", "kind", "evidence_class",
                        "external", "source_event_id", "confidence", "authored", "base_salience", "tags_json")})

    def _bind_memory(self, db, key, phase, content, memory_id):
        row = db.execute("SELECT * FROM memories WHERE id=?", (memory_id,)).fetchone()
        declared = json.loads(_read(db, MEMORY_PLANE + memory_id) or '{}')
        if row is None or declared.get("plane") != "owned":
            raise PermissionError("Typed memory binding requires an owned declaration")
        if not self._eligible_memory_entry(db, row, key, phase, content):
            raise PermissionError("Typed admission does not bind the memory and its source")
        binding = {"id": memory_id, "fingerprint": self._memory_fingerprint(row)}
        if phase == "preawakening_import":
            proof = getattr(self.brain, "_pending_preawakening_import", None)
            self.brain._pending_preawakening_import = None
            if (proof is None or proof[0] != memory_id or _read(db, CANON_INIT) is not None
                    or proof[1]["metadata_sha256"] != self._canonical_metadata_digest(db, memory_id)):
                raise PermissionError("No verified canonical preawakening import grant")
            binding["canonical_source"] = proof[1]
        return binding

    @staticmethod
    def _eligible_memory_entry(db, row, key, phase, content):
        # Phase and exact source binding matter. References in deliberation,
        # thought, imagination motifs or renderer frames confer no ownership.
        mid = row["id"]
        if phase == "preawakening_import":
            return (key == "preawakening:" + mid
                    and row["evidence_class"] == "reconstructed_preawakening_memory"
                    and row["authored"] and not row["external"] and row["source_event_id"] is None
                    and content == [{"organ": "Mnemosyne", "text": row["text"],
                                     "mode": "recollection", "attribution": "inferred",
                                     "source_refs": [mid], "external": False}])
        if phase in ("acquisition", "communication") and key == phase + ":" + mid:
            if len(content) != 1 or content[0]["text"] != row["text"]:
                return False
            item = content[0]
            event_id = row["source_event_id"]
            event = db.execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
            if event is None or any(event[k] != row[k] for k in ("source", "kind", "evidence_class", "external")):
                return False
            if phase == "communication":
                return (row["source"].startswith("local-conversation:")
                        and item["source_refs"] == [mid] and item["organ"] == "Sensus"
                        and item["mode"] == "percept" and item["attribution"] == "told" and item["external"])
            if item["source_refs"][:2] != [mid, event_id]:
                return False
            if row["evidence_class"] == "self_observed_expression":
                return (item["organ"] == "Expression" and item["mode"] == "self_perception"
                        and item["attribution"] == "self_observed" and not item["external"])
            return (row["evidence_class"] in ("lived_runtime_memory", "external_statement")
                    and json.loads(event["payload_json"]).get("text") == row["text"]
                    and item["mode"] in ("percept", "bodily_sensation", "recollection", "self_perception")
                    and (not row["external"] or item["external"]))
        if phase == "imagination" and row["evidence_class"] == "dreamed_not_lived":
            source = row["source"]
            prefix = "phantasmagorium:dream-recollection:"
            return (source.startswith(prefix) and key == "imagination:" + source[len(prefix):]
                    and bool(row["external"]) and any(item["organ"] == "Phantasmagorium"
                    and item["mode"] == "recollection" and item["attribution"] == "dreamed"
                    and item["external"] and item["text"] == row["text"]
                    and len(item["source_refs"]) == 2 and item["source_refs"][1] == mid
                    for item in content))
        return False

    def _indexed_history(self, db):
        head = self.verify_tail(db)
        identity = self._verification_identity()
        cached = getattr(self.brain, "_owned_set_index", None)
        if cached is None or cached[:2] != (identity, head["sha256"]):
            cached = (identity, head["sha256"], verify_subject_history(db))
            self.brain._owned_set_index = cached
        return cached[2]

    def owned_memory_ids(self):
        """Only typed admissions matching actual memory and provenance qualify."""
        with closing(self.store.connect()) as db:
            db.execute("BEGIN")
            entries = self._indexed_history(db)
            rows = {r["id"]: r for r in db.execute("SELECT * FROM memories WHERE active=1")}
            owned = set()
            for entry in entries:
                key = entry["key"].removeprefix(RECORD)
                binding = entry.get("memory_binding")
                if binding is not None:
                    candidates = [binding["id"]]
                elif "form_version" not in entry and entry["phase"] in ("acquisition", "communication"):
                    candidates = [key.split(":", 1)[-1]]
                elif "form_version" not in entry and entry["phase"] == "imagination":
                    candidates = [i["source_refs"][1] for i in entry["content"]
                                  if i["organ"] == "Phantasmagorium" and len(i["source_refs"]) == 2]
                else:
                    continue
                for mid in candidates:
                    row = rows.get(mid)
                    if row is None:
                        continue
                    declared = json.loads(_read(db, MEMORY_PLANE + mid) or '{}')
                    if declared.get("plane") == "evidence":
                        continue
                    if binding is not None and (declared.get("plane") != "owned"
                            or binding["fingerprint"] != self._memory_fingerprint(row)):
                        continue
                    if entry["phase"] == "preawakening_import":
                        proof = binding.get("canonical_source") if binding is not None else None
                        if (not proof or proof.get("metadata_sha256") != self._canonical_metadata_digest(db, mid)
                                or proof.get("manifest_fingerprint") != _read(db, "canonical_evidence_manifest_fingerprint")):
                            continue
                    if (subject_line_form(row["text"], diary_fragment=declared.get("diary_fragment") is True)
                            and self._eligible_memory_entry(db, row, key, entry["phase"], entry["content"])):
                        owned.add(mid)
            return owned

    @staticmethod
    def _canonical_metadata_digest(db, mid):
        classification = db.execute("SELECT * FROM memory_classifications WHERE memory_id=?", (mid,)).fetchone()
        provenance = db.execute("SELECT * FROM memory_provenance WHERE memory_id=?", (mid,)).fetchone()
        return _digest({"classification": dict(classification) if classification else None,
                        "provenance": dict(provenance) if provenance else None})

    def admit_pinned_preawakening(self, db):
        """Append source-authenticated reconstruction admissions, never lived events.

        Reuse memory IDs, original source/classification and timestamps. The
        three source-specific form repairs keep their exact originals in the
        hash-protected import binding. Do not migrate arbitrary stored rows.
        """
        from .history import pinned_preawakening_specs
        if not self._bound_in(db) or not db.in_transaction:
            raise PermissionError("Canonical import requires a bound transaction")
        if _read(db, CANON_INIT) is not None:
            return
        evidence = self.brain.evidence
        if _read(db, "canonical_evidence_manifest_fingerprint") != evidence.manifest_fingerprint:
            raise PermissionError("Canonical import authority mismatch")
        specs = pinned_preawakening_specs(evidence)
        if len(specs) != 15:
            raise PermissionError("Unexpected pinned reconstruction count")
        # Match every source before changing anything. Extra arbitrary rows
        # cannot qualify, and missing/ambiguous canonical records fail closed.
        matches = []
        for key, spec in specs.items():
            if spec["provenance"] is None:
                rows = db.execute("""SELECT m.* FROM memories m
                    LEFT JOIN memory_provenance p ON p.memory_id=m.id
                    WHERE p.memory_id IS NULL AND m.source=? AND m.kind=? AND m.text=?""",
                    (spec["source"], spec["kind"], spec["original_text"])).fetchall()
            else:
                rows = db.execute("""SELECT m.* FROM memories m JOIN memory_provenance p
                    ON p.memory_id=m.id WHERE p.history_key=?""", (key,)).fetchall()
            if len(rows) != 1:
                raise PermissionError("Missing or ambiguous canonical reconstruction: " + key)
            row = rows[0]
            mid = row["id"]
            expected = {"text": spec["original_text"], "source": spec["source"], "kind": spec["kind"],
                        "confidence": spec["confidence"], "base_salience": spec["base_salience"],
                        "tags_json": spec["tags_json"], "evidence_class": "reconstructed_preawakening_memory",
                        "authored": 1, "external": 0, "source_event_id": None}
            classification = db.execute("SELECT * FROM memory_classifications WHERE memory_id=?", (mid,)).fetchone()
            provenance = db.execute("SELECT * FROM memory_provenance WHERE memory_id=?", (mid,)).fetchone()
            cls = spec["classification"]
            fields = ("autobiographical_class", "event_subtype", "canon_rank", "continuity",
                      "material_category", "wording", "classifier")
            if (any(row[k] != value for k, value in expected.items()) or not row["active"]
                    or classification is None or classification["status"] != "active"
                    or any(classification[k] != cls[k] for k in fields)
                    or json.loads(classification["classification_reasoning_json"]) != cls["classification_reasoning"]
                    or (json.loads(provenance["provenance_json"]) if provenance else None) != spec["provenance"]):
                raise PermissionError("Canonical reconstruction differs from verified source: " + key)
            require_subject_line(spec["text"])
            matches.append((key, spec, mid))
        if len({mid for _, _, mid in matches}) != len(specs):
            raise PermissionError("Canonical reconstruction identity collision")
        for key, spec, mid in matches:
            # This is a documented wording repair, not a new recollection or
            # a provenance rewrite. The evidence artifacts are untouched.
            if spec["text"] != spec["original_text"]:
                db.execute("UPDATE memories SET text=? WHERE id=?", (spec["text"], mid))
            self.store.set_meta(MEMORY_PLANE + mid, _stable({"plane": "owned", "diary_fragment": False}), db)
            proof = {"locator": key, "artifact": spec["artifact"],
                     "manifest_fingerprint": evidence.manifest_fingerprint,
                     "original_text": spec["original_text"],
                     "form_repair": spec["text"] != spec["original_text"],
                     "metadata_sha256": self._canonical_metadata_digest(db, mid)}
            event = self.event("Mnemosyne", spec["text"], PhenomenalMode.RECOLLECTION, (mid,),
                               attribution=SubjectiveSourceKind.INFERRED)
            self.brain._pending_preawakening_import = (mid, proof)
            try:
                self.record(db, "preawakening:" + mid, (event,), phase="preawakening_import", memory_id=mid)
            finally:
                self.brain._pending_preawakening_import = None
        self.store.set_meta(CANON_INIT, evidence.manifest_fingerprint, db)
        self.store.bump_state_version(db)

    _STATE_FIELDS = {
        "needs": ("felt",),
        "relationships": ("trust", "reliability", "affection", "intellectual_respect", "irritation"),
        "concerns": ("importance", "uncertainty"),
    }
    _STATE_KEYS = {"needs": "key", "relationships": "peer_id", "concerns": "id"}

    @staticmethod
    def _bound_in(db):
        return bool(db.execute("SELECT 1 FROM meta WHERE key IN (?,?)",
                   (LABORATORY_OWNERSHIP, "small-tower:world-binding-v1")).fetchone())

    def require_prior_state(self, db, family):
        """Reject unowned SQL changes before a trusted mutation consumes them.

        The caller holds the same BEGIN IMMEDIATE transaction for validation,
        mutation and state_line(). The fingerprint covers the full prior row,
        including hidden actual levels and lifecycle fields, without exposing
        them in the conscious scoring projection. Missing legacy fingerprints
        are not an authorization to adopt mutable SQL values.
        """
        if not self._bound_in(db):
            return
        if not db.in_transaction:
            raise PermissionError("Owned state mutation requires a transaction")
        if not _read(db, STATE_INIT):
            raise PermissionError("Owned state has not been initialized")
        field = self._STATE_KEYS[family]
        expected = {}
        for entry in self._indexed_history(db):
            if entry["phase"] != "state_line":
                continue
            for item in entry["content"]:
                state = item["state"]
                if state["family"] == family:
                    expected[state["key"]] = state.get("row_sha256")
        actual = {row[field]: _digest(dict(row))
                  for row in db.execute(f"SELECT * FROM {family}")}
        if any(value is None for value in expected.values()) or actual != expected:
            raise PermissionError("Unowned prior state mutation: " + family)

    def state_line(self, db, family, keys, *, tick, cause):
        """Lightweight same-transaction report of a real authorized mutation."""
        if not self._bound_in(db):
            return None
        field = self._STATE_KEYS[family]
        content = []
        for key in sorted(set(keys)):
            row = db.execute(f"SELECT * FROM {family} WHERE {field}=?", (key,)).fetchone()
            if row is None:
                raise PermissionError("Missing state mutation source")
            levels = {k: round(float(row[k]), 15) for k in self._STATE_FIELDS[family]}
            if any(not 0.0 <= value <= 1.0 for value in levels.values()):
                raise PermissionError("Invalid subject state level")
            values = {field: key, **levels}
            if family == "needs":
                f = levels["felt"]
                distance = abs(f - .5)
                band = ("settled" if distance <= .05 else "stirring" if distance <= .15
                        else "pressing" if distance <= .30 else "urgent")
                felt = band if band == "settled" else band + (":high" if f > .5 else ":low")
                line = self.brain._felt_subject_text(key, felt) or f"I feel settled in my {key}."
                organ = "Corpus" if key == "fatigue" else "Affectus"
            elif family == "relationships":
                name = row["display_name"]
                values["display_name"] = name
                values["updated_tick"] = row["updated_tick"]
                trust = levels["trust"]
                line = ("I feel some trust toward " if trust >= .5 else "I feel wary of ") + name + "."
                organ = "Affectus"
            else:
                values.update({k: row[k] for k in ("description", "status", "actor", "source", "updated_tick")})
                line = ("I remain concerned about " if row["status"] == "open" else
                        "I no longer hold open my concern about ") + row["description"].rstrip(".") + "."
                organ = "Noesis"
            require_subject_line(line)
            content.append({"organ": organ, "text": line, "mode": "state_report",
                            "attribution": "self_observed", "external": False,
                            "source_refs": [], "state": {"family": family, "key": key,
                                "values": values, "cause": cause, "tick": tick,
                                "row_sha256": _digest(dict(row))}})
        if content:
            return self._append(db, new_id("state-line"), content, phase="state_line", tick=tick)
        return None

    def initialize_owned_state(self, db):
        """Verified bootstrap only; never promote an old mutable SQL snapshot."""
        if _read(db, STATE_INIT) is not None:
            return
        # An inhabited legacy store has no source-bound state reports yet.
        # Refuse automatic adoption; its migration requires authenticated
        # checkpoint provenance, not a reset or reconstructed past.
        if int(_read(db, "tick") or "0") != 0:
            raise PermissionError("Existing lived state requires an authenticated owned-state migration")
        bootstrap = json.loads(self.brain.evidence.artifact_path("bootstrap").read_text(encoding="utf-8"))
        needs = {row["key"]: (row["actual"], row["felt"]) for row in db.execute("SELECT * FROM needs")}
        if needs != {k: (float(v), float(v)) for k,v in bootstrap["needs"].items()}:
            raise PermissionError("Initial needs differ from verified bootstrap")
        rels = {r["peer_id"]: r for r in db.execute("SELECT * FROM relationships")}
        expected = {r["peer_id"]:r for r in bootstrap.get("relationships", [])}
        if set(rels) != set(expected) or db.execute("SELECT 1 FROM concerns LIMIT 1").fetchone():
            raise PermissionError("Initial relationships or concerns differ from verified bootstrap")
        for key,row in rels.items():
            source = expected[key]
            if row["display_name"] != source["display_name"] or any(float(row[k]) != float(source.get(k, .5 if k in ("trust","reliability","intellectual_respect") else 0.0)) for k in self._STATE_FIELDS["relationships"]):
                raise PermissionError("Initial relationship differs from verified bootstrap")
        self.state_line(db, "needs", needs, tick=0, cause="verified_bootstrap")
        self.state_line(db, "relationships", rels, tick=0, cause="verified_bootstrap")
        self.store.set_meta(STATE_INIT, "verified_bootstrap", db)
        self.store.bump_state_version(db)

    def owned_state_rows(self, family):
        with closing(self.store.connect()) as db:
            db.execute("BEGIN")
            if not _read(db, STATE_INIT):
                raise PermissionError("Owned state has not been initialized")
            result = {}
            for entry in self._indexed_history(db):
                if entry["phase"] != "state_line":
                    continue
                for item in entry["content"]:
                    state = item["state"]
                    if state["family"] == family:
                        result[state["key"]] = {**state["values"], "owned_entry_key": entry["key"]}
            if family == "concerns":
                result = {k:v for k,v in result.items() if v["status"] == "open"}
                return sorted(result.values(), key=lambda row: (-row["importance"], -row["updated_tick"], row["id"]))
            if family == "relationships":
                return sorted(result.values(), key=lambda row: -row["updated_tick"])
            return [result[key] for key in sorted(result)]

    def validate_ingress(self, exp, projected):
        """Require the existing typed ingress projection, not a new raw gateway."""
        if not subject_line_form(exp.text):
            raise PermissionError("Tower input must be natural first-person experience")
        if projected is None:
            if (exp.source.startswith("local-emission:")
                    and exp.kind in ("confirmed_written_utterance","perceived_utterance")):
                if self.store.meta(LABORATORY_OWNERSHIP) is not None:
                    from .speech_emission import SpeechEmissionJournal
                    key=exp.source.removeprefix("local-emission:")
                    if not (self.brain.state_dir / "speech_emission.sqlite3").is_file():
                        raise PermissionError("Missing acknowledged local emission")
                    with SpeechEmissionJournal(self.brain.state_dir) as journal:
                        row=journal._row(key)
                    if row is None or row[2]!="acknowledged" or exp.external or not row[3]:
                        raise PermissionError("Missing acknowledged local emission")
                    quote="I see my words appear in the conversation: “"+row[0]+"”"
                    fallback="I see that my reply has been written to the conversation."
                    if exp.text not in (quote,fallback) or self.store.tick!=row[4] or self.brain.neural.tick!=row[5]:
                        raise PermissionError("Local emission differs from acknowledged source")
                return
            raise PermissionError("Tower input requires the canonical ingress projector")
        if (type(projected) is not PhenomenalEvent or projected.subject_id!="pretorius"
                or projected.subject_text!=exp.text
                or SubjectRendererCapability.read(SubjectFrame.from_events((projected,)))!=(exp.text,)):
            raise PermissionError("Projected experience differs from admitted subject")

    def record_ingress(self,db,*,source,kind,text,memory_id,event_id,external,tick,digest,projected=None):
        """Commit all supported ingress channels before recurrent thought."""
        communication=source.startswith("local-conversation:")
        if (source.startswith(("virtual-world:small-tower:", "laboratory-home:"))
                or communication or source.startswith("local-emission:")):
            # Preserve existing source-bound replay format byte for byte.
            organ=("Expression" if kind=="confirmed_written_utterance" else
                   "Corpus" if ":action:" in source else "Sensus")
            attribution=(SubjectiveSourceKind.TOLD if communication else
                         SubjectiveSourceKind.SELF_OBSERVED if organ=="Expression" else SubjectiveSourceKind.LIVED)
            mode=PhenomenalMode.SELF_PERCEPTION if organ=="Expression" else PhenomenalMode.PERCEPT
            refs=(memory_id,) if communication else (memory_id,event_id)
            reported=communication or external
        else:
            if projected is None:
                raise PermissionError("Non-world input lacks typed provenance")
            mode=projected.mode
            attribution=projected.subjective_source.kind
            organ=("Corpus" if mode==PhenomenalMode.BODILY_SENSATION else
                   "Mnemosyne" if mode==PhenomenalMode.RECOLLECTION else "Sensus")
            refs=(memory_id,event_id,*projected.source_state_refs)
            reported=external or projected.objective_provenance.external
        event=self.event(organ,text,mode,refs,attribution=attribution,external=reported,
                         digest=digest,tick=tick)
        return self.record(db,("communication:" if communication else "acquisition:")+memory_id,
                           (event,),phase="communication" if communication else "acquisition",tick=tick,
                           memory_id=memory_id)

    def acquisition(self, memory_id):
        memory=self.store.get_memory(memory_id)
        if (not memory or not memory["active"] or memory["external"]
                or memory["evidence_class"]!="lived_runtime_memory"
                or not memory.get("source_event_id")):
            raise PermissionError("Owned acquisition requires an actual admitted experience")
        organ=("Expression" if memory["kind"]=="confirmed_written_utterance" else
               "Corpus" if ":action:" in memory["source"] else "Sensus")
        kind=(SubjectiveSourceKind.SELF_OBSERVED if organ=="Expression" else SubjectiveSourceKind.LIVED)
        event=self.event(organ,memory["text"],PhenomenalMode.SELF_PERCEPTION if organ=="Expression"
                         else PhenomenalMode.PERCEPT,(memory_id,memory["source_event_id"]),attribution=kind)
        with self.store.transaction() as db:
            return self.record(db,"acquisition:"+memory_id,(event,),phase="acquisition",
                               memory_id=memory_id if _read(db, MEMORY_PLANE+memory_id) else None)

    def commitment_event(self, item, digest):
        """Reacquire my own earlier native decision; do not assume every row is mine."""
        source=item["source"]
        prefix="telos:native:"
        # The verified Laboratory chooser creates this admission only after
        # authenticating its native goal. Generic SQL commitments cannot enter.
        if source.startswith(prefix) and not source.startswith((prefix+"tower:",prefix+"tower-prospective:")):
            key=RECORD+"laboratory-intention:"+item["id"]
            with closing(self.store.connect()) as db:
                raw=_read(db,key)
            if raw is None:
                return None
            entry=_checked_entry(raw,key)
            line="I still intend to "+item["description"]+"."
            content=entry["content"]
            if (entry["phase"]!="intention" or len(content)!=1
                    or content[0]["organ"]!="Telos" or content[0]["mode"]!="intention"
                    or content[0]["text"]!=line or content[0]["external"]
                    or content[0]["attribution"]!="self_observed"
                    or content[0]["source_refs"][:2]!=[item["id"],source.removeprefix(prefix)]):
                raise PermissionError("Laboratory intention differs from owned goal")
            return self.event("Telos",line,PhenomenalMode.INTENTION,content[0]["source_refs"],
                              attribution=SubjectiveSourceKind.SELF_OBSERVED,digest=digest)
        if not source.startswith(prefix+"tower:") and not source.startswith(prefix+"tower-prospective:"):
            return None
        pid=source.rsplit(":",1)[-1]
        with closing(self.store.connect()) as db:
            policy=db.execute("SELECT selected_action,state_pressure_json FROM policy_decisions "
                              "WHERE id=? AND trigger='noesis_world_affordance'",(pid,)).fetchone()
            thought=db.execute("SELECT id,text FROM thoughts WHERE generated_by=?",
                               ("noesis_world_affordance:"+pid,)).fetchone()
            if not policy or not thought or not thought["text"].startswith("I intend to "):
                return None
            if source.startswith(prefix+"tower-prospective:"):
                raw=_read(db,"telos:tower-prospective:"+item["id"])
                if not raw:
                    raise PermissionError("Own prospective commitment lacks origin")
                goal=json.loads(raw)
                candidate=json.loads(policy["state_pressure_json"]).get("prospective_goals",{}).get("candidates",{}).get(policy["selected_action"])
                if (not candidate or goal["origin_policy_id"]!=pid
                        or goal["description"]!=item["description"]
                        or any(goal[k]!=candidate[k] for k in ("target","room","prior_policy_id","prior_memory_id"))):
                    raise PermissionError("Own prospective commitment differs from prior decision")
                origin=db.execute("SELECT id,text FROM thoughts WHERE generated_by=?",
                                  ("ipseity_prospective:"+pid,)).fetchone()
                if origin and origin["text"]!="I intend to "+item["description"]+".":
                    raise PermissionError("First-person intention differs from protected goal")
                refs=(item["id"],pid,thought["id"])+( (origin["id"],) if origin else ())
            else:
                if thought["text"].removeprefix("I intend to ").rstrip(".")!=item["description"]:
                    raise PermissionError("Own motor intention differs from prior thought")
                refs=(item["id"],pid,thought["id"])
        return self.event("Telos","I still intend to "+item["description"]+".",
                          PhenomenalMode.INTENTION,refs,
                          attribution=SubjectiveSourceKind.SELF_OBSERVED,digest=digest)

    def owned_events(self, digest=None):
        rows=self.store.open_commitments()
        if not rows:
            return []
        digest=digest or self.store.digest()
        result=[]
        for item in rows:
            event=self.commitment_event(item,digest)
            if event is not None:
                result.append((item["id"],event))
        return result

    def admit_private(self, key, organ, text, refs=(), *, mode=PhenomenalMode.INTERNAL_THOUGHT,
                      attribution=SubjectiveSourceKind.SELF_OBSERVED):
        line=require_subject_line(text)
        event=self.event(organ,line,mode,refs,attribution=attribution)
        with self.store.transaction() as db:
            return self.record(db,key,(event,),phase="private_experience")

    def communication(self, memory_id):
        memory=self.store.get_memory(memory_id)
        if (not memory or not memory["active"]
                or memory["evidence_class"] not in ("external_statement","lived_runtime_memory")
                or not memory["source"].startswith("local-conversation:")):
            raise PermissionError("Actual received conversation required")
        event=self.event("Sensus",memory["text"],PhenomenalMode.PERCEPT,(memory_id,),
                         attribution=SubjectiveSourceKind.TOLD,external=True)
        with self.store.transaction() as db:
            return self.record(db,"communication:"+memory_id,(event,),phase="communication",
                               memory_id=memory_id if _read(db, MEMORY_PLANE+memory_id) else None)

    def expression_frame(self, frame, *, focused=False):
        """Use the same owned first-person history in actual local expression."""
        lines=SubjectRendererCapability.read(frame)
        digest=self.store.digest()
        events=[]
        history=self.verify_history()
        recent=[(entry,item) for entry in history[-24:] for item in entry["content"]
                if entry["phase"] in ("decision","private_thought") and item["organ"]=="Noesis"][-4:]
        for entry,item in (() if focused else recent):
            line="I recall having thought: "+item["text"]
            if first_person_line(line)==line:
                events.append(self.event("Mnemosyne",line,PhenomenalMode.RECOLLECTION,
                                         (entry["key"],),attribution=SubjectiveSourceKind.SELF_OBSERVED,digest=digest))
        for line in lines[:64-len(events)]:
            owned_line=first_person_line(line)
            events.append(self.event("Expression",owned_line,PhenomenalMode.INTERNAL_THOUGHT,digest=digest))
        subject_frame=self.frame(events)
        with self.store.transaction() as db:
            self.record(db,new_id("expression-context"),events,phase="expression_context")
        return subject_frame

    def _verification_identity(self):
        """Scope the cold audit to this process, store object and file identity."""
        path = self.store.path.resolve(strict=True)
        stat = path.stat()
        return (os.getpid(), self.store, path, stat.st_dev, stat.st_ino)

    def _mark_verified(self, identity):
        self.brain._ipseity_verified_store = identity

    def verify_tail(self, db=None):
        """O(1) append check after full cold-open audit; older histories use full scan."""
        if db is None:
            with closing(self.store.connect()) as conn:
                conn.execute("BEGIN")
                return self.verify_tail(conn)
        identity = self._verification_identity()
        if getattr(self.brain, "_ipseity_verified_store", None) != identity:
            # A direct append on a fresh brain is also a cold-open boundary.
            # Never mark the store verified before the full audit succeeds.
            verify_subject_history(db)
            self._mark_verified(identity)
        head=json.loads(_read(db,HEAD) or '{"sequence":0,"sha256":null}')
        tail=_read(db,TAIL)
        if tail is None:
            # Old chains without a protected tail still need full verification.
            verify_subject_history(db)
            return head
        raw=_read(db,tail)
        if raw is None or not tail.startswith(RECORD):
            raise PermissionError("Missing first-person history tail")
        entry=_checked_entry(raw,tail)
        if head!={"sequence":entry["sequence"],"sha256":entry["sha256"]}:
            raise PermissionError("First-person history head mismatch")
        return head

    def verify_history(self):
        """Read-only full verification of the single ordered subject history."""
        with closing(self.store.connect()) as db:
            db.execute("BEGIN")
            identity = self._verification_identity()
            entries = verify_subject_history(db)
            self._mark_verified(identity)
            return entries

    def capture(self, observation, narrative, offers, interpretation_cues, imaginative_cues, affective_lines=()):
        """Conscious working experience before deliberation, not after rendering."""
        if (not observation["active"] or observation["external"]
                or observation["evidence_class"]!="lived_runtime_memory"
                or not observation["source"].startswith("virtual-world:small-tower:")
                or any(line not in observation["text"] for line in narrative)):
            raise PermissionError("Ipseity requires the admitted present perception")
        state_digest=self.store.digest()
        events=[]
        def add(organ,text,mode,refs=(),attribution=SubjectiveSourceKind.UNKNOWN,external=False):
            # A malformed optional projection is withheld rather than made into
            # an invented subjective event. Source-bound perception is strict.
            events.append(self.event(organ,text,mode,refs,attribution=attribution,
                                     external=external,digest=state_digest))
        for line in narrative:
            add("Sensus",line,PhenomenalMode.PERCEPT,(observation["id"],),
                SubjectiveSourceKind.LIVED)
        for offer in offers:
            add("Corpus",offer["text"],PhenomenalMode.EXPECTATION,(observation["id"],))
        for key,value in self.brain._felt_state().items():
            line=self.brain._felt_subject_text(key,value)
            if line:
                add("Corpus" if key=="fatigue" else "Affectus",line,
                    PhenomenalMode.BODILY_SENSATION if key=="fatigue" else PhenomenalMode.FEELING,
                    ("need:"+key,))
        for line in affective_lines:
            add("Affectus",line,PhenomenalMode.FEELING,(observation["id"],))
        owned_events=self.owned_events(state_digest)
        owned={rid:event[1].subject_text for rid,event in owned_events}
        with self.cognitive_access(owned):
            _, ranked=self.brain._ranked_memory_sets(8,query=" ".join(narrative),audit=False)
        for score,memory in ranked:
            item=self.brain._view_item(score,memory)
            line=first_person_line(item.first_person)
            if line.startswith("I cannot make sense of"):
                continue
            organ=("Phantasmagorium" if memory["evidence_class"]=="dreamed_not_lived" else
                   "Expression" if memory["kind"]=="confirmed_written_utterance" else "Mnemosyne")
            attribution=(SubjectiveSourceKind.DREAMED if organ=="Phantasmagorium" else
                         SubjectiveSourceKind.SELF_OBSERVED if organ=="Expression" else SubjectiveSourceKind.UNKNOWN)
            add(organ,line,PhenomenalMode.RECOLLECTION,(memory["id"],),attribution,bool(memory["external"]))
        for thought in self.store.thoughts(3):
            if thought["text"].startswith(("I ","My ")):
                line=first_person_line(thought["text"])
                if not line.startswith("I cannot make sense of"):
                    add("Noesis",line,PhenomenalMode.INTERNAL_THOUGHT,(thought["id"],),
                        SubjectiveSourceKind.SELF_OBSERVED)
        for cue in interpretation_cues:
            line="I associate this impression with "+cue.rstrip(".")+"."
            if first_person_line(line)==line:
                add("Conclave",line,PhenomenalMode.BELIEF,(observation["id"],),SubjectiveSourceKind.INFERRED)
        for motif in imaginative_cues:
            line="I imagine "+motif.rstrip(".")+", without taking it for something I witnessed."
            if first_person_line(line)==line:
                add("Phantasmagorium",line,PhenomenalMode.INTERNAL_THOUGHT,(observation["id"],),SubjectiveSourceKind.IMAGINED)
        events.extend(event for _,event in owned_events)
        frame=self.frame(events)
        with self.store.transaction() as db:
            entry=self.record(db,new_id("opportunity"),events,phase="deliberation")
        return frame,owned,entry

    @contextmanager
    def cognitive_access(self,owned):
        """Noesis consumes first-person owned commitments, not raw SQL goals."""
        previous=getattr(self.brain,"_ipseity_owned_commitments",None)
        self.brain._ipseity_owned_commitments=dict(owned)
        try:
            yield
        finally:
            self.brain._ipseity_owned_commitments=previous
