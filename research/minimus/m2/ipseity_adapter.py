"""Native atomic mutation of the original subject record; never an admission API."""
import contextlib,hashlib,inspect,pathlib,sqlite3,textwrap
from unittest.mock import patch
PINS={'tower_ipseity.py':'ccc6f4a00578034fe301dc1b09accad8896b795d','store.py':'2c502cfa66e37d3dff7010e1ef76e0d11f3b2e97'}
def load(db,lib):
    db.enable_load_extension(True)
    try:db.load_extension(str(lib.resolve()))
    finally:db.enable_load_extension(False)
@contextlib.contextmanager
def installed(lib,counts):
    from doctor_lives import tower_ipseity as ti,store
    for mod in (ti,store):
        p=pathlib.Path(mod.__file__);b=p.read_bytes()
        if hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()!=PINS[p.name]:raise RuntimeError('original subject/store source drift')
    src=textwrap.dedent(inspect.getsource(ti.TowerIpseity.record))
    needle='''    self.store.set_meta(key,_stable(entry),db)
    self.store.set_meta(HEAD,_stable({"sequence":entry["sequence"],"sha256":entry["sha256"]}),db)
    self.store.set_meta(TAIL,key,db)
    self.store.bump_state_version(db)'''
    if src.count(needle)!=1:raise RuntimeError('original mutation boundary drift')
    def mutate(db,key,entry,payload,previous):
        load(db,lib)
        try:
            rc=db.execute('SELECT minimus_ipseity_append(?,?,?,?,?)',(key,ti._stable(entry),ti._stable(payload),ti._stable(previous),ti._stable(dict(sequence=entry['sequence'],sha256=entry['sha256'])))).fetchone()[0]
        except sqlite3.Error as e:raise PermissionError('Native admission rejected; owning transaction must roll back') from e
        if rc!=1:raise PermissionError('Native admission did not commit to parent')
        counts['append']+=1
    ns=dict(vars(ti),_native_mutate=mutate)
    exec(compile(src.replace(needle,'    _native_mutate(db,key,entry,payload,previous)'),'<IP-N01 native original mutation>','exec'),ns)
    with patch.object(ti.TowerIpseity,'record',ns['record']):yield
