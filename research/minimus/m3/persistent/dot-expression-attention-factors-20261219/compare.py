import json,sys
out=[]
for p in sys.argv[1:]:
 s=json.load(open(p))
 a=s['arms']; base=a['off']; full=a['full']
 assert all(r['observation_memory']==base['observation_memory'] and r['observation_hash']==base['observation_hash'] for r in a.values())
 assert a['sham']==full==a['restored']
 assert set(base['scores'])==set(full['scores'])
 assert a["both_removed"]["retrieval"]==base["retrieval"]
 assert a["both_removed"]["scores"]==base["scores"]
 assert [a[k]["choice"] for k in ("off","full","identity_only","rehearsal_only","both_removed")]==["read","move_bedchamber","move_bedchamber","read","read"]
 out.append({'prior':s['prior_choices'],'branches':{k:{'winner':r['choice'],'read':r['scores']['read'],'bedchamber':r['scores']['move_bedchamber'],'direct_changed_vs_off':sum(base['retrieval'].get(k)!=r['retrieval'].get(k) for k in base['retrieval'].keys()|r['retrieval'].keys()),'ranking':r['ranking']} for k,r in a.items()}})
if len(out)>1:
 assert [r['winner'] for r in out[0]['branches'].values()]==[r['winner'] for r in out[1]['branches'].values()]
print(json.dumps(out,indent=2))
