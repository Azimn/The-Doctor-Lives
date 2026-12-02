"""EX-N04 focused native evidence and adapter tests; not a whole-host run."""
import ctypes as C
from dataclasses import dataclass, replace
import hashlib
import pathlib
import re
import sqlite3
import sys
import tempfile
from types import SimpleNamespace as NS
from self_hearing_adapter import bind, span, validate_local

@dataclass(frozen=True)
class Exp:
    source: str
    kind: str
    text: str
    external: bool = False

PREFIX = 'I see my words appear in the conversation: “'
FALLBACK = 'I see that my reply has been written to the conversation.'

def expected(path, exp, tick, neural):
    # Focused independent transcription of the pinned lab receipt predicate;
    # full original language checks and projectors are deliberately not mocked
    # as genuine source authority.
    if (not exp.source.startswith('local-emission:') or exp.kind not in
            ('confirmed_written_utterance', 'perceived_utterance') or exp.external):
        return False
    if not path.is_file(): return False
    with sqlite3.connect(path) as db:
        row = db.execute('SELECT content,content_sha256,state,sink_id,before_tick,before_neural_tick FROM emissions WHERE delivery_key=?',
                         (exp.source.removeprefix('local-emission:'),)).fetchone()
    if not row or hashlib.sha256(row[0].encode()).hexdigest() != row[1] or row[2] != 'acknowledged' or not row[3]:
        return False
    return exp.text in (PREFIX+row[0]+'”',FALLBACK) and (tick,neural)==(row[4],row[5])

def run(libpath):
    check=bind(libpath); lib=C.CDLL(str(pathlib.Path(libpath).resolve()))
    from self_hearing_adapter import Span
    lib.min_speech_init.argtypes=[C.c_char_p]
    lib.min_speech_prepare.argtypes=[C.c_char_p,Span,Span,C.c_int64,C.c_int64]
    lib.min_speech_begin.argtypes=[C.c_char_p,Span,C.c_void_p]
    lib.min_speech_ack.argtypes=[C.c_char_p]+[Span]*7
    checks=0
    with tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp); path=root/'speech_emission.sqlite3'; p=bytes(path)
        assert lib.min_speech_init(p)==0
        def prepare(key,text):
            assert lib.min_speech_prepare(p,span(key),span(text),7,11)==0
        def ack(key,text):
            buf=C.create_string_buffer(17000)
            assert lib.min_speech_begin(p,span(key),buf)==1
            # Actual scratch-file sink; only then acknowledge its exact bytes.
            sink=root/('sink-'+hashlib.sha256(key.encode()).hexdigest());sink.write_bytes(text.encode())
            assert lib.min_speech_ack(p,*map(span,(key,key,hashlib.sha256(sink.read_bytes()).hexdigest(),'sink','utc','bmt','beat')))==0
        def verify(exp,tick=7,neural=11,match=None):
            nonlocal checks
            want=expected(path,exp,tick,neural) if match is None else match
            got=check(p,span(exp.source),span(exp.kind),span(exp.text),int(exp.external),tick,neural)
            assert (got==1)==want,(exp,tick,neural,got,want)
            checks+=1
        for key,text in [('ascii','I recall the book.'),('clé\0🧪','café\0骨🧪'),('long','🧪'*4000)]:
            prepare(key,text); ack(key,text)
            e=Exp('local-emission:'+key,'confirmed_written_utterance',PREFIX+text+'”')
            verify(e);verify(replace(e,kind='perceived_utterance'));verify(replace(e,text=FALLBACK))
            verify(replace(e,text=e.text+'!'));verify(replace(e,text='I heard something else.'))
            verify(replace(e,external=True));verify(e,tick=8);verify(e,neural=12)
            verify(replace(e,kind='percept'));verify(replace(e,source='local-conversation:'+key))
        for key in ['prepared','emitting','absent']:
            if key!='absent': prepare(key,'unconfirmed')
            if key=='emitting': assert lib.min_speech_begin(p,span(key),C.create_string_buffer(17000))==1
            verify(Exp('local-emission:'+key,'confirmed_written_utterance',FALLBACK))
        prepare('corrupt','a');ack('corrupt','a')
        with sqlite3.connect(path) as db: db.execute("UPDATE emissions SET content='b' WHERE delivery_key='corrupt'")
        verify(Exp('local-emission:corrupt','confirmed_written_utterance',FALLBACK))
        with sqlite3.connect(path) as db: db.execute("UPDATE emissions SET sink_id='' WHERE delivery_key='ascii'")
        verify(Exp('local-emission:ascii','confirmed_written_utterance',FALLBACK))
        # Legacy acknowledged receipt: preserve absent time metadata.
        with sqlite3.connect(path) as db:
            db.execute('INSERT INTO emissions VALUES(?,?,?,?,?,?,?,?,?,?)',('legacy','old',hashlib.sha256(b'old').hexdigest(),'acknowledged','sink',7,11,None,None,None))
        e=Exp('local-emission:legacy','confirmed_written_utterance',FALLBACK);verify(e)
        # Exercise adapter dispatch with explicit mock lexical boundary. Not
        # evidence that the real first-person governor or source chain ran.
        owner=NS(store=NS(meta=lambda _: 'present',tick=7),brain=NS(state_dir=root,neural=NS(tick=11)))
        host=NS(LABORATORY_OWNERSHIP='lab',first_person_line=lambda t:t.strip(),_FIRST=re.compile(r'^I\b'))
        assert validate_local(check,owner,e,None,host);checks+=1
        for invalid in [replace(e,text='He heard something.'),replace(e,external=True),replace(e,source='local-emission:absent')]:
            try: validate_local(check,owner,invalid,None,host)
            except PermissionError: pass
            else: raise AssertionError('adapter admitted invalid fixture')
            checks+=1
        assert not validate_local(check,owner,e,object(),host);checks+=1
        owner.store.meta=lambda _:None
        assert not validate_local(check,owner,e,None,host);checks+=1
        missing=root/'missing.sqlite3'
        assert check(bytes(missing),span(e.source),span(e.kind),span(e.text),0,7,11)<0 and not missing.exists();checks+=1
        with sqlite3.connect(path) as db: assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
    print(f'{checks} scenario groups passed')
if __name__=='__main__': run(sys.argv[1])
