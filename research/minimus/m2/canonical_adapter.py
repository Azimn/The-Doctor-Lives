"""IP-N02: native canonical mutations and volatile handoffs at original boundaries."""
import contextlib,ctypes as C,hashlib,inspect,json,pathlib,sqlite3,textwrap,weakref
from unittest.mock import patch
from ipseity_adapter import load
PINS={'tower_ipseity.py':'ccc6f4a00578034fe301dc1b09accad8896b795d','store.py':'2c502cfa66e37d3dff7010e1ef76e0d11f3b2e97','mnemosyne_pilot.py':'8e4de86b5cf8a44a063e735917227c07e4501f42','cognition.py':'8059d42b1e4baa2a5e472c01d976095658664d8a'}
def replace(src,old,new):
    if src.count(old)!=1:raise RuntimeError('original source drift: '+old)
    return src.replace(old,new)
def compiled(fn,src,**extra):
    ns=dict(fn.__globals__,**extra);exec(compile(src,'<IP-N02 pinned source boundary>','exec'),ns);return ns[fn.__name__]

def bind(lib):
    dll=C.CDLL(str(lib));P=C.c_void_p;I=C.c_int;S=C.c_size_t
    for name,args,rest in [('grants_new',[],P),('grants_free',[P],None),('grants_pending',[P],I),('grant_issue',[P,I,P,S],I),('grant_take',[P,I],P),('grant_drop',[P],None),('grant_clear',[P,I],None),('grant_matches',[P,P,S],I)]:
        f=getattr(dll,'minimus_'+name);f.argtypes=args;f.restype=rest
    return dll

