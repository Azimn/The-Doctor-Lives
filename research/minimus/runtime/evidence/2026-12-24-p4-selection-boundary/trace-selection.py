"""Audit historical selection using recorded order, not present-day scoring."""
import collections
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def compare(pid, tick, candidate, selected, pressure, audit, roots):
    require(audit is not None, "missing matched retrieval audit")
    atick, query, direct, ranked = audit
    require(atick == tick, "tick mismatch")
    require(hashlib.sha256(query.encode()).hexdigest() ==
            pressure["decision_text_sha256"], "query digest mismatch")
    require(len(candidate) == len(set(candidate)) and
            len(selected) == len(set(selected)) and len(selected) <= 4
            and set(selected) <= set(candidate), "invalid selection")
    # This particular trajectory has no identity-root exclusion in these
    # receipts; reject any differing order rather than infer it.
    require(candidate == ranked, "ranked/candidate discrepancy")
    p4 = pressure["mnemosyne_p4"]
    slot = p4["selected_slot"]
    require(0 <= slot < len(selected) and selected[slot] == p4["memory_id"],
            "P4 selected source mismatch")
    context = dict(pressure.get("episode_context_scores", []))
    return {"policy_id": pid, "tick": tick,
            "query_sha256": pressure["decision_text_sha256"],
            "candidate": candidate, "selected": selected,
            "p4_root": p4["memory_id"], "p4_slot": slot,
            "roots": [{"id": r, "direct_rank": direct.index(r)+1 if r in direct else None,
                       "candidate_rank": candidate.index(r)+1,
                       "selected_rank": selected.index(r)+1 if r in selected else None,
                       "context_score": context.get(r)}
                      for r in sorted(roots.intersection(candidate))]}

def audit_db(path):
    db = sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro", uri=True)
    rows = [(t,i,a,json.loads(c),json.loads(s),json.loads(p))
            for t,i,a,c,s,p in db.execute(
                "select tick,id,selected_action,candidate_record_ids_json,"
                "selected_record_ids_json,state_pressure_json from policy_decisions order by tick,id")]
    temporal = [(t,p["mnemosyne_p4"]["memory_id"]) for t,_,_,_,_,p in rows
                if "episode_time" in (p.get("mnemosyne_p4") or {})]
    roots = {r for _,r in temporal}
    last = max(t for t,_ in temporal)
    details = []
    for t,pid,action,c,s,p in rows:
        if t <= last or not p.get("mnemosyne_p4"):
            continue
        require(pid.startswith("policy_"), "unexpected policy ID")
        a = db.execute("select tick,query,direct_memory_ids_json,ranked_memory_ids_json "
                       "from retrieval_audits where id=?",("retrieval_"+pid[7:],)).fetchone()
        r = compare(pid,t,c,s,p,(a[0],a[1],json.loads(a[2]),json.loads(a[3])) if a else None,roots)
        r["action"] = action
        details.append(r)
    db.close()
    instances = [r for d in details for r in d["roots"]]
    return {"scope":"recorded historical order; no recomputed scores",
            "temporal_roots":sorted(roots), "temporal_receipts":len(temporal),
            "last_temporal_tick":last, "later_receipts":len(details),
            "later_with_root":sum(bool(d["roots"]) for d in details),
            "root_instances":len(instances),
            "root_direct_top4":sum(r["direct_rank"] is not None and r["direct_rank"] <=4 for r in instances),
            "root_candidate_top4":sum(r["candidate_rank"]<=4 for r in instances),
            "root_candidate_top8":sum(r["candidate_rank"]<=8 for r in instances),
            "root_selected":sum(r["selected_rank"] is not None for r in instances),
            "root_positive_context":sum((r["context_score"] or 0)>0 for r in instances),
            "candidate_rank_histogram":dict(sorted(collections.Counter(r["candidate_rank"] for r in instances).items())),
            "selection_changed_from_top4":sum(d["selected"]!=d["candidate"][:4] for d in details),
            "details":details}

if __name__ == "__main__":
    print(json.dumps(audit_db(sys.argv[1]),indent=2))
