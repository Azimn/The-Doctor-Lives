"""Exercise native immediate Telos with a genuine original Tower outcome.
The policy and owning history rows are controlled fixtures, not native selection."""
import argparse, contextlib, ctypes as C, json, pathlib, sqlite3, subprocess, sys, tempfile
from hashlib import sha1
P=C.c_void_p; S=C.c_char_p; L=C.c_int64; I=C.c_int
HERE=pathlib.Path(__file__).resolve().parent
def dump(v):return json.dumps(v,sort_keys=True)
def enc(v):return v.encode() if isinstance(v,str) else v
def connect(p):
    db=sqlite3.connect(p);db.row_factory=sqlite3.Row;return db
class Store:
    def __init__(self,path):self.path=path
    def connect(self):return connect(self.path)
    @property
    def tick(self):
        with contextlib.closing(self.connect()) as db:return int(db.execute("SELECT value FROM meta WHERE key='tick'").fetchone()[0])
    def get_memory(self,mid):
        with contextlib.closing(self.connect()) as db:
            row=db.execute("SELECT * FROM memories WHERE id=?",(mid,)).fetchone();return dict(row) if row is not None else None
    def set_meta(self,key,value,db):db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)",(key,value))
    def bump_state_version(self,db):db.execute("UPDATE meta SET value=CAST(CAST(value AS INTEGER)+1 AS TEXT) WHERE key='state_version'")
    @contextlib.contextmanager
    def transaction(self):
        with contextlib.closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:yield db;db.commit()
            except BaseException:db.rollback();raise
def native(lib,path,op,args,rollback=False):
    db=P();assert lib.sqlite3_open_v2(enc(str(path)),C.byref(db),2,None)==0
    def sql(s):assert lib.sqlite3_exec(db,enc(s),None,None,None)==0,s
    try:
        sql("BEGIN IMMEDIATE");sql("UPDATE meta SET value=value WHERE key='tick'")
        rc=getattr(lib,'tt_'+op)(db,*map(enc,args))
        if rc==1 and op=='reconcile':sql("UPDATE meta SET value=CAST(CAST(value AS INTEGER)+1 AS TEXT) WHERE key='state_version'")
        sql("ROLLBACK" if rollback or rc<0 else "COMMIT")
        return rc
    finally:assert lib.sqlite3_close(db)==0
def snapshot(path):
    with contextlib.closing(connect(path)) as db:
        return {t:[(r[0],dump(json.loads(r[1]))) if t=='meta' and r[0].startswith('telos:tower-outcome:') else tuple(r)
                   for r in db.execute("SELECT * FROM "+t+" ORDER BY rowid")]
                for t in ('meta','commitments','policy_decisions','thoughts','memories')}
