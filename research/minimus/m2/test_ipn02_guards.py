"""IP-N02 native-only boundaries and actual-host impairment controls."""
import argparse,contextlib,hashlib,json,os,pathlib,shutil,sqlite3,subprocess,sys,tempfile
from collections import Counter
import canonical_adapter as adapter
from ipseity_adapter import load
HEAD='ipseity:tower-history-head:v1';TAIL='ipseity:tower-history-tail-key:v1';PREFIX='ipseity:tower-history:'

def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def meta(db):return [tuple(r) for r in db.execute('SELECT rowid,key,value FROM meta ORDER BY rowid')]
def clock(db,n):return db.execute('SELECT minimus_clock(?)',(n,)).fetchone()[0]
def audit(db):return db.execute('SELECT minimus_history_audit()').fetchone()[0]
def connect(path,lib):
    db=sqlite3.connect(path);db.row_factory=sqlite3.Row;load(db,lib);return db

def pack(db,key,text,*,phase='private_experience',tick=0):
    row=db.execute('SELECT value FROM meta WHERE key=?',(HEAD,)).fetchone();head=json.loads(row[0]) if row else dict(sequence=0,sha256=None)
    content=[dict(organ='Affectus',mode='feeling',attribution='self_observed',text=text,source_refs=[],external=False)]
    raw=db.execute('SELECT minimus_pack_append(?,?,?,?,?)',(key,phase,stable(content),stable(head),tick)).fetchone()[0]
    payload=dict(content=content,key=key,phase=phase,previous_sha256=head['sha256'],sequence=head['sequence']+1,subject='pretorius',tick=tick)
    expected=stable(dict(payload,sha256=hashlib.sha256(stable(payload).encode()).hexdigest()))
    assert raw==expected,(raw,expected);return raw

def crash(path,lib):
    db=connect(path,lib);db.execute('BEGIN IMMEDIATE');clock(db,1);pack(db,PREFIX+'crash','I consider a controlled observation.');os._exit(91)

def fresh_grants(lib):
    dll=adapter.bind(lib);g=dll.minimus_grants_new();assert g and not dll.minimus_grants_pending(g) and not dll.minimus_grant_take(g,0) and not dll.minimus_grant_take(g,1);dll.minimus_grants_free(g)

