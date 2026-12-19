#!/usr/bin/env python3
"""Read-only comparison of native assembly progress before staged speech."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from contextlib import closing
from collections import Counter
def run(root,arm):
    db=root/arm/'native.sqlite3'
    before=sha256(db.read_bytes()).hexdigest()
    log=[json.loads(x) for x in (root/(arm+'.log')).read_text().splitlines() if x.startswith('{')]
    errors=(root/(arm+'.err')).read_text().strip().splitlines()
    with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro&immutable=1",uri=True)) as c:
        rows=c.execute("""SELECT selected_action,action_scores_json,state_pressure_json
            FROM policy_decisions WHERE trigger='native_situated_source_choice' ORDER BY tick,id""").fetchall()
        decisions=[]
        for i,(action,score,raw) in enumerate(rows,1):
            audit=json.loads(raw)
            key=audit["abstract_policy_id"]
            abstract=json.loads(c.execute("SELECT state_pressure_json FROM policy_decisions WHERE id=?",(key,)).fetchone()[0])
            scores=json.loads(score)
            observation=c.execute("SELECT text FROM memories WHERE id=?",(audit["observation_memory_id"],)).fetchone()
            assert observation is not None and isinstance(scores,dict) and action in scores
            decisions.append({"cycle":i,"action":action,"offered":sorted(scores),
                       "scores":scores,"observation_sha256":sha256(observation[0].encode()).hexdigest(),
                       "private_stages":[k for k in ("mnemosyne_p4","mnemosyne_p5","mnemosyne_p6") if isinstance(abstract.get(k),dict)]})
        written=[]
        for key,body,digest,state in c.execute("SELECT delivery_key,content,content_sha256,state FROM emissions ORDER BY before_tick") if any(x[0]=="emissions" for x in c.execute("SELECT name FROM sqlite_master")) else []:
            f=Path(str(db)+".written-transcript")/(key.removeprefix("tower-conversation:")+".txt")
            data=f.read_bytes()
            assert state=="acknowledged" and sha256(data).hexdigest()==digest and data==body.encode()
            n=c.execute("SELECT count(*) FROM memories WHERE source=? AND kind='confirmed_written_utterance'",("local-emission:"+key,)).fetchone()[0]
            assert n==1
            written.append({"text":body,"sha256":digest,"receipts":n})
    assert sha256(db.read_bytes()).hexdigest()==before
    return {"choices":decisions,"stage_counts":dict(Counter(k for x in decisions for k in x["private_stages"])),
            "staged_visitor":next((x for x in log if "assembly_fixture" in x),None),
            "return_trial":next((x for x in log if "return_acknowledged" in x),None),
            "verified_assembly":any(x.get("ten_organ_assembly_exercised") is True for x in log),
            "delivered":written,"terminal_diagnostic":errors[-1] if errors else None}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("arms",nargs="+")
    a=p.parse_args(); report={arm:run(a.root,arm) for arm in a.arms}
    before=report[a.arms[0]]["choices"]
    first={}
    for arm,result in report.items():
        first[arm]=next(({"cycle":x["cycle"],"control":x["action"],"candidate":y["action"],"same_offers":x["offered"]==y["offered"],"same_observation":x["observation_sha256"]==y["observation_sha256"]} for x,y in zip(before,result["choices"]) if x["action"]!=y["action"]),None)
    print(json.dumps({"arms":report,"first_action_divergences":first},indent=2))
