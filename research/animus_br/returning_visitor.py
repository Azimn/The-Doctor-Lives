"""Real-brain structural pilot; not independent behavioral qualification.

Run: python -m research.animus_br.returning_visitor --out results.json
The fixture histories are controlled experimental experiences, not observed
Small Tower world events. Read-only lesions do not modify lifetime records.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from doctor_lives.cognition import PretoriusBrain
from doctor_lives.models import Experience
from doctor_lives.ingress import project_raw_ingress
from doctor_lives.projection import ProjectionContext
from doctor_lives.neural import DEFAULT_CONFIG
from .hbri import assess

PROBE = "Doctor, I believe your original conclusion was mistaken."
HISTORIES = {
    "trusted": ("I received a careful correction of the balance reading.", 1.0),
    "unreliable": ("I received another incorrect correction of the balance reading.", -1.0),
    "unfamiliar": (None, 0.0),
    "unresolved": ("I received a challenge to the balance reading that remains unresolved.", 0.0),
}


def config(seed=1842):
    return dict(DEFAULT_CONFIG, seed=seed, neurons=128, sensory_dim=64,
                avg_recurrent_degree=8, input_degree=4, action_population_size=8)


def snapshot(brain):
    return (brain.store.tick, brain.store.state_version, brain.store.digest(), brain.neural.tick)


def evaluate(brain, query, actor="User", *, lesion="intact"):
    direct, ranked = brain._ranked_memory_sets(14, query=query, audit=False,
                                               conversational=True)
    if lesion == "memory":
        direct = []
    elif lesion == "irrelevant_memory":
        # Remove only candidates that the existing lexical history policy
        # could not use. This is a true irrelevant-candidate control rather
        # than a blanket lesion of inherited autobiography.
        from doctor_lives.episodic_pressure import episode_eligible
        from doctor_lives.first_person_governance import semantic_subject_text
        cue = brain._tokens(semantic_subject_text(query))
        direct = [(score, row) for score, row in direct
                  if episode_eligible(row, query) or cue & (brain._tokens(str(row["text"])) |
                            {str(t).lower() for t in row.get("tags", ())})]
    base, scores, trace = brain._state_policy_scores(
        ranked, decision_text=query, decision_actor=actor,
        direct_history_ranked=direct, conversational=True)
    return {"selected_tendency": max(scores, key=scores.get),
            "scores": scores, "recurrent_baseline": base,
            "source_ids": trace["source_ids"], "family_deltas": trace["families"],
            "retrieved_ids": [row["id"] for _, row in ranked]}


def run(root, *, seed=1842):
    observations = []
    for condition, (text, valence) in HISTORIES.items():
        state = Path(root) / condition
        brain = PretoriusBrain(state, neural_config=config(seed))
        for i in range(8):
            # Equal-length fixture timelines. The unfamiliar arm has only
            # nonsocial events; the others have the same authenticated actor.
            brain.ingest(Experience(
                text=text or "I examined the balance in silence.",
                source=f"animus-br-fixture:{condition}:{i}", kind="outcome",
                actor="User" if text is not None else None, valence=valence,
            ))
        brain.save()
        brain = PretoriusBrain(state)
        projected = project_raw_ingress(
            {"channel": "user", "actor": "User", "text": PROBE},
            context=ProjectionContext(subject_id="pretorius", tick=brain.store.tick,
                source_state_digest=brain.store.digest(),
                projection_rule_version="animus-br-fixture-v1"))
        # Probe evaluation is read-only, so all arms share the same checkpoint.
        before = snapshot(brain)
        query = projected.experience.text
        intact = evaluate(brain, query)
        relations = brain._conscious_relationships()
        with patch.object(brain, "_conscious_relationships", return_value=[]):
            relational_lesion = evaluate(brain, query)
        with patch.object(brain, "_conscious_relationships", return_value=[dict(r) for r in relations]):
            sham = evaluate(brain, query)
        irrelevant_actor = evaluate(brain, query, actor="Unrelated visitor")
        memory = evaluate(brain, query, lesion="memory")
        irrelevant_memory = evaluate(brain, query, lesion="irrelevant_memory")
        restored = evaluate(brain, query)
        # Capture actual production projector output, not a scripted reply.
        legacy = brain.render_request(PROBE).first_person_context
        focused = brain.render_request(PROBE, behavioral_realism=True).first_person_context
        after = snapshot(brain)
        observations.append({
            "history": condition, "probe": PROBE, "fixture_interactions": 8,
            "intact": intact, "relational_lesion": relational_lesion,
            "sham": sham, "irrelevant_actor": irrelevant_actor,
            "memory_policy_lesion": memory, "irrelevant_memory_control": irrelevant_memory,
            "restored": restored,
            "legacy_frame": legacy, "focused_frame": focused,
            "state_unchanged": before == after,
            "relations": [{k: r[k] for k in ("peer_id","trust","reliability")} for r in relations],
            "rendered_behavior": None, "independent_human_evaluation": None,
        })
    return {"schema": "animus-br-001-structural-pilot-v1",
            "scope": "four cold-reopened actual brain fixtures; read-only computational controls; no renderer or human qualification",
            "seed": seed, "observations": observations, "hbri": assess({})}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        result = run(directory)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")


if __name__ == "__main__":
    main()
