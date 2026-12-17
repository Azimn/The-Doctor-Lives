"""Run recovered conversational implementations on the frozen ALC-C-001 encounters.

No donor response logic is modified. PARRY and Harry have different personas.
Emora uses the already recovered Pretorius compact comparator, not a full socialbot.
No routing metric is treated as a naturalness score.
"""
import argparse
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path
from .alc_c_boundary import SCENARIOS, DONOR

PINS = {
    "parry": "c2fdf40ec98ceee72d056867582c29cab791a6df",
    "emora": "d0a81489e381af5f49fd128a1fadb8ac835f5e6f",
    "harry": "9f5eec4736ba22bd992a6498c1e0052e2a795125",
    "pybot": "7d63c7fbebb44c7e466e5c8b5c1f341ab767929e",
}
def checked(path, expected):
    actual = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
    if actual != expected:
        raise RuntimeError("Unexpected source revision: " + actual)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--engine", choices=tuple(PINS), required=True)
    p.add_argument("--donor", type=Path, required=True)
    p.add_argument("--upstream", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    donor, upstream = a.donor.resolve(), a.upstream.resolve()
    checked(donor, DONOR)
    checked(upstream, PINS[a.engine])
    sys.path.insert(0, str(donor))
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    random.seed(2015)
    with (a.out / "transcript.jsonl").open("x", encoding="utf-8") as stream:
        def record(scenario, n, q, reply, **extra):
            row = dict(engine=a.engine, upstream_sha=PINS[a.engine], donor_sha=DONOR,
                       scenario=scenario, turn=n, input=q, reply=reply, **extra)
            rows.append(row)
            stream.write(json.dumps(row, ensure_ascii=False)+"\n")
            stream.flush()
            print(json.dumps(row, ensure_ascii=False), flush=True)
        if a.engine == "parry":
            spec = importlib.util.spec_from_file_location("historical_parry", upstream / "parry.py")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            for scenario, prompts in SCENARIOS.items():
                bot = module.Parry(suppress=True, anger="MILD", fear="LOW",
                                   mistrust="HIGH", echo=False, rdata=str(upstream / "RDATA"))
                for i, q in enumerate(prompts, 1):
                    bot.out.clear()
                    if bot.ende:
                        record(scenario, i, q, None, status="ended_before_turn")
                        continue
                    bot.hear(q)
                    record(scenario, i, q, " / ".join(bot.out), ended=bool(bot.ende))
        elif a.engine == "emora":
            sys.path.insert(0, str(donor / "evaluation" / "alexa_prize"))
            from emora_compact import CompactExperiment
            for scenario, prompts in SCENARIOS.items():
                bot = CompactExperiment()
                for i, q in enumerate(prompts, 1):
                    reply, trace = bot.turn(q)
                    assert trace["calls"] == 0
                    record(scenario, i, q, reply, trace=trace)
        elif a.engine == "pybot":
            # Use the unchanged actual runtime, not the CLI wrapper that hides
            # exceptions by returning a stock greeting. Preserve state per visit.
            sys.path.insert(0, str(upstream))
            from bot import runtime
            import time
            for scenario, prompts in SCENARIOS.items():
                memory = {}
                for i, q in enumerate(prompts, 1):
                    started = time.perf_counter()
                    try:
                        result = runtime.turn(q, memory)
                        record(scenario, i, q, result["reply"], module=result.get("module"),
                               latency_ms=round((time.perf_counter()-started)*1000, 2))
                    except Exception as exc:
                        record(scenario, i, q, None, error=repr(exc))
                        break
        else:
            import native_benchmark as nb
            for name in ("LOGS", "USERS", "TMP", "TOPIC", "VERIFY"):
                (upstream / name).mkdir(exist_ok=True)
            exe = upstream / "BINARIES" / "LinuxChatScript64"
            exe.chmod(exe.stat().st_mode | 0o111)
            nb.run_cmd([str(exe), "local", "build1=filesHarry.txt"], upstream,
                       a.out.resolve() / "harry-build.log")
            nb.CASES = list(SCENARIOS.values())
            results, _ = nb.serve(exe, upstream, 1025, "harry", a.out.resolve())
            for scenario, case in zip(SCENARIOS, results):
                for i, turn in enumerate(case["turns"], 1):
                    record(scenario, i, turn["input"], turn["reply"],
                           opening=case["greeting"] if i == 1 else None)
    expected = sum(map(len, SCENARIOS.values()))
    assert len(rows) == expected, (len(rows), expected)
    summary = dict(engine=a.engine, expected=expected, recorded=len(rows),
                   nonempty=sum(bool(r["reply"]) for r in rows),
                   explicit_abstentions=sum(r.get("trace", {}).get("route") == "abstain" for r in rows),
                   ended_before_turn=sum(r.get("status") == "ended_before_turn" for r in rows),
                   independent_human_rating=None, conversational_quality_qualified=False)
    (a.out / "summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary), flush=True)

if __name__ == "__main__":
    main()
