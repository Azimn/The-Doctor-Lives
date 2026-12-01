"""PF-T01 disposable canonical-schema differential and restart tests."""
import argparse, ctypes as C, hashlib, json, pathlib, sqlite3, subprocess, sys, tempfile, contextlib
from unittest.mock import patch
HERE=pathlib.Path(__file__).resolve().parent
PIN={'tower_prospective.py':'7299a7ceed8e70cc1ae49170c25c9cb0573ed7f1','tower_telos.py':'13d571bcbb6598adafec30ebfcf9e71149132098'}
PREFIX='telos:native:tower-prospective:'
META='telos:tower-prospective:'
DONE='telos:tower-prospective-completion:'
def dump(x):return json.dumps(x,sort_keys=True)
def gid(pid):return 'telos_prospective_'+pid
def enc(x):return None if x is None else x.encode()
def connect(path):
    db=sqlite3.connect(path);db.row_factory=sqlite3.Row;return db
class Store:
    def __init__(self,path):self.path=path
    @property
    def tick(self):
        with contextlib.closing(connect(self.path)) as db:return int(db.execute("SELECT value FROM meta WHERE key='tick'").fetchone()[0])
    def set_meta(self,key,value,db):db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(key,str(value)))

def verify(root):
    for name,pin in PIN.items():
        b=(root/'doctor_lives'/name).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==pin,name
    schema=(root/'doctor_lives/store.py').read_text().split('SCHEMA = """')[1].split('"""')[0]
    h=2166136261
    for b in schema.encode():h=((h^b)*16777619)&0xffffffff
    assert len(schema)==9528 and h==0x9d657706
    return schema

def native(libpath,path,operation,args,mode='commit'):
    lib=C.CDLL(str(libpath));P=C.c_void_p;S=C.c_char_p;I=C.c_int
    lib.sqlite3_open_v2.argtypes=[S,C.POINTER(P),I,S];lib.sqlite3_close.argtypes=[P];lib.sqlite3_exec.argtypes=[P,S,P,P,P]
    lib.pf_reserve.argtypes=[P,S,S,S,S,S];lib.pf_complete.argtypes=[P,S,S]
    db=P();assert lib.sqlite3_open_v2(enc(str(path)),C.byref(db),2,None)==0
    def sql(s):assert lib.sqlite3_exec(db,enc(s),None,None,None)==0,s
    try:
        sql('PRAGMA foreign_keys=ON');sql('PRAGMA synchronous=FULL')
        if mode!='autocommit':sql('BEGIN IMMEDIATE')
        rc=getattr(lib,'pf_'+operation)(db,*map(enc,args))
        if mode=='crash':
            import os
            os._exit(71 if rc>=0 else 72)
        if mode!='autocommit':sql('ROLLBACK' if mode=='rollback' else 'COMMIT')
        return rc
    finally:assert lib.sqlite3_close(db)==0

