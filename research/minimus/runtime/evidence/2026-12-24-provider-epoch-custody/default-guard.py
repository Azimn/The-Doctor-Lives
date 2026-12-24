import pathlib as p,subprocess as s,json,hashlib
r=p.Path(__file__).resolve().parent; exe=r/'source/research/minimus/runtime/build-default/minimus-lifecycle'
for name,epoch,ok in [('old-founder','legacy-test',True),('new-founder','hunger-v2-test',False)]:
 db=r/name/'native.sqlite3';b=hashlib.sha256(db.read_bytes()).hexdigest()
 q=s.run([str(exe),'certified-tower-progress',str(db),epoch,'-'],capture_output=True,text=True)
 assert (q.returncode==0)==ok and hashlib.sha256(db.read_bytes()).hexdigest()==b
 print(json.dumps(dict(name=name,accepted=ok,code=q.returncode,unchanged=True,output=q.stdout,error=q.stderr)))
