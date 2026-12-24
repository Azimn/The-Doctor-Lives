import pathlib as P,subprocess as S,sqlite3,json,shutil,hashlib
r=P.Path(__file__).resolve().parent
old=r/'source/original-source/research/minimus/runtime/tower_provider/tower_lifecycle.js'
new=r/'source/research/minimus/runtime/tower_provider/tower_lifecycle.js'
legacy=r/'prior-adapter/tower_lifecycle.js'
orig=r/'donor/original';cand=r/'donor';before=r/'before';after=r/'source/research/minimus/runtime/build-candidate/minimus-lifecycle'
a=r/'low-old';b=r/'low-cross'
# Controlled body condition only, actual original donor generates text and identity.
js="""const [root,file]=process.argv.slice(1);const S=require(root+'/src/store'),H=require(root+'/src/history');const s=S.load(file,H.externalIdentity(root+'/identity.json'),H.readCanon(root+'/canon/Pretorius_v12_450_Events_Complete.jsonl'));s.needs.hunger=10;S.save(file,s);"""
S.run(['node','-e',js,str(orig),str(a/'world.json')],check=True)
shutil.copytree(a,b)
def snap(d):
 return {str(x.relative_to(d)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [d/'native.sqlite3',d/'world.json',*sorted((d/'world.json.events').glob('*')),*sorted((d/'world.json.snapshots').glob('*'))] if x.is_file()}
def call(adapter,source,folder,exe,ok=True):
 p0=snap(folder)
 p=S.run(['node',str(adapter),str(source),str(folder/'world.json'),'legacy-low',str(folder/'native.sqlite3'),str(exe),str(folder/'source.key'),'observe'],capture_output=True,text=True,timeout=120)
 if not ok:
  assert p.returncode and snap(folder)==p0,(p.stdout,p.stderr);return dict(refused=True,all_data_unchanged=True,stderr=p.stderr)
 assert p.returncode==0,p.stderr
 with sqlite3.connect(folder/'native.sqlite3') as db:
  rows=db.execute("SELECT source,text FROM memories WHERE source LIKE 'virtual-world:small-tower:%'").fetchall()
 assert len(rows)==1
 return dict(result=json.loads(p.stdout),row=rows[0])
x=call(old,orig,a,before)
y=call(legacy,cand,b,before)
assert x['row'][0]==y['row'][0] and x['row'][1]!=y['row'][1] and 'I am not hungry.' in y['row'][1]
z=call(new,cand,a,after,False)
(r/'low-qualification.json').write_text(json.dumps(dict(original=x,prior_mixed=y,guarded=z),indent=2))
print(json.dumps(dict(same_id=x['row'][0],before=x['row'][1],after=y['row'][1],guarded=z['refused'])))
