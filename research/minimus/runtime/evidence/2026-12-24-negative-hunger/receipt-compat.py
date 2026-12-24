import pathlib,hashlib,sqlite3,json,subprocess,sys,shutil
trials=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir()
rows=[]
for label,case,old in [('new-negative','case-0-candidate',True),('old-positive','case-12-baseline',False)]:
 src=trials/case
 for arm,exe in [('baseline',sys.argv[3]),('candidate',sys.argv[4])]:
  db=out/(label+'-'+arm+'.sqlite3');shutil.copyfile(src/'dialogue.sqlite3',db)
  with sqlite3.connect(db) as c:
   policy=c.execute("select substr(key,length('expression:tower-intent:')+1) from meta where key like 'expression:tower-intent:%' and json_extract(value,'$.status')='resolved' order by json_extract(value,'$.resolved_tick') desc limit 1").fetchone()[0]
  before=hashlib.sha256(db.read_bytes()).hexdigest()
  proc=subprocess.run([exe,'certified-tower-expression-ack',str(db),'minimus-autonomous-life',policy,str(src/'ack')],capture_output=True,text=True)
  same=hashlib.sha256(db.read_bytes()).hexdigest()==before
  assert same
  expected=2 if old and arm=='baseline' else 0
  assert proc.returncode==expected,(label,arm,proc.stderr,proc.stdout)
  if not expected:assert json.loads(proc.stdout)['replayed']
  rows.append(dict(label=label,arm=arm,returncode=proc.returncode,byte_identical=same,replay=not expected))
print(json.dumps(rows,indent=2))
