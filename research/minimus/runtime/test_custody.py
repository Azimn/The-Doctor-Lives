"""RT-N05 full-cartridge custody and legacy transition controls."""
import argparse, contextlib, hashlib, json, os, pathlib, shutil, sqlite3, struct, subprocess
from test_rt_n03 import digest, rows
def run(a):
    assert __debug__;a.out.mkdir()
    src=a.db.resolve();env=dict(os.environ,PATH='/nonexistent')
    before=hashlib.sha256(src.read_bytes()).hexdigest();checks=[]
    def check(name,ok):
        assert ok,name;checks.append(name)
    def call(*args,exe=None,code=0,fault=None):
        e=dict(env)
        if fault:e['MINIMUS_RT_FAULT']=fault
        p=subprocess.run([str(exe or a.exe),*map(str,args)],env=e,capture_output=True,timeout=30)
        assert p.returncode==code,(args,p.returncode,p.stderr)
        return json.loads(p.stdout) if code==0 else None
    def cp(name):
        p=a.out/(name+'.sqlite3');shutil.copyfile(src,p);return p
    def alter(path,sql):
        with sqlite3.connect(path) as db:db.execute(sql)
    base=call('inspect',src);fp=call('fingerprint',src)
    for name,sql in (
        ('event',"UPDATE events SET payload_json='{\"tampered\":true}' WHERE id='structural-fixture'"),
        ('need',"UPDATE needs SET felt=.91 WHERE key='fatigue'"),
        ('aux',"INSERT INTO retrieval_audits DEFAULT VALUES"),
        ('journal',"UPDATE emissions SET content='tampered' WHERE delivery_key='unicode'"),
        ('journal-valid-content',"UPDATE emissions SET sink_id='other' WHERE delivery_key='unicode'"),
        ('old-request',"UPDATE minimus_native_requests SET input_sha=printf('%064d',0) WHERE generation=1"),
        ('schema',"CREATE TABLE unreviewed(value TEXT)"),
        ('seal',"UPDATE minimus_native_custody SET digest=printf('%064d',0)")):
        p=cp(name)
        if name=='aux':
            # Test an auxiliary table excluded by original BrainStore.digest;
            # use a schema-valid row with its exact required fields.
            with contextlib.closing(sqlite3.connect(p)) as db:
                cols=db.execute('PRAGMA table_info(retrieval_audits)').fetchall()
                required=[c for c in cols if c[3] and c[4] is None or c[5]]
                names=','.join('"'+c[1]+'"' for c in required)
                vals=[0 if c[2].upper()=='INTEGER' else 'fixture-aux' for c in required]
                db.execute(f'INSERT INTO retrieval_audits({names}) VALUES({",".join("?" for _ in vals)})',vals);db.commit()
        else:alter(p,sql)
        raw=hashlib.sha256(p.read_bytes()).hexdigest()
        call('inspect',p,code=2);call('heartbeat',p,'new',base['waking_tick'],code=2)
        check('reject '+name+' without repair',hashlib.sha256(p.read_bytes()).hexdigest()==raw)
    legacy=cp('legacy');alter(legacy,'DROP TABLE minimus_native_custody')
    call('inspect',legacy,code=2)
    expected=call('custody-preflight',legacy)['custody_sha256']
    call('seal',legacy,'0'*64,code=2)
    check('legacy cannot silently adopt or seal wrong digest',call('custody-preflight',legacy)['custody_sha256']==expected)
    call('seal',legacy,expected)
    check('explicit migration preserves state and receipts',call('fingerprint',legacy)==fp and rows(legacy)==rows(src))
    call('seal',legacy,expected,code=2);call('custody-preflight',legacy,code=2)
    for fault in ('custody-seal-before-commit','custody-seal-after-commit'):
        p=cp(fault);alter(p,'DROP TABLE minimus_native_custody')
        call('seal',p,expected,exe=a.fault,code=91,fault=fault)
        if fault.endswith('before-commit'):
            call('inspect',p,code=2);call('seal',p,expected)
        check('cold recovery '+fault,call('fingerprint',p)==fp)
    p=cp('continuation')
    call('heartbeat',p,'custody-heartbeat',base['waking_tick'])
    check('new heartbeat and seal committed',call('inspect',p)['waking_tick']==base['waking_tick']+1)
    ops=a.out/'one.mint';text=b'I recall a fixture.'
    ops.write_bytes(struct.pack('<8sII',b'MINT0001',1,len(text))+text+struct.pack('<12dfiif',*([0.]*12),0.,0,-1,0.))
    call('advance',p,'custody-replay',base['neural_tick'],ops)
    check('new recurrent state and seal committed',call('inspect',p)['neural_tick']==base['neural_tick']+1)
    check('old input replay still idempotent',call('advance',p,'custody-replay',base['neural_tick'],ops)['replayed'])
    for fault in ('heartbeat-recorded','heartbeat-committed','receipt-written','committed'):
        p=cp(fault);heartbeat=fault.startswith('heartbeat')
        cmd=('heartbeat',p,'fault',base['waking_tick']) if heartbeat else ('advance',p,'fault',base['neural_tick'],ops)
        call(*cmd,exe=a.fault,code=91,fault=fault)
        check('seal and checkpoint remain coherent '+fault,call('inspect',p)['requests']==base['requests']+int(fault.endswith('committed') or fault=='committed'))
        call(*cmd);check('exact cold retry '+fault,call('inspect',p)['requests']==base['requests']+1)
    check('frozen input unchanged',hashlib.sha256(src.read_bytes()).hexdigest()==before)
    (a.out/'report.json').write_text(json.dumps(dict(checks=checks,status='pass',scope='structural_fixture_only'),indent=2)+'\n')
    print(f'{len(checks)} custody checks passed')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('exe','fault','db','out'):p.add_argument('--'+k,type=pathlib.Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
