"""Read persisted choices, never recompute historical ranks with later facts."""
import sqlite3, json, sys
from pathlib import Path
db=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+"?mode=ro", uri=True)
rows=[(t,json.loads(c),json.loads(s),json.loads(p)) for t,c,s,p in db.execute(
    "select tick,candidate_record_ids_json,selected_record_ids_json,state_pressure_json "
    "from policy_decisions order by tick,id")]
temporal=[(t,p["mnemosyne_p4"]) for t,_,_,p in rows
          if "episode_time" in (p.get("mnemosyne_p4") or {})]
roots={p["memory_id"] for _,p in temporal}
last=max(t for t,_ in temporal)
late=[(t,c,s,p) for t,c,s,p in rows if t>last and p.get("mnemosyne_p4")]
details=[]
for t,c,s,p in late:
    details.append({"tick":t,
                    "candidate_roots":sorted(roots.intersection(c)),
                    "selected_roots":sorted(roots.intersection(s)),
                    "p4_root":p["mnemosyne_p4"]["memory_id"]})
out={"temporal_roots":len(roots), "temporal_receipts":len(temporal),
     "last_temporal_tick":last, "later_p4_receipts":len(details),
     "later_with_root_in_candidates":sum(bool(d["candidate_roots"]) for d in details),
     "later_with_root_selected":sum(bool(d["selected_roots"]) for d in details),
     "later_with_root_rendered":sum(d["p4_root"] in roots for d in details),
     "details":details}
assert all(set(d["selected_roots"])<=set(d["candidate_roots"]) for d in details)
print(json.dumps(out,indent=2))
