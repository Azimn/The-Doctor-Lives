import sys,json,sqlite3,collections,pathlib
def read(path):
 return [json.loads(s) for s in pathlib.Path(path).read_text().splitlines()]
def ledger(db):
 d=sqlite3.connect('file:'+str(pathlib.Path(db).resolve())+'?mode=ro',uri=True);d.row_factory=sqlite3.Row
 ev=collections.defaultdict(list)
 all_mem=collections.defaultdict(list)
 for m in d.execute('select * from memories'):
  all_mem[m['source_event_id']].append(dict(m))
 for row in d.execute('select * from events order by tick,id'):
  e=dict(row)
  if not (e['source'].startswith('virtual-world:small-tower:minimus-autonomous-life:') and e['kind']=='virtual_world_observation' and e['external']==0 and e['evidence_class']=='lived_runtime_memory'):continue
  role=e['source'].split(':')[3]
  if role not in ('action','observation'):continue
  e['text']=json.loads(e['payload_json'])['text'];e['role']=role
  ms=[m for m in all_mem[e['id']] if m['active']==1 and m['created_tick']==e['tick'] and all(m[k]==e[k] for k in ('source','kind','external','evidence_class','text'))]
  e['mid']=ms[0]['id'] if len(ms)==1 else None
  ev[e['tick']].append(e)
 roots={r[0] for r in d.execute("select json_extract(state_pressure_json,'$.mnemosyne_p4.memory_id') from policy_decisions where json_type(state_pressure_json,'$.mnemosyne_p4.episode_time')='object'")}
 d.close();return ev,roots
def reconstruct(ev,cutoff=None):
 def actions(t):return [e for e in ev.get(t,[]) if e['role']=='action']
 def only_action(t):
  a=actions(t)
  return a[0] if len(a)==1 else {}
 obs=[e for t,events in sorted(ev.items()) if cutoff is None or t<=cutoff for e in events if e['role']=='observation']
 expected=[]
 for c in obs:
  t=c['tick'];prev=only_action(t-1);pid=prev.get('mid')
  peers=[p for p in obs if p['tick']<t and p['text']==c['text']]
  pairs=[p for p in peers if only_action(p['tick']-1).get('mid') and pid and only_action(p['tick']-1).get('text')==prev.get('text')]
  unknown=sum(not p['mid'] or (p['tick']>1 and not only_action(p['tick']-1).get('mid')) for p in peers)
  current_single=sum(x['tick']==t for x in obs)==1
  def candidate(ps):
   return only_action(ps[0]['tick']+1).get('mid') if len(ps)==1 and ps[0]['mid'] and ps[0]['tick']+1<t and c['mid'] and current_single else None
  expected.append(dict(tick=t,observation_id=c['mid'],observation=c['text'],predecessor_id=pid,predecessor=prev.get('text') if pid else None,obs_peers=len(peers),pair_peers=len(pairs),unknown_peers=unknown,obs_candidate=candidate(peers),pair_candidate=candidate(pairs) if pid and not unknown else None,pair_ids=[p['mid'] for p in pairs]))
 return expected
def validate(rows,db,cutoff=None):
 ev,roots=ledger(db);expected=reconstruct(ev,cutoff)
 assert rows==expected, next(((a,b) for a,b in zip(rows,expected) if a!=b), ('length',len(rows),len(expected)))
 return ev,roots
def summarize(rows,ev,roots):
 bymid={e['mid']:e for events in ev.values() for e in events if e['mid']}
 out={}
 for arm in ('obs','pair'):
  pool=collections.Counter();hits=[]
  for r in rows:
   n=r[arm+'_peers'];pool['no_match' if not n else 'unique' if n==1 else 'ambiguous']+=1
   mid=r[arm+'_candidate']
   if mid:
    e=bymid[mid];assert e['tick']<r['tick']
    a=[x for x in ev.get(r['tick']+1,[]) if x['role']=='action']
    hits.append({'cue_tick':r['tick'],'selected_tick':e['tick'],'selected_id':mid,'later_temporal_root':mid in roots,'same_next_body':len(a)==1 and e['text']==a[0]['text']})
  out[arm]={'peer_counts':dict(pool),'admissions':len(hits),'later_temporal_root_hits':sum(x['later_temporal_root'] for x in hits),'same_next_body':sum(x['same_next_body'] for x in hits),'hits':hits}
 return out
if __name__=='__main__':
 rows=read(sys.argv[1]);ev,roots=validate(rows,sys.argv[2]);print(json.dumps(summarize(rows,ev,roots),indent=2))
