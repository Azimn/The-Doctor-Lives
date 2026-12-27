"""Actual original quiet heartbeat vs native waking lifecycle, cold processes."""
import argparse,contextlib,hashlib,json,os,pathlib,shutil,sqlite3,subprocess,sys
import numpy as np
from test_rt_n01 import blob,canonical,decode,files,sha,snapshot
HERE=pathlib.Path(__file__).resolve()
COG='8059d42b1e4baa2a5e472c01d976095658664d8a';STORE='2c502cfa66e37d3dff7010e1ef76e0d11f3b2e97'
def worker(root,state):
    sys.path.insert(0,str(root));from doctor_lives.cognition import PretoriusBrain
    assert blob(root/'doctor_lives/cognition.py')==COG and blob(root/'doctor_lives/store.py')==STORE
    brain=PretoriusBrain(state);r=brain.heartbeat(1);assert r['thoughts']==[];return r
def read_needs(db):
    with contextlib.closing(sqlite3.connect(db)) as c:return c.execute('SELECT key,actual,felt,last_tick FROM needs ORDER BY key').fetchall()
def dump(db):
    return canonical(db),snapshot(db)
def run(a):
    assert __debug__;a.out.mkdir();original=files(a.state);sys.path.insert(0,str(a.root));from doctor_lives.neural import PretoriusRecurrentSubstrate
    from doctor_lives.tower_ipseity import verify_subject_history
    base=a.fixture/'frozen.sqlite3';pack=a.fixture/'start.minp';ops=a.fixture/'first.mint';source=sha(base.read_bytes());initial=pack.read_bytes();meta,nt,arrays=decode(initial);env={**os.environ,'PATH':'/nonexistent'};env.pop('MINIMUS_RT_FAULT',None)
    checks=[];pairs=[]
    def check(n,x):assert x,n;checks.append(n)
    def call(*args,code=0,fault=None,binary=False):
        e=dict(env);exe=a.fault if fault else a.exe
        if fault:e['MINIMUS_RT_FAULT']=fault
        p=subprocess.run([str(exe),*map(str,args)],env=e,capture_output=True,timeout=30);assert p.returncode==code,(args,p.returncode,p.stderr.decode());return p.stdout if binary else json.loads(p.stdout) if code==0 else p.stderr.decode()
    def init(name,origin=base):p=a.out/(name+'.sqlite3');call('init',p,origin,pack,sha(initial));return p
    def inspect(db):return call('inspect',db)
    def heartbeat(db,id,wake,**kw):return call('heartbeat',db,id,wake,**kw)
    def original_run(state):
        p=subprocess.run([sys.executable,str(HERE),'--worker','--root',str(a.root),'--state',str(state)],capture_output=True,text=True,timeout=60);assert p.returncode==0,p.stderr;return json.loads(p.stdout)
    native=init('native');ref=a.out/'reference';shutil.copytree(a.state,ref);wake=inspect(native)['waking_tick'];rev=inspect(native)['state_revision'];assert canonical(ref/'brain.sqlite3')==canonical(base)
    for i in range(4):
        rr=original_run(ref);r=heartbeat(native,'wake-'+str(i),wake+i);reference=ref/'brain.sqlite3';ns=inspect(native);needs=read_needs(native);rn=read_needs(reference);errors=[abs(x[j]-y[j]) for x,y in zip(needs,rn) for j in (1,2)]
        check('original heartbeat '+str(i+1)+' exact full canonical tables',canonical(native)==canonical(reference));check('original heartbeat '+str(i+1)+' exact needs and clocks',needs==rn and max(errors)==0. and rr['tick']==r['waking_tick']==ns['waking_tick']==wake+i+1 and ns['state_revision']==rev+i+1);check('original heartbeat '+str(i+1)+' no new neural steps/history',ns['neural_tick']==nt and ns['structural_history_entries']==33 and call('export',native,binary=True)==initial)
        net=PretoriusRecurrentSubstrate.load(ref/'pretorius_recurrent.npz');check('original unchanged recurrent arrays '+str(i+1),net.tick==nt and np.array_equal(net.v,arrays['v']) and np.array_equal(net.rate,arrays['rate']) and np.array_equal(net.W.data,arrays['w']) and np.array_equal(net.motor_w.reshape(-1),arrays['mw']) and np.array_equal(net.eligibility,arrays['elig']));pairs.append(dict(index=i+1,reference=rr,native=r,needs=needs,canonical_sha256=canonical(native),max_needs_error=max(errors)))
    old=dump(native);r=heartbeat(native,'wake-0',wake);check('historical heartbeat replay does not advance time',r['replayed'] and r['waking_tick']==wake+1 and dump(native)==old);heartbeat(native,'wake-0',wake+1,code=2);heartbeat(native,'stale',wake,code=2);check('changed heartbeat and stale expected time rejected',dump(native)==old)
    # Mixed command types share one request ledger, no duplicate neural checkpoint authority.
    advance=call('advance',native,'latent',nt,ops);s=inspect(native);check('native latent replay after waking continues full neural state',s['neural_tick']==nt+8 and s['waking_tick']==wake+4 and s['requests']==5 and advance['neural_tick']==nt+8);before_mix=dump(native);heartbeat(native,'latent',wake+4,code=2);call('advance',native,'wake-0',nt,ops,code=2);check('request IDs cannot cross operation domains',dump(native)==before_mix);r=heartbeat(native,'wake-4',wake+4);check('waking after native replay preserves latest neural state',r['neural_tick']==nt+8 and r['checkpoint_sha256']==s['checkpoint_sha256'] and inspect(native)['requests']==6)
    # Actual reference condition semantics; controlled changes before import, never to originals.
    def modified(name,sql,params=()):
        p=a.out/(name+'-source.sqlite3');shutil.copyfile(base,p)
        with sqlite3.connect(p) as db:db.execute(sql,params)
        return p
    concern=modified('concern',"INSERT INTO concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,actor,source) VALUES('rtn02-c',?,?,'I consider the unfinished matter.','open',.5,.5,NULL,'research-control')",(wake,wake));
    for label,sql in [('overdue',"UPDATE commitments SET status='overdue' WHERE id=(SELECT id FROM commitments LIMIT 1)"),('new-due',f"UPDATE commitments SET status='open',due_tick={wake} WHERE id=(SELECT id FROM commitments LIMIT 1)")]:
        db=init(label,modified(label,sql));before=dump(db);err=heartbeat(db,'blocked',wake,code=2);check(label+' requires original deliberation, no time mutation','requires original deliberation' in err and dump(db)==before)
    db=init('concern',concern);before=dump(db);err=heartbeat(db,'blocked',wake,code=2);check('open concern requires original deliberation, no mutation','requires original deliberation' in err and dump(db)==before)
    source_equal=modified('due-equal',f"UPDATE commitments SET status='open',due_tick={wake+1} WHERE id=(SELECT id FROM commitments LIMIT 1)");db=init('due-equal',source_equal);heartbeat(db,'equal',wake);before=dump(db);err=heartbeat(db,'next',wake+1,code=2);check('due equal next is quiet; strictly past due blocks','requires original deliberation' in err and dump(db)==before)
    bad=modified('invalid-need',"UPDATE needs SET actual='NaN' WHERE key='fatigue'");db=init('invalid-need',bad);before=dump(db);heartbeat(db,'invalid',wake,code=2);check('malformed need rolls back clock and journal',dump(db)==before)
    for fault in ('heartbeat-mutated','heartbeat-recorded','heartbeat-committed'):
        db=init(fault);before=dump(db);heartbeat(db,'fault',wake,fault=fault,code=91)
        if fault=='heartbeat-committed':check('cold after committed heartbeat sees one advance',inspect(db)['waking_tick']==wake+1)
        else:check('cold rollback '+fault,dump(db)==before and inspect(db)['waking_tick']==wake)
        r=heartbeat(db,'fault',wake);check('heartbeat retry '+fault,r['replayed']==(fault=='heartbeat-committed') and inspect(db)['waking_tick']==wake+1 and inspect(db)['requests']==1 and call('export',db,binary=True)==initial)
    db=init('race');cmd=lambda i:[str(a.exe),'heartbeat',str(db),i,str(wake)];ps=[subprocess.Popen(cmd(i),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE) for i in ('one','two')];[p.communicate(timeout=30) for p in ps];check('two waking writers one winner',sorted(p.returncode for p in ps)==[0,2] and inspect(db)['requests']==1 and inspect(db)['waking_tick']==wake+1)
    check('source files unchanged',files(a.state)==original and sha(base.read_bytes())==source);report=dict(status='pass',passed=len(checks),checks=checks,pairs=pairs,initial_waking_tick=wake,initial_neural_tick=nt,final_paired_waking_tick=wake+4,final_paired_revision=rev+4,final_paired_neural_tick=nt,original_reference_pins=[COG,STORE],max_needs_error=0.,scope='quiet heartbeat only; open concern or overdue thought fails closed');(a.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('checks','pairs')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','state','fixture','exe','fault','out'):p.add_argument('--'+k,type=pathlib.Path)
    p.add_argument('--worker',action='store_true');a=p.parse_args()
    for k,v in vars(a).items():
        if isinstance(v,pathlib.Path):setattr(a,k,v.resolve())
    if a.worker:print(json.dumps(worker(a.root,a.state)))
    else:run(a)