def run(root,tower,lib):
    sys.path.insert(0,str(root))
    from doctor_lives import tower_telos as ref
    from doctor_lives.small_tower import SmallTowerSource,PIN
    from doctor_lives.store import SCHEMA
    for name,pin in [('tower_telos.py','13d571bcbb6598adafec30ebfcf9e71149132098'),('tower_prospective.py','7299a7ceed8e70cc1ae49170c25c9cb0573ed7f1'),('store.py','921391b1bd78a9bc5335d6dbf09050c293f41974')]:
        raw=(root/'doctor_lives'/name).read_bytes();assert sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==pin
    with tempfile.TemporaryDirectory() as tmp:
        work=pathlib.Path(tmp);epoch='native-telos-test';p=SmallTowerSource(tower,work/'world.json');p.initialize(epoch);before=p.snapshot()
        offer=next(o for o in before['offers'] if o['key'].startswith('move_'));action=offer['key'];pid='policy_test_native';mid='memory_outcome'
        text='I intend to '+offer['text'][8:];paths=[work/'reference.sqlite',work/'native.sqlite'];a,b=paths
        for path in paths:
            with contextlib.closing(connect(path)) as db:
                db.executescript(SCHEMA);db.executemany("INSERT INTO meta(key,value) VALUES(?,?)",[('tick','100'),('state_version','41'),('small-tower:world-binding-v1',dump({'epoch':epoch,'source':PIN})),('ipseity:tower-history:decision:'+pid,dump({'phase':'decision','content':[{'text':text}]}))])
                db.execute("INSERT INTO policy_decisions(id,tick,created_at,trigger,selected_action,state_pressure_json,action_scores_json,candidate_record_ids_json,selected_record_ids_json,neural_tick,neural_checkpoint_sha256,policy_version) VALUES(?,100,'fixed','noesis_world_affordance',?,?, '{}','[]','[]',100,'fixed','fixed')",(pid,action,dump({'ipseity':{'required':True}})))
                db.execute("INSERT INTO thoughts(id,tick,text,trigger,generated_by,source_record_ids_json,action_tendencies_json) VALUES('thought_fixture',100,?,'noesis_world_affordance',?,'[]','{}')",(text,'noesis_world_affordance:'+pid));db.commit()
        def compare():assert snapshot(a)==snapshot(b)
        def reserve_ref():
            with Store(a).transaction() as db:return ref.reserve_intention(Store(a),db,{'policyRef':pid,'choice':action})
        old=snapshot(b)
        assert native(lib,b,'reserve',(pid,'wrong',100))==-1 and snapshot(b)==old
        assert native(lib,b,'reserve',(pid,action,100),rollback=True)==1 and snapshot(b)==old
        assert reserve_ref()=='telos_tower_'+pid
        assert native(lib,b,'reserve',(pid,action,100))==1;compare()
        reserve_ref();assert native(lib,b,'reserve',(pid,action,100))==0;compare()
        # Provider action occurs only after both reservations are durable.
        result=p.pulse({'id':'request_native_test','revision':before['revision'],'choice':action,'policyRef':pid,'steps':1000})
        current=p.snapshot(before['cursor']);i=0
        while current['busy'] and i<10:
            i+=1;p.pulse({'id':'continue_'+str(i),'revision':current['revision'],'choice':None,'policyRef':None,'steps':1000});current=p.snapshot(before['cursor'])
        row=next(r for r in current['events'] if r['kind']=='completed' and r['policyRef']==pid);receipt=p.event_receipt(row)
        assert p.verify_receipt(receipt) and row['operation']=='doctor_move'
        expected='virtual-world:small-tower:'+epoch+':action:'+receipt.event_id
        for path in paths:
            with contextlib.closing(connect(path)) as db:
                db.execute("UPDATE meta SET value='101' WHERE key='tick'")
                db.execute("INSERT INTO events(id,tick,created_at,kind,source,payload_json,evidence_class,external,confidence,parent_id) VALUES('event_fixture',101,?,'virtual_world_observation',?,?,'lived_runtime_memory',0,1,NULL)",
                           ("2026-01-01T00:00:00Z",expected,dump({"text":receipt.first_person})))
                db.execute("INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,external,confidence,authored,base_salience,tags_json,source_event_id) VALUES(?,101,101,'virtual_world_observation',?,?,'lived_runtime_memory',0,1,1,.8,'[]','event_fixture')",(mid,receipt.first_person,expected));db.commit()
        compare();args=(pid,row['kind'],row['operation'],epoch,receipt.event_id,mid,receipt.first_person,101)
        old=snapshot(b)
        for index,value in [(1,'action_failed'),(2,'read'),(3,'foreign'),(4,'L999-fake'),(5,'missing'),(6,'I invented an outcome.'),(7,102)]:
            bad=list(args);bad[index]=value;assert native(lib,b,'reconcile',bad)==-1 and snapshot(b)==old
        # A nonexistent intention is ignored by the original contract.
        assert native(lib,b,'reconcile',('unknown_policy',*args[1:]))==0 and snapshot(b)==old
        assert native(lib,b,'reconcile',args,rollback=True)==1 and snapshot(b)==old
        assert ref.reconcile_intention(Store(a),p,row,receipt,mid)['status']=='kept'
        assert native(lib,b,'reconcile',args)==1;compare()
        old=snapshot(b);assert native(lib,b,'reconcile',args)==0 and snapshot(b)==old;compare()
        assert native(lib,b,'reserve',(pid,action,101))==-1 and snapshot(b)==old
        print('Genuine original provider completion; matching immediate reservation, rollback, reopen, exact replay and 9 refusal/no-op controls; fixture policy and memory admission.')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--tower',type=pathlib.Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        so=pathlib.Path(tmp)/'telos.so'
        subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(HERE/'tower_telos_native.c'),str(HERE/'../m3/persistent/pf_telos.c'),'-lsqlite3','-o',str(so)],check=True)
        lib=C.CDLL(str(so));lib.sqlite3_open_v2.argtypes=[S,C.POINTER(P),I,S];lib.sqlite3_exec.argtypes=[P,S,P,P,P];lib.sqlite3_close.argtypes=[P];lib.tt_reserve.argtypes=[P,S,S,L];lib.tt_reconcile.argtypes=[P,S,S,S,S,S,S,S,L]
        run(a.root.resolve(),a.tower.resolve(),lib)
