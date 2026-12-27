"""RT-N03 structural integration controls, not a developed individual.
Build the complete lifecycle executable first; Python is only the test oracle.
The canonical schema is extracted from the exact frozen original store.py.
"""
import argparse
import ast
import contextlib
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import struct
import subprocess
import zlib

TABLES = ("meta","events","memories","relationships","relationship_events","concerns",
          "concern_events","commitments","self_model","thoughts","policy_decisions",
          "associations","needs","action_values","sleep_fragments","archive",
          "memory_provenance","memory_classifications","canon_authority",
          "synthesis_admissions","conflict_resolutions","source_custody",
          "withheld_claims","reference_material","history_nodes","history_edges")
SCHEMA = """CREATE TABLE emissions(delivery_key TEXT PRIMARY KEY,
content TEXT NOT NULL, content_sha256 TEXT NOT NULL,
state TEXT NOT NULL CHECK(state IN ('prepared','emitting','acknowledged')),
sink_id TEXT,before_tick INTEGER NOT NULL,before_neural_tick INTEGER NOT NULL,
emitted_utc TEXT,emitted_bmt_date TEXT,emitted_beat TEXT)"""
def sha(data): return hashlib.sha256(data).hexdigest()
def blob(data): return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
def original_schema(source):
    data=source.read_bytes()
    assert blob(data)=='2c502cfa66e37d3dff7010e1ef76e0d11f3b2e97'
    for node in ast.parse(data).body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SCHEMA' for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError('Original schema missing')
def digest(path):
    h=hashlib.sha256()
    with contextlib.closing(sqlite3.connect(path)) as db:
        db.row_factory=sqlite3.Row
        for table in TABLES:
            for row in db.execute('SELECT * FROM '+table+' ORDER BY rowid'):
                h.update(table.encode());h.update(json.dumps(dict(row),sort_keys=True,default=str).encode())
    return h.hexdigest()
def rows(path):
    with contextlib.closing(sqlite3.connect(path)) as db:
        return db.execute('SELECT rowid,* FROM emissions ORDER BY rowid').fetchall()
def journal_hash(records):
    h=hashlib.sha256(b'minimus-expression-journal-v1\n')
    for row in records:
        h.update(('['+','.join(json.dumps(v,default=str) for v in row)+']\n').encode())
    return h.hexdigest()
def fixture_pack():
    # Structural MINP fixture, NOT original learned topology or biography.
    n=4096; offsets=struct.pack('<4097I',*range(n+1))
    raw=struct.pack('<8sIIQ',b'MINA0001',n,n,11)+offsets+struct.pack('<4096I',*range(n))
    raw+=offsets+struct.pack('<4096I',*(i%534 for i in range(n)))+bytes([1])*n
    raw+=struct.pack('<f',.1)*n+struct.pack('<f',.01)*n+bytes(4*(n+3*n+10*n+10))
    metadata=(b'a6c3125917062c07b923c17e27bc82cbaabbfaa5'+hashlib.sha256(b'structural-fixture').digest()
              +hashlib.sha256(raw).digest()+bytes(16)+b'\x01'+bytes(15)+bytes(8)
              +struct.pack('<720H',*range(720)))
    assert len(metadata)==1584
    data=struct.pack('<8sII',b'MINP0001',len(metadata),len(raw))+metadata+raw
    return data+struct.pack('<I',zlib.crc32(data))
