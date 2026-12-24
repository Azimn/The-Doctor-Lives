import json, sqlite3, pathlib as P, hashlib, subprocess
r=P.Path(__file__).resolve().parent
report={}
for arm in ['old','new']:
 folder=r/(arm+'-endurance'); logs=json.loads((r/(arm+'.json')).read_text())
 # Restrict to confirmed, recorded terminal cycles; any failed cycle remains in raw records.
 success=[x for x in logs if x['returncode']==0 and x['result']['terminal']]
 assert len(success)==len(logs) or len(success)==len(logs)-1
 assert all(x['result']['selected'] in {o['key'] for o in x['pre']['offers']} for x in success)
 assert all(x['result']['revision']==x['post']['revision'] for x in success)
 with sqlite3.connect(f'file:{folder}/native.sqlite3?mode=ro',uri=True) as db:
  assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
  memory=db.execute("SELECT id,source,text,source_event_id FROM memories WHERE source LIKE 'virtual-world:small-tower:%' ORDER BY created_tick").fetchall()
  assert len(memory)==len({x[1] for x in memory})
  intents={k[len('expression:tower-intent:'):]:json.loads(v) for k,v in db.execute("SELECT key,value FROM meta WHERE key LIKE 'expression:tower-intent:%'")}
  printed=[]
  for x in success:
   if x['result']['selected']!='converse':continue
   p=x['result']['policy']; rec=intents[p]; raw=(folder/'native.sqlite3.written-transcript'/f'{p}.txt').read_bytes()
   assert rec['status']=='resolved' and hashlib.sha256(raw).hexdigest()==rec['content_sha256']
   assert rec['self_heard_memory_id'] and db.execute('SELECT 1 FROM memories WHERE id=?',(rec['self_heard_memory_id'],)).fetchone()
   printed.append(dict(index=x['index'],policy=p,intent=rec,text=raw.decode(),source_events=x['post']['events']))
  rows=[dict(index=x['index'],selected=x['result']['selected'],offers=[o['key'] for o in x['pre']['offers']],negative_hunger='I am not hungry.' in x['pre']['narrative']) for x in success]
  report[arm]=dict(cycles=len(success),failed_attempts=len(logs)-len(success),rows=rows,negative_hunger=sum(x['negative_hunger'] for x in rows),converse_opportunities=sum('converse' in x['offers'] for x in rows),conversations=printed,world_memories=len(memory),question_events=[e for x in success for e in x['post']['events'] if e['kind']=='visitor_conversation' and '?' in e['text']],needs=db.execute('SELECT * FROM needs').fetchall())
 base=r/'donor' if arm=='new' else r/'donor/original'
 cmd="""const b=process.argv[1],f=process.argv[2],S=require(b+'/src/store'),H=require(b+'/src/history');let x=S.load(f,H.externalIdentity(b+'/identity.json'),H.readCanon(b+'/canon/Pretorius_v12_450_Events_Complete.jsonl'));console.log(JSON.stringify({needs:x.needs,location:x.location,clock:x.clock,events:x.events.length,visitor_events:x.events.filter(e=>['visitor_arrival','visitor_departure','visitor_conversation'].includes(e.type)),provisions:x.provisions,stock:x.stock}));"""
 report[arm]['physical']=json.loads(subprocess.check_output(['node','-e',cmd,str(base),str(folder/'world.json')]))
a,b=report['old'],report['new']; report['same_choices']=[x['selected'] for x in a['rows']]==[x['selected'] for x in b['rows']];report['same_written']=[x['text'] for x in a['conversations']]==[x['text'] for x in b['conversations']]
(r/'summary.json').write_text(json.dumps(report,indent=2))
for arm in ['old','new']:
 q=report[arm];print(arm,{k:q[k] for k in ['cycles','failed_attempts','negative_hunger','converse_opportunities','world_memories']},'written',len(q['conversations']),'visitor questions',len(q['question_events']),q['physical']['clock'],q['physical']['needs'])
print('same choices/written',report['same_choices'],report['same_written'])
