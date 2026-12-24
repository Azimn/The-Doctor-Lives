import collections,json,math,sys,sqlite3
from pathlib import Path
p=Path(sys.argv[1])
rows=[json.loads(x) for x in p.read_text().splitlines()]
assert len(rows)==18
groups=collections.defaultdict(dict)
for r in rows:
    assert r["arm"] not in groups[r["audit"]]
    groups[r["audit"]][r["arm"]]=r
assert len(groups)==6
summary=[]
source=sqlite3.connect(Path(sys.argv[2]).resolve().as_uri()+"?mode=ro",uri=True) if len(sys.argv)>2 else None
for aid,g in groups.items():
    assert set(g)=={"full","observation","remainder"}
    f,o,t=(g[k] for k in ("full","observation","remainder"))
    assert len({x["tick"] for x in g.values()})==len({x["observation"] for x in g.values()})==1
    assert f["query"]==o["query"]+" "+t["query"]
    if source:
        assert source.execute("select tick,query from retrieval_audits where id=?",(aid,)).fetchone()==(f["tick"],f["query"])
        assert source.execute("select m.created_tick,m.text from memories m join events e on e.id=m.source_event_id where m.id=? and e.source=m.source and e.tick=m.created_tick and json_extract(e.payload_json,'$.text')=m.text",(f["observation"],)).fetchone()==(o["tick"],o["query"])
    sf,so,st=(set(x["terms"]) for x in (f,o,t))
    assert sf==so|st
    roots=[]
    for x in (f,o,t):
        terms=set(x["terms"]); pool=x["pool"]
        assert len({r["id"] for r in pool})==len(pool)
        assert {r["rank"] for r in pool if r["rank"]<=48}==set(range(1,49))
        assert all(set(r["exact_terms"])<=terms and r["hits"]>=len(r["exact_terms"]) and math.isfinite(r["activated"]) for r in pool)
        roots.append({r["id"]:r for r in pool if r["root"]})
    assert roots[0].keys()==roots[1].keys()==roots[2].keys() and len(roots[0])==7
    summary.append(dict(tick=f["tick"],audit=aid,observation=f["observation"],observation_text=o["query"],
      terms=dict(full=len(sf),observation=len(so),remainder=len(st),remainder_only=len(st-so),observation_only=len(so-st),shared=len(so&st)),
      remainder_only=sorted(st-so),
      roots=[dict(id=rid,ranks=[d[rid]["rank"] for d in roots],hits=[d[rid]["hits"] for d in roots],context=[d[rid]["context"] for d in roots],exact_terms=[d[rid]["exact_terms"] for d in roots]) for rid in sorted(roots[0])],
      distinct_top48=len({r["id"] for r in f["pool"] if r["rank"]<=48}&{r["id"] for r in o["pool"] if r["rank"]<=48}),
      top4={k:[r["id"] for r in x["pool"] if r["rank"]<=4] for k,x in g.items()}))
totals={k:sum(s["terms"][k] for s in summary) for k in summary[0]["terms"]}
print(json.dumps(dict(queries=len(summary),retrievals=len(rows),term_totals=totals,roots_per_arm=sum(len(s["roots"]) for s in summary),root_top48=[sum(r["ranks"][i]<=48 for s in summary for r in s["roots"]) for i in range(3)],root_top4=[sum(r["ranks"][i]<=4 for s in summary for r in s["roots"]) for i in range(3)],root_context_positive=[sum(r["context"][i]>0 for s in summary for r in s["roots"]) for i in range(3)],summary=summary),indent=2))
