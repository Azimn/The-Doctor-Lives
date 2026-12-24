import csv, json, sqlite3, sys, collections, hashlib, math
from pathlib import Path
def rows(db):
    c=sqlite3.connect(Path(db).resolve().as_uri()+"?mode=ro",uri=True)
    p=c.execute("select id,tick,selected_action,candidate_record_ids_json,selected_record_ids_json,state_pressure_json from policy_decisions order by tick,id").fetchall()
    c.close()
    return p
a,b,trace=map(Path,sys.argv[1:4])
ra,rb=rows(a),rows(b)
prefix=[r for r in ra if r[1]<279]
assert prefix==[r for r in rb if r[1]<279], "history before move diverged"
assert rb[-1][1]>=279

roots={p["mnemosyne_p4"]["memory_id"] for *_,s in prefix if "episode_time" in (p:=json.loads(s)).get("mnemosyne_p4",{})}
group=collections.defaultdict(list)
pools=collections.defaultdict(list)
for line in trace.read_text().splitlines():
    if not line.startswith(("P4RANK\t","P4POOL\t")):
        assert not line.startswith("P4RANK_ERROR"),line
        continue
    tag,tick,dig,winner,rank,mid,hits,total,concern,access,direct,context,dream,activated,salience,rehearsed,last,confidence,kind,final=line.split("\t")
    r=dict(id=mid,rank=int(rank),hits=int(hits),query_count=int(total),concern=int(concern),access=float(access),direct=float(direct),context=float(context),dream=float(dream),activated=float(activated),base=float(salience),rehearsed=int(rehearsed),last=int(last),confidence=float(confidence),kind=kind,final=float(final))
    assert all(math.isfinite(v) for v in r.values() if type(v)==float)
    if tag=='P4POOL':
        r['pool_count']=int(final); del r['final']; pools[int(tick),dig].append(r)
    else: group[int(tick),dig].append(r)
matched=[]
for pid,tick,action,c,s,raw in rb:
    if tick<279: continue
    p=json.loads(raw); selected=json.loads(s); candidate=json.loads(c)
    if not p.get('mnemosyne_p4'): continue
    rk=group[tick,p['decision_text_sha256']]
    assert rk and len(rk)<=48, (tick,len(rk))
    assert [x['rank'] for x in rk]==list(range(1,len(rk)+1))
    assert set(x['id'] for x in rk)==set(candidate)
    assert [x['id'] for x in rk[:4]]==selected
    assert all(x['final']>=y['final'] for x,y in zip(rk,rk[1:]))
    pool=pools[tick,p['decision_text_sha256']]
    assert pool and len(pool)==min(pool[0]['pool_count'],1024)
    assert [x['rank'] for x in pool]==list(range(1,len(pool)+1))
    assert all(x['activated']>=y['activated'] for x,y in zip(pool,pool[1:]))
    assert len(set(x['id'] for x in pool))==len(pool)
    assert [x['id'] for x in pool[:48] if x['id'] in candidate]==candidate
    assert all(x['id'] in {r['id'] for r in pool[:48]} for x in rk)
    details=[]
    for x in pool:
        if x['id'] in roots:
            details.append(dict(x,activated_gap_to_cutoff=pool[47]['activated']-x['activated'],selected_rank=next((z['rank'] for z in rk if z['id']==x['id']),None)))
    matched.append(dict(policy=pid,tick=tick,action=action,selected=selected,fourth=rk[3],pool_size=pool[0]['pool_count'],cutoff=pool[47],roots=details))
assert len(matched)==1,len(matched)
print(json.dumps(dict(historical_policies_matched=len(prefix),new_decisions=len(matched),prior_temporal_roots=len(roots),root_occurrences=sum(len(x['roots']) for x in matched),matched=matched),indent=2))
