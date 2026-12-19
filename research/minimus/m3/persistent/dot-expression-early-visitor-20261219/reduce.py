import json,sys
out={}
for f in sys.argv[1:]:
 d=json.load(open(f)); a=d['arms']; off=a['off']; full=a['full']
 offers=set(off['scores'])
 assert all(set(v['scores'])==offers and v['observation_memory']==off['observation_memory'] and v['observation_hash']==off['observation_hash'] for v in a.values())
 assert a['sham']==full==a['restored']
 assert a['both_removed']['scores']==off['scores']
 for v in a.values():assert v['choice']==v['ranking'][0]
 out[f]={'prior_choices':d['prior_choices'],'physical_offers':d['physical_offers'],'arms':{k:{'winner':v['choice'],'converse_score':v['scores'].get('converse'),'converse_rank':v['ranking'].index('converse')+1 if 'converse'in v['ranking'] else None,'winner_score':v['scores'][v['choice']]} for k,v in a.items()}}
print(json.dumps(out,indent=2))
