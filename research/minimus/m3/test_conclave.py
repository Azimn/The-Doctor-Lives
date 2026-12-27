"""Exact certified draft and shield parity, not host source admission."""
import argparse, ast, ctypes as C, hashlib, json, random, sqlite3, subprocess, sys, types
from pathlib import Path
PIN='155bf9fcbd3a22c63b238c7166c9fd884016d5f1'
F=2240
class Draft(C.Structure):
    _fields_=[('id',C.c_char*42),('key',C.c_char*F),('proposition',C.c_char*F),('question',C.c_char*F),('scope',C.c_char*32),('cues',(C.c_char*F)*3),('observation',C.c_char*F),('suggestion',C.c_char*F),('trace',C.c_char*F),('cue_count',C.c_uint)]
KINDS=['world_verified','lived_acquired','reported','recalled','dreamed','imagined','divined','inferred']
def oracle(root):
    raw=(root/'doctor_lives/conclave.py').read_bytes();assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==PIN
    tree=ast.parse(raw);nodes=[n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.level) and not (isinstance(n,ast.ClassDef) and n.name=='Conclave')]
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Conclave');truth=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_truth')
    mod=types.ModuleType('conclave_oracle');sys.modules[mod.__name__]=mod;exec(compile(ast.Module(body=nodes+[truth],type_ignores=[]),'pinned-conclave','exec'),mod.__dict__);return mod

def run(lib,ref):
    U=C.c_ubyte; P=C.POINTER(U);S=C.c_char_p
    lib.m3_conclave.argtypes=[C.c_int,C.c_int,S,S,S,C.c_size_t,C.POINTER(Draft)];lib.m3_shield.argtypes=[P,P];lib.m3_sha256.argtypes=[S,C.c_size_t,P];lib.m3_conclave_truth.argtypes=[C.c_uint];lib.m3_conclave_truth.restype=S
    rng=random.Random(1842);dig=(U*32)();out=Draft();counts={m:0 for m in ref.METHODS};silence=counts.copy();cases=0
    for n in [0,1,55,56,63,64,65,127,128,129,8000]+[rng.randrange(4097) for _ in range(256)]:
        raw=rng.randbytes(n);assert lib.m3_sha256(raw,n,dig)==0 and bytes(dig)==hashlib.sha256(raw).digest()
    # Entire Unicode scalar lowercase mapping that can contribute ASCII letters.
    mapped=[i for i in range(128,0x110000) if any('a'<=c<='z' for c in chr(i).lower())];assert mapped==[0x130,0x212a]
    words=list(ref.ELEMENTAL)+list(ref.CELESTIAL)+['light','music','night','air','sound','sleep','warmth','cold','song','unknown','I','a','Éléphant','İA','K','漢字','😀','123','-','\0']
    texts=['raven moon garden light','moon raven cold air','unknown unknown 123','123?!','😀','İK','İaKé','A'*2000,'😀'*2000,'İ'*2000,'a\0raven','\u2003raven\u3000','stone '+ 'a '*996+'a']
    texts+=[' '.join(rng.choices(words,k=rng.randrange(1,70))) for _ in range(1600)]
    for i,t in enumerate(texts):
        source='a'*120 if i%13==0 else f'event:{i}';context='Z'*120 if i%17==0 else f'context.{i%29}';kind=i%8;s=ref.Stimulus(source,KINDS[kind],context,t);s.validate();raw=t.encode()
        for j,(method,fn) in enumerate(ref.METHODS.items()):
            want=fn(s);C.memset(C.byref(out),0xA5,C.sizeof(out));before=bytes(out);rc=lib.m3_conclave(j,kind,source.encode(),context.encode(),raw,len(raw),C.byref(out));cases+=1
            if want is None:assert rc==0 and bytes(out)==before;silence[method]+=1;continue
            assert rc==1,(i,j,rc)
            def dec(x):return bytes(x).split(b'\0',1)[0].decode()
            got=(dec(out.key),dec(out.proposition),dec(out.question),dec(out.scope),tuple(dec(out.cues[k]) for k in range(out.cue_count)),(dec(out.observation),) if out.observation else (), (dec(out.suggestion),) if out.suggestion else (),dec(out.trace))
            expected=(want.proposition_key,want.proposition,want.question,want.claim_scope,want.memory_cues,want.possible_observations,want.action_suggestions,want.method_trace)
            assert got==expected,(i,method,got,expected)
            ident='conclave:'+hashlib.sha256('|'.join((source,context,KINDS[kind],t,method)).encode()).hexdigest()[:32];assert dec(out.id)==ident;counts[method]+=1
    shield=(U*60)();m=(U*16)();judges=set()
    for mask in range(65536):
        m[:]=[1+((mask>>i)&1) for i in range(16)];mothers=tuple(tuple(m[i*4+j] for j in range(4)) for i in range(4));daughters=tuple(tuple(mothers[j][i] for j in range(4)) for i in range(4));first=mothers+daughters;nieces=tuple(ref._add_figures(first[i],first[i+1]) for i in range(0,8,2));witnesses=(ref._add_figures(nieces[0],nieces[1]),ref._add_figures(nieces[2],nieces[3]));judge=ref._add_figures(*witnesses);judges.add(judge);assert lib.m3_shield(m,shield)==0 and list(shield)==[v for f in first+nieces+witnesses+(judge,) for v in f]
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE conclave_support(reading_id TEXT,direction TEXT)')
        for mask in range(4):
            db.execute('DELETE FROM conclave_support');db.executemany('INSERT INTO conclave_support VALUES (?,?)',[('r',d) for i,d in enumerate(('for','against')) if mask&(1<<i)]);assert lib.m3_conclave_truth(mask).decode()==ref._truth(db,'r')
    invalid=[(-1,0,b'e',b'c',b'abc'),(5,0,b'e',b'c',b'abc'),(0,8,b'e',b'c',b'abc'),(0,0,b'.e',b'c',b'abc'),(0,0,b'e',b'a'*121,b'abc'),(0,0,b'e',b'c',b' '),(0,0,b'e',b'c',b'a'*2001),(0,0,b'e',b'c',b'\xc0\x80'),(0,0,b'e',b'c',b'\xed\xa0\x80'),(0,0,b'e',b'c',b'\xf0\x80\x80\x80')]
    for method,kind,source,context,raw in invalid:
        before=bytes(out);assert lib.m3_conclave(method,kind,source,context,raw,len(raw),C.byref(out))==-1 and bytes(out)==before
    before=bytes(shield);m[0]=0;assert lib.m3_shield(m,shield)==-1 and bytes(shield)==before;assert lib.m3_conclave_truth(4) is None
    return dict(stimuli=len(texts),method_calls=cases,drafts=counts,silent=silence,sha256_cases=267,shield_cases=65536,reachable_judges=len(judges),truth_cases=4,negative_controls=len(invalid)+2,draft_bytes=C.sizeof(Draft))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args();assert __debug__;ref=oracle(a.root);lib=Path(__file__).with_name('conclave_'+a.cc+'.so');subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(Path(__file__).with_name('conclave.c')),'-o',str(lib)],check=True);print(json.dumps(dict(compiler=a.cc,library_bytes=lib.stat().st_size,**run(C.CDLL(str(lib)),ref)),indent=2))