def run(a):
    sys.path.insert(0,str(a.root));from doctor_lives.tower_ipseity import TowerIpseity,verify_subject_history
    from doctor_lives.store import BrainStore
    from doctor_lives.phenomenology import PhenomenalMode,SubjectiveSourceKind
    from types import SimpleNamespace
    checks=[]
    def check(name,x):assert x,name;checks.append(name)
    def denied(name,fn):
        try:fn()
        except (sqlite3.Error,PermissionError,ValueError,KeyError):checks.append(name)
        else:raise AssertionError(name)
    before_hash=hashlib.sha256(a.frozen.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp);path=tmp/'brain.sqlite3';shutil.copyfile(a.frozen,path)
        with contextlib.closing(connect(path,a.lib)) as db:
            original=meta(db);n=audit(db);check('authentic structural history matches original',n==len(verify_subject_history(db)))
            denied('clock requires parent transaction',lambda:clock(db,1));denied('pack requires parent transaction',lambda:pack(db,PREFIX+'no-parent','I consider a thought.'))
            db.execute('BEGIN IMMEDIATE');t=int(db.execute("SELECT value FROM meta WHERE key='tick'").fetchone()[0]);v=int(db.execute("SELECT value FROM meta WHERE key='state_version'").fetchone()[0]);check('revision increments independently',clock(db,0)==v+1 and int(db.execute("SELECT value FROM meta WHERE key='tick'").fetchone()[0])==t);check('clock increments tick and revision',clock(db,1)==t+1 and int(db.execute("SELECT value FROM meta WHERE key='state_version'").fetchone()[0])==v+2)
            for mode in (-1,2,2**32,'1',1.0,None):denied('invalid clock mode '+repr(mode),lambda:clock(db,mode))
            db.rollback();check('clock parent rollback exact',meta(db)==original)
            for key,value in [('tick','-1'),('tick','01'),('tick','9223372036854775807'),('state_version','9223372036854775807'),('state_version','NaN')]:
                db.execute('BEGIN IMMEDIATE');db.execute('UPDATE meta SET value=? WHERE key=?',(value,key));snap=meta(db);denied('invalid '+key+' '+value,lambda:clock(db,1));check('rejected clock no write '+key+' '+value,meta(db)==snap);db.rollback()
            db.execute('BEGIN IMMEDIATE');db.execute("CREATE TEMP TRIGGER fail_revision BEFORE INSERT ON meta WHEN NEW.key='state_version' BEGIN SELECT RAISE(ABORT,'controlled failure'); END");denied('atomic clock trigger failure',lambda:clock(db,1));db.rollback();check('clock trigger rollback exact',meta(db)==original)
            db.execute('BEGIN IMMEDIATE');pack(db,PREFIX+'unicode','I consider café, α, and “a thought”.\nI remember it.');check('native canonical Unicode construction and structural audit',audit(db)==n+1);denied('duplicate native construction',lambda:pack(db,PREFIX+'unicode','I consider café.'));db.rollback();check('native append rollback exact',meta(db)==original)
            for key,value in [(HEAD,'{"sequence":0,"sha256":null}'),(TAIL,PREFIX+'missing')]:
                db.execute('BEGIN IMMEDIATE');db.execute('UPDATE meta SET value=? WHERE key=?',(value,key));denied('audit rejects '+key,lambda:audit(db));db.rollback()
            db.execute('BEGIN IMMEDIATE');db.execute('DELETE FROM meta WHERE key=?',(TAIL,));check('legacy missing-tail read-only audit',audit(db)==n);denied('legacy missing-tail append fails closed',lambda:pack(db,PREFIX+'legacy','I consider a thought.'));db.rollback()
            key=db.execute('SELECT key FROM meta WHERE key LIKE ? ORDER BY rowid LIMIT 1',(PREFIX+'%',)).fetchone()[0]
            for replacement in ('{}','{',None):
                db.execute('BEGIN IMMEDIATE')
                if replacement is None:db.execute('DELETE FROM meta WHERE key=?',(key,))
                else:db.execute('UPDATE meta SET value=? WHERE key=?',(replacement,key))
                denied('audit rejects damaged entry '+str(replacement),lambda:audit(db));db.rollback()
            db.execute('BEGIN IMMEDIATE');raw=db.execute('SELECT value FROM meta WHERE key=?',(key,)).fetchone()[0];db.execute('UPDATE meta SET value=? WHERE key=?',(raw.replace('"subject":"pretorius"','"subject":"another"'),key));denied('audit rejects changed subject',lambda:audit(db));db.rollback()
            # A valid digest is not linguistic or source authority; native CLI says so explicitly.
            db.execute('BEGIN IMMEDIATE');pack(db,PREFIX+'non-subject','This is not first-person experience.');check('structural verification deliberately does not authorize text',audit(db)==n+1);denied('original lexical boundary rejects structural-only record',lambda:verify_subject_history(db));db.rollback()
        p=subprocess.run([sys.executable,__file__,'--crash',str(path),'--lib',str(a.lib)],capture_output=True);check('native clock and history exit before commit',p.returncode==91)
        with contextlib.closing(connect(path,a.lib)) as db:
            check('exact cold recovery of both mutations',meta(db)==original);db.execute('BEGIN IMMEDIATE');clock(db,1);pack(db,PREFIX+'retry','I consider a controlled observation.');db.commit();check('cold retry committed',audit(db)==n+1);check('database integrity',db.execute('PRAGMA integrity_check').fetchone()[0]=='ok')
        # Process-local grants, exact byte comparison and separation. No persisted credential.
        dll=adapter.bind(a.lib);g=dll.minimus_grants_new();other=dll.minimus_grants_new();payload=b'["recall:1",7,"digest",9]'
        try:
            check('empty grant slots',not dll.minimus_grants_pending(g));check('issue exact admission grant',dll.minimus_grant_issue(g,0,payload,len(payload))==1);check('reject second concurrent grant',not dll.minimus_grant_issue(g,1,payload,len(payload)));check('wrong slot cannot consume',not dll.minimus_grant_take(g,1));check('another subject context cannot consume',not dll.minimus_grant_take(other,0));tok=dll.minimus_grant_take(g,0);check('consume detaches original grant',tok and not dll.minimus_grants_pending(g));check('mismatched state rejected',not dll.minimus_grant_matches(tok,b'wrong',5));dll.minimus_grant_drop(tok);check('consumed grant unavailable for retry',not dll.minimus_grant_take(g,0));check('issue separate processing grant',dll.minimus_grant_issue(g,1,payload,len(payload))==1);tok=dll.minimus_grant_take(g,1);check('exact processing grant accepted',dll.minimus_grant_matches(tok,payload,len(payload))==1);dll.minimus_grant_drop(tok);check('processing cannot replay',not dll.minimus_grant_take(g,1));check('oversized grant rejected',not dll.minimus_grant_issue(g,0,b'x',1048577));check('new live grant',dll.minimus_grant_issue(g,0,payload,len(payload))==1)
            p=subprocess.run([sys.executable,__file__,'--fresh-grants','--lib',str(a.lib)],capture_output=True);check('fresh process contains no grant',p.returncode==0)
            dll.minimus_grant_clear(g,0);check('explicit grant cancellation',not dll.minimus_grants_pending(g))
        finally:dll.minimus_grants_free(g);dll.minimus_grants_free(other)
        # Original host record cannot use a fabricated Python-side pending tuple.
        store=BrainStore(path);brain=SimpleNamespace(store=store,neural=SimpleNamespace(tick=0));counts=Counter()
        # SimpleNamespace is unhashable/non-weakrefable, so use actual minimal holder.
        class Holder:pass
        brain=Holder();brain.store=store;brain.neural=SimpleNamespace(tick=0);subject=TowerIpseity(brain)
        with adapter.installed(a.lib,counts):
            text='I recall a controlled thought.';event=subject.event('Mnemosyne',text,PhenomenalMode.RECOLLECTION,attribution=SubjectiveSourceKind.SELF_OBSERVED)
            brain._pending_recollection_admission=('recollection:forged','private_experience',[dict(organ='Mnemosyne',text=text,mode='recollection',attribution='self_observed',source_refs=[],external=False)],store.tick,store.digest(),0)
            def forge():
                with store.transaction() as db:subject.record(db,'recollection:forged',(event,),phase='private_experience')
            denied('raw Python pending tuple cannot authorize native admission',forge);check('no native append after forgery',counts['append']==0)
            event=subject.event('Affectus','I consider my next observation.',PhenomenalMode.FEELING,attribution=SubjectiveSourceKind.SELF_OBSERVED)
            with store.transaction() as db:
                e=subject.record(db,'ipn02-replay',(event,),phase='private_experience');assert subject.record(db,'ipn02-replay',(event,),phase='private_experience')==e
            check('original exact replay bypasses new mutation',counts['append']==1)
        check('source checkpoint unchanged',hashlib.sha256(a.frozen.read_bytes()).hexdigest()==before_hash)
    return dict(passed=len(checks),checks=checks,scope='native storage/grants and original record boundary; no full source or linguistic port')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path);p.add_argument('--frozen',type=pathlib.Path);p.add_argument('--lib',type=pathlib.Path,required=True);p.add_argument('--crash',type=pathlib.Path);p.add_argument('--fresh-grants',action='store_true');a=p.parse_args();a.lib=a.lib.resolve()
    if a.crash:crash(a.crash,a.lib)
    elif a.fresh_grants:fresh_grants(a.lib)
    else:print(json.dumps(run(a),indent=2))