def run(a):
    assert __debug__
    a.out.mkdir()
    root=a.out;checks=[]
    env=dict(os.environ,PATH='/nonexistent');env.pop('MINIMUS_RT_FAULT',None)
    def check(name,truth):
        assert truth,name
        checks.append(name)
    def call(*args,exe=a.exe,code=0,fault=None,binary=False):
        e=dict(env)
        if fault:e['MINIMUS_RT_FAULT']=fault
        p=subprocess.run([str(exe),*map(str,args)],env=e,capture_output=True,timeout=30)
        assert p.returncode==code,(args,p.returncode,p.stderr.decode(errors='replace'))
        return (p.stdout if binary else json.loads(p.stdout)) if code==0 else None
    frozen=root/'frozen.sqlite3'
    with contextlib.closing(sqlite3.connect(frozen)) as db:
        db.executescript(original_schema(a.store_source))
        db.executemany('INSERT INTO meta(key,value) VALUES(?,?)',[('tick','7'),('state_version','11'),('fixture-note','café 🧪\0')])
        db.execute("INSERT INTO events(id,tick,created_at,kind,source,payload_json,evidence_class,external,confidence,parent_id) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   ('structural-fixture',7,'utc','fixture','fixture','{}','fixture',0,.1,None))
        db.execute("INSERT INTO needs(key,actual,felt,last_tick) VALUES('fatigue',.4,.3,7)")
        db.commit();db.execute('PRAGMA wal_checkpoint(TRUNCATE)');db.execute('PRAGMA journal_mode=DELETE')
    original=frozen.read_bytes()
    pack=root/'fixture.minp';pack.write_bytes(fixture_pack())
    expected_neural=sha(pack.read_bytes());expected_state=digest(frozen)
    def init(name):
        path=root/(name+'.sqlite3')
        call('init',path,frozen,pack,expected_neural)
        return path
    def fingerprint(path):
        result=call('fingerprint',path)
        assert result['admission_authority'] is False
        return result
    def has_journal(path):
        with contextlib.closing(sqlite3.connect(path)) as db:
            return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='emissions'").fetchone())
    native=init('native')
    baseline=fingerprint(native)
    check('original 26-table fingerprint matches Python stream',baseline['state_sha256']==expected_state)
    check('separate neural checkpoint fingerprint',baseline['neural_checkpoint_sha256']==expected_neural)
    call('speech-status',native,'missing',code=2)
    source=root/'speech.sqlite3'
    entries=[]
    for rowid,key,text,state,tick,neural,sink,stamp in (
        (2,'unicode','I remember café, 骨 and 🧪.','acknowledged',7,11,'récepteur',('utc','bmt','beat')),
        (5,'nul\0🧪','a\0b','acknowledged',7,11,'sink\0id',('utc','bmt','beat')),
        (6,'legacy','old','acknowledged',2,3,'legacy-sink',(None,None,None)),
        (8,'uncertain','unconfirmed','emitting',7,11,None,(None,None,None)),
        (9,'prepared','not emitted','prepared',7,11,None,(None,None,None)),
        (11,'long','🧪'*4000,'acknowledged',7,11,'sink',('utc','bmt','beat'))):
        entries.append((rowid,key,text,sha(text.encode()),state,sink,tick,neural,*stamp))
    with contextlib.closing(sqlite3.connect(source)) as db:
        db.execute(SCHEMA);db.executemany('INSERT INTO emissions(rowid,delivery_key,content,content_sha256,state,sink_id,before_tick,before_neural_tick,emitted_utc,emitted_bmt_date,emitted_beat) VALUES(?,?,?,?,?,?,?,?,?,?,?)',entries);db.commit()
    source_bytes=source.read_bytes();expected=journal_hash(entries)
    report=call('speech-source-digest',source)
    check('native source digest exact independent oracle',report['journal_sha256']==expected and report['entries']==6)
    call('speech-import',native,source,'0'*64,code=2)
    check('wrong digest rolls back schema and state',not has_journal(native) and fingerprint(native)==baseline)
    call('speech-import',native,root/'absent.sqlite3',expected,code=2)
    check('missing source not created and target unchanged',not (root/'absent.sqlite3').exists() and not has_journal(native))
    result=call('speech-import',native,source,expected)
    check('one native transaction imports all original rows',result['imported']==6 and rows(native)==entries)
    check('exact copied journal fingerprint',call('speech-source-digest',native)['journal_sha256']==expected)
    check('cognitive digest and neural envelope unchanged',fingerprint(native)==baseline and call('export',native,binary=True)==pack.read_bytes())
    check('operational migration did not invent requests or ticks',call('inspect',native)['requests']==0 and call('inspect',native)['waking_tick']==7)
    for key,state,matched in [('unicode','acknowledged',True),('legacy','acknowledged',False),('uncertain','emitting',False),('prepared','prepared',False),('long','acknowledged',True)]:
        status=call('speech-status',native,key)
        check('receipt state '+key,status['state']==state and status['acknowledged_at_current_clocks']==matched and status['admission_authority'] is False)
    check('unknown key is absent',call('speech-status',native,'missing')['state']=='absent')
    check('full UTF-8 byte length',call('speech-status',native,'long')['text_bytes']==16000)
    call('speech-import',native,source,expected,code=2)
    check('second import cannot overwrite',rows(native)==entries and fingerprint(native)==baseline)
    for name,sql in [('content',"UPDATE emissions SET content='tampered' WHERE delivery_key='unicode'"),
                     ('sink',"UPDATE emissions SET sink_id=NULL WHERE delivery_key='unicode'"),
                     ('schema',"ALTER TABLE emissions ADD COLUMN extra TEXT")]:
        bad=root/(name+'-source.sqlite3');shutil.copyfile(source,bad)
        with sqlite3.connect(bad) as db:db.execute(sql)
        target=init(name+'-target')
        call('speech-source-digest',bad,code=2);call('speech-import',target,bad,expected,code=2)
        check('reject '+name+' without mutation',not has_journal(target) and fingerprint(target)==baseline)
    for fault in ('speech-import-before-commit','speech-import-after-commit'):
        target=init(fault)
        call('speech-import',target,source,expected,exe=a.fault,code=91,fault=fault)
        if fault.endswith('before-commit'):
            check('crash before commit rolls back',not has_journal(target))
            call('speech-import',target,source,expected)
        else:
            check('crash after commit retains receipt rows',rows(target)==entries)
            call('speech-import',target,source,expected,code=2)
        check('recovered target exact '+fault,rows(target)==entries and fingerprint(target)==baseline)
    call('heartbeat',native,'wake-001',7)
    check('quiet waking heartbeat preserves journal',rows(native)==entries and call('inspect',native)['waking_tick']==8)
    check('old acknowledgment becomes stale',not call('speech-status',native,'unicode')['acknowledged_at_current_clocks'])
    check('updated fingerprint matches independent oracle',fingerprint(native)['state_sha256']==digest(native))
    ops=root/'one.mint';text=b'I recall a fixture.'
    ops.write_bytes(struct.pack('<8sII',b'MINT0001',1,len(text))+text+struct.pack('<12dfiif',*([0.]*12),0.,0,-1,0.))
    call('advance',native,'replay-001',11,ops)
    check('existing native recurrent replay still executes',call('inspect',native)['neural_tick']==12 and rows(native)==entries)
    check('both frozen source files unchanged',frozen.read_bytes()==original and source.read_bytes()==source_bytes)
    with contextlib.closing(sqlite3.connect(native)) as db:check('cartridge integrity',db.execute('PRAGMA integrity_check').fetchone()==('ok',))
    (root/'report.json').write_text(json.dumps(dict(status='pass',scope='structural_fixture_only',checks=checks,source_digest=expected),indent=2)+'\n')
    print(f'{len(checks)} native integration checks passed (structural fixture only)')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('exe','fault','store-source','out'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    for k,v in vars(a).items():setattr(a,k,v.resolve())
    run(a)
