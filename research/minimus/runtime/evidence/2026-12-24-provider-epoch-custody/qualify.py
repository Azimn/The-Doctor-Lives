import pathlib as P,subprocess as S,hashlib,json,shutil,sqlite3,os
r=P.Path(__file__).resolve().parent
old=r/'source/original-source/research/minimus/runtime/tower_provider/tower_lifecycle.js'
new=r/'source/research/minimus/runtime/tower_provider/tower_lifecycle.js'
legacy=r/'prior-adapter/tower_lifecycle.js'
orig=r/'donor/original';cand=r/'donor';before=r/'before';after=r/'source/research/minimus/runtime/build-candidate/minimus-lifecycle'
o=r/'old-founder';n=r/'new-founder'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fingerprints(d):
 return {x.name:sha(x) for x in (d/'native.sqlite3',d/'world.json')}
def go(adapter,source,epoch,folder,exe,mode='observe',ok=True):
 b=fingerprints(folder)
 p=S.run(['node',str(adapter),str(source),str(folder/'world.json'),epoch,str(folder/'native.sqlite3'),str(exe),str(folder/'source.key'),mode],capture_output=True,text=True,timeout=180)
 a=fingerprints(folder)
 if not ok:
  assert p.returncode!=0 and a==b,(p.returncode,p.stdout,p.stderr,b,a)
  return dict(refused=True,unchanged=True,error=p.stderr.splitlines()[0:8])
 assert p.returncode==0,(p.stdout,p.stderr)
 return json.loads(p.stdout)
results={}
# Prior experimental adapter and original C can cross-bind to an original
# enrolled save; run on disposable copy only, before native acquisition.
x=r/'cross-old';shutil.copytree(o,x)
results['prior_wrong_provider']=go(legacy,cand,'legacy-test',x,before)
assert results['prior_wrong_provider']['observed_only']
results['guarded_wrong_provider']=go(new,cand,'legacy-test',o,after,ok=False)
results['old_binary_new_binding']=go(new,cand,'hunger-v2-test',n,before,ok=False)
results['new_binary_old_binding']=go(old,orig,'legacy-test',o,after,ok=False)
results['wrong_provider_checkout']=go(new,orig,'hunger-v2-test',n,after,ok=False)
results['wrong_world_epoch']=go(new,cand,'hunger-v2-test',o,after,ok=False)
# Same source original default and new explicitly versioned source work.
for name,adapter,source,epoch,folder,exe in [('old',old,orig,'legacy-test',o,before),('new',new,cand,'hunger-v2-test',n,after)]:
 a=go(adapter,source,epoch,folder,exe)
 assert a['observed_only']
 b=fingerprints(folder)
 replay=go(adapter,source,epoch,folder,exe)
 assert not replay['admitted'] and fingerprints(folder)==b
 reserve=go(adapter,source,epoch,folder,exe,'reserve')
 b=fingerprints(folder)
 repeated=go(adapter,source,epoch,folder,exe,'reserve')
 assert repeated['pending']==reserve['pending'] and fingerprints(folder)==b
 terminal=go(adapter,source,epoch,folder,exe,'cycle')
 assert terminal['terminal'] and terminal['policy']==reserve['pending']['policy']
 choices=[terminal]
 for i in range(5):
  z=go(adapter,source,epoch,folder,exe,'cycle')
  assert z['terminal'];choices.append(z)
 with sqlite3.connect(folder/'native.sqlite3') as db:
  binding=json.loads(db.execute("SELECT value FROM meta WHERE key='small-tower:world-binding-v1'").fetchone()[0])
  assert binding['epoch']==epoch
  rows=db.execute("SELECT source,text FROM memories WHERE source LIKE 'virtual-world:small-tower:%' ORDER BY created_tick").fetchall()
  assert all(s.startswith('virtual-world:small-tower:'+epoch+':') for s,t in rows)
  assert len(set(s for s,t in rows))==len(rows)
  assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
 results[name]=dict(observe=a,replay=replay,reservation=reserve,repeated=repeated,cycles=choices,binding=binding,memories=rows,sha=fingerprints(folder))
(r/'qualification.json').write_text(json.dumps(results,indent=2))
print(json.dumps({k: ([x['selected'] for x in v['cycles']] if 'cycles' in v else v.get('refused',v.get('observed_only'))) for k,v in results.items()},indent=2))
