import pathlib,json,re,collections
p=pathlib.Path(__file__).resolve().parent
load=lambda n:[json.loads(x) for x in (p/n).read_text().splitlines()]
off,on=map(load,('partial-off.jsonl','partial-on.jsonl'))
assert off[-1]==on[-1]==dict(roots=7,cues=1812,source_unchanged=True)
context=collections.defaultdict(dict)
for x in off[:-1]:context[x['root']][x['full_context']]=x['occurrences']
def words(s):return set(re.findall(r"[a-z0-9']+",s.lower()))
def matches(cue,full):
 f=words(full);a=set(re.findall(r'[a-z]+',full.lower()))
 return sum(w in f or (len(w)>=4 and w in a) for w in words(cue))
counts=collections.defaultdict(lambda:[0,0,0])
ties=collections.Counter()
for b,c in zip(off[:-1],on[:-1]):
 assert {k:v for k,v in b.items() if k!='receipt'}=={k:v for k,v in c.items() if k!='receipt'}
 a,z=b['receipt'],c['receipt']
 assert {k:v for k,v in a.items() if k!='detail_metrics'}=={k:v for k,v in z.items() if k!='detail_metrics'}
 assert a['detail_metrics'][0]==z['detail_metrics'][0]
 ao,zo=a['detail_metrics'][1]['overlap'],z['detail_metrics'][1]['overlap']
 assert zo<=ao
 k='own' if b['root_context'] else 'rival'
 counts[k][0]+=1;counts[k][1]+=ao>0;counts[k][2]+=zo>0
 if k=='own' and ao>0 and zo==0:
  peer=context[b['root']]
  best=matches(b['cue'],b['full_context'])
  identical=peer[b['full_context']]>1
  others=[x for x in peer if x!=b['full_context'] and matches(b['cue'],x)>=best]
  assert identical or others
  ties['lost_own']+=1;ties['with_distinct_peer_tie']+=bool(others);ties['with_identical_peer']+=identical
assert counts==dict(own=[113,47,14],rival=[1699,196,0])
print(json.dumps(dict(counts=counts,ties=ties,source_read_only=True),sort_keys=True))
print('All 33 suppressed own-context boosts had an equally matching peer; exact root and rival excerpt identities remain distinct from recollection.')
