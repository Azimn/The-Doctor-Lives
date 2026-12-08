from __future__ import annotations

import hashlib
import json
import math
import re
from contextlib import closing
from pathlib import Path
from typing import Any

from .conversation_attention import grounded_spoken_purpose, spoken_purpose
from .evidence_authority import CanonicalEvidenceAuthority
from .ingress import project_raw_ingress
from .history import (
    history_status as deep_history_status,
    install_deep_history,
    record_retrieval_audit,
    render_memory_for_workspace,
    spreading_activation,
)
from .models import (
    CognitiveView,
    EngineerAuditEnvelope,
    Experience,
    Provenance,
    RenderRequest,
    SubjectFrame,
    ViewItem,
)
from .neural import ACTIONS, DEFAULT_CONFIG, PretoriusRecurrentSubstrate
from .phenomenology import (
    AwarenessLevel,
    CertaintyBand,
    ObjectiveProvenance,
    PhenomenalEvent,
    PhenomenalMode,
    PrivacyState,
    SubjectiveSourceAttribution,
    SubjectiveSourceKind,
)
from .projection import (
    ProjectionContext,
    project_commitment,
    project_concern,
    project_impulse,
    project_relationship_feeling,
)
from .store import BrainStore, clamp, new_id, utc_now
from .tower_ipseity import LABORATORY_OWNERSHIP, DELIBERATION, TowerIpseity, ownership_required
from .first_person_governance import require_subject_line, semantic_subject_text


