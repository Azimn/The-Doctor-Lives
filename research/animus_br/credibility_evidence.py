"""Cross relationship history and verified observation agreement.

Read-only diagnostic on original 4096-unit brain; controlled simulated
provider, not an independent social agent or uncoached Tower life.
No score tuning, no new cognitive authority, no model-generated behavior.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from doctor_lives.neural import DEFAULT_CONFIG
from doctor_lives.organs import SixOrganRuntime
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort, VirtualWorldReceipt
from doctor_lives.semantic_grounding import interpret, compare
from doctor_lives.projection import ProjectionContext
from doctor_lives.ingress import project_raw_ingress
from research.animus_br.consequence_grounding import memory_for
from research.animus_br.returning_visitor import snapshot, evaluate


class FixtureWorld:
    world_id = "credibility-cabinet"

    def __init__(self, trust):
        self.world_epoch = "fixture"
        self.receipts = {}
        for i in range(8):
            text = ("I see User return the promised instrument." if trust
                    else "I see User fail to return the promised instrument.")
            event = "interaction-" + str(i)
            self.receipts[event] = VirtualWorldReceipt(
                self.world_id, self.world_epoch, event, "observation", text,
                actor="User", social_valence=1.0 if trust else -1.0,
                social_kind="social")
        self.receipts["cabinet"] = VirtualWorldReceipt(
            self.world_id, self.world_epoch, "cabinet", "observation",
            "I see that the cabinet is closed.")
        self.current = "interaction-0"

    def observe(self):
        return self.receipts[self.current]

    def verify_receipt(self, receipt):
        return self.receipts.get(receipt.event_id) == receipt

    def act(self, op, *, event_id, **args):
        raise PermissionError("Observation-only fixture")


def run(root, seeds=(1842, 2941, 5017, 7123)):
    rows = []
    for seed in seeds:
        for trusted in (True, False):
            state = Path(root) / (str(seed) + ("-trusted" if trusted else "-untrusted"))
            runtime = SixOrganRuntime.open(state, neural_config=dict(DEFAULT_CONFIG, seed=seed))
            world = FixtureWorld(trusted)
            env = VirtualWorldEnvironmentPort(runtime, world, authorized=True)
            for i in range(8):
                world.current = "interaction-" + str(i)
                env.observe()
            world.current = "cabinet"
            feedback = env.observe()
            runtime.checkpoint()
            del runtime, env
            runtime = SixOrganRuntime.open(state)
            env = VirtualWorldEnvironmentPort(runtime, world, authorized=True)
            brain = runtime._port.brain
            observation = memory_for(brain, world.observe(), feedback)
            if not observation or observation["text"] != "I see that the cabinet is closed.":
                raise AssertionError("Missing exact source-bound observation")
            before = snapshot(brain)
            relationships = brain._conscious_relationships()
            peer = next(r for r in relationships if r["peer_id"] == "user")
            # The fixture's explicit observation clause is extracted only
            # after verifying the source row and receipt. Not a general parser.
            evidence = interpret(observation["text"][len("I see that "):],
                                 speaker="pretorius", source_id=observation["id"],
                                 evidence_kind="lived_recollection")
            for accurate in (True, False):
                message = "The cabinet is closed." if accurate else "The cabinet is not closed."
                projected = project_raw_ingress(
                    {"channel":"user","actor":"User","text":message},
                    context=ProjectionContext(subject_id="pretorius", tick=brain.store.tick,
                        source_state_digest=brain.store.digest(), projection_rule_version="credibility-fixture"))
                query = projected.experience.text
                claim = interpret(message, speaker="User", source_id="probe")
                relation = compare(claim, evidence)
                assert relation == ("cross_source_agreement" if accurate else "cross_source_conflict")
                intact = evaluate(brain, query)
                with patch.object(brain, "_conscious_relationships", return_value=[]):
                    relation_off = evaluate(brain, query)
                with patch.object(brain, "_conscious_relationships", return_value=[dict(r) for r in relationships]):
                    sham = evaluate(brain, query)
                memory_off = evaluate(brain, query, lesion="memory")
                with patch.object(brain, "_conscious_relationships", return_value=[]):
                    both_off = evaluate(brain, query, lesion="memory")
                restored = evaluate(brain, query)
                assert intact == sham == restored
                assert snapshot(brain) == before
                rows.append({"seed":seed,"trusted_history":trusted,"claim_accurate":accurate,
                    "trust":peer["trust"],"reliability":peer["reliability"],
                    "observation_id":observation["id"],"claim":message,
                    "comparison":relation,"intact":intact,"relationship_off":relation_off,
                    "all_direct_history_off":memory_off,"both_off":both_off,
                    "restoration_equal":True,"state_unchanged":True})
    for seed in seeds:
        pair = [r for r in rows if r["seed"]==seed]
        assert min(r["trust"] for r in pair if r["trusted_history"]) > max(
            r["trust"] for r in pair if not r["trusted_history"])
    return {"schema":"animus-credibility-evidence-v1","rows":rows,
            "lifetimes":len(rows)//2,"conditions":len(rows),
            "relationship_score_changes":sum(r["intact"]["scores"]!=r["relationship_off"]["scores"] for r in rows),
            "relationship_winner_changes":sum(r["intact"]["selected_tendency"]!=r["relationship_off"]["selected_tendency"] for r in rows),
            "history_score_changes":sum(r["intact"]["scores"]!=r["all_direct_history_off"]["scores"] for r in rows),
            "history_winner_changes":sum(r["intact"]["selected_tendency"]!=r["all_direct_history_off"]["selected_tendency"] for r in rows),
            "scope":"source comparison diagnostic and existing policy tendencies, not selected communicative acts or human realism"}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    with TemporaryDirectory() as root:
        result=run(root)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2,ensure_ascii=False)
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},sort_keys=True))


if __name__=="__main__":
    main()
