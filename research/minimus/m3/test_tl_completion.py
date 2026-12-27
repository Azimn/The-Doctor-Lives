"""Compare the native completion mutation with certified complete() on scratch canonical tables."""
import argparse, concurrent.futures, hashlib, json, os, pathlib, sqlite3, subprocess, sys, tempfile, threading
HERE=pathlib.Path(__file__).resolve().parent
PIN='7299a7ceed8e70cc1ae49170c25c9cb0573ed7f1'
SCHEMA="""PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS memories (
 id TEXT PRIMARY KEY, created_tick INTEGER NOT NULL, updated_tick INTEGER NOT NULL,
 kind TEXT NOT NULL, text TEXT NOT NULL, source TEXT NOT NULL,
 evidence_class TEXT NOT NULL, external INTEGER NOT NULL,
 confidence REAL NOT NULL, authored INTEGER NOT NULL,
 base_salience REAL NOT NULL, rehearsal_count INTEGER NOT NULL DEFAULT 0,
 last_rehearsed_tick INTEGER, tags_json TEXT NOT NULL,
 active INTEGER NOT NULL DEFAULT 1, source_event_id TEXT
);
CREATE TABLE IF NOT EXISTS commitments (
 id TEXT PRIMARY KEY, created_tick INTEGER NOT NULL, updated_tick INTEGER NOT NULL,
 description TEXT NOT NULL, status TEXT NOT NULL, due_tick INTEGER,
 importance REAL NOT NULL, actor TEXT, source TEXT NOT NULL, outcome TEXT
);
CREATE TABLE IF NOT EXISTS policy_decisions (
 id TEXT PRIMARY KEY, tick INTEGER NOT NULL, created_at TEXT NOT NULL,
 trigger TEXT NOT NULL, selected_action TEXT NOT NULL,
 base_action_scores_json TEXT NOT NULL DEFAULT '{}',
 state_pressure_json TEXT NOT NULL DEFAULT '{}',
 action_scores_json TEXT NOT NULL, candidate_record_ids_json TEXT NOT NULL,
 selected_record_ids_json TEXT NOT NULL, neural_tick INTEGER NOT NULL,
 neural_checkpoint_sha256 TEXT NOT NULL, policy_version TEXT NOT NULL
);"""
class Scratch:
    tick=50
    def set_meta(self,key,value,db):db.execute('INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)',(key,str(value)))

def verify(root):
    raw=(root/'doctor_lives/tower_prospective.py').read_bytes();assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==PIN

def connect(path):
    db=sqlite3.connect(path,timeout=10,isolation_level=None);db.row_factory=sqlite3.Row;db.execute('PRAGMA synchronous=FULL');return db

def setup(path,i,control=None):
    db=connect(path);db.executescript(SCHEMA);db.execute('BEGIN IMMEDIATE');store=Scratch();links=[];n=i%4;action='move_library' if i%11==0 else ['tea','read','preserve'][i%3]
    for j in range(3):
        pid=f'origin-{j}';rid='telos_prospective_'+pid;source='telos:native:tower-prospective:'+pid;target=action if not(j==1 and i%5==0) else 'sleep';room='library' if j==2 and i%7==0 else 'kitchen';status='open' if not(control=='closed' and j==1) else 'kept'
        if control=='source' and j==1:source+='-bad'
        db.execute('INSERT INTO commitments VALUES(?,?,?, ?,?,NULL,?,NULL,?,NULL)',(rid,1,1,'return to '+room,status,.6,source))
        if not(control=='missing' and j==1):store.set_meta('telos:tower-prospective:'+rid,json.dumps(dict(target=target,room=room,origin_policy_id=pid)),db)
        if j<n:links.append(rid)
    # Control fixtures have two eligible linked goals, so first mutation precedes error.
    audit={'prospective_goals':{'room':'kitchen','links':{action:links}}}
    db.execute('INSERT INTO policy_decisions(id,tick,created_at,trigger,selected_action,state_pressure_json,action_scores_json,candidate_record_ids_json,selected_record_ids_json,neural_tick,neural_checkpoint_sha256,policy_version) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',('policy',45,'fixed','noesis_world_affordance',action,json.dumps(audit),'{}','[]','[]',45,'a'*64,'v1'))
    db.execute('INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,external,confidence,authored,base_salience,tags_json,source_event_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',('memory',50,50,'action','I prepared tea beside the café window. 茶.','scratch','lived_runtime_memory',0,1.,1,.5,'[]','event'))
    if control=='sql':db.execute("CREATE TRIGGER bad_receipt BEFORE INSERT ON meta WHEN NEW.key LIKE 'telos:tower-prospective-completion:%' BEGIN SELECT RAISE(ABORT,'forced receipt failure'); END")
    db.commit();db.close();return dict(status='broken' if i%13==0 else 'kept',source_memory_id='memory',source_event_id='event',origin_policy_id='policy',commitment_id='immediate')