def run(root,libpath,work,schema):
    sys.path.insert(0,str(root));from doctor_lives import tower_prospective as tp, store as source_store
    ref=work/'reference.sqlite';nat=work/'native.sqlite';paths=[ref,nat]
    comparisons=0;processes=0;controls=0;transitions=0
    for p in paths:
        with contextlib.closing(connect(p)) as db:
            db.executescript(schema);db.execute("INSERT INTO meta VALUES('tick','100'),('state_version','41')");db.commit()
    def both(sql,args=()):
        for p in paths:
            with contextlib.closing(connect(p)) as db:db.execute(sql,args);db.commit()
    def snapshot(path):
        result={}
        with contextlib.closing(connect(path)) as db:
            for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
                rows=[tuple(x) for x in db.execute('SELECT * FROM "'+table+'" ORDER BY rowid')]
                if table=='meta':rows=[(k,dump(json.loads(v)) if k.startswith(DONE) else v) for k,v in rows]
                result[table]=rows
        return result
    def compare():
        nonlocal comparisons
        a,b=snapshot(ref),snapshot(nat);assert a==b,[k for k in a if a[k]!=b[k]];comparisons+=1
    def memory(mid,text='I completed the remembered activity.'):
        both("INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,external,confidence,authored,base_salience,tags_json,source_event_id) VALUES(?,100,100,'experience',?,'virtual-world:small-tower:epoch:action:test','lived_runtime_memory',0,1,1,.8,'[]',?)",(mid,text,'evt_'+mid))
    def policy(pid,action,room,candidate=None,links=()):
        audit={'prospective_goals':{'room':room,'candidates':{action:candidate} if candidate else {},'links':{action:list(links)}}}
        both("INSERT INTO policy_decisions(id,tick,created_at,trigger,selected_action,state_pressure_json,action_scores_json,candidate_record_ids_json,selected_record_ids_json,neural_tick,neural_checkpoint_sha256,policy_version) VALUES(?,100,'fixed','noesis_world_affordance',?,?, '{}','[]','[]',100,'fixed','fixed')",(pid,action,dump(audit)))
    def reserve_args(pid,room,target,prior='prior',importance=.6):
        candidate=dict(target=target,room=room,epoch='epoch',prior_policy_id='previous',prior_memory_id=prior,description='original offer',importance=importance,appraisal=.15)
        action='move_'+room;policy(pid,action,'library',candidate)
        goal=dict(candidate,id=gid(pid),origin_policy_id=pid,description='return to '+room+' to '+target.replace('_',' '))
        return [pid,action,dump(goal),'thought_'+pid,dump([prior])]
    def result(pid,mid='done',status='kept'):
        return dict(commitment_id='telos_tower_'+pid,origin_policy_id=pid,status=status,source_memory_id=mid,source_event_id='evt_'+mid)
    def invoke(op,args,mode='commit',child=False):
        nonlocal processes
        if child or mode=='crash':
            processes+=1
            x=subprocess.run([sys.executable,str(HERE/'test_pf_telos.py'),'--worker',str(libpath),str(nat),op,mode,json.dumps(args)],capture_output=True,text=True)
            if mode=='crash':assert x.returncode==71,(x.returncode,x.stderr);return None
            assert x.returncode==0,x.stderr;return int(x.stdout)
        return native(libpath,nat,op,args,mode)
    def paired(op,args,expected,mode='commit',child=False):
        nonlocal controls,transitions
        before=snapshot(ref)
        try:
            with contextlib.closing(connect(ref)) as db:
                db.execute('BEGIN IMMEDIATE')
                if op=='reserve':
                    with patch.object(source_store,'new_id',return_value=args[3]):tp.reserve(Store(ref),db,{'policyRef':args[0],'choice':args[1]})
                else:tp.complete(Store(ref),db,args[0],json.loads(args[1]))
                if mode in ('rollback','crash'):db.rollback()
                else:db.commit()
            assert expected>=0,'reference unexpectedly succeeded'
        except (PermissionError,sqlite3.IntegrityError):
            assert expected<0,'reference unexpectedly rejected'
        rc=invoke(op,args,mode,child)
        if mode!='crash':assert rc==expected,(op,args,rc,expected)
        if expected<0 or mode in ('rollback','crash'):
            assert snapshot(ref)==before;controls+=1
        else:transitions+=1
        compare()
    memory('prior');memory('done','I completed the task.');memory('foreign','I imagined a task.');both("UPDATE memories SET evidence_class='imagined' WHERE id='foreign'")
    a=reserve_args('a','kitchen','tea');b=reserve_args('b','library','read');c=reserve_args('c','garden','tend');d=reserve_args('d','laboratory','work')
    paired('reserve',a,1,child=True);paired('reserve',b,1,child=True);paired('reserve',c,1,child=True);paired('reserve',d,-1,child=True)
    # A long interruption advances only the host clock/version, not the faculty.
    both("UPDATE meta SET value='1100' WHERE key='tick'");both("UPDATE meta SET value='42' WHERE key='state_version'");compare()
    # Prior active goals survive restart and unrelated work, including a kept movement and a failed target.
    for pid,action,room,links,status,n in [('travel','move_kitchen','library',[gid('a')],'kept',0),('other','work','laboratory',[],'kept',0),('failed','tea','kitchen',[gid('a')],'broken',0),('wrongroom','tea','library',[gid('a')],'kept',0),('wrongtask','read','kitchen',[gid('a')],'kept',0),('tea','tea','kitchen',[gid('a'),gid('b')],'kept',1)]:
        policy(pid,action,room,links=links);paired('complete',[pid,dump(result(pid,status=status))],n,child=True)
    # Duplicate completion rejected, freeing budget only for genuinely completed task.
    paired('complete',['tea',dump(result('tea'))],-1);paired('reserve',d,1,child=True)
    policy('read','read','library',links=[gid('b')]);paired('complete',['read',dump(result('read'))],1,mode='rollback');paired('complete',['read',dump(result('read'))],1,mode='crash');paired('complete',['read',dump(result('read'))],1,child=True)
    # A later missing goal causes all prior writes in the same batch to roll back.
    policy('badlink','tend','garden',links=[gid('c'),gid('missing')]);paired('complete',['badlink',dump(result('badlink'))],-1,child=True)
    policy('tend','tend','garden',links=[gid('c')]);paired('complete',['tend',dump(result('tend'))],1)
    policy('work','work','laboratory',links=[gid('d')]);paired('complete',['work',dump(result('work'))],1)
    # Restart/rollback at reservation too, then complete all 15 original activity types.
    for i,target in enumerate(sorted(tp.ACTIONS)):
        pid='r'+str(i);args=reserve_args(pid,'kitchen',target,importance=.45+i*.01)
        if i==0:
            paired('reserve',args,1,mode='crash');paired('reserve',args,1,mode='rollback')
        paired('reserve',args,1,child=(i==0));pid='c'+str(i);policy(pid,target,'kitchen',links=[gid(args[0])]);paired('complete',[pid,dump(result(pid))],1,child=(i==0))
    # Native-only stricter invalid-origin controls against a genuinely open goal.
    fresh=reserve_args('fresh','kitchen','tea');baseline=snapshot(nat)
    for op,args,mode in [('reserve',fresh,'autocommit'),('reserve',[fresh[0],'move_garden',*fresh[2:]],'commit'),('reserve',[fresh[0],fresh[1],fresh[2].replace('return to kitchen','return to garden'),*fresh[3:]],'commit'),('reserve',[*fresh[:4],dump(['wrong'])],'commit')]:
        assert invoke(op,args,mode)==-1;assert snapshot(nat)==baseline;controls+=1
    paired('reserve',fresh,1,child=True)
    policy('freshdone','tea','kitchen',links=[gid('fresh')]);baseline=snapshot(nat)
    invalid_outcomes=[dump(result('freshdone',mid='missing')),dump(result('freshdone',mid='foreign')),dump(dict(result('freshdone'),source_event_id='wrong')),dump(result('other')),'not json']
    for raw in invalid_outcomes:
        assert invoke('complete',['freshdone',raw])==-1;assert snapshot(nat)==baseline;controls+=1
    paired('complete',['freshdone',dump(result('freshdone'))],1,child=True)
    compare();verify(root)
    with contextlib.closing(connect(nat)) as db:assert db.execute("SELECT count(*) FROM commitments WHERE status='open'").fetchone()[0]==0
    return dict(comparisons=comparisons,transitions=transitions,controls=controls,child_processes=processes,activities=len(tp.ACTIONS),final_open=0,library_bytes=libpath.stat().st_size,sqlite_python=sqlite3.sqlite_version,reference_blobs=PIN,schema_fnv1a='9d657706')
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':
        _,_,lib,path,op,mode,args=sys.argv;print(native(pathlib.Path(lib),pathlib.Path(path),op,json.loads(args),mode));sys.exit(0)
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=pathlib.Path);p.add_argument('--cc',default='gcc');p.add_argument('--output',type=pathlib.Path);a=p.parse_args();root=a.root.resolve();schema=verify(root)
    with tempfile.TemporaryDirectory() as t:
        work=pathlib.Path(t);lib=work/'pf.so';flags=['-std=c99','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC'];subprocess.run([a.cc,*flags,str(HERE/'pf_telos.c'),'-lsqlite3','-o',str(lib)],check=True);r=run(root,lib,work,schema);r.update(compiler=subprocess.check_output([a.cc,'--version'],text=True).splitlines()[0],python=sys.version,flags=flags);report=json.dumps(r,indent=2)+'\n';print(report,end='');
        if a.output:a.output.write_text(report)
