"""Exact original request preparation, actual pinned world; no donor execution.
The reference's donor call is intercepted before it runs. Owning subject and
memory admission are controlled fixtures, not a qualified native subject."""
import argparse, contextlib, ctypes as C, hashlib, json, pathlib, sqlite3, subprocess, sys, tempfile
from unittest.mock import patch
HERE=pathlib.Path(__file__).resolve().parent
P=C.c_void_p;S=C.c_char_p;I=C.c_int;L=C.c_int64
def dump(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def connect(path):
    db=sqlite3.connect(path);db.row_factory=sqlite3.Row;return db
class Store:
    def __init__(self,path):self.path=path
    def connect(self):return connect(self.path)
    def digest(self):return 'fixture-subject'
    def get_memory(self,mid):
        with contextlib.closing(self.connect()) as db:
            r=db.execute('SELECT * FROM memories WHERE id=?',(mid,)).fetchone();return dict(r) if r else None
    def meta(self,key):
        with contextlib.closing(self.connect()) as db:
            r=db.execute('SELECT value FROM meta WHERE key=?',(key,)).fetchone();return r[0] if r else None
class Captured(Exception):pass
def run(root,tower,lib):
    sys.path.insert(0,str(root))
    from doctor_lives import tower_phantasmagorium as original
    from doctor_lives.small_tower import SmallTowerSource,PIN
    from doctor_lives.store import SCHEMA
    for name,pin in [('tower_phantasmagorium.py','3a8745d6276d7b03e47f3cdaab4019fa4174595b'),('store.py','921391b1bd78a9bc5335d6dbf09050c293f41974')]:
        b=(root/'doctor_lives'/name).read_bytes();assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==pin
    with tempfile.TemporaryDirectory() as tmp:
        work=pathlib.Path(tmp);dbpath=work/'memory.sqlite';epoch='phanta_test';provider=SmallTowerSource(tower,work/'world.json');provider.initialize(epoch)
        with contextlib.closing(connect(dbpath)) as db:
            db.executescript(SCHEMA);db.execute("INSERT INTO meta VALUES('small-tower:world-binding-v1',?)",(dump({'epoch':epoch,'source':PIN}),));db.commit()
        store=Store(dbpath);prefix='virtual-world:small-tower:'+epoch+':';count=0;controls=0
        def memory(mid,tick,text,source,external=0,evidence='lived_runtime_memory'):
            with contextlib.closing(connect(dbpath)) as db:
                db.execute("INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,external,confidence,authored,base_salience,tags_json,source_event_id) VALUES(?,?,?,'experience',?,?,?,?,1,1,.4,'[]',?)",(mid,tick,tick,text,source,evidence,external,'evt_'+mid));db.commit()
        def invoke(args):
            before=dbpath.read_bytes();db=P();out=P()
            assert lib.sqlite3_open_v2(str(dbpath).encode(),C.byref(db),1,None)==0
            try:
                assert lib.sqlite3_exec(db,b'BEGIN',None,None,None)==0
                rc=lib.tower_phanta_request(db,*[v.encode() if isinstance(v,str) else v for v in args],C.byref(out))
                data=json.loads(C.string_at(out).decode()) if out.value else None
                assert (rc==0)==(data is not None)
                return rc,data
            finally:
                if out.value:lib.sqlite3_free(out)
                assert lib.sqlite3_close(db)==0
                assert dbpath.read_bytes()==before
        def compare(receipt,mid,files,nights):
            nonlocal count,controls
            state=dict(epoch=epoch,files=files,nights=nights,last_sleep_revision=0,last_read_revision=0)
            with contextlib.closing(connect(dbpath)) as db:
                db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(original.STATE,dump({'payload':state,'sha256':original._digest(state)})));db.commit()
            captured=[]
            def capture(archive,request):
                captured.append(request);raise Captured()
            with patch.object(original,'_require_subject'),patch.object(original,'verify_archive',return_value='unexecuted'),patch.object(original,'_run',side_effect=capture):
                try:original.sync_tower_phantasmagorium(store,provider,receipt,mid,'unexecuted')
                except Captured:pass
                else:raise AssertionError('Reference did not reach donor request')
            assert len(captured)==1
            source=prefix+'action:'+receipt.event_id
            digest=hashlib.sha256(source.encode()).hexdigest()
            args=[epoch,receipt.event_id,receipt.operation,receipt.first_person,mid,digest,dump(files),nights]
            rc,actual=invoke(args);assert rc==0 and actual==captured[0],(actual,captured[0]);count+=1
            for ix,value in [(0,'foreign'),(1,'L999-fake'),(2,'walk'),(3,'I imagined an event.'),(4,'absent'),(5,'bad-digest'),(6,'[]'),(7,-1)]:
                invalid=args.copy();invalid[ix]=value;assert invoke(invalid)==(-1,None);controls+=1
            return actual
        s=provider.snapshot()
        # Source observation is genuine; other fixture memories test selection only.
        memory('seen',1,provider.observe().first_person,prefix+'observation:'+s['revision'][:48])
        memory('foreign',2,'I witnessed a foreign event.','virtual-world:small-tower:foreign:observation:one')
        memory('imagined',3,'I dreamed an impossible scene.',prefix+'observation:imagined',1,'dreamed_not_lived')
        memory('unicode',4,'I saw '+('é🌙'*600),prefix+'observation:unicode')
        tick=10
        for ix,action in enumerate(['rest','move_library','read','move_bedchamber','sleep']):
            assert action in [o['key'] for o in s['offers']]
            after=s['cursor'];pid='phanta_policy_'+str(ix)
            provider.pulse({'id':'phanta_req_'+str(ix),'steps':1000,'revision':s['revision'],'choice':action,'policyRef':pid})
            s=provider.snapshot(after);j=0
            while s['busy'] and j<10:
                j+=1;provider.pulse({'id':f'phanta_continue_{ix}_{j}','steps':1000,'revision':s['revision'],'choice':None,'policyRef':None});s=provider.snapshot(after)
            assert not s['busy']
            for row in s['events']:
                r=provider.event_receipt(row);assert provider.verify_receipt(r)
                mid='memory_'+str(tick);memory(mid,tick,r.first_person,prefix+r.kind+':'+r.event_id);tick+=1
                if row['kind']=='completed' and row['policyRef']==pid and action in original.ELIGIBLE:
                    req=compare(r,mid,{'state.json':'e30='},2)
                    assert req['day']==3 and req['op']==('night' if action=='sleep' else 'fancy')
                    assert all('foreign event' not in cue and 'impossible scene' not in cue for cue in req['cues'])
        assert count==3
        print(json.dumps(dict(authentic_source_requests=count,reference_request_matches=count,refusal_controls=controls,donor_executed=False)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--tower',type=pathlib.Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        so=pathlib.Path(tmp)/'phanta.so'
        subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(HERE/'tower_phanta_request.c'),'-lsqlite3','-o',str(so)],check=True)
        lib=C.CDLL(str(so));lib.sqlite3_open_v2.argtypes=[S,C.POINTER(P),I,S];lib.sqlite3_exec.argtypes=[P,S,P,P,P];lib.sqlite3_close.argtypes=[P];lib.sqlite3_free.argtypes=[P]
        lib.tower_phanta_request.argtypes=[P,S,S,S,S,S,S,S,L,C.POINTER(P)];lib.tower_phanta_request.restype=I
        run(a.root.resolve(),a.tower.resolve(),lib)
