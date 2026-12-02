"""EX-N02 differential journal controls; Python is a test-only oracle."""
import ctypes as C
import hashlib
import pathlib
import sqlite3
import subprocess
import tempfile
import sys
from concurrent.futures import ThreadPoolExecutor

class Bytes(C.Structure):
    _fields_ = [('p', C.c_char_p), ('n', C.c_int)]
class Speech(C.Structure):
    _fields_ = [('text', C.c_char * 16001), ('digest', C.c_char * 65), ('n', C.c_int)]
def b(s):
    if isinstance(s, str): s = s.encode()
    return Bytes(s, len(s))
def run(libpath):
    lib = C.CDLL(str(libpath))
    lib.min_speech_init.argtypes = [C.c_char_p]
    lib.min_speech_prepare.argtypes = [C.c_char_p, Bytes, Bytes, C.c_int64, C.c_int64]
    lib.min_speech_begin.argtypes = [C.c_char_p, Bytes, C.POINTER(Speech)]
    lib.min_speech_ack.argtypes = [C.c_char_p] + [Bytes]*7
    checks = 0
    with tempfile.TemporaryDirectory() as tmp:
        path = pathlib.Path(tmp)/'speech.sqlite3'; p = bytes(path)
        assert lib.min_speech_init(p) == 0
        for i, text in enumerate(['I recall the café.', '骨と夢 🧪', 'e\u0301', 'a\0b', '🧪'*4000, '\0']):
            key = f'clé:{i}\0tail'; out = Speech(); digest = hashlib.sha256(text.encode()).hexdigest()
            assert lib.min_speech_prepare(p,b(key),b(text),9,12)==0
            assert lib.min_speech_prepare(p,b(key),b(text),99,99)==0
            assert lib.min_speech_prepare(p,b(key),b('changed'),9,12)==-2
            assert lib.min_speech_begin(p,b(key),C.byref(out))==1
            assert C.string_at(C.addressof(out),out.n)==text.encode() and out.digest.decode()==digest
            assert lib.min_speech_begin(p,b(key),C.byref(Speech()))==-2
            # Actual file sink write; deliberately reject wrong digest first.
            sink = pathlib.Path(tmp)/f'sink-{i}'; sink.write_bytes(text.encode())
            ack=lambda h: lib.min_speech_ack(p,b(key),b(key),b(h),b('récepteur 🧪'),b('utc'),b('bmt'),b('beat'))
            assert ack('0'*64)==-2 and ack(digest)==0
            # New connection for every call; acknowledged replay does not call sink.
            assert lib.min_speech_begin(p,b(key),C.byref(out))==3
            assert sink.read_bytes()==text.encode()
            with sqlite3.connect(path) as db:
                row=db.execute('SELECT * FROM emissions WHERE delivery_key=?',(key,)).fetchone()
                assert row==(key,text,digest,'acknowledged','récepteur 🧪',9,12,'utc','bmt','beat')
            checks+=1
        for text in ['', '\u3000\u0085', '🧪'*4001, b'\xed\xa0\x80', b'\xc0\x80', b'\xf4\x90\x80\x80', b'\xe2\x82']:
            assert lib.min_speech_prepare(p,b('invalid'),b(text),0,0)==-3; checks+=1
        assert lib.min_speech_prepare(p,b('lost'),b('uncertain'),1,2)==0
        assert lib.min_speech_begin(p,b('lost'),C.byref(Speech()))==1
        assert lib.min_speech_begin(p,b('lost'),C.byref(Speech()))==-2; checks+=1
        assert lib.min_speech_prepare(p,b('race'),b('one'),1,2)==0
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda _:lib.min_speech_begin(p,b('race'),C.byref(Speech())),range(2)))
        assert sorted(results)==[-2,1]; checks+=1
        assert lib.min_speech_prepare(p,b('corrupt'),b('original'),1,2)==0
        with sqlite3.connect(path) as db: db.execute("UPDATE emissions SET content='tampered' WHERE delivery_key='corrupt'")
        assert lib.min_speech_begin(p,b('corrupt'),C.byref(Speech()))==-2; checks+=1
        with sqlite3.connect(path) as db: assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
    print(f'{checks} scenario groups passed')
if __name__=='__main__':
    run(pathlib.Path(sys.argv[1]).resolve())
