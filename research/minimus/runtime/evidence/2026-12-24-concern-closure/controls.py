import pathlib,sqlite3,tempfile,subprocess,shutil,hashlib,json,sys
root=pathlib.Path(sys.argv[1]);cases=[
 ('valid',None,1,1),
 ('foreign source',"UPDATE concern_events SET source='foreign'",1,0),
 ('foreign actor',"UPDATE concern_events SET actor='other'",1,0),
 ('altered origin',"UPDATE concern_events SET outcome=json_set(outcome,'$.origin_memory_id','other')",1,0),
 ('altered failure root',"UPDATE concern_events SET outcome=json_set(outcome,'$.failure_memory_id','other')",1,0),
 ('altered failure tick',"UPDATE concern_events SET outcome=json_set(outcome,'$.failure_tick',1)",1,0),
 ('string tick',"UPDATE concern_events SET outcome=json_set(outcome,'$.failure_tick','2')",1,0),
 ('altered opening tick',"UPDATE concern_events SET tick=4",1,0),
 ('duplicate opening',"INSERT INTO concern_events SELECT id||'_duplicate',concern_id,tick,created_at,transition,outcome,actor,source FROM concern_events",1,0),
 ('wrong operation',"UPDATE concern_events SET outcome=json_set(outcome,'$.operation','inspect')",0,0),
 ('missing opening',"DELETE FROM concern_events",0,0),
]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
out=[]
for name in ['synthetic-question-346','synthetic-question-355']:
 src=root/name/'native.sqlite3'; before=sha(src)
 for label,sql,b,c in cases:
  with tempfile.TemporaryDirectory() as td:
   db=pathlib.Path(td)/'test.sqlite3';shutil.copyfile(src,db)
   if sql:
    with sqlite3.connect(db) as conn:conn.execute(sql)
   changed=sha(db)
   raw=subprocess.check_output(['./test-opening',str(db)],text=True)
   got=json.loads(raw);assert got==dict(baseline=b,candidate=c),(name,label,got)
   assert sha(db)==changed
   out.append(dict(fixture=name,label=label,sql=sql,**got))
 assert sha(src)==before
print(json.dumps(out,indent=2))