def dump(db):return {t:[tuple(row) for row in db.execute('SELECT * FROM '+t+' ORDER BY 1')] for t in ('meta','commitments','policy_decisions','memories')}
def read(path):
    db=connect(path);data=dump(db);assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';db.close();return data

def run(root,lib,work):
    sys.path.insert(0,str(root));from tl_completion_adapter import install,complete_native,ref
    reference=ref.complete;store=Scratch();closed=0;reopened=0
    def mutate(path,outcome,native,rollback=False):
        db=connect(path)
        if native:install(db,lib)
        db.execute('BEGIN IMMEDIATE')
        try:
            (complete_native if native else reference)(store,db,'policy',outcome);data=dump(db)
            if rollback:db.rollback()
            else:db.commit()
            return data
        except Exception:
            db.rollback();raise
        finally:db.close()
    for i in range(128):
        a=work/f'a{i}.db';b=work/f'b{i}.db';outcome=setup(a,i);assert setup(b,i)==outcome;assert read(a)==read(b)
        x=mutate(a,outcome,False);y=mutate(b,outcome,True);assert x==y and read(a)==read(b)==x;reopened+=1
        closed+=sum(row[4]=='kept' for row in x['commitments'])
    controls=0
    for mode in ['missing','source','closed','sql']:
        for native in (False,True):
            p=work/f'bad-{mode}-{native}.db';o=setup(p,2,mode);before=read(p)
            try:mutate(p,o,native)
            except (PermissionError,sqlite3.DatabaseError):pass
            else:raise AssertionError(mode)
            assert read(p)==before
        controls+=1
    p=work/'direct.db';o=setup(p,2);before=read(p);db=connect(p);install(db,lib)
    args=('telos_prospective_origin-0','telos:native:tower-prospective:origin-0',50,'x','{}')
    try:db.execute('SELECT minimus_telos_close(?,?,?,?,?)',args).fetchone()
    except sqlite3.DatabaseError:controls+=1
    else:raise AssertionError('autocommit accepted')
    db.execute('BEGIN IMMEDIATE')
    try:db.execute('SELECT minimus_telos_close(?,?,?,?,?)',args[:2]+(-1,)+args[3:]).fetchone()
    except sqlite3.DatabaseError:controls+=1
    else:raise AssertionError('invalid tick accepted')
    db.rollback();db.close();assert read(p)==before
    p=work/'crash.db';o=setup(p,2);before=read(p)
    child=subprocess.run([sys.executable,str(HERE/'test_tl_completion.py'),'--root',str(root),'--crash-db',str(p),'--lib',str(lib),'--outcome',json.dumps(o)])
    assert child.returncode==91 and read(p)==before
    after=mutate(p,o,True);assert read(p)==after
    try:mutate(p,o,True)
    except sqlite3.DatabaseError:pass
    else:raise AssertionError('retry accepted twice')
    assert read(p)==after
    p=work/'race.db';o=setup(p,2);gate=threading.Barrier(2)
    def compete():
        gate.wait()
        try:mutate(p,o,True);return 'committed'
        except sqlite3.DatabaseError:return 'rejected'
    with concurrent.futures.ThreadPoolExecutor(2) as ex:
        first=ex.submit(compete);second=ex.submit(compete);race=sorted([first.result(),second.result()])
    assert race==['committed','rejected'];assert read(p)==after
    return dict(pairs=128,reopen_pairs=reopened,goals_closed=closed,negative_controls=controls,crash_exit=91,crash_recovered=True,retry_rejected=True,race=race,sqlite=sqlite3.sqlite_version,library_bytes=lib.stat().st_size)

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',required=True,type=pathlib.Path);a.add_argument('--cc',default='gcc');a.add_argument('--output',type=pathlib.Path);a.add_argument('--crash-db',type=pathlib.Path);a.add_argument('--lib',type=pathlib.Path);a.add_argument('--outcome');args=a.parse_args();root=args.root.resolve();verify(root)
    if args.crash_db:
        sys.path.insert(0,str(root));from tl_completion_adapter import install,complete_native
        db=connect(args.crash_db);install(db,args.lib);db.execute('BEGIN IMMEDIATE');complete_native(Scratch(),db,'policy',json.loads(args.outcome));os._exit(91)
    with tempfile.TemporaryDirectory() as tmp:
        work=pathlib.Path(tmp);lib=work/'tl.so';flags=['-std=c99','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC'];subprocess.run([args.cc,*flags,str(HERE/'tl_completion.c'),'-o',str(lib)],check=True);result=run(root,lib,work);verify(root);result.update(compiler=subprocess.check_output([args.cc,'--version'],text=True).splitlines()[0],python=sys.version,flags=flags,pin=PIN);report=json.dumps(result,indent=2)+'\n';print(report,end='')
        if args.output:args.output.write_text(report)