@contextlib.contextmanager
def installed(lib,counts):
    from doctor_lives import tower_ipseity as ti,store,mnemosyne_pilot as mp,cognition as co
    for mod in (ti,store,mp,co):
        p=pathlib.Path(mod.__file__);b=p.read_bytes()
        if hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()!=PINS[p.name]:raise RuntimeError('source drift '+p.name)
    dll=bind(lib);slots=weakref.WeakKeyDictionary();allocated=[];taken=[]
    def slot(brain):
        if brain not in slots:
            ptr=dll.minimus_grants_new()
            if not ptr:raise MemoryError('native grant allocation failed')
            slots[brain]=ptr;allocated.append(ptr)
        return slots[brain]
    def pending(brain):return bool(dll.minimus_grants_pending(slot(brain)))
    def issue(brain,kind,expected):
        raw=ti._stable(expected).encode('utf8')
        if not dll.minimus_grant_issue(slot(brain),kind,raw,len(raw)):raise PermissionError('native grant issue rejected')
        counts['grant_issue']+=1
    def clear(brain,kind):dll.minimus_grant_clear(slot(brain),kind)
    def take(brain,kind):
        ptr=dll.minimus_grant_take(slot(brain),kind)
        if ptr:
            taken.append(ptr);counts['grant_take']+=1
        return ptr
    def matches(ptr,expected):
        if not ptr:return False
        raw=ti._stable(expected).encode('utf8')
        try:
            ok=bool(dll.minimus_grant_matches(ptr,raw,len(raw)));counts['grant_match']+=int(ok);return ok
        finally:
            taken.remove(ptr);dll.minimus_grant_drop(ptr)
    def clock(db,advance):
        load(db,lib)
        try:r=db.execute('SELECT minimus_clock(?)',(advance,)).fetchone()[0]
        except sqlite3.Error as e:raise PermissionError('native clock rejected; rollback parent') from e
        counts['clock' if advance else 'revision']+=1;return r
    def advance(self,conn):return clock(conn,1)
    def bump(self,conn):return clock(conn,0)
    def append(db,key,content,previous,phase,tick):
        load(db,lib)
        try:raw=db.execute('SELECT minimus_pack_append(?,?,?,?,?)',(key,phase,ti._stable(content),ti._stable(previous),tick)).fetchone()[0]
        except sqlite3.Error as e:raise PermissionError('native record rejected; rollback parent') from e
        counts['append']+=1;return json.loads(raw)
    def audit(db):
        # Native structural scan; retain original lexical authority on the same snapshot.
        own=not db.in_transaction
        if own:db.execute('BEGIN')
        try:
            load(db,lib)
            try:n=db.execute('SELECT minimus_history_audit()').fetchone()[0]
            except sqlite3.Error as e:raise PermissionError('native structural audit rejected') from e
            entries=[json.loads(row[0]) for row in db.execute("SELECT value FROM meta WHERE key LIKE ? ORDER BY json_extract(value,'$.sequence')",(ti.RECORD+'%',))]
            if len(entries)!=n:raise PermissionError('history snapshot mismatch')
            for entry in entries:
                for item in entry['content']:
                    if not ti._FIRST.match(item['text']) or ti.first_person_line(item['text'])!=item['text']:raise PermissionError('Non-subject content in history')
            counts['audit']+=1;counts['audit_entries']+=n;return entries
        finally:
            if own:db.rollback()
    record=ti.TowerIpseity.record;src=textwrap.dedent(inspect.getsource(record))
    src=replace(src,'grant=getattr(self.brain,"_pending_recollection_admission",None)\n        self.brain._pending_recollection_admission=None','grant=_take(self.brain,0)')
    src=replace(src,'grant is None or grant!=expected','not _matches(grant,expected)')
    start=src.index('    payload={"subject":"pretorius"');end=src.index('    return entry',start)+len('    return entry')
    src=src[:start]+'    return _append(db,key,content,previous,phase,self.store.tick if tick is None else tick)'+src[end:]
    patched_record=compiled(record,src,_take=take,_matches=matches,_append=append)
    reflect=mp.MnemosyneEndogenousPilot.reflect_selected_recollection;src=textwrap.dedent(inspect.getsource(reflect))
    src=replace(src,'(getattr(brain, "_pending_recollection_admission", None) is not None\n            or getattr(brain, "_pending_recollection_processing", None) is not None)','_pending(brain)')
    src=replace(src,'brain._pending_recollection_admission = (\n        key, "private_experience", content, brain.store.tick, brain.store.digest(), brain.neural.tick)','_issue(brain,0,(\n        key, "private_experience", content, brain.store.tick, brain.store.digest(), brain.neural.tick))')
    src=replace(src,'brain._pending_recollection_processing = (\n        admission["sha256"], brain.store.tick, brain.store.digest(), brain.neural.tick)','_issue(brain,1,(\n        admission["sha256"], brain.store.tick, brain.store.digest(), brain.neural.tick))')
    src=replace(src,'brain._pending_recollection_admission = None','_clear(brain,0)');src=replace(src,'brain._pending_recollection_processing = None','_clear(brain,1)')
    patched_reflect=compiled(reflect,src,_pending=pending,_issue=issue,_clear=clear)
    think=co.PretoriusBrain.think;src=textwrap.dedent(inspect.getsource(think))
    src=replace(src,'grant = getattr(self, "_pending_recollection_processing", None)\n        self._pending_recollection_processing = None','grant = _take(self,1)')
    src=replace(src,'grant is None or grant != (latest["sha256"], self.store.tick,\n                                             self.store.digest(), self.neural.tick)','not _matches(grant,(latest["sha256"], self.store.tick,\n                                             self.store.digest(), self.neural.tick))')
    patched_think=compiled(think,src,_take=take,_matches=matches)
    try:
        with patch.object(store.BrainStore,'advance_tick',advance),patch.object(store.BrainStore,'bump_state_version',bump),patch.object(ti,'verify_subject_history',audit),patch.object(ti.TowerIpseity,'record',patched_record),patch.object(mp.MnemosyneEndogenousPilot,'reflect_selected_recollection',patched_reflect),patch.object(co.PretoriusBrain,'think',patched_think):yield
    finally:
        for ptr in taken:dll.minimus_grant_drop(ptr)
        for ptr in allocated:dll.minimus_grants_free(ptr)
