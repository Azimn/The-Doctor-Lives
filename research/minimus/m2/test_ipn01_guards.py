"""Trusted SQL mutation and original host replay/grant controls on disposable state."""
import argparse,contextlib,hashlib,json,os,pathlib,shutil,sqlite3,subprocess,sys,tempfile
from types import SimpleNamespace
from ipseity_adapter import load,installed
HEAD='ipseity:tower-history-head:v1';TAIL='ipseity:tower-history-tail-key:v1';PREFIX='ipseity:tower-history:'
def stable(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def meta(db):return list(db.execute('SELECT key,value FROM meta ORDER BY key'))
def packet(db,*,subject='pretorius',previous=None,key=PREFIX+'ipn01-control',text='I consider this controlled observation.'):
    row=db.execute('SELECT value FROM meta WHERE key=?',(HEAD,)).fetchone();previous=previous or json.loads(row[0] if row else '{"sequence":0,"sha256":null}')
    payload=dict(subject=subject,sequence=previous['sequence']+1,previous_sha256=previous['sha256'],key=key,phase='private_experience',tick=0,content=[dict(organ='Affectus',text=text,mode='feeling',attribution='self_observed',source_refs=[],external=False)])
    h=hashlib.sha256(stable(payload).encode()).hexdigest();return [key,stable(dict(payload,sha256=h)),stable(payload),stable(previous),stable(dict(sequence=payload['sequence'],sha256=h))]
def append(db,args):return db.execute('SELECT minimus_ipseity_append(?,?,?,?,?)',args).fetchone()[0]
def connect(path,lib):
    db=sqlite3.connect(path);load(db,lib);return db
def crash(path,lib):
    db=connect(path,lib);db.execute('BEGIN IMMEDIATE');assert append(db,packet(db))==1;os._exit(91)
def run(root,frozen,lib):
    sys.path.insert(0,str(root));from doctor_lives.tower_ipseity import TowerIpseity,verify_subject_history
    from doctor_lives.store import BrainStore
    from doctor_lives.phenomenology import PhenomenalMode,SubjectiveSourceKind
    checks=[]
    def check(name,ok):assert ok,name;checks.append(name)
    def denied(name,db,args):
        try:append(db,args)
        except sqlite3.Error:checks.append(name)
        else:raise AssertionError(name)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=pathlib.Path(tmp);original=frozen/'state'/'brain.sqlite3';path=tmp/'brain.sqlite3';shutil.copyfile(original,path)
        with contextlib.closing(connect(path,lib)) as db:
            before=meta(db);args=packet(db);denied('no parent transaction',db,args)
            db.execute('BEGIN IMMEDIATE')
            for name,index,value in [('bad key',0,'wrong'),('malformed JSON',1,'{'),('mismatched payload',2,'{}'),('stale head',3,'{"sequence":0,"sha256":null}'),('wrong successor',4,'{}'),('NUL key',0,args[0]+'\x00')]:
                bad=args.copy();bad[index]=value;denied(name,db,bad);assert meta(db)==before
            denied('wrong subject with valid digest',db,packet(db,subject='other'))
            bad=args.copy();e=json.loads(bad[1]);e['sha256']='0'*64;bad[1]=stable(e);denied('wrong SHA256',db,bad)
            db.execute('DELETE FROM meta WHERE key=?',(TAIL,));denied('missing tail on nonempty history',db,args);db.rollback();assert meta(db)==before
            db.execute('BEGIN IMMEDIATE');db.execute("CREATE TEMP TRIGGER deny_revision BEFORE INSERT ON meta WHEN NEW.key='state_version' BEGIN SELECT RAISE(ABORT,'forced revision failure'); END");denied('write trigger failure',db,args);db.rollback();check('parent rollback after trigger',meta(db)==before)
            db.execute('BEGIN IMMEDIATE');check('native write succeeds',append(db,args)==1);denied('duplicate native append',db,args);db.rollback();check('rollback of successful append',meta(db)==before)
        p=subprocess.run([sys.executable,__file__,'--crash',str(path),'--lib',str(lib)],capture_output=True);check('crash after append before commit',p.returncode==91)
        with contextlib.closing(connect(path,lib)) as db:
            check('cold crash recovery exact',meta(db)==before);db.execute('BEGIN IMMEDIATE');check('cold retry succeeds',append(db,packet(db,text='I consider café and α.'))==1);db.commit();db.row_factory=sqlite3.Row;check('cold chain audit Unicode',bool(verify_subject_history(db)));check('integrity',db.execute('pragma integrity_check').fetchone()[0]=='ok')
        # Genuine original record function remains responsible for grant and replay.
        store=BrainStore(path);brain=SimpleNamespace(store=store,neural=SimpleNamespace(tick=0));subject=TowerIpseity(brain);counts=dict(append=0)
        with installed(lib,counts):
            event=subject.event('Affectus','I consider my next observation.',PhenomenalMode.FEELING,attribution=SubjectiveSourceKind.SELF_OBSERVED)
            with store.transaction() as db:
                e=subject.record(db,'ipn01-host-control',(event,),phase='private_experience');assert subject.record(db,'ipn01-host-control',(event,),phase='private_experience')==e
            check('host exact replay bypasses native duplicate write',counts['append']==1)
            try:
                with store.transaction() as db:subject.record(db,'recollection:ipn01-ungranted',(event,),phase='private_experience')
            except PermissionError:checks.append('ungranted recollection rejected before native call')
            else:raise AssertionError('missing recollection grant accepted')
            check('grant rejection has no native mutation',counts['append']==1)
        # Empty genesis on a minimal canonical metadata table, no claimed subject source.
        with contextlib.closing(connect(tmp/'genesis.sqlite3',lib)) as db:
            db.execute('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)');db.execute('BEGIN IMMEDIATE');check('empty genesis append',append(db,packet(db))==1);db.commit();db.row_factory=sqlite3.Row;check('genesis chain verifies',len(verify_subject_history(db))==1)
    return dict(passed=len(checks),checks=checks)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path);p.add_argument('--frozen',type=pathlib.Path);p.add_argument('--lib',type=pathlib.Path,required=True);p.add_argument('--crash',type=pathlib.Path);a=p.parse_args()
    if a.crash:crash(a.crash,a.lib)
    else:print(json.dumps(run(a.root,a.frozen,a.lib),indent=2))
