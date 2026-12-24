import pathlib as P,subprocess as S,hashlib,json,sqlite3,os,sys
r=P.Path(__file__).resolve().parent
arm=sys.argv[1]; new=arm=='new'; root=r/'source' if new else r/'source/original-source'; donor=r/'donor' if new else r/'donor/original'
epoch='hunger-v2-endurance' if new else 'legacy-endurance'
folder=r/(arm+'-endurance'); exe=root/'research/minimus/runtime'/('build-candidate' if new else 'build-default')/'minimus-lifecycle'
adapter=root/'research/minimus/runtime/tower_provider/tower_lifecycle.js'
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONHASHSEED='0',PRETORIUS_EXPERIMENTAL_CORPUS_FULL_BODY='1')
res=S.run(['python',str(r/'founder.py'),str(root),str(donor),str(folder),epoch,str(exe)],env=env,capture_output=True,text=True)
assert res.returncode==0,res.stderr
def cli(after=0):
 p=S.run(['node',str(donor/'src/doctor_world_cli.js'),str(folder/'world.json')],cwd=donor,input=json.dumps(dict(op='observe',after=after)),capture_output=True,text=True,check=True)
 return json.loads(p.stdout)
def physical():
 w=json.loads((folder/'world.json').read_text());return w
def native(*args):
 p=S.run([str(exe),*map(str,args)],capture_output=True,text=True,check=True);return json.loads(p.stdout)
records=[]
for i in range(70):
 s=cli();w=physical()
 # Store real feasible offers and source events, no choice or state injection.
 p=S.run(['node',str(adapter),str(donor),str(folder/'world.json'),epoch,str(folder/'native.sqlite3'),str(exe),str(folder/'source.key'),'cycle'],capture_output=True,text=True,env=env,timeout=180)
 after=cli(s['cursor']);aw=physical()
 rec=dict(index=i,pre=s,post=after,preclock=w.get('clock'),postclock=aw.get('clock'),physical=aw.get('needs'),location=aw.get('location'),returncode=p.returncode)
 if p.returncode:rec.update(error=p.stderr,stdout=p.stdout)
 else:rec['result']=json.loads(p.stdout)
 records.append(rec);(r/(arm+'.json')).write_text(json.dumps(records,indent=2))
 print(i, rec['postclock'],rec.get('result',{}).get('selected'),[x['kind'] for x in after['events']],p.returncode,flush=True)
 if p.returncode or (aw.get('clock',{}).get('centibeats',0)>=61000):break
with sqlite3.connect(folder/'native.sqlite3') as db:
 rows=db.execute("SELECT source,text FROM memories WHERE source LIKE 'virtual-world:small-tower:%' ORDER BY created_tick").fetchall()
 integrity=db.execute('PRAGMA integrity_check').fetchone()
 trans=list((folder/'native.sqlite3.written-transcript').glob('*.txt'))
 (r/(arm+'-final.json')).write_text(json.dumps(dict(integrity=integrity,memories=rows,transcripts=[dict(file=x.name,text=x.read_text()) for x in trans]),indent=2))
