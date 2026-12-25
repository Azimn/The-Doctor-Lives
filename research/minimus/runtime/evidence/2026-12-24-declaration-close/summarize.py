import pathlib,json,sqlite3,hashlib
root=pathlib.Path(__file__).parent
out={}
for arm in ['old','new']:
 rows=json.loads((root/f'{arm}.json').read_text())
 assert len(rows)==24 and all(r['returncode']==0 and r['result']['terminal'] and r['result']['completed'] for r in rows)
 folder=root/f'{arm}-endurance'
 db=sqlite3.connect(folder/'native.sqlite3')
 assert db.execute('pragma integrity_check').fetchone()==('ok',)
 assert db.execute("select count(*),count(distinct source) from memories where source like 'virtual-world:small-tower:%'").fetchone()[0]==db.execute("select count(distinct source) from memories where source like 'virtual-world:small-tower:%'").fetchone()[0]
 receipts=[]
 for k,text,digest,tick,m,intent in db.execute("select delivery_key,content,content_sha256,before_tick,json_extract(value,'$.declaration_memory_id'),json_extract(value,'$.intent') from emissions join meta on key='expression:tower-intent:'||substr(delivery_key,length('tower-conversation:')+1) where state='acknowledged' and json_extract(value,'$.status')='resolved' order by before_tick"):
  assert hashlib.sha256(text.encode()).hexdigest()==digest
  assert (folder/'native.sqlite3.written-transcript'/f'{k.split(":",1)[1]}.txt').read_text()==text
  assert db.execute("select count(*) from memories where source=? and text=?",('local-emission:'+k,'I see my words appear in the conversation: “'+text+'”')).fetchone()==(1,)
  heard=db.execute("select text,created_tick,source from memories where id=?",(m,)).fetchone() if m else None
  if heard: assert 'Coal by weight, Doctor. The old account needs no ceremony.' in heard[0] and 0<tick-heard[1]<=8
  receipts.append(dict(key=k,text=text,tick=tick,digest=digest,source_memory=m,heard=heard,intent=intent))
 choices=[r['result']['selected'] for r in rows]
 assert len(receipts)==choices.count('converse')
 out[arm]=dict(choices=choices,deliveries=receipts,actual_visitor_utterances=[x for r in rows for x in r['post']['events'] if x['kind']=='visitor_conversation'],terminal_cycles=len(rows))
out['matched_choices']=sum(a==b for a,b in zip(out['old']['choices'],out['new']['choices']))
out['baseline_acknowledgments']=sum(x['intent']=='declaration_ack' for x in out['old']['deliveries'])
out['candidate_acknowledgments']=sum(x['intent']=='declaration_ack' for x in out['new']['deliveries'])
out['baseline_closures']=sum(x['intent']=='declaration_close' for x in out['old']['deliveries'])
out['candidate_closures']=sum(x['intent']=='declaration_close' for x in out['new']['deliveries'])
print(json.dumps(out,indent=2))
