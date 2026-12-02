"""Offline oracle/preparation only. No interpreter is invoked by lifecycle itself."""
import argparse, contextlib, hashlib, json, os, pathlib, shutil, sqlite3, struct, subprocess, sys, zlib
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent
PIN='a6c3125917062c07b923c17e27bc82cbaabbfaa5'
PINS={'min001/minimus.c':'854ed6f2c7e3afbc61ecd1c38b91731876945a30','min001/durable.h':'2449b1d1c89bcd08f0ba22eccc713224a7f4dac6','min001/encoder.c':'4e1b180587513988fa0eb5f23ebd7a3e9d081cea','m2/canonical_core.c':'3b75d4635cdea537898235e082af61600597a88f','m2/ipseity_append.c':'da09175c0f77d951a940d22ca8988b54161aac78'}
FIELDS=('wr','wc','ir','ic','exc','w','in','elig','v','rate','bias','mw','mb')
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def files(state):return {p.name:sha(p.read_bytes()) for p in sorted(state.glob('brain.sqlite3*')) if p.is_file()}|{'pretorius_recurrent.npz':sha((state/'pretorius_recurrent.npz').read_bytes())}
def raw(net):
    arrays=[(net.W.indptr,'<u4'),(net.W.indices,'<u4'),(net.Win.indptr,'<u4'),(net.Win.indices,'<u4'),(net.excitatory,'u1'),(net.W.data,'<f4'),(net.Win.data,'<f4'),(net.eligibility,'<f4'),(net.v,'<f4'),(net.rate,'<f4'),(net.bias,'<f4'),(net.motor_w,'<f4'),(net.motor_b,'<f4')]
    return struct.pack('<8sIIQ',b'MINA0001',net.W.nnz,net.Win.nnz,net.tick)+b''.join(np.asarray(a,dtype=d).tobytes() for a,d in arrays)
def envelope(net,source,actions):
    initial=raw(net);rng=net.rng.bit_generator.state;state=rng['state'];meta=PIN.encode()+bytes.fromhex(sha(source))+bytes.fromhex(sha(initial))+state['state'].to_bytes(16,'little')+state['inc'].to_bytes(16,'little')+struct.pack('<II',rng['has_uint32'],rng['uinteger'])+struct.pack('<720H',*(int(v) for a in actions for v in net.action_populations[a]));assert len(meta)==1584 and rng['bit_generator']=='PCG64'
    body=struct.pack('<8sII',b'MINP0001',len(meta),len(initial))+meta+initial;return body+struct.pack('<I',zlib.crc32(body))
def decode(data):
    magic,ml,rl=struct.unpack_from('<8sII',data);assert magic==b'MINP0001' and ml==1584 and len(data)==20+ml+rl and zlib.crc32(data[:-4])==struct.unpack_from('<I',data,len(data)-4)[0]
    meta=data[16:16+ml];r=data[16+ml:-4];magic,nw,ni,tick=struct.unpack_from('<8sIIQ',r);assert magic==b'MINA0001';pos=24;result={}
    for name,dtype,n in zip(FIELDS,('<u4','<u4','<u4','<u4','u1','<f4','<f4','<f4','<f4','<f4','<f4','<f4','<f4'),(4097,nw,4097,ni,4096,nw,ni,nw,4096,4096,4096,40960,10)):
        result[name]=np.frombuffer(r,dtype=dtype,count=n,offset=pos);pos+=n*np.dtype(dtype).itemsize
    assert pos==len(r);return meta,tick,result

def canonical(dbpath):
    with contextlib.closing(sqlite3.connect(dbpath)) as db:
        assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';h=hashlib.sha256()
        for name,sql in db.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'minimus_native_%' ORDER BY name").fetchall():
            h.update(repr((name,sql)).encode());ident='"'+name.replace('"','""')+'"'
            for r in db.execute('SELECT * FROM '+ident+' ORDER BY rowid'):h.update(repr(r).encode())
        return h.hexdigest()