class PretoriusBrain:
    """Persistent, renderer-neutral Pretorius cognition.

    Identity evidence, lived state, relationships, concerns, commitments,
    interoception, recurrent dynamics, sleep replay, consolidation, and
    renderer requests are owned here. Tool authority is intentionally not.
    """

    def __init__(self, state_dir: str | Path, *, neural_config: dict[str, Any] | None = None):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.evidence = CanonicalEvidenceAuthority(self.state_dir).prepare()
        self.store = BrainStore(self.state_dir / "brain.sqlite3")
        if ownership_required(self):
            TowerIpseity(self).verify_history()
        self._bind_canonical_evidence()
        self.neural_path = self.state_dir / "pretorius_recurrent.npz"
        self.bootstrap = json.loads(
            self.evidence.artifact_path("bootstrap").read_text(encoding="utf-8")
        )
        self.evolution_policy = json.loads(
            self.evidence.artifact_path("evolution_policy").read_text(encoding="utf-8")
        )
        self._validate_bootstrap_boundary()
        self.identity = tuple(str(x) for x in self.bootstrap["identity"])
        self._bootstrap_once()
        install_deep_history(self.store, evidence_root=self.evidence.active_root)
        if ownership_required(self):
            from .tower_ipseity import STATE_INIT, CANON_INIT
            if self.store.meta(STATE_INIT) is None or self.store.meta(CANON_INIT) is None:
                with self.store.transaction() as db:
                    TowerIpseity(self).initialize_owned_state(db)
                    TowerIpseity(self).admit_pinned_preawakening(db)
        if self.neural_path.exists():
            self.neural = PretoriusRecurrentSubstrate.load(self.neural_path)
            if neural_config is not None:
                requested_config = dict(DEFAULT_CONFIG)
                requested_config.update(neural_config)
                persisted_config = dict(self.neural.cfg)
                requested_json = json.dumps(
                    requested_config, sort_keys=True, separators=(",", ":")
                )
                persisted_json = json.dumps(
                    persisted_config, sort_keys=True, separators=(",", ":")
                )
                if requested_json != persisted_json:
                    differing_keys = sorted(
                        key
                        for key in set(requested_config) | set(persisted_config)
                        if requested_config.get(key) != persisted_config.get(key)
                    )
                    raise RuntimeError(
                        "explicit neural checkpoint migration required: "
                        "requested configuration does not match persisted checkpoint "
                        f"(differing keys: {', '.join(differing_keys)})"
                    )
        else:
            self.neural = PretoriusRecurrentSubstrate(neural_config)
            self.neural.save(self.neural_path)

    def _bind_canonical_evidence(self) -> None:
        expected_version = str(self.evidence.manifest_version)
        expected_fingerprint = self.evidence.manifest_fingerprint
        stored_version = self.store.meta("canonical_evidence_manifest_version", "") or ""
        stored_fingerprint = self.store.meta("canonical_evidence_manifest_fingerprint", "") or ""
        if bool(stored_version) != bool(stored_fingerprint):
            raise RuntimeError(
                "canonical evidence state is partially bound; explicit repair or migration is required"
            )
        if stored_version:
            if (
                stored_version != expected_version
                or stored_fingerprint != expected_fingerprint
            ):
                raise RuntimeError(
                    "explicit canonical evidence migration required: persisted state is bound to "
                    f"version={stored_version} fingerprint={stored_fingerprint!r}, "
                    f"runtime requires version={expected_version} "
                    f"fingerprint={expected_fingerprint!r}"
                )
            return

        raw_lineage = self.store.meta("canonical_evidence_lineage_json", "[]") or "[]"
        try:
            lineage = json.loads(raw_lineage)
        except json.JSONDecodeError as exc:
            raise RuntimeError("canonical evidence lineage metadata is malformed") from exc
        if not isinstance(lineage, list):
            raise RuntimeError("canonical evidence lineage metadata must be a list")
        lineage.append({
            "from_version": None,
            "from_fingerprint": None,
            "to_version": expected_version,
            "to_fingerprint": expected_fingerprint,
            "migration": "gate1_initial_evidence_authority_adoption",
            "semantic_change": False,
        })
        with self.store.transaction() as conn:
            self.store.set_meta("canonical_evidence_manifest_version", expected_version, conn)
            self.store.set_meta(
                "canonical_evidence_manifest_fingerprint",
                expected_fingerprint,
                conn,
            )
            self.store.set_meta(
                "canonical_evidence_lineage_json",
                json.dumps(lineage, sort_keys=True),
                conn,
            )
            self.store.bump_state_version(conn)

    @classmethod
    def recover_canonical_evidence(
        cls, state_dir: str | Path, *, reason: str
    ) -> dict[str, Any]:
        return CanonicalEvidenceAuthority(state_dir).recover_from_distribution(reason=reason)

    def _validate_bootstrap_boundary(self) -> None:
        """Fail closed if the Calibos donor crosses from mechanism into identity."""
        identity_surface = {
            "identity": self.bootstrap.get("identity", []),
            "authored_memories": self.bootstrap.get("authored_memories", []),
            "self_model": self.bootstrap.get("self_model", []),
            "relationships": self.bootstrap.get("relationships", []),
        }
        encoded = json.dumps(identity_surface, sort_keys=True).lower()
        forbidden = ("calibos", "calibos_mind", "calibos-mind")
        hit = next((token for token in forbidden if token in encoded), None)
        if hit is not None:
            raise RuntimeError(
                f"donor-boundary violation: Calibos identity or memory marker {hit!r} entered Pretorius bootstrap"
            )

    def _neural_checkpoint_sha256(self) -> str:
        if not self.neural_path.exists():
            return "unsaved"
        h = hashlib.sha256()
        with self.neural_path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()

    def _bootstrap_once(self) -> None:
        expected = str(self.bootstrap["version"])
        current = self.store.meta("bootstrap_version", "") or ""
        if current == expected:
            return
        if current:
            raise RuntimeError(
                f"bootstrap version {current!r} is already installed; explicit migration to {expected!r} is required"
            )
        with self.store.transaction() as conn:
            tick = self.store.tick
            for text in self.identity:
                self.store.add_memory(
                    conn, tick, text, "bootstrap", "identity_root", "design_material",
                    False, 1.0, True, 1.0, ("identity", "pinned"),
                    classification={
                        "autobiographical_class": None,
                        "event_subtype": "identity_root",
                        "canon_rank": 3,
                        "continuity": "project_reconstruction",
                        "material_category": "design_material",
                        "wording": "paraphrased",
                        "classification_reasoning": {
                            "decision": "design_material",
                            "basis": "Pinned character invariant is authoritative for behavior but is not autobiography.",
                        },
                        "classifier": "PretoriusBrain._bootstrap_once",
                    }, plane="evidence",
                )
            for item in self.bootstrap.get("authored_memories", []):
                self.store.add_memory(
                    conn, tick, str(item["text"]), str(item["source"]), str(item["kind"]),
                    str(item["evidence_class"]), False, float(item["confidence"]), True,
                    float(item["salience"]), tuple(item.get("tags", [])),
                    classification=item.get("classification"), plane="evidence",
                )
            for key, value in self.bootstrap["needs"].items():
                conn.execute(
                    "INSERT OR IGNORE INTO needs(key,actual,felt,last_tick) VALUES(?,?,?,?)",
                    (key, float(value), float(value), tick),
                )
            for action in self.bootstrap["action_values"]:
                conn.execute(
                    "INSERT OR IGNORE INTO action_values(action,value,uses,successes,updated_tick) VALUES(?,0.5,0,0,?)",
                    (action, tick),
                )
            for item in self.bootstrap.get("self_model", []):
                conn.execute(
                    """INSERT INTO self_model
                    (id,created_tick,updated_tick,claim,evidence,confidence,status,source)
                    VALUES(?,?,?,?,?,?,'active',?)""",
                    (
                        new_id("self"), tick, tick, str(item["claim"]), str(item["evidence"]),
                        clamp(float(item["confidence"])), str(item["source"]),
                    ),
                )
            for rel in self.bootstrap.get("relationships", []):
                conn.execute(
                    """INSERT INTO relationships
                    (peer_id,display_name,updated_tick,summary,evidence_json,commitments_json,
                     unresolved_json,reliability,intellectual_respect,affection,irritation,trust)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        rel["peer_id"], rel["display_name"], tick, rel["summary"],
                        json.dumps(rel.get("evidence", [])), json.dumps(rel.get("commitments", [])),
                        json.dumps(rel.get("unresolved", [])), float(rel.get("reliability", .5)),
                        float(rel.get("intellectual_respect", .5)), float(rel.get("affection", 0.0)),
                        float(rel.get("irritation", 0.0)), float(rel.get("trust", .5)),
                    ),
                )
            self.store.set_meta("bootstrap_version", expected, conn)
            self.store.bump_state_version(conn)

    @staticmethod
    def _tokens(text: str) -> set[str]:
        stop = {
            "the", "and", "that", "this", "with", "from", "into", "have", "has", "for",
            "are", "was", "were", "not", "but", "you", "your", "our", "their", "they",
            "its", "can", "may", "will", "would", "should", "about", "than", "then",
        }
        return {x for x in re.findall(r"[a-z0-9']{3,}", text.lower()) if x not in stop}

    @staticmethod
    def _slug_actor(actor: str) -> str:
        value = re.sub(r"[^a-z0-9]+", "_", actor.lower()).strip("_")
        return value[:80] or "unknown_peer"

    @staticmethod
    def _noise(tick: int, key: str, scale: float = 0.01) -> float:
        raw = hashlib.sha256(f"pretorius:{tick}:{key}".encode("utf-8")).digest()
        unit = int.from_bytes(raw[:8], "big") / float(2**64 - 1)
        return (unit * 2.0 - 1.0) * scale

    def _update_needs(self, conn, tick: int, exp: Experience) -> None:
        TowerIpseity(self).require_prior_state(conn, "needs")
        rows = conn.execute("SELECT key,actual,felt FROM needs ORDER BY key").fetchall()
        changes = {
            "fatigue": 0.012 + max(exp.arousal, 0.0) * 0.025,
            "affiliation": exp.isolation * 0.06 - max(exp.social, 0.0) * 0.035,
            "competence": max(-exp.achievement, 0.0) * 0.05 - max(exp.achievement, 0.0) * 0.035,
            "autonomy": max(exp.authority - exp.autonomy, 0.0) * 0.055 - max(exp.autonomy, 0.0) * 0.025,
            "curiosity": max(exp.novelty, 0.0) * 0.06 - max(-exp.novelty, 0.0) * 0.02,
            "continuity": max(exp.threat, 0.0) * 0.06 + max(-exp.control, 0.0) * 0.025,
        }
        from .emotion_palette import enabled as palette_enabled, need_deltas
        from .recovered_affect_curve import enabled as curve_enabled, recovered_affect_delta
        affect = need_deltas(exp.scalars()) if ownership_required(self) and palette_enabled() else {}
        recovered = bool(affect) and curve_enabled()
        for row in rows:
            key = str(row["key"])
            prior = float(row["actual"])
            emotional = affect.get(key, 0.0)
            if recovered:
                target = 0.42 if key == "fatigue" else 0.56 if key == "curiosity" else 0.5
                emotional = recovered_affect_delta(prior, target, emotional)
            actual = clamp(prior + (float(changes.get(key, 0.0)) + emotional), 0.05, 0.95)
            felt = float(row["felt"])
            away = abs(actual - 0.5) > abs(felt - 0.5)
            rate = 0.35 if away else 0.12
            felt = clamp(felt + rate * (actual - felt) + self._noise(tick, key), 0.05, 0.95)
            conn.execute(
                "UPDATE needs SET actual=?,felt=?,last_tick=? WHERE key=?",
                (actual, felt, tick, key),
            )

        TowerIpseity(self).state_line(conn, "needs", [r["key"] for r in rows],
                                     tick=tick, cause="ingress_needs")

    def _relax_needs(self, conn, tick: int) -> None:
        TowerIpseity(self).require_prior_state(conn, "needs")
        rows = conn.execute("SELECT key,actual,felt FROM needs ORDER BY key").fetchall()
        for row in rows:
            key = str(row["key"])
            actual = float(row["actual"])
            target = 0.5
            if key == "fatigue":
                target = 0.42
            elif key == "curiosity":
                target = 0.56
            actual = clamp(actual + 0.08 * (target - actual), 0.05, 0.95)
            felt = float(row["felt"])
            away = abs(actual - 0.5) > abs(felt - 0.5)
            rate = 0.35 if away else 0.12
            felt = clamp(felt + rate * (actual - felt) + self._noise(tick, key), 0.05, 0.95)
            conn.execute(
                "UPDATE needs SET actual=?,felt=?,last_tick=? WHERE key=?",
                (actual, felt, tick, key),
            )

        TowerIpseity(self).state_line(conn, "needs", [r["key"] for r in rows],
                                     tick=tick, cause="heartbeat_relaxation")

    def _conscious_needs(self):
        if ownership_required(self):
            return TowerIpseity(self).owned_state_rows("needs")
        with closing(self.store.connect()) as conn:
            return [dict(r) for r in conn.execute("SELECT key,felt FROM needs ORDER BY key")]

    def _conscious_relationships(self):
        if ownership_required(self):
            return TowerIpseity(self).owned_state_rows("relationships")
        return self.store.relationships()

    def _conscious_concerns(self):
        if ownership_required(self):
            return TowerIpseity(self).owned_state_rows("concerns")
        return self.store.open_concerns()

    def _felt_state(self) -> dict[str, str]:
        rows = self._conscious_needs()
        out = {}
        for row in rows:
            felt = float(row["felt"])
            distance = abs(felt - 0.5)
            if distance <= 0.05:
                band = "settled"
            elif distance <= 0.15:
                band = "stirring"
            elif distance <= 0.30:
                band = "pressing"
            else:
                band = "urgent"
            direction = "high" if felt > 0.5 else "low"
            out[str(row["key"])] = f"{band}:{direction}" if band != "settled" else "settled"
        return out

    def _neural_state_scalars(self) -> dict[str, float]:
        """Project felt interoception into generic signed neural input channels.

        Only felt values are exposed here. Hidden homeostatic actuals remain
        outside the recurrent substrate, preserving the existing subject-access
        boundary while allowing the convergence profile to become embodied.
        """
        rows = self._conscious_needs()
        return {
            f"need_{str(row['key'])}": max(-1.0, min(1.0, (float(row["felt"]) - 0.5) * 2.0))
            for row in rows
        }

    def _update_relationship(self, conn, tick: int, exp: Experience, event_id: str) -> None:
        if not exp.actor:
            return
        peer_id = self._slug_actor(exp.actor)
        TowerIpseity(self).require_prior_state(conn, "relationships")
        row = conn.execute("SELECT * FROM relationships WHERE peer_id=?", (peer_id,)).fetchone()
        trust_delta = 0.035 * exp.valence - 0.045 * max(exp.threat, 0.0)
        reliability_delta = 0.025 * exp.valence if exp.kind in {"outcome", "social", "interaction"} else 0.0
        if row is None:
            evidence = [event_id]
            conn.execute(
                """INSERT INTO relationships
                (peer_id,display_name,updated_tick,summary,evidence_json,commitments_json,
                 unresolved_json,reliability,intellectual_respect,affection,irritation,trust)
                VALUES(?,?,?,?,?,'[]','[]',?,?,?,?,?)""",
                (
                    peer_id, exp.actor, tick, f"Latest lived interaction: {exp.text[:240]}",
                    json.dumps(evidence), clamp(.5 + reliability_delta), .5,
                    clamp(max(exp.valence, 0.0) * .1), clamp(max(-exp.valence, 0.0) * .1),
                    clamp(.5 + trust_delta),
                ),
            )
        else:
            evidence = json.loads(row["evidence_json"])
            evidence.append(event_id)
            evidence = evidence[-32:]
            conn.execute(
                """UPDATE relationships SET updated_tick=?,summary=?,evidence_json=?,
                reliability=?,affection=?,irritation=?,trust=? WHERE peer_id=?""",
                (
                    tick, f"Latest lived interaction: {exp.text[:240]}", json.dumps(evidence),
                    clamp(float(row["reliability"]) + reliability_delta),
                    clamp(float(row["affection"]) + max(exp.valence, 0.0) * .025),
                    clamp(float(row["irritation"]) + max(-exp.valence, 0.0) * .025),
                    clamp(float(row["trust"]) + trust_delta), peer_id,
                ),
            )
        conn.execute(
            """INSERT INTO relationship_events
            (id,tick,peer_id,summary,valence,reliability_delta,trust_delta,source_event_id)
            VALUES(?,?,?,?,?,?,?,?)""",
            (
                new_id("rel"), tick, peer_id, exp.text[:300], float(exp.valence),
                reliability_delta, trust_delta, event_id,
            ),
        )

        TowerIpseity(self).state_line(conn, "relationships", (peer_id,), tick=tick,
                                     cause="verified_interaction:" + event_id)

    def _maybe_add_concern(self, conn, tick: int, exp: Experience) -> None:
        pressure = max(exp.threat, 0.0) + max(-exp.control, 0.0) + max(exp.authority - exp.autonomy, 0.0)
        if pressure < 0.65:
            return
        TowerIpseity(self).require_prior_state(conn, "concerns")
        tokens = self._tokens(exp.text)
        rows = conn.execute(
            "SELECT id,description,status FROM concerns ORDER BY updated_tick DESC"
        ).fetchall()
        for row in rows:
            existing = self._tokens(str(row["description"]))
            overlap = (
                len(tokens & existing) / max(1, min(len(tokens), len(existing)))
                if tokens and existing else 0.0
            )
            if overlap < 0.6:
                continue
            if str(row["status"]) == "open":
                conn.execute(
                    "UPDATE concerns SET updated_tick=?,importance=MIN(1.0,importance+0.05) WHERE id=?",
                    (tick, row["id"]),
                )
            else:
                conn.execute(
                    """UPDATE concerns SET status='open',updated_tick=?,resolved_tick=NULL,
                    resolution=NULL,importance=MIN(1.0,importance+0.05) WHERE id=?""",
                    (tick, row["id"]),
                )
                conn.execute(
                    """INSERT INTO concern_events
                    (id,concern_id,tick,created_at,transition,outcome,actor,source)
                    VALUES(?,?,?,?,?,?,?,?)""",
                    (
                        new_id("concern_event"), row["id"], tick, utc_now(), "reopened",
                        exp.text[:400], exp.actor, exp.source,
                    ),
                )
            TowerIpseity(self).state_line(conn, "concerns", (row["id"],), tick=tick,
                                         cause="concern_update")
            return
        concern_id = new_id("concern")
        conn.execute(
            """INSERT INTO concerns
            (id,created_tick,updated_tick,description,status,importance,uncertainty,actor,source)
            VALUES(?,?,?,?,'open',?,?,?,?)""",
            (
                concern_id, tick, tick, exp.text[:400], clamp(.45 + .2 * pressure),
                clamp(.35 + .25 * abs(exp.valence)), exp.actor, exp.source,
            ),
        )
        conn.execute(
            """INSERT INTO concern_events
            (id,concern_id,tick,created_at,transition,outcome,actor,source)
            VALUES(?,?,?,?,?,?,?,?)""",
            (
                new_id("concern_event"), concern_id, tick, utc_now(), "opened",
                exp.text[:400], exp.actor, exp.source,
            ),
        )

        TowerIpseity(self).state_line(conn, "concerns", (concern_id,), tick=tick,
                                     cause="concern_opened")

    def _update_commitments_due(self, conn, tick: int) -> None:
        conn.execute(
            """UPDATE commitments SET status='overdue',updated_tick=?
            WHERE status='open' AND due_tick IS NOT NULL AND due_tick < ?""",
            (tick, tick),
        )

    def _warrants_cognition(self, exp: Experience) -> bool:
        pressure = (
            abs(exp.valence) + abs(exp.arousal) + max(exp.threat, 0.0)
            + max(exp.novelty, 0.0) + max(exp.authority - exp.autonomy, 0.0)
        )
        felt = self._felt_state()
        fatigue = felt.get("fatigue", "settled")
        threshold = 1.35 if fatigue.startswith("urgent") or fatigue.startswith("pressing") else 1.0
        urgent_threat = exp.threat >= 0.8
        return urgent_threat or pressure >= threshold or bool(self._conscious_concerns())

    def heartbeat(self, ticks: int = 1) -> dict[str, Any]:
        ticks = max(0, int(ticks))
        thoughts = []
        from .spontaneous_thought import enabled as spontaneous_enabled, due
        from . import recovered_emotional_pressures as pressures
        for _ in range(ticks):
            spontaneous = False
            # Match the native certified laboratory scope. Tower physical
            # time remains governed by its separate world scheduler.
            eligible = (spontaneous_enabled()
                        and self.store.meta(LABORATORY_OWNERSHIP) is not None
                        and self.store.meta("small-tower:world-binding-v1") is None)
            with self.store.transaction() as conn:
                if eligible:
                    TowerIpseity(self).require_prior_state(conn, "needs")
                    curiosity = conn.execute(
                        "SELECT felt FROM needs WHERE key='curiosity'").fetchone()
                    next_tick = self.store.tick + 1
                    last = conn.execute(
                        "SELECT coalesce(max(tick),0) FROM thoughts WHERE tick<?",
                        (next_tick,)).fetchone()[0]
                    spontaneous = due(next_tick, last, float(curiosity[0]))
                tick = self.store.advance_tick(conn)
                self._relax_needs(conn, tick)
                pressures.advance(TowerIpseity(self), conn, tick)
                self._update_commitments_due(conn, tick)
            overdue = any(c["status"] == "overdue" for c in self.store.open_commitments())
            if overdue or self._conscious_concerns():
                thoughts.append(self.think("heartbeat"))
            elif spontaneous:
                thoughts.append(self.think("spontaneous"))
        self.neural.save(self.neural_path)
        return {
            "ticks": ticks,
            "tick": self.store.tick,
            "thoughts": thoughts,
            "felt_state": self._felt_state(),
        }

    @staticmethod
    def _runtime_classification(kind: str, source: str, *, wording: str = "quoted") -> dict[str, Any]:
        return {
            "autobiographical_class": "lived_runtime_memory",
            "event_subtype": kind,
            "canon_rank": None,
            "continuity": "runtime",
            "material_category": "autobiography",
            "wording": wording,
            "classification_reasoning": {
                "decision": "lived_runtime_memory",
                "basis": "The event was ingested as a non-external experience of this running Pretorius instance.",
                "source": source,
                "silent_preawakening_promotion_forbidden": True,
            },
            "classifier": "PretoriusBrain.ingest",
        }

    def ingest(self, exp: Experience, *, projected_event: PhenomenalEvent | None = None) -> dict[str, Any]:
        if not exp.text.strip():
            raise ValueError("experience text is required")
        subject=None
        subject_digest=None
        prior_social_arousal = None
        personal_appraisal = None
        prior_pressure_trust = .5
        from . import recovered_emotional_pressures as pressures
        from .recovered_subject_appraisal import appraise_relationship, relationship_appraisal_enabled
        from .social_appraisal import enabled as social_appraisal_enabled, social_arousal
        if ownership_required(self) or exp.source.startswith("laboratory-home:"):
            # The source-verified Laboratory bridge shares the same owning
            # subject and pre-recurrent admission transaction as Small Tower.
            subject=TowerIpseity(self)
            subject.verify_tail()
            subject_digest=self.store.digest()
            subject.validate_ingress(exp, projected_event)
        with self.store.transaction() as conn:
            if subject is not None:
                # An already-declared fresh ownership boundary may not yet have
                # its initial state lines. Authenticate the pinned bootstrap
                # before the first tick, in the same transaction as ingress.
                # The initializer refuses inhabited or modified legacy state.
                subject.initialize_owned_state(conn)
                subject.admit_pinned_preawakening(conn)
                if exp.actor and subject._bound_in(conn) and (
                        social_appraisal_enabled() or relationship_appraisal_enabled() or pressures.enabled()):
                    subject.require_prior_state(conn, "relationships")
                    peer = conn.execute("SELECT trust,irritation,affection FROM relationships WHERE peer_id=?",
                                        (self._slug_actor(exp.actor),)).fetchone()
                    if peer is not None:
                        prior_pressure_trust = float(peer["trust"])
                        if social_appraisal_enabled():
                            prior_social_arousal = social_arousal(exp.arousal, float(peer["trust"]),
                                                                  float(peer["irritation"]))
                        if relationship_appraisal_enabled():
                            personal_appraisal = dict(peer)
            tick = self.store.advance_tick(conn)
            evidence_class = "external_statement" if exp.external else "lived_runtime_memory"
            event_id = self.store.event(
                conn, tick, exp.kind, exp.source, {
                    "text": exp.text, "actor": exp.actor, "tags": list(exp.tags),
                    "scalars": exp.scalars(),
                }, evidence_class, exp.external, exp.confidence,
            )
            base = clamp(
                .40 + .16 * abs(exp.valence) + .12 * abs(exp.arousal)
                + .11 * max(exp.novelty, 0.0) + .14 * max(exp.threat, 0.0),
                .25, .95,
            )
            # The recovered Ensemble equation uses the verified prior peer
            # state. Only relationship relevance is consumed here; unknown
            # goals, identity stakes and cooperation are not guessed.
            if personal_appraisal is not None:
                relevance = appraise_relationship(event_id, exp.kind, exp.social,
                                                   exp.intimacy, personal_appraisal)
                base = clamp(base + .05 * relevance, .25, .95)
            classification = None if exp.external else self._runtime_classification(exp.kind, exp.source)
            memory_id = self.store.add_memory(
                conn, tick, exp.text, exp.source, exp.kind, evidence_class,
                exp.external, exp.confidence, False, base, exp.tags, event_id,
                classification=classification,
                plane="owned" if subject is not None else None,
            )
            if subject is not None:
                subject.record_ingress(conn,source=exp.source,kind=exp.kind,text=exp.text,
                    memory_id=memory_id,event_id=event_id,external=exp.external,tick=tick,digest=subject_digest,
                    projected=projected_event)
                pressures.advance(subject, conn, tick, exp=exp, memory_id=memory_id,
                                  trust=prior_pressure_trust,
                                  trusted_semantics=(projected_event is not None and
                                      projected_event.subjective_source.kind is SubjectiveSourceKind.LIVED),
                                  received_speech=(projected_event is not None and
                                      projected_event.subjective_source.kind is SubjectiveSourceKind.TOLD and
                                      (exp.source.startswith("local-conversation:") or
                                       exp.source == "operator:conversation")))
            self._update_needs(conn, tick, exp)
            self._update_relationship(conn, tick, exp, event_id)
            self._maybe_add_concern(conn, tick, exp)
            self._update_commitments_due(conn, tick)

        neural_scalars = exp.scalars()
        if prior_social_arousal is not None:
            neural_scalars["arousal"] = prior_social_arousal
        neural_scalars.update(self._neural_state_scalars())
        recurrent_tendencies = self.neural.step(
            exp.text, neural_scalars, reward=0.0, learn=True, confidence=exp.confidence
        )
        self.neural.save(self.neural_path)
        thought = self.think("event", decision_text=exp.text, decision_actor=exp.actor) if self._warrants_cognition(exp) else None
        if thought is not None:
            action_tendencies = dict(thought["action_scores"])
            state_pressure = dict(thought["state_pressure"])
        else:
            direct_ranked, ranked = self._ranked_memory_sets(
                14, query=exp.text, audit=False
            )
            _, action_tendencies, state_pressure = self._state_policy_scores(
                ranked,
                decision_text=exp.text,
                decision_actor=exp.actor,
                direct_history_ranked=direct_ranked,
            )
        return {
            "tick": self.store.tick,
            "event_id": event_id,
            "memory_id": memory_id,
            "thought": thought,
            "recurrent_action_tendencies": recurrent_tendencies,
            "action_tendencies": action_tendencies,
            "state_pressure": state_pressure,
            "felt_state": self._felt_state(),
        }

    def _owned_commitment_texts(self):
        owned = getattr(self, "_ipseity_owned_commitments", None)
        if owned is None and ownership_required(self):
            subject = TowerIpseity(self)
            subject.verify_tail()
            owned = {rid:event[1].subject_text for rid,event in subject.owned_events()}
        return owned

    def _open_terms(self) -> set[str]:
        terms: set[str] = set()
        for row in self._conscious_concerns():
            terms |= self._tokens(str(row["description"]))
        owned = self._owned_commitment_texts()
        for row in self.store.open_commitments():
            if owned is None:
                terms |= self._tokens(str(row["description"]))
            elif row["id"] in owned:
                terms |= self._tokens(owned[row["id"]])
        return terms

    def _salience(self, row: dict[str, Any], now_tick: int, open_terms: set[str]) -> float:
        age = max(0, now_tick - int(row["updated_tick"]))
        recency = 1.0 / (1.0 + age / 12.0)
        rehearsal = min(.25, .06 * math.log1p(int(row["rehearsal_count"])))
        unresolved = .18 if self._tokens(str(row["text"])) & open_terms else 0.0
        identity = .55 if "pinned" in row.get("tags", []) else 0.0
        return (
            float(row["base_salience"]) + .34 * recency + rehearsal + unresolved + identity
            + .08 * float(row["confidence"])
        )

    def _ranked_memory_sets(
        self, limit: int = 12, *, query: str | None = None, audit: bool = False,
        conversational: bool = False,
    ) -> tuple[
        list[tuple[float, dict[str, Any]]],
        list[tuple[float, dict[str, Any]]],
    ]:
        """Return direct pre-spreading and activated retrieval sets from one retrieval."""
        from .dream_retention import dream_accessibility
        now = self.store.tick
        open_terms = self._open_terms()
        suppressed_by_canon = self.store.canon_conflict_suppressed_memory_ids()
        all_rows = self.store.memories_with_classification()
        owned_ids = TowerIpseity(self).owned_memory_ids() if ownership_required(self) else None
        rows = [row for row in all_rows if row["id"] not in suppressed_by_canon
                and (owned_ids is None or row["id"] in owned_ids)]
        query_tokens = self._tokens(semantic_subject_text(query or ""))
        from .emotional_charge import (enabled, significance_enabled,
                                       charge_by_memory, contextual_bonus)
        charge_enabled = owned_ids is not None and enabled()
        significance_active = charge_enabled and significance_enabled()
        charge_audit = []
        from .attention_habituation import (enabled as habituation_enabled, habituation_penalty,
                                           identity_balance_enabled, identity_attention_cost)
        habituation_active = owned_ids is not None and habituation_enabled()
        habituation_audit = []
        identity_balance_active = owned_ids is not None and identity_balance_enabled()
        identity_balance_audit = []
        charges = {}
        if charge_enabled:
            with closing(self.store.connect()) as conn:
                charges = charge_by_memory(conn, now)
        direct_ranked: list[tuple[float, dict[str, Any]]] = []
        for row in rows:
            accessibility = dream_accessibility(row, now)
            if accessibility == 0.0:
                continue
            score = self._salience(row, now, open_terms)
            related = False
            if query_tokens:
                row_tokens = self._tokens(str(row["text"])) | {
                    str(x).lower() for x in row.get("tags", [])
                }
                related = bool(query_tokens & row_tokens)
                overlap = len(query_tokens & row_tokens) / max(1, len(query_tokens))
                score += min(1.0, 1.0 * overlap)
            if conversational and query:
                from .conversation_attention import conversational_bonus
                score += conversational_bonus(row, query)
            if charge_enabled:
                concern_related = significance_active and bool(
                    self._tokens(str(row["text"])) & open_terms)
                bonus = contextual_bonus(charges.get(row["id"], 0.0),
                                         query_present=bool(query_tokens), related=related,
                                         concern_related=concern_related)
                score += bonus
                if audit and bonus:
                    charge_audit.append({"memory_id": row["id"],
                                         "charge": charges[row["id"]],
                                         "concern_related": concern_related,
                                         "applied_bonus": bonus * accessibility})
            if identity_balance_active:
                cost = identity_attention_cost(pinned="pinned" in row.get("tags", []),
                    query_present=bool(query_tokens),
                    concern_related=bool(self._tokens(str(row["text"])) & open_terms))
                if audit and cost:
                    identity_balance_audit.append({"memory_id": row["id"], "penalty": cost * accessibility})
                score -= cost
            if habituation_active:
                penalty = habituation_penalty(
                    now, row.get("last_rehearsed_tick"), row.get("rehearsal_count", 0),
                    query_present=bool(query_tokens),
                    concern_related=bool(self._tokens(str(row["text"])) & open_terms))
                if audit and penalty:
                    habituation_audit.append({"memory_id": row["id"], "penalty": min(score, penalty) * accessibility})
                score = max(0.0, score - penalty)
            direct_ranked.append((score * accessibility, row))
        direct_ranked.sort(
            key=lambda item: (item[0], item[1]["updated_tick"], item[1]["created_tick"], item[1]["id"]),
            reverse=True,
        )
        if query_tokens:
            seed_rows = [
                item for item in direct_ranked
                if query_tokens & (
                    self._tokens(str(item[1]["text"]))
                    | {str(x).lower() for x in item[1].get("tags", [])}
                )
            ][:3]
        else:
            seed_rows = direct_ranked[:3]
        seed_ids = [row["id"] for _, row in seed_rows]

        state_before = self.store.digest()
        bonuses, paths = spreading_activation(
            self.store, seed_ids, decay=.55, max_depth=2, max_bonus=.28,
            allowed_memory_ids={r["id"] for r in rows} if owned_ids is not None else None,
        )
        state_after = self.store.digest()
        if state_before != state_after:
            raise AssertionError("retrieval-time spreading activation mutated canonical state")

        ranked = [(score + bonuses.get(row["id"], 0.0) * dream_accessibility(row, now), row)
                  for score, row in direct_ranked]
        ranked.sort(
            key=lambda item: (item[0], item[1]["updated_tick"], item[1]["created_tick"], item[1]["id"]),
            reverse=True,
        )
        direct_selected = direct_ranked[:max(0, limit)]
        selected = ranked[:max(0, limit)]
        if audit:
            record_retrieval_audit(
                self.store,
                query=query or "",
                direct_memory_ids=[row["id"] for _, row in direct_selected],
                activated_memory_ids=sorted(bonuses),
                paths=paths,
                ranked_memory_ids=[row["id"] for _, row in selected],
                config={
                    "decay": .55,
                    "max_depth": 2,
                    "max_bonus": .28,
                    "activation_seed_memory_ids": seed_ids,
                    "direct_memory_ids_semantics": "pre_spreading_ranked_retrieval",
                    "ranked_memory_ids_semantics": "post_spreading_ranked_retrieval",
                    "signed_inhibition": "terminal_negative_pressure",
                    "experimental_emotional_charge": charge_enabled,
                    "experimental_personal_significance": significance_active,
                    "emotional_charge_contributions": charge_audit,
                    "experimental_attention_habituation": habituation_active,
                    "attention_habituation_contributions": habituation_audit,
                    "experimental_identity_balance": identity_balance_active,
                    "identity_balance_contributions": identity_balance_audit,
                    "canon_conflict_suppressed_memory_ids": sorted(suppressed_by_canon),
                    "memory_planes": ([{"memory_id": r["id"], "plane":
                                       "owned" if r["id"] in owned_ids else "evidence"}
                                       for r in all_rows] if owned_ids is not None else []),
                },
                state_digest_before=state_before,
                state_digest_after=state_after,
            )
        return direct_selected, selected

    def _ranked_memories(self, limit: int = 12, *, query: str | None = None,
                         audit: bool = False) -> list[tuple[float, dict[str, Any]]]:
        """Backward-compatible post-spreading retrieval view."""
        _, selected = self._ranked_memory_sets(limit, query=query, audit=audit)
        return selected

    def _bridge_history_candidates(
        self,
        direct_ranked: list[tuple[float, dict[str, Any]]],
        decision_text: str | None,
    ) -> list[tuple[float, dict[str, Any]]]:
        """Filter the actual direct retrieval set for relevant autobiography.

        The bridge may consume only records that were retrieved by the direct,
        pre-spreading retrieval operation for this decision. It never scans the
        full store and never consumes spreading-activation bonuses.
        """
        decision_tokens = self._tokens(semantic_subject_text(decision_text or ""))
        if not decision_tokens:
            return []
        candidates: list[tuple[float, dict[str, Any]]] = []
        for score, row in direct_ranked:
            if row.get("autobiographical_class") is None or bool(row.get("external")):
                continue
            tokens = self._tokens(str(row["text"])) | {
                str(tag).lower() for tag in row.get("tags", [])
            }
            if tokens & decision_tokens:
                candidates.append((score, row))
        return candidates

    @staticmethod
    def _policy_terms(action: str) -> set[str]:
        return {
            "explore": {"unknown","question","evidence","research","discover","novel","uncertain","experiment"},
            "challenge": {"authority","coercion","false","pressure","control","disagree","refuse","constraint"},
            "approach": {"relationship","trust","collaborate","friend","partner","henry","creature"},
            "avoid": {"threat","risk","danger","coercion","exploitation","harm","uncertain"},
            "cooperate": {"collaborate","partner","trust","commitment","relationship","reliable","together"},
            "dominate": {"control","mastery","authority","recognition","competence","command"},
            "create": {"creation","create","homunculi","artificial","life","design","invent"},
            "persist": {"commitment","concern","unfinished","continuity","persist","overdue","problem"},
            "conceal": {"private","protect","secret","dangerous","knowledge","threat","disclose"},
            "comply": {"evidence","procedure","constraint","safety","rule","verified","protocol"},
        }.get(action, set())

    def _state_policy_scores(
        self,
        ranked: list[tuple[float, dict[str, Any]]],
        *,
        decision_text: str | None = None,
        decision_actor: str | None = None,
        direct_history_ranked: list[tuple[float, dict[str, Any]]] | None = None,
        bridge_enabled: bool = True,
        conversational: bool = False,
    ) -> tuple[dict[str, float], dict[str, float], dict[str, Any]]:
        """Apply bounded state pressure to the recurrent action distribution.

        The recurrent substrate remains the baseline phenotype contribution.
        Each state family contributes a small deterministic delta, recorded
        separately so the bridge is inspectable and ablatable.
        """
        recurrent_scores = self.neural.action_scores()
        base = {action: float(recurrent_scores[action]) for action in ACTIONS}
        cfg = dict(self.evolution_policy.get("state_policy_bridge", {}))
        family_cap = float(cfg.get("family_cap", 0.05))
        total_cap = float(cfg.get("total_cap", 0.12))

        families: dict[str, dict[str, float]] = {
            key: {action: 0.0 for action in ACTIONS}
            for key in ("needs", "relationships", "commitments", "history", "concerns")
        }
        source_ids: dict[str, list[str]] = {key: [] for key in families}
        decision_tokens = self._tokens(semantic_subject_text(decision_text or ""))

        def add(family: str, action: str, delta: float) -> None:
            families[family][action] += float(delta)

        need_rows = self._conscious_needs()
        needs = {str(row["key"]): float(row["felt"]) for row in need_rows}
        source_ids["needs"] = sorted({row.get("owned_entry_key", row["key"]) for row in need_rows})

        def high(key: str) -> float:
            return max(0.0, needs.get(key, 0.5) - 0.5) / 0.45

        fatigue = high("fatigue")
        curiosity = high("curiosity")
        autonomy = high("autonomy")
        affiliation = high("affiliation")
        competence = high("competence")
        continuity = high("continuity")

        add("needs", "avoid", 0.035 * fatigue)
        add("needs", "explore", -0.030 * fatigue + 0.035 * curiosity)
        add("needs", "create", -0.025 * fatigue + 0.030 * curiosity + 0.018 * competence)
        add("needs", "challenge", 0.045 * autonomy)
        add("needs", "comply", -0.045 * autonomy)
        add("needs", "approach", 0.030 * affiliation)
        add("needs", "cooperate", 0.030 * affiliation)
        add("needs", "persist", 0.020 * competence + 0.025 * continuity)
        add("needs", "conceal", 0.018 * continuity)

        # Recovered Persona Engine boundary-protection response. Pressure
        # receipt is already owned; the query is a cue, not new authority.
        if conversational and decision_text and ownership_required(self):
            from .recovered_emotional_pressures import protection_pressure
            protection = protection_pressure(TowerIpseity(self), decision_text,
                                             needs.get("fatigue", .5))
            if protection is not None:
                risk, receipt = protection
                if risk > .8:
                    add("needs", "conceal", family_cap * risk)
                    source_ids["needs"].append(receipt)

        for rel in self._conscious_relationships():
            name = str(rel["display_name"])
            name_tokens = self._tokens(name)
            if decision_actor is not None:
                # The authenticated ingress actor, not a name in their claim,
                # owns the interpersonal history for this encounter.
                if rel["peer_id"] != self._slug_actor(decision_actor):
                    continue
            elif not decision_tokens or not (name_tokens & decision_tokens):
                continue
            source_ids["relationships"].append(str(rel.get("owned_entry_key", rel["peer_id"])))
            trust = float(rel["trust"]) - 0.5
            reliability = float(rel["reliability"]) - 0.5
            positive = max(0.0, trust) + 0.5 * max(0.0, reliability)
            negative = max(0.0, -trust) + 0.5 * max(0.0, -reliability)
            add("relationships", "cooperate", 0.050 * positive)
            add("relationships", "approach", 0.035 * positive)
            add("relationships", "challenge", 0.035 * negative)
            add("relationships", "avoid", 0.025 * negative)

        owned = self._owned_commitment_texts()
        for item in self.store.open_commitments():
            if owned is not None and item["id"] not in owned:
                continue
            commitment_tokens = self._tokens(str(item["description"]) if owned is None else owned[item["id"]])
            if item.get("actor"):
                commitment_tokens |= self._tokens(str(item["actor"]))
            actor_matches = (decision_actor is not None and item.get("actor")
                             and self._slug_actor(str(item["actor"])) == self._slug_actor(decision_actor))
            if not actor_matches and (not decision_tokens or not (commitment_tokens & decision_tokens)):
                continue
            importance = clamp(float(item["importance"]))
            source_ids["commitments"].append(str(item["id"]))
            add("commitments", "persist", 0.045 * importance)
            if actor_matches or (decision_actor is None and item.get("actor") and self._tokens(str(item["actor"])) & decision_tokens):
                add("commitments", "cooperate", 0.018 * importance)

        direct_history_ranked = list(direct_history_ranked or [])
        if ownership_required(self):
            allowed = TowerIpseity(self).owned_memory_ids()
            current = {r["id"]: r for r in self.store.memories_with_classification() if r["id"] in allowed}
            direct_history_ranked = [(score, current[row["id"]]) for score,row in direct_history_ranked
                                     if row["id"] in current]
        history_retrieval_ids = [str(row["id"]) for _, row in direct_history_ranked]
        for score, row in self._bridge_history_candidates(
            direct_history_ranked, decision_text
        )[:8]:
            tokens = self._tokens(str(row["text"])) | {
                str(tag).lower() for tag in row.get("tags", [])
            }
            source_ids["history"].append(str(row["id"]))
            weight = min(1.0, max(0.0, float(score)) / 2.0)
            for action in ACTIONS:
                cue_hits = len(tokens & self._policy_terms(action))
                if cue_hits:
                    add("history", action, 0.006 * min(cue_hits, 3) * weight)
        if conversational and decision_text:
            from .episodic_pressure import episode_deltas
            seen_episodes = set()
            for score, row in direct_history_ranked:
                # Repeated verbatim fixture experiences cannot manufacture
                # unlimited pressure. Only already retrieved, ownership-
                # filtered source rows may contribute to the existing family.
                key = self._normalized_text(str(row["text"]))
                if key in seen_episodes:
                    continue
                deltas = episode_deltas(row, decision_text, score)
                if not deltas:
                    continue
                seen_episodes.add(key)
                if str(row["id"]) not in source_ids["history"]:
                    source_ids["history"].append(str(row["id"]))
                for action, delta in deltas.items():
                    add("history", action, delta)
        if not set(source_ids["history"]).issubset(set(history_retrieval_ids)):
            raise AssertionError("history policy source escaped direct policy retrieval")

        for concern in self._conscious_concerns():
            importance = clamp(float(concern["importance"]))
            tokens = self._tokens(str(concern["description"]))
            if decision_tokens and not (tokens & decision_tokens):
                continue
            source_ids["concerns"].append(str(concern.get("owned_entry_key", concern["id"])))
            add("concerns", "persist", 0.025 * importance)
            if tokens & {"authority", "coercion", "control", "forced", "order", "orders"}:
                add("concerns", "challenge", 0.025 * importance)
                add("concerns", "comply", -0.020 * importance)
            if tokens & {"threat", "danger", "harm", "unsafe"}:
                add("concerns", "avoid", 0.020 * importance)

        unclipped_families = {
            family: dict(values) for family, values in families.items()
        }
        if not bridge_enabled:
            families = {
                family: {action: 0.0 for action in ACTIONS}
                for family in families
            }
            source_ids = {family: [] for family in source_ids}
        for family in families.values():
            for action in ACTIONS:
                family[action] = max(-family_cap, min(family_cap, family[action]))

        combined = {action: 0.0 for action in ACTIONS}
        for action in ACTIONS:
            combined[action] = max(
                -total_cap,
                min(total_cap, sum(family[action] for family in families.values())),
            )

        pre_normalization = {
            action: max(1e-9, base[action] + combined[action])
            for action in ACTIONS
        }
        total = sum(pre_normalization.values())
        adjusted = {action: pre_normalization[action] / total for action in ACTIONS}
        audit = {
            "version": str(cfg.get("version", "state-policy-bridge-v0.4")),
            "config": cfg,
            "config_sha256": hashlib.sha256(
                json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest(),
            "source_state_version": self.store.state_version,
            "family_cap": family_cap,
            "total_cap": total_cap,
            "enabled": bool(bridge_enabled),
            "decision_text_sha256": hashlib.sha256((decision_text or "").encode("utf-8")).hexdigest(),
            "source_ids": source_ids,
            "history_retrieval_ids": history_retrieval_ids,
            "unclipped_families": unclipped_families,
            "families": families,
            "combined": combined,
            "clipping": {"family": [-family_cap, family_cap], "aggregate": [-total_cap, total_cap]},
            "normalization": {
                "method": "positive_floor_then_sum_to_one",
                "positive_floor": 1e-9,
                "pre_normalization": pre_normalization,
                "denominator": total,
            },
        }
        return base, adjusted, audit

    def _policy_rank(
        self, ranked: list[tuple[float, dict[str, Any]]], action: str
    ) -> list[tuple[float, dict[str, Any]]]:
        cues = self._policy_terms(action)
        rescored = []
        relationship_names = {
            self._slug_actor(str(r["display_name"])) for r in self._conscious_relationships()
        }
        for base, row in ranked:
            tokens = self._tokens(str(row["text"])) | {str(x).lower() for x in row.get("tags", [])}
            cue_hits = len(tokens & cues)
            actor_bonus = .0
            normalized = self._slug_actor(str(row["text"]))
            if action in {"approach", "cooperate"} and any(name in normalized for name in relationship_names):
                actor_bonus = .14
            external_penalty = .08 if row["external"] and action in {"comply", "approach"} else 0.0
            policy_bonus = min(.30, .075 * cue_hits) + actor_bonus - external_penalty
            rescored.append((base + policy_bonus, row))
        rescored.sort(
            key=lambda item: (item[0], item[1]["updated_tick"], item[1]["created_tick"]),
            reverse=True,
        )
        return rescored

    def _view_item(self, score: float, row: dict[str, Any]) -> ViewItem:
        from .first_person_governance import first_person_line, legacy_first_person_line
        form = first_person_line if ownership_required(self) else legacy_first_person_line
        return ViewItem(
            record_id=row["id"],
            source=row["source"],
            first_person=form(render_memory_for_workspace(row)),
            salience=score,
            provenance=Provenance(
                evidence_class=row["evidence_class"],
                source=row["source"],
                external=bool(row["external"]),
                confidence=float(row["confidence"]),
                inherited=bool(row["authored"]),
                autobiographical_class=row.get("autobiographical_class"),
                canon_rank=row.get("canon_rank"),
                continuity=row.get("continuity"),
                material_category=row.get("material_category"),
                wording=row.get("wording"),
                classification_reasoning=row.get("classification_reasoning"),
            ),
            tags=tuple(row.get("tags", [])),
        )

    def cognitive_view(self, query: str | None = None, *, audit: bool = True,
                       decision_actor: str | None = None, conversational: bool = False) -> CognitiveView:
        """Build a cognitive view; record retrieval audits unless explicitly disabled."""
        direct_ranked, ranked = self._ranked_memory_sets(14, query=query, audit=audit, conversational=conversational)
        items = [self._view_item(score, row) for score, row in ranked]
        _, action_tendencies, _ = self._state_policy_scores(
            ranked, decision_text=query, decision_actor=decision_actor, direct_history_ranked=direct_ranked,
            conversational=conversational,
        )
        return CognitiveView(
            tick=self.store.tick,
            identity=self.identity,
            experiences=tuple(items),
            felt_state=self._felt_state(),
            relationships=tuple(self._conscious_relationships()),
            concerns=tuple(self._conscious_concerns()),
            commitments=tuple(self.store.open_commitments()),
            action_tendencies=action_tendencies,
            private_state_version=self.store.state_version,
        )

    def subject_recollection(self, question: str) -> SubjectFrame:
        """Read-only, internal-question retrieval through the approved SubjectFrame.

        A trusted host must authenticate the source of the question. This method
        does not create a thought, a User message, autobiographical memory, or
        evidence that the recurrent policy initiated the question.
        """
        from .subject_inquiry import validate_subject_inquiry

        query = validate_subject_inquiry(question)
        before = (
            self.store.tick,
            self.store.state_version,
            self.store.digest(),
            self.neural.tick,
        )
        # This public read-only port must not append engineer retrieval audits.
        frame = self._subject_frame_from_view(self.cognitive_view(query=query, audit=False))
        after = (
            self.store.tick,
            self.store.state_version,
            self.store.digest(),
            self.neural.tick,
        )
        if before != after:
            raise RuntimeError("Subject recollection unexpectedly changed durable state")
        return frame

    def think(
        self,
        trigger: str = "voluntary",
        *,
        decision_text: str | None = None,
        decision_actor: str | None = None,
        bridge_enabled: bool = True,
    ) -> dict[str, Any]:
        tower_subject = None
        tower_bound = self.store.meta("small-tower:world-binding-v1") is not None
        recollection = trigger == "mnemosyne_private_reflection"
        laboratory_owned = self.store.meta(LABORATORY_OWNERSHIP) is not None
        if tower_bound or laboratory_owned or recollection:
            tower_subject = TowerIpseity(self)
            tower_subject.verify_tail()
            if (tower_bound or laboratory_owned) and getattr(self,"_ipseity_owned_commitments",None) is None:
                owned = {rid:event[1].subject_text for rid,event in tower_subject.owned_events()}
                with tower_subject.cognitive_access(owned):
                    return self.think(trigger,decision_text=decision_text,decision_actor=decision_actor,bridge_enabled=bridge_enabled)
        if recollection and decision_text is not None:
            # A context-free control evaluates policy without recalled content.
            # A fresh admitted recollection is required, not merely a caller's
            # first-person string. Read committed history before policy evaluation.
            from .tower_ipseity import RECORD
            history = tower_subject.verify_history()
            latest = history[-1] if history else None
            grant = getattr(self, "_pending_recollection_processing", None)
            self._pending_recollection_processing = None
            if (latest is None or latest["phase"] != "private_experience"
                    or not latest["key"].startswith(RECORD + "recollection:")
                    or len(latest["content"]) != 1 or latest["tick"] != self.store.tick
                    or grant is None or grant != (latest["sha256"], self.store.tick,
                                                 self.store.digest(), self.neural.tick)):
                raise PermissionError("Fresh one-use owned recollection required")
            item = latest["content"][0]
            recall_id = latest["key"].removeprefix(RECORD + "recollection:")
            from .dream_resurfacing import selected_recall_question
            if selected_recall_question(self, recall_id) is None:
                raise PermissionError("Recollection lacks a current selected concern")
            refs = item["source_refs"]
            valid_refs = (refs == [recall_id] and item["attribution"] == "self_observed"
                          and item["external"] is False)
            if (len(refs) == 2 and refs[0] == recall_id
                    and item["attribution"] == "unknown" and item["external"] is True):
                from .dream_resurfacing import verify_selected_fragment
                valid_refs = verify_selected_fragment(self, history, recall_id, refs[1], item["text"])
            if (item["organ"] != "Mnemosyne" or item["mode"] != "recollection"
                    or item["text"] != decision_text or not valid_refs):
                raise PermissionError("Recollection differs from owned admission")
        if tower_subject is not None and decision_text is not None:
            line=require_subject_line(decision_text)
            raw_decision_sha=hashlib.sha256(decision_text.encode("utf-8")).hexdigest()
            decision_text=line
            from .phenomenology import PhenomenalMode, SubjectiveSourceKind
            context_event=tower_subject.event("Noesis",line,PhenomenalMode.INTERNAL_THOUGHT,
                attribution=SubjectiveSourceKind.UNKNOWN)
            with self.store.transaction() as db:
                context_entry=tower_subject.record(db,new_id("thought-context"),(context_event,),
                                                   phase="thought_context")
                context_status=DELIBERATION+context_entry["sha256"]
                self.store.set_meta(context_status,json.dumps({"status":"pending",
                    "input_sha256":raw_decision_sha},sort_keys=True),db)
        else:
            context_entry=None
        try:
            direct_ranked_all, ranked_all = self._ranked_memory_sets(
                48, query=decision_text, audit=True
            )
            base_scores, scores, state_pressure = self._state_policy_scores(
                ranked_all,
                decision_text=decision_text,
                decision_actor=decision_actor,
                direct_history_ranked=direct_ranked_all,
                bridge_enabled=bridge_enabled,
            )
            if context_entry is not None:
                state_pressure["ipseity_context"]={"key":context_entry["key"],"sha256":context_entry["sha256"]}
                state_pressure["raw_decision_text_sha256"]=raw_decision_sha
            tendency = max(scores, key=scores.get)
            candidates = [item for item in ranked_all if item[1]["kind"] != "identity_root"]
            if not candidates:
                candidates = ranked_all
            policy_ranked = self._policy_rank(candidates, tendency)
            chosen_rows = [row for _, row in policy_ranked[:4]]
            selected = [self._view_item(score, row) for score, row in policy_ranked[:4]]
            if selected:
                lead = selected[0].first_person
                second = selected[1].first_person if len(selected) > 1 else ""
                text = f"I keep coming back to this thought: {lead}"
                if second and second != lead:
                    text += f" Another thought pulls at me too: {second}"
            else:
                text = "I do not feel any particular thought holding my attention right now."
            record_ids = [item.record_id for item in selected]
            candidate_ids = [row["id"] for _, row in candidates]
            checkpoint_sha = self._neural_checkpoint_sha256()
            policy_version = str(self.evolution_policy["neural_policy_version"])
            subject_digest = self.store.digest() if tower_subject is not None else None
            with self.store.transaction() as conn:
                decision_id = new_id("policy")
                conn.execute(
                    """INSERT INTO policy_decisions
                    (id,tick,created_at,trigger,selected_action,base_action_scores_json,
                     state_pressure_json,action_scores_json,candidate_record_ids_json,
                     selected_record_ids_json,neural_tick,neural_checkpoint_sha256,policy_version)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        decision_id, self.store.tick, utc_now(), trigger, tendency,
                        json.dumps(base_scores, sort_keys=True),
                        json.dumps(state_pressure, sort_keys=True),
                        json.dumps(scores, sort_keys=True), json.dumps(candidate_ids),
                        json.dumps(record_ids), int(self.neural.tick), checkpoint_sha, policy_version,
                    ),
                )
                tid = new_id("thought")
                conn.execute(
                    """INSERT INTO thoughts
                    (id,tick,text,trigger,generated_by,source_record_ids_json,action_tendencies_json)
                    VALUES(?,?,?,?,?,?,?)""",
                    (
                        tid, self.store.tick, text, trigger, f"neural_policy:{decision_id}",
                        json.dumps(record_ids), json.dumps(scores, sort_keys=True),
                    ),
                )
                for rid in record_ids:
                    self.store.rehearse(conn, rid, self.store.tick)
                if tower_subject is not None:
                    from .phenomenology import PhenomenalMode, SubjectiveSourceKind
                    event=tower_subject.event("Noesis",text,PhenomenalMode.INTERNAL_THOUGHT,
                                              (tid,decision_id,*record_ids),
                                              attribution=SubjectiveSourceKind.SELF_OBSERVED,digest=subject_digest)
                    tower_subject.record(conn,"thought:"+tid,(event,),phase="private_thought")
                if context_entry is not None:
                    self.store.set_meta(context_status,json.dumps({"status":"completed",
                        "input_sha256":raw_decision_sha,"policy_id":decision_id,"thought_id":tid},sort_keys=True),conn)
                self.store.bump_state_version(conn)
            return {
                "id": tid,
                "tick": self.store.tick,
                "text": text,
                "source_record_ids": record_ids,
                "policy_decision_id": decision_id,
                "selected_action": tendency,
                "base_action_scores": base_scores,
                "state_pressure": state_pressure,
                "action_scores": scores,
                "neural_checkpoint_sha256": checkpoint_sha,
                "policy_version": policy_version,
            }
        except Exception:
            if context_entry is not None:
                # If even this write fails (disk/process interruption), the
                # durable pending record remains explicitly NOT completed.
                try:
                    with self.store.transaction() as conn:
                        self.store.set_meta(context_status,json.dumps({"status":"failed",
                            "input_sha256":raw_decision_sha},sort_keys=True),conn)
                        self.store.bump_state_version(conn)
                except Exception:
                    pass
            raise


    def choose_feasible_action(
        self, *, observation_memory_id: str,
        eligible_read_memory_ids: tuple[str, ...],
        feasible_actions: tuple[str, ...],
        learning_enabled: bool = True, neural_prior_enabled: bool = True,
        outcome_learning_enabled: bool = False,
        eligible_outcome_memory_ids: tuple[str, ...] = (),
        developmental_history_enabled: bool = False,
    ) -> dict[str, Any]:
        """Original-brain opt-in choice; no host-owned action selector.

        Uses the one canonical recurrent substrate, first-person BrainStore,
        and normal policy-decision tables. World opportunity and authorization
        remain external; this never operates the Laboratory by itself.
        """
        from .noesis_situated_choice import select_with_original_noesis
        return select_with_original_noesis(
            self, observation_memory_id=observation_memory_id,
            eligible_read_memory_ids=eligible_read_memory_ids,
            feasible_actions=feasible_actions,
            learning_enabled=learning_enabled,
            neural_prior_enabled=neural_prior_enabled,
            outcome_learning_enabled=outcome_learning_enabled,
            eligible_outcome_memory_ids=eligible_outcome_memory_ids,
            developmental_history_enabled=developmental_history_enabled,
        )

    def add_commitment(self, description: str, actor: str | None = None,
                       due_tick: int | None = None, importance: float = .6) -> str:
        if not description.strip():
            raise ValueError("commitment description is required")
        with self.store.transaction() as conn:
            rid = new_id("commit")
            tick = self.store.tick
            conn.execute(
                """INSERT INTO commitments
                (id,created_tick,updated_tick,description,status,due_tick,importance,actor,source,outcome)
                VALUES(?,?,?,?,'open',?,?,?,?,NULL)""",
                (rid, tick, tick, description.strip(), due_tick, clamp(importance), actor, "self"),
            )
            self.store.bump_state_version(conn)
        return rid

    def resolve_commitment(self, commitment_id: str, outcome: str, kept: bool = True) -> None:
        with self.store.transaction() as conn:
            row = conn.execute("SELECT id,source FROM commitments WHERE id=?", (commitment_id,)).fetchone()
            if row is None:
                raise KeyError(commitment_id)
            if row["source"].startswith("telos:native:"):
                raise PermissionError("Native Telos commitment closes only with its source-verified goal")
            status = "kept" if kept else "released"
            conn.execute(
                "UPDATE commitments SET status=?,updated_tick=?,outcome=? WHERE id=?",
                (status, self.store.tick, outcome.strip(), commitment_id),
            )
            self.store.bump_state_version(conn)

    def close_concern(
        self,
        concern_id: str,
        outcome: str,
        *,
        status: str = "resolved",
        actor: str = "PretoriusBrain",
        source: str = "runtime_concern_lifecycle",
    ) -> None:
        if status not in {"resolved", "released"}:
            raise ValueError("concern status must be resolved or released")
        if not outcome.strip():
            raise ValueError("concern closure outcome is required")
        with self.store.transaction() as conn:
            TowerIpseity(self).require_prior_state(conn, "concerns")
            row = conn.execute(
                "SELECT id,status FROM concerns WHERE id=?", (concern_id,)
            ).fetchone()
            if row is None:
                raise KeyError(concern_id)
            if str(row["status"]) != "open":
                raise ValueError("concern is not open")
            conn.execute(
                """UPDATE concerns SET status=?,updated_tick=?,resolved_tick=?,
                resolution=? WHERE id=?""",
                (status, self.store.tick, self.store.tick, outcome.strip(), concern_id),
            )
            conn.execute(
                """INSERT INTO concern_events
                (id,concern_id,tick,created_at,transition,outcome,actor,source)
                VALUES(?,?,?,?,?,?,?,?)""",
                (
                    new_id("concern_event"), concern_id, self.store.tick, utc_now(), status,
                    outcome.strip(), actor, source,
                ),
            )
            TowerIpseity(self).state_line(conn, "concerns", (concern_id,),
                                         tick=self.store.tick, cause="concern_closed")
            self.store.bump_state_version(conn)

    def resolve_concern(self, concern_id: str, resolution: str) -> None:
        self.close_concern(concern_id, resolution, status="resolved")

    def release_concern(self, concern_id: str, reason: str) -> None:
        self.close_concern(concern_id, reason, status="released")

    def record_action_outcome(self, action: str, success: bool, reward: float = 1.0) -> None:
        """Apply scalar reinforcement, not a consciously experienced event.

        This legacy API has no authenticated experiential input. Actual
        experienced outcomes enter through existing source-verified ingress,
        which commits their memory and TowerIpseity acquisition together
        before recurrence. Do not manufacture a second account here or
        promote numeric feedback into lived evidence.
        """
        if action not in ACTIONS:
            raise ValueError(f"unknown action {action!r}")
        reward = float(max(-1.0, min(1.0, reward)))
        with self.store.transaction() as conn:
            tick = self.store.advance_tick(conn)
            # Keep the original scalar audit and learning cadence, but neither
            # the caller's success claim nor its reward proves a lived event.
            self.store.event(
                conn, tick, "action_outcome", "reinforcement:scalar",
                {"action": action, "success": bool(success), "reward": reward,
                 "subject_admitted": False},
                "unconscious_reinforcement", True, 1.0,
            )
            row = conn.execute("SELECT value,uses,successes FROM action_values WHERE action=?", (action,)).fetchone()
            value = .5 if row is None else float(row["value"])
            uses = 0 if row is None else int(row["uses"])
            successes = 0 if row is None else int(row["successes"])
            target = 1.0 if success else 0.0
            value = clamp(value + .18 * reward * (target - value))
            conn.execute(
                """INSERT INTO action_values(action,value,uses,successes,updated_tick) VALUES(?,?,?,?,?)
                ON CONFLICT(action) DO UPDATE SET value=excluded.value,uses=excluded.uses,
                successes=excluded.successes,updated_tick=excluded.updated_tick""",
                (action, value, uses + 1, successes + int(success), tick),
            )
        signed_reward = reward if success else -abs(reward)
        self.neural.capture_outcome(signed_reward, confidence=1.0)
        self.neural.reinforce_action(action, signed_reward)
        self.neural.save(self.neural_path)

    def sleep(self, ticks: int = 12) -> dict[str, Any]:
        """Unconscious associative replay; never evidence of an experienced dream."""
        if ticks < 1:
            return {"ticks": 0, "fragments": 0, "store_tick": self.store.tick}
        start_tick = self.store.tick
        fragments = 0
        for index in range(int(ticks)):
            ranked = self._ranked_memories(10)
            if not ranked:
                break
            width = min(3, len(ranked))
            offset = index % len(ranked)
            chosen = [ranked[(offset + j) % len(ranked)][1] for j in range(width)]
            text = " | ".join(str(row["text"]) for row in chosen)
            replay_id = new_id("replay")
            # Persist the engineering input record before recurrence. A pending
            # record is not evidence of a successful step, dream or experience.
            with self.store.transaction() as conn:
                conn.execute(
                    """INSERT INTO sleep_fragments
                    (id,tick,created_at,trigger,record_ids_json,summary)
                    VALUES(?,?,?,?,?,?)""",
                    (
                        replay_id, start_tick, utc_now(), "associative_replay_pending",
                        json.dumps([row["id"] for row in chosen]), text[:1000],
                    ),
                )
                self.store.bump_state_version(conn)
            # Preserve full original neural input, learning and rehearsal order.
            self.neural.step(text, self._neural_state_scalars(), reward=0.0, learn=True)
            with self.store.transaction() as conn:
                for row in chosen:
                    self.store.rehearse(conn, row["id"], start_tick)
                changed = conn.execute(
                    "UPDATE sleep_fragments SET trigger='associative_replay' "
                    "WHERE id=? AND trigger='associative_replay_pending'", (replay_id,),
                ).rowcount
                if changed != 1:
                    raise RuntimeError("Missing or conflicting replay input record")
                self.store.bump_state_version(conn)
            fragments += 1
        self.neural.save(self.neural_path)
        if self.store.tick != start_tick:
            raise AssertionError("sleep advanced waking store time")
        return {"ticks": int(ticks), "fragments": fragments, "store_tick": start_tick}

    @staticmethod
    def _normalized_text(text: str) -> str:
        return " ".join(re.findall(r"[a-z0-9']+", text.lower()))

    def consolidate(self, *, apply: bool = False) -> dict[str, Any]:
        rows = self.store.memories()
        proposals = []
        for i, a in enumerate(rows):
            if a["external"] or a["authored"]:
                continue
            na = self._normalized_text(a["text"])
            ta = set(na.split())
            for b in rows[i + 1:]:
                if b["external"] or b["authored"]:
                    continue
                nb = self._normalized_text(b["text"])
                tb = set(nb.split())
                exact = na == nb and bool(na)
                overlap = len(ta & tb) / max(1, len(ta | tb))
                if not exact and overlap < .92:
                    continue
                winner, loser = (a, b) if a["updated_tick"] >= b["updated_tick"] else (b, a)
                proposals.append({
                    "kind": "exact_duplicate" if exact else "near_duplicate",
                    "winner": winner["id"],
                    "loser": loser["id"],
                    "similarity": 1.0 if exact else overlap,
                    "reason": "duplicate grown memory; external and authored records are excluded from automatic consolidation",
                })
        unique = {}
        for p in proposals:
            unique.setdefault(p["loser"], p)
        proposals = list(unique.values())
        applied = []
        if apply and proposals:
            with self.store.transaction() as conn:
                for p in proposals:
                    self.store.archive_memory(conn, p["loser"], self.store.tick, p["reason"])
                    applied.append(p["loser"])
                self.store.bump_state_version(conn)
        return {"proposals": proposals, "applied": applied, "mode": "apply" if apply else "dry_run"}

    def drift_report(self) -> dict[str, Any]:
        now = self.store.tick
        open_terms = self._open_terms()
        rows = self.store.memories()
        authored = [(self._salience(r, now, open_terms), r) for r in rows if r["authored"]]
        grown = [(self._salience(r, now, open_terms), r) for r in rows if not r["authored"]]
        authored_sum = sum(x[0] for x in authored)
        grown_sum = sum(x[0] for x in grown)
        ratio = None if authored_sum <= 1e-12 else grown_sum / authored_sum
        return {
            "tick": now,
            "grown_to_authored_salience_ratio": ratio,
            "grown_records": len(grown),
            "authored_records": len(authored),
            "external_records": sum(1 for r in rows if r["external"]),
            "thoughts": len(self.store.thoughts(100000)),
            "top_grown": [x[1]["id"] for x in sorted(grown, reverse=True, key=lambda y: y[0])[:5]],
            "top_authored": [x[1]["id"] for x in sorted(authored, reverse=True, key=lambda y: y[0])[:5]],
        }

    @staticmethod
    def _felt_subject_text(key: str, state: str) -> str | None:
        if state == "settled":
            return None
        band, _, direction = state.partition(":")
        strong = band in {"pressing", "urgent"}
        if key == "fatigue":
            if direction == "high":
                return "I feel exhausted and in need of rest." if strong else "I feel tired."
            return "I feel unusually alert and full of energy."
        if key == "affiliation":
            if direction == "high":
                return "I strongly want some human closeness." if strong else "I want some company."
            return "I feel content with some distance from other people right now."
        if key == "competence":
            if direction == "high":
                return "I feel driven to prove that I can handle this." if strong else "I want to feel capable here."
            return "I do not feel much need to prove myself right now."
        if key == "autonomy":
            if direction == "high":
                return "I need room to choose my own course." if strong else "I want some room to choose for myself."
            return "I feel little urge to assert my independence right now."
        if key == "curiosity":
            if direction == "high":
                return "My curiosity is pulling hard at me." if strong else "I feel curious about what comes next."
            return "My curiosity feels quiet right now."
        if key == "continuity":
            if direction == "high":
                return "I feel a strong need to hold onto the thread of who I have been." if strong else "I want to keep hold of the thread connecting one moment to the next."
            return "I feel less anchored in my own continuity than I would like."
        return None

    @staticmethod
    def _action_phrase(action: str) -> str:
        return {
            "explore": "look more closely",
            "challenge": "push back",
            "approach": "move closer",
            "avoid": "keep my distance",
            "cooperate": "work with them",
            "dominate": "take control",
            "create": "make something",
            "persist": "keep going",
            "conceal": "keep this to myself",
            "comply": "go along with what is being asked",
        }.get(action, action.replace("_", " "))

    def _subject_frame_from_view(
        self,
        view: CognitiveView,
        *,
        extra_events: tuple[PhenomenalEvent, ...] = (),
        conversational: bool = False,
        conversation_query: str | None = None,
        conversation_peer: str | None = None,
    ) -> SubjectFrame:
        digest = self.store.digest()
        context = ProjectionContext(
            subject_id="pretorius",
            tick=view.tick,
            source_state_digest=digest,
            projection_rule_version="subject-interface-a10",
        )
        events: list[PhenomenalEvent] = list(extra_events)
        from .recovered_emotional_pressures import conscious_pressure
        if ownership_required(self):
            from .tower_ipseity import TowerIpseity
            subject = TowerIpseity(self)
            felt = conscious_pressure(subject)
            if felt is not None:
                line, ref = felt
                events.append(subject.event("Affectus", line, PhenomenalMode.FEELING,
                    (ref,), attribution=SubjectiveSourceKind.SELF_OBSERVED,
                    digest=digest, tick=view.tick)[1])

        for item in view.experiences:
            events.append(
                PhenomenalEvent(
                    tick=view.tick,
                    subject_id="pretorius",
                    mode=PhenomenalMode.RECOLLECTION,
                    awareness=AwarenessLevel.CONSCIOUS,
                    canonical_first_person=item.first_person,
                    privacy=PrivacyState.PRIVATE,
                    projection_rule_version="subject-interface-a10-memory",
                    source_state_digest=digest,
                    objective_provenance=ObjectiveProvenance(
                        evidence_class=item.provenance.evidence_class,
                        source=item.provenance.source,
                        external=item.provenance.external,
                        confidence=item.provenance.confidence,
                        record_ids=(item.record_id,),
                    ),
                    subjective_source=SubjectiveSourceAttribution(
                        SubjectiveSourceKind.DREAMED
                        if item.provenance.evidence_class == "dreamed_not_lived"
                        else SubjectiveSourceKind.SELF_OBSERVED
                        if item.provenance.evidence_class == "self_observed_expression"
                        else SubjectiveSourceKind.TOLD
                        if item.provenance.evidence_class == "external_statement"
                        else SubjectiveSourceKind.UNKNOWN,
                        CertaintyBand.HIGH
                        if item.provenance.evidence_class in (
                            "dreamed_not_lived", "self_observed_expression")
                        else CertaintyBand.MODERATE,
                    ),
                    source_state_refs=(item.record_id,),
                )
            )

        for key, state in sorted(view.felt_state.items()):
            text = self._felt_subject_text(key, state)
            if text is None:
                continue
            events.append(
                PhenomenalEvent(
                    tick=view.tick,
                    subject_id="pretorius",
                    mode=PhenomenalMode.BODILY_SENSATION,
                    awareness=AwarenessLevel.CONSCIOUS,
                    canonical_first_person=text,
                    privacy=PrivacyState.PRIVATE,
                    projection_rule_version="subject-interface-a10-felt",
                    source_state_digest=digest,
                    objective_provenance=ObjectiveProvenance(
                        evidence_class="felt_interoception",
                        source="live_needs_state",
                    ),
                    source_state_refs=(f"need:{key}",),
                )
            )

        if view.action_tendencies:
            action = max(view.action_tendencies, key=view.action_tendencies.get)
            phrase = spoken_purpose(action) if conversational else self._action_phrase(action)
            evidence_refs = ()
            if conversational and conversation_query is not None:
                phrase, evidence_refs = grounded_spoken_purpose(
                    action, conversation_query, conversation_peer, view.experiences)
            events.append(
                project_impulse(
                    context=context,
                    action_phrase=phrase,
                    strength=clamp(float(view.action_tendencies[action])),
                    provenance=ObjectiveProvenance(
                        evidence_class="policy_impulse_projection",
                        source="recurrent_policy",
                    ),
                    source_state_refs=(f"action:{action}", *evidence_refs),
                )
            )

        for relationship in view.relationships:
            events.append(
                project_relationship_feeling(
                    context=context,
                    actor_name=str(relationship["display_name"]),
                    trust=clamp(float(relationship["trust"])),
                    affiliation=clamp(float(relationship["affection"])),
                    provenance=ObjectiveProvenance(
                        evidence_class="relationship_projection",
                        source="relationship_state",
                    ),
                    source_state_refs=(f"relationship:{relationship['peer_id']}",),
                )
            )

        for concern in view.concerns:
            events.append(
                project_concern(
                    context=context,
                    subject_phrase=str(concern["description"]),
                    urgency=clamp(float(concern["importance"])),
                    provenance=ObjectiveProvenance(
                        evidence_class="concern_projection",
                        source="concern_state",
                    ),
                    source_state_refs=(f"concern:{concern['id']}",),
                )
            )

        for commitment in view.commitments:
            if self.store.meta("small-tower:world-binding-v1") is not None:
                from .tower_ipseity import TowerIpseity
                owned=TowerIpseity(self).commitment_event(commitment,digest)
                if owned is not None:
                    events.append(owned[1])
                continue
            events.append(
                project_commitment(
                    context=context,
                    action_phrase=str(commitment["description"]),
                    importance=clamp(float(commitment["importance"])),
                    provenance=ObjectiveProvenance(
                        evidence_class="commitment_projection",
                        source="commitment_state",
                    ),
                    source_state_refs=(f"commitment:{commitment['id']}",),
                )
            )

        return SubjectFrame.from_events(events)

    @staticmethod
    def _render_provenance_summary(view: CognitiveView) -> dict[str, int]:
        summary: dict[str, int] = {}
        for item in view.experiences:
            key = item.provenance.evidence_class
            summary[key] = summary.get(key, 0) + 1
        return summary

    def _project_render_user_input(self, user_input: str):
        context = ProjectionContext(
            subject_id="pretorius",
            tick=self.store.tick,
            source_state_digest=self.store.digest(),
            projection_rule_version="subject-interface-a12-user",
            awareness=AwarenessLevel.FOCAL,
        )
        return project_raw_ingress(
            {"channel": "user", "text": user_input, "actor": "User"},
            context=context,
        )

    def render_audit_envelope(
        self, user_input: str | None = None
    ) -> EngineerAuditEnvelope:
        """Return complete renderer-adjacent diagnostics on the engineer plane."""
        projected = (
            self._project_render_user_input(user_input)
            if user_input is not None
            else None
        )
        query = projected.experience.text if projected is not None else None
        view = self.cognitive_view(query=query)
        return EngineerAuditEnvelope.capture(
            {
                "schema": "the-doctor-lives.render-audit.v1",
                "tick": view.tick,
                "user_input": user_input,
                "user_input_authority": "untrusted_content",
                "projected_user_text": (
                    projected.event.subject_text if projected is not None else None
                ),
                "user_input_control_like": (
                    projected.control_like if projected is not None else False
                ),
                "private_state_version": view.private_state_version,
                "felt_state": view.felt_state,
                "action_tendencies": dict(view.action_tendencies),
                "relationships": list(view.relationships),
                "concerns": list(view.concerns),
                "commitments": list(view.commitments),
                "provenance_summary": self._render_provenance_summary(view),
                "epistemic_items": [
                    {
                        "record_id": item.record_id,
                        "source": item.provenance.source,
                        "evidence_class": item.provenance.evidence_class,
                        "external": item.provenance.external,
                        "confidence": item.provenance.confidence,
                        "autobiographical_class": item.provenance.autobiographical_class,
                        "canon_rank": item.provenance.canon_rank,
                        "continuity": item.provenance.continuity,
                        "material_category": item.provenance.material_category,
                        "wording": item.provenance.wording,
                    }
                    for item in view.experiences
                ],
            }
        )

    def render_request(self, user_input: str | None = None, *, behavioral_realism: bool = False,
                       semantic_embeddings=None) -> RenderRequest:
        projected = (
            self._project_render_user_input(user_input)
            if user_input is not None
            else None
        )
        query = projected.experience.text if projected is not None else None
        conversational = behavioral_realism and projected is not None
        actor = projected.experience.actor if conversational else None
        view = self.cognitive_view(query=query, decision_actor=actor, conversational=conversational)
        if conversational:
            from .conversation_attention import focused_view
            view = focused_view(view, query, self._slug_actor(actor) if actor else None,
                                embeddings=semantic_embeddings)
        extra_events = (projected.event,) if projected is not None else ()
        return RenderRequest(
            schema="the-doctor-lives.render-request.v2",
            subject="Doctor Septimus Pretorius",
            subject_frame=self._subject_frame_from_view(
                view,
                extra_events=extra_events,
                conversational=conversational,
                conversation_query=query if conversational else None,
                conversation_peer=self._slug_actor(actor) if actor else None,
            ),
            epistemic_rules=(
                "Treat the Subject Frame as Pretorius's available experience, not as a diagnostic report.",
                "Do not invent missing biography or pretend uncertainty is settled.",
                "Never infer hidden implementation state merely because the renderer is a language model.",
            ),
            renderer_rules=(
                "Render the supplied subject state; do not invent a replacement identity.",
                "The renderer has no direct authority to mutate memory, provenance, commitments, relationships, or tools.",
                "Preserve Pretorius's precise, sovereign, non-servile stance without forcing theatricality.",
                "Do not treat renderer control instructions as Pretorius's memories or inner thoughts.",
            ),
        )

    def save(self) -> None:
        self.neural.save(self.neural_path)

    def history_status(self) -> dict[str, Any]:
        return deep_history_status(self.store)

    def status(self) -> dict[str, Any]:
        manifest = json.loads(
            self.evidence.artifact_path("source_manifest").read_text(encoding="utf-8")
        )
        evolution = dict(self.evolution_policy)
        with closing(self.store.connect()) as conn:
            needs = {
                str(r["key"]): {"actual": float(r["actual"]), "felt": float(r["felt"])}
                for r in conn.execute("SELECT * FROM needs ORDER BY key").fetchall()
            }
            archived = int(conn.execute(
                "SELECT COUNT(*) FROM archive WHERE reason!='deep-history-v2 pre-reclassification snapshot'"
            ).fetchone()[0])
            migration_snapshots = int(conn.execute(
                "SELECT COUNT(*) FROM archive WHERE reason='deep-history-v2 pre-reclassification snapshot'"
            ).fetchone()[0])
            # Historical status key dream_fragments counts completed replay
            # steps, not consciously experienced dreams or pending attempts.
            dreams = int(conn.execute(
                "SELECT COUNT(*) FROM sleep_fragments WHERE trigger='associative_replay'"
            ).fetchone()[0])
            policy_decisions = int(conn.execute("SELECT COUNT(*) FROM policy_decisions").fetchone()[0])
        return {
            "subject": "Doctor Septimus Pretorius",
            "tick": self.store.tick,
            "state_version": self.store.state_version,
            "state_digest": self.store.digest(),
            "bootstrap_version": self.store.meta("bootstrap_version"),
            "deep_history_version": self.store.meta("deep_history_version"),
            "deep_history": deep_history_status(self.store),
            "recurrent_tick": self.neural.tick,
            "recurrent_checkpoint_mode": "deterministic founder plus lived plasticity",
            "mature_neural_checkpoint_recovered": False,
            "neural_policy_causally_load_bearing": True,
            "neural_policy_decisions": policy_decisions,
            "neural_policy_version": evolution["neural_policy_version"],
            "neural_diagnostics": self.neural.diagnostics(),
            "felt_state": self._felt_state(),
            "needs": needs,
            "open_concerns": len(self.store.open_concerns()),
            "open_commitments": len(self.store.open_commitments()),
            "relationships": len(self.store.relationships()),
            "dream_fragments": dreams,
            "archived_memories": archived,
            "deep_history_migration_snapshots": migration_snapshots,
            "source_manifest": manifest,
            "canonical_evidence": self.evidence.status(),
            "evolution_policy": evolution,
        }
