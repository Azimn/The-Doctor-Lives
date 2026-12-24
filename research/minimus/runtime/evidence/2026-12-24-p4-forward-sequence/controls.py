from verify import *
import shutil,subprocess,tempfile,hashlib
db=pathlib.Path(sys.argv[1]).resolve()
base=read("raw.jsonl")
bytick={r['tick']:r for r in base}
def run(path,cutoff):
 proc=subprocess.run(['./prospective-sequence',str(path),str(cutoff)],capture_output=True,text=True,check=True)
 rows=[json.loads(x) for x in proc.stdout.splitlines()]
 validate(rows,path,cutoff)
 return rows,proc.stderr
def mutate(label,cutoff,sql,args,fn):
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td)/'test.db';shutil.copyfile(db,p)
  d=sqlite3.connect(p);d.execute(sql,args);d.commit();d.close()
  rows,log=run(p,cutoff); before=bytick[cutoff];after=rows[-1];assert fn(before,after),(label,before,after)
  return dict(label=label,cutoff=cutoff,sql=sql,args=args,baseline=before,result=after,stderr=log)
cases=[]
# Candidate's 15-tick historical pair has a unique source at action 14.
r=bytick[15];assert r['pair_candidate']
ev,roots=ledger(db)
# actual past cue at tick 13 belongs to prior action tick 12
for tt,label,pred in [(12,"missing historical predecessor",lambda b,a:a['pair_candidate'] is None and a['unknown_peers']>0),(14,"invalid historical outcome",lambda b,a:a['pair_candidate'] is None and a['pair_peers']==b['pair_peers']),(14,"missing current predecessor",lambda b,a:a['pair_candidate'] is None and a['predecessor_id'] is None)]:
 # Outcome at 14 also current predecessor for tick 15; choose another root for separate case.
 if label.startswith("invalid"):continue
 mid=ev[tt][0]['mid']
 cases.append(mutate(label,15,"UPDATE memories SET active=0 WHERE id=?",[mid],pred))
# tick 23 selects action 20, distinct from current predecessor at 22.
cases.append(mutate("invalid historical outcome",23,"UPDATE memories SET text=text||' altered' WHERE id=?",[bytick[23]['pair_candidate']],lambda b,a:a['pair_candidate'] is None and a['pair_peers']==b['pair_peers']))
cases.append(mutate("invalid current observation",23,"UPDATE memories SET source=source||' altered' WHERE id=?",[bytick[23]['observation_id']],lambda b,a:a['pair_candidate'] is None and a['observation_id'] is None))
# Incomplete matched observation itself must not be silently deleted from peer ambiguity.
p=ev[19][0]['mid'];cases.append(mutate("missing matched historical observation",23,"UPDATE memories SET active=0 WHERE id=?",[p],lambda b,a:a['pair_candidate'] is None and a['unknown_peers']>0))
# Prefix source table truncation tests actual native result without future rows.
for cutoff in (23,73,201,277):
 with tempfile.TemporaryDirectory() as td:
  p=pathlib.Path(td)/'prefix.db';shutil.copyfile(db,p)
  d=sqlite3.connect(p);d.execute("DELETE FROM memories WHERE created_tick>?",(cutoff,));d.execute("DELETE FROM events WHERE tick>?",(cutoff,));d.commit();d.close()
  rows,log=run(p,cutoff)
  assert rows==[r for r in base if r['tick']<=cutoff]
  cases.append(dict(label="physically truncated prefix",cutoff=cutoff,rows=len(rows),stderr=log))
print(json.dumps(cases,indent=2))
