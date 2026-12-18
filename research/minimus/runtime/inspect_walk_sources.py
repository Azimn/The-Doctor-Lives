"""Independently attribute walk-history pressure from an offline matched run.

Read the authenticated run's persisted inputs. Does not alter any score.
"""
import argparse
import json
import math
import re
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOKENS = re.compile(r"[a-z0-9']+")
STOP = set(re.findall(r'"([a-z]+)"', (HERE/"policy_bridge.h").read_text().split("const char *stop[]={",1)[1].split("};",1)[0]))
EXPLORE = set(re.search(r'rt10_cues\[A\]=\{"([^"]+)"', (HERE/"deliberation_retrieval.h").read_text())[1].split())


def words(text):
    return set(TOKENS.findall(text.lower()))


def inspect(db):
    with sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True) as c:
        ((tick, audit),) = c.execute("SELECT tick,state_pressure_json FROM policy_decisions "
                                    "WHERE trigger='native_situated_source_choice' ORDER BY tick DESC LIMIT 1")
        a = json.loads(audit)
        w = a["offer_appraisals"]["walk"]
        assert w["tendency"] == "explore"
        pressure = w["state_pressure"]
        current = c.execute("SELECT text FROM memories WHERE id=?", (a["observation_memory_id"],)).fetchone()[0]
        def terms(text):
            return {t for t in words(text)-STOP if len(t)>=3}
        query_overlap = terms(current + " " + w["text"])
        ((abstract,),) = c.execute("SELECT state_pressure_json FROM policy_decisions WHERE id=?",
                                   (a["abstract_policy_id"],))
        context_key = json.loads(abstract)["ipseity_context"]["key"]
        ((entry,),) = c.execute("SELECT value FROM meta WHERE key=?", (context_key,))
        shared_query = terms(json.loads(entry)["content"][0]["text"])
        sources = []
        for mid, score in pressure["history_input_scores"]:
            kind,text,tags = c.execute("SELECT kind,text,tags_json FROM memories WHERE id=?", (mid,)).fetchone()
            tags = {t.lower() for t in json.loads(tags) if isinstance(t, str)}
            t = words(text)
            hits = sorted((t | tags) & EXPLORE)
            contribution = .006 * min(3,len(hits)) * min(1,max(0,score)/2)
            sources.append(dict(memory_id=mid,kind=kind,score=score,tendency_cue_hits=hits,
                                contribution=contribution,
                                current_or_offer_token_overlap=sorted((t|tags)&query_overlap),
                                shared_query_overlap=sorted((t|tags)&shared_query)))
        raw = pressure["unclipped_families"]["history"]["explore"]
        assert math.isclose(raw,sum(x["contribution"] for x in sources),abs_tol=1e-12)
        return dict(tick=tick,raw_explore_history_pressure=raw,sources=sources)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run_dir",type=Path)
    for state in sorted(p.parse_args().run_dir.glob("walk-probe-*-intact/native.sqlite3")):
        print(json.dumps(inspect(state)))
