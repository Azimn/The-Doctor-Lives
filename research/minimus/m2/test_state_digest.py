"""IP-N03 serializer, snapshot and standalone C99 controls."""
import argparse,ctypes as C,hashlib,json,math,os,pathlib,random,sqlite3,struct,subprocess,sys,tempfile
from contextlib import closing
from ipseity_adapter import load
TABLES='meta events memories relationships relationship_events concerns concern_events commitments self_model thoughts policy_decisions associations needs action_values sleep_fragments archive memory_provenance memory_classifications canon_authority synthesis_admissions conflict_resolutions source_custody withheld_claims reference_material history_nodes history_edges'.split()

def oracle(db):
    db.row_factory=sqlite3.Row;h=hashlib.sha256()
    for t in TABLES:
        for row in db.execute(f'SELECT * FROM {t} ORDER BY rowid'):
            h.update(t.encode());h.update(json.dumps(dict(row),sort_keys=True,default=str).encode())
    return h.hexdigest()

def run(a):
    dll=C.CDLL(str(a.lib));fn=dll.minimus_test_double;fn.argtypes=[C.c_double,C.c_char_p];fn.restype=C.c_int;b=C.create_string_buffer(64)
    rng=random.Random(42);powers=[math.ldexp(1.,n) for n in range(-1074,1024)];values=powers+[math.nextafter(x,math.inf) for x in powers]+[math.nextafter(x,0) for x in powers]
    values+=[-x for x in values];values+=[struct.unpack('<d',rng.getrandbits(64).to_bytes(8,'little'))[0] for _ in range(200000)];values += [-0.,0.,math.inf,-math.inf,math.nan]
    for x in values:assert fn(x,b) and b.value.decode()==json.dumps(x),(x,b.value,json.dumps(x))
    checks=[]
    def check(name,ok):assert ok,name;checks.append(name)
    def rejected(name,fn):
        try:fn()
        except sqlite3.Error:checks.append(name)
        else:raise AssertionError(name)
    def native(db):return db.execute('SELECT minimus_state_digest()').fetchone()[0]
    def cli(p):return subprocess.run([str(a.exe),str(p)],env={'PATH':'/nonexistent'},capture_output=True,text=True)
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)/'fixture.db'
        with closing(sqlite3.connect(p)) as db:
            load(db,a.lib);db.execute('PRAGMA journal_mode=WAL')
            for t in TABLES:db.execute(f'CREATE TABLE {t}(z, a, "é", "😀")')
            db.commit();rejected('requires caller snapshot',lambda:native(db));db.execute('BEGIN');check('empty canonical tables',native(db)==oracle(db)==hashlib.sha256(b'').hexdigest());db.rollback()
            strings=['', ''.join(chr(x) for x in range(128)), 'café α 𐀀 😀 雪', 'quote " backslash \\ \x00 end', '\u2028\u2029\uffff\U0010ffff'];blobs=[b'',bytes(range(256)),b"a'b",b'a"b',b"a'\"b",b'\x00\t\n\r\\']
            for i,t in enumerate(TABLES):
                for j in range(12):db.execute(f'INSERT INTO {t} VALUES(?,?,?,?)',(strings[j%len(strings)],blobs[j%len(blobs)],values[i*12+j],None if j%2 else (-2**63 if j%4 else 2**63-1)))
            db.commit();db.execute('BEGIN');expected=oracle(db);check('26 tables with Unicode names and JSON scalar types',native(db)==expected);db.rollback()
            # Each canonical table participates; the same row inserted then rolled back.
            for t in TABLES:
                db.execute('BEGIN');db.execute(f'INSERT INTO {t} VALUES(?,?,?,?)',(t,0.1,b'\x00',None));check('mutated '+t,native(db)==oracle(db)!=expected);db.rollback()
            db.execute('BEGIN');check('all 26 rollbacks restore exact digest',native(db)==expected);db.rollback()
            db.execute('CREATE TABLE minimus_native_requests(id,content)');db.execute('INSERT INTO minimus_native_requests VALUES(1,?)',('not in the original digest',));db.commit();db.execute('BEGIN');check('operational ledger excluded',native(db)==expected);db.rollback()
            db.execute('BEGIN');db.execute('INSERT INTO meta VALUES(?,?,?,?)',('I remember the order.',None,None,None));db.execute('INSERT INTO meta VALUES(?,?,?,?)',('I remember another item.',None,None,None));first=native(db);db.rollback();db.execute('BEGIN');db.execute('INSERT INTO meta VALUES(?,?,?,?)',('I remember another item.',None,None,None));db.execute('INSERT INTO meta VALUES(?,?,?,?)',('I remember the order.',None,None,None));check('row insertion order retained',native(db)==oracle(db)!=first);db.rollback()
            db.execute('BEGIN');db.execute("INSERT INTO meta VALUES(CAST(X'FF' AS TEXT),NULL,NULL,NULL)");rejected('invalid UTF8 fails closed',lambda:native(db));db.rollback()
            db.execute('BEGIN');db.execute('DROP TABLE history_edges');rejected('missing canonical table fails closed',lambda:native(db));db.rollback()
            db.execute('BEGIN');check('initial snapshot digest',native(db)==expected)
            with closing(sqlite3.connect(p)) as writer:writer.execute('INSERT INTO meta VALUES(?,?,?,?)',('separate writer',None,None,None));writer.commit()
            check('same snapshot survives concurrent commit',native(db)==expected);db.rollback();db.execute('BEGIN');check('fresh snapshot sees committed change',native(db)==oracle(db)!=expected);db.rollback()
            check('database integrity',db.execute('PRAGMA integrity_check').fetchone()[0]=='ok');expected=oracle(db)
        before=hashlib.sha256(p.read_bytes()).hexdigest();r=cli(p);check('standalone fixture read matches Python',r.returncode==0 and r.stdout.strip()==expected);check('CLI does not change database bytes',hashlib.sha256(p.read_bytes()).hexdigest()==before)
        missing=pathlib.Path(tmp)/'missing.db';check('CLI missing DB rejected without creation',cli(missing).returncode==1 and not missing.exists())
        with closing(sqlite3.connect(p)) as db:db.execute('DROP TABLE archive');db.commit()
        check('CLI rejects incomplete schema',cli(p).returncode==1)
    for path in a.actual:
        with closing(sqlite3.connect(path)) as db:expected=oracle(db)
        before=hashlib.sha256(path.read_bytes()).hexdigest();r=cli(path);check('actual CLI parity '+path.parent.parent.parent.name,r.returncode==0 and r.stdout.strip()==expected);check('actual DB bytes unchanged '+path.parent.parent.parent.name,hashlib.sha256(path.read_bytes()).hexdigest()==before)
    return dict(float_cases=len(values),checks=len(checks),passed=checks,actual_count=len(a.actual))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--lib',type=pathlib.Path,required=True);p.add_argument('--exe',type=pathlib.Path,required=True);p.add_argument('--actual',nargs='*',type=pathlib.Path,default=[]);a=p.parse_args();a.lib=a.lib.resolve();a.exe=a.exe.resolve();print(json.dumps(run(a),indent=2))