def snapshot(dbpath):
    with contextlib.closing(sqlite3.connect(dbpath)) as db:
        return db.execute('SELECT * FROM minimus_native_checkpoint').fetchall(),db.execute('SELECT * FROM minimus_native_requests ORDER BY generation').fetchall()
def write_ops(path,records):
    b=bytearray(struct.pack('<8sI',b'MINT0001',len(records)))
    for text,scalars,reward,learn,action,strength in records:
        t=text.encode('utf8');b+=struct.pack('<I',len(t))+t+struct.pack('<12d',*scalars)+struct.pack('<fiif',reward,learn,action,strength)
    path.write_bytes(b)

def run(a):
    assert __debug__;root=a.root.resolve();sys.path.insert(0,str(root));from doctor_lives.neural import PretoriusRecurrentSubstrate as Net,DEFAULT_CONFIG,ACTIONS,SCALAR_KEYS
    from doctor_lives.tower_ipseity import verify_subject_history
    assert blob(root/'doctor_lives/neural.py')==PIN;assert all(blob(HERE.parent/p)==h for p,h in PINS.items())
    for line in (root/'source-sha256.txt').read_text().splitlines():
        h,p=line.split(maxsplit=1);assert sha((root/p).read_bytes())==h,p
    a.out.mkdir();original=files(a.state);source=(a.state/'pretorius_recurrent.npz').read_bytes();net=Net.load(a.state/'pretorius_recurrent.npz');assert net.cfg==DEFAULT_CONFIG and net.n==4096 and net.encoder.input_dim==534 and not np.any(net.synaptic_tags) and not np.any(net.noise_state) and net.state_gain==1 and net.homeostasis_events==0 and net.last_recurrent_gain is None
    # Read the original only through a frozen copied SQLite main/WAL image, then backup.
    staging=a.out/'original-copy';staging.mkdir()
    for name in original:
        if name.startswith('brain.sqlite3'):shutil.copyfile(a.state/name,staging/name)
    frozen=a.out/'frozen.sqlite3'
    with contextlib.closing(sqlite3.connect(staging/'brain.sqlite3')) as db,contextlib.closing(sqlite3.connect(frozen)) as dst:db.backup(dst)
    with contextlib.closing(sqlite3.connect(frozen)) as db:
        db.row_factory=sqlite3.Row;history=verify_subject_history(db);assert history;original_clock=dict(db.execute("SELECT key,value FROM meta WHERE key IN ('tick','state_version')"));assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    initial_tick=net.tick;before=canonical(frozen);pack=a.out/'start.minp';pack.write_bytes(envelope(net,source,ACTIONS));initial_pack=pack.read_bytes();initial_meta,_,initial_fields=decode(initial_pack)
    # Real prior admitted text, engineering-only ordering/scalars/reward. No new memory or physical effect claimed.
    lines=[item['text'] for e in history for item in e['content']];assert len(lines)>=24
    records=[]
    for i,text in enumerate(lines[:24]):
        scalars=tuple(((i+j)%7-3)/4 for j in range(12));records.append((text,scalars,(-.5,0.,.25,.75)[i%4],int(i%5!=0),i%10 if i%3==0 else -1,(-.25,.5)[i%2]))
    full,first,last=(a.out/n for n in ('full.mint','first.mint','last.mint'));write_ops(full,records);write_ops(first,records[:8]);write_ops(last,records[8:]);checks=[]
    env={**os.environ,'PATH':'/nonexistent'};env.pop('MINIMUS_RT_FAULT',None)
    def check(name,value):assert value,name;checks.append(name)
    def call(exe,*args,code=0,fault=None,binary=False):
        e=dict(env)
        if fault:e['MINIMUS_RT_FAULT']=fault
        r=subprocess.run([str(exe),*map(str,args)],env=e,capture_output=True,timeout=30)
        assert r.returncode==code,(args,r.returncode,r.stderr.decode(errors='replace'));return r.stdout if binary else json.loads(r.stdout) if code==0 else None
    def dbcopy(name):p=a.out/(name+'.sqlite3');shutil.copyfile(frozen,p);return p
    def attach(db,exe=a.exe):return call(exe,'attach',db,pack,sha(initial_pack))
    def inspect(db):return call(a.exe,'inspect',db)
    def advance(db,id,tick,ops,exe=a.exe,**kw):return call(exe,'advance',db,id,tick,ops,**kw)
    bad=dbcopy('bad-attach');call(a.exe,'attach',bad,pack,'0'*64,code=2);check('wrong import digest does not create runtime schema',canonical(bad)==before and not sqlite3.connect(bad).execute("select 1 from sqlite_master where name='minimus_native_checkpoint'").fetchone())
    full_db=dbcopy('single');split_db=dbcopy('split');attach(full_db);attach(split_db);check('native attach exact imported checkpoint',call(a.exe,'export',full_db,binary=True)==initial_pack);check('native inspect original clock/history',inspect(full_db)['waking_tick']==int(original_clock['tick']) and inspect(full_db)['structural_history_entries']==len(history) and inspect(full_db)['neurons']==4096)
    original_snapshot=snapshot(full_db);call(a.exe,'attach',full_db,pack,sha(initial_pack),code=2);check('duplicate attach cannot reset developed network',snapshot(full_db)==original_snapshot)
    r=advance(full_db,'whole',initial_tick,full);r1=advance(split_db,'part-1',initial_tick,first);r2=advance(split_db,'part-2',initial_tick+8,last);final=call(a.exe,'export',full_db,binary=True);end=call(a.exe,'export',split_db,binary=True);check('cold split continuation exact bytes',final==end and r['checkpoint_sha256']==r2['checkpoint_sha256']==sha(final));check('native neural tick independent of waking tick',inspect(full_db)['neural_tick']==initial_tick+24 and inspect(full_db)['waking_tick']==int(original_clock['tick']) and inspect(full_db)['state_revision']==int(original_clock['state_version']));check('canonical cognitive tables unchanged',canonical(full_db)==canonical(split_db)==before)
    oracle=a.out/'legacy-final.minp';p=subprocess.run([str(a.legacy),str(pack),str(full),str(oracle),'none','--text'],env=env,capture_output=True,timeout=30);check('existing MIN-001 C99 CLI oracle succeeded',p.returncode==0);check('native lifecycle equals unchanged native CLI',oracle.read_bytes()==final)
    meta,tick,fields=decode(final);check('source/RNG/populations metadata exact',meta==initial_meta);check('full static graph/input weights exact',all(np.array_equal(fields[k],initial_fields[k]) for k in ('wr','wc','ir','ic','exc','in')));check('learned recurrent and motor weights changed',not np.array_equal(fields['w'],initial_fields['w']) and not np.array_equal(fields['mw'],initial_fields['mw']));
    for text,values,reward,learn,action,strength in records:
        net.step(text,dict(zip(SCALAR_KEYS,values)),reward=reward,learn=bool(learn));
        if action>=0:net.reinforce_action(ACTIONS[action],strength)
    _,_,ref=decode(envelope(net,source,ACTIONS));errors={}
    for key in FIELDS:
        expected=ref[key].astype('float64');actual=fields[key].astype('float64');errors[key]=float(np.max(np.abs(actual-expected)));check('Python neural oracle '+key,np.allclose(actual,expected,atol=2e-6,rtol=2e-5))
    scores=inspect(full_db)['abstract_tendencies'];expected=net.action_scores();errors['scores']=max(abs(scores[k]-float(expected[k])) for k in ACTIONS);check('original reference abstract score vector',all(np.isclose(scores[k],expected[k],atol=2e-6,rtol=2e-5) for k in ACTIONS));check('original abstract argmax',max(scores,key=scores.get)==max(expected,key=expected.get))
    before_split=snapshot(split_db);old=advance(split_db,'part-1',initial_tick,first);check('old exact request replay does not execute again',old['replayed'] and old['neural_tick']==r1['neural_tick'] and snapshot(split_db)==before_split);advance(split_db,'part-1',initial_tick,last,code=2);advance(split_db,'part-1',initial_tick+1,first,code=2);advance(split_db,'stale',initial_tick,first,code=2);check('conflict, changed prior and stale CAS do not mutate',snapshot(split_db)==before_split)
    badops=[('truncated',last.read_bytes()[:-1]),('trailing',last.read_bytes()+b'x'),('wrong-magic',b'BADMAGIC'+last.read_bytes()[8:]),('zero-count',struct.pack('<8sI',b'MINT0001',0)),('oversized-count',struct.pack('<8sI',b'MINT0001',4097)),('invalid-utf8',struct.pack('<8sII',b'MINT0001',1,1)+b'\xff'+bytes(112)),('nonfinite',struct.pack('<8sII',b'MINT0001',1,1)+b'I'+struct.pack('<12d',float('nan'),*([0.]*11))+bytes(16))]
    for name,data in badops:
        badfile=a.out/(name+'.mint');badfile.write_bytes(data);advance(split_db,'bad-'+name,initial_tick+24,badfile,code=2);check('invalid '+name+' rolls back',snapshot(split_db)==before_split)
    for name,sql in [('waking','UPDATE meta SET value=CAST(CAST(value AS INTEGER)+1 AS TEXT) WHERE key=\'tick\''),('revision','UPDATE meta SET value=CAST(CAST(value AS INTEGER)+1 AS TEXT) WHERE key=\'state_version\''),('history','DELETE FROM meta WHERE key LIKE \'ipseity:tower-history:%\''),('blob','UPDATE minimus_native_checkpoint SET checkpoint=zeroblob(length(checkpoint))'),('receipt','DELETE FROM minimus_native_requests WHERE generation=1'),('world','UPDATE meta SET value=\'foreign\' WHERE key=\'small-tower:world-binding-v1\'')]:
        path=a.out/(name+'-damage.sqlite3');shutil.copyfile(split_db,path)
        with sqlite3.connect(path) as db:db.execute(sql)
        call(a.exe,'inspect',path,code=2);check('cold rejects '+name+' damage',True)
    # Actual subprocess exit within SQLite transactions; full state/receipt recovery.
    for fault in ('checkpoint-written','receipt-written','committed'):
        path=dbcopy(fault);attach(path);old=snapshot(path);advance(path,'fault',initial_tick,first,exe=a.fault,code=91,fault=fault)
        if fault=='committed':check('post-commit cold state visible',inspect(path)['neural_tick']==initial_tick+8)
        else:check('pre-commit crash restored '+fault,snapshot(path)==old and inspect(path)['neural_tick']==initial_tick)
        receipt=advance(path,'fault',initial_tick,first);check('exact retry after '+fault,receipt['replayed']==(fault=='committed') and inspect(path)['requests']==1 and inspect(path)['neural_tick']==initial_tick+8 and canonical(path)==before)
    for fault in ('attach-before-commit','attach-after-commit'):
        path=dbcopy(fault);call(a.fault,'attach',path,pack,sha(initial_pack),code=91,fault=fault)
        if fault=='attach-before-commit':attach(path)
        check('attach fault recovery '+fault,call(a.exe,'export',path,binary=True)==initial_pack and canonical(path)==before)
    # Two competing cooperating writers, one expected boundary; one must lose CAS.
    path=dbcopy('race');attach(path);cmd=lambda id:[str(a.exe),'advance',str(path),id,str(initial_tick),str(first)];ps=[subprocess.Popen(cmd(i),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for i in ('r1','r2')];[p.communicate(timeout=30) for p in ps];check('competing writers only one advance',sorted(p.returncode for p in ps)==[0,2] and inspect(path)['requests']==1 and inspect(path)['neural_tick']==initial_tick+8)
    # Native exclusive POSIX publication from frozen canonical DB + MINP.
    frozen_sha=sha(frozen.read_bytes());native_db=a.out/'native-init.sqlite3';call(a.exe,'init',native_db,frozen,pack,sha(initial_pack));check('native init copies complete canonical snapshot and exact envelope',canonical(native_db)==before and call(a.exe,'export',native_db,binary=True)==initial_pack and inspect(native_db)['requests']==0)
    initial_native=snapshot(native_db);call(a.exe,'init',native_db,frozen,pack,sha(initial_pack),code=2);check('native init refuses existing cartridge',snapshot(native_db)==initial_native)
    call(a.exe,'init',frozen,frozen,pack,sha(initial_pack),code=2);check('native init refuses original source as target',sha(frozen.read_bytes())==frozen_sha)
    existing=a.out/'existing.txt';existing.write_bytes(b'preserve');call(a.exe,'init',existing,frozen,pack,sha(initial_pack),code=2);check('native init cannot overwrite existing unrelated file',existing.read_bytes()==b'preserve')
    bad=a.out/'native-init-invalid.sqlite3';call(a.exe,'init',bad,frozen,pack,'0'*64,code=2);check('wrong envelope digest leaves no target',not bad.exists())
    corrupt=a.out/'corrupt.minp';corrupt.write_bytes(initial_pack[:-1]+bytes([initial_pack[-1]^1]));call(a.exe,'init',bad,frozen,corrupt,sha(corrupt.read_bytes()),code=2);check('bad CRC with valid external digest leaves no target',not bad.exists())
    damaged=a.out/'damaged-origin.sqlite3';shutil.copyfile(frozen,damaged)
    with sqlite3.connect(damaged) as db:db.execute("UPDATE meta SET value='{}' WHERE key='ipseity:tower-history-head:v1'")
    call(a.exe,'init',bad,damaged,pack,sha(initial_pack),code=2);check('invalid original structural history leaves no target',not bad.exists())
    for fault in ('init-staged','init-linked'):
        target=a.out/(fault+'.sqlite3');call(a.fault,'init',target,frozen,pack,sha(initial_pack),code=91,fault=fault)
        if fault=='init-staged':
            check('pre-publication exit leaves no target',not target.exists());call(a.exe,'init',target,frozen,pack,sha(initial_pack))
        else:
            check('post-publication exit preserves complete target',call(a.exe,'export',target,binary=True)==initial_pack);call(a.exe,'init',target,frozen,pack,sha(initial_pack),code=2)
        check('native init recovery '+fault,canonical(target)==before and call(a.exe,'export',target,binary=True)==initial_pack)
    target=a.out/'init-race.sqlite3';cmd=[str(a.exe),'init',str(target),str(frozen),str(pack),sha(initial_pack)];ps=[subprocess.Popen(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for _ in range(2)];[p.communicate(timeout=30) for p in ps];check('exclusive publication one winner',sorted(p.returncode for p in ps)==[0,2] and call(a.exe,'export',target,binary=True)==initial_pack)
    check('native init frozen source byte-exact',sha(frozen.read_bytes())==frozen_sha)
    advance(native_db,'first-native-life',initial_tick,first);check('native initialized cartridge executes and saves directly',inspect(native_db)['neural_tick']==initial_tick+8 and inspect(native_db)['requests']==1 and canonical(native_db)==before)
    check('original files untouched',files(a.state)==original);check('frozen DB untouched',canonical(frozen)==before);check('native state no NPZ required',not any(a.out.glob('*.npz')))
    report=dict(scope='latent replay only',passed=len(checks),checks=checks,source=original,reviewer_manifest=sha((root/'source-sha256.txt').read_bytes()),initial_neural_tick=initial_tick,final_neural_tick=tick,canonical=original_clock,history_entries=len(history),neuron_count=4096,recurrent_edges=net.W.nnz,input_edges=net.Win.nnz,initial_checkpoint_sha256=sha(initial_pack),final_checkpoint_sha256=sha(final),max_abs_error=errors,abstract_argmax=max(scores,key=scores.get),native_binary_bytes=a.exe.stat().st_size,original_cognitive_tables_sha256=before,request_receipts=[r,r1,r2],no_interpreter_PATH=env['PATH'])
    (a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('checks','source','request_receipts')},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','state','exe','fault','legacy','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
