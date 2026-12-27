"""IC-013 native component test, no authority or persistent state."""
import ctypes as C
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path


def load(path):
    fn=C.CDLL(str(Path(path).resolve())).social_felt
    fn.argtypes=[C.c_uint32,C.c_int,C.c_double,C.c_void_p,C.c_size_t]
    fn.restype=C.c_int
    return fn


def realize(fn,n,known,trust):
    buf=C.create_string_buffer(256)
    rank=fn(n,known,trust,buf,len(buf))
    if rank<0:raise ValueError('invalid social appraisal')
    return rank,buf.value.decode('ascii')


def run(fn):
    count=0
    for n in [0,1,2,3,5,6,11,12,13,100,2**32-1]:
        for trust in [0.,.1,.349999,.35,.5,.65,.650001,.9,1.]:
            rank,text=realize(fn,n,1,trust)
            assert rank==sum(n>=t for t in (1,3,6,12))
            assert text.startswith('I ') and not any(ch.isdigit() for ch in text)
            assert ('wary' in text)==(n>0 and trust<.35)
            assert ('inclined to trust' in text)==(n>0 and trust>.65)
            assert ('neither especially' in text)==(n>0 and .35<=trust<=.65)
            count+=1
    for trust in [0.,.5,1.]:
        assert realize(fn,0,0,trust)==(0,'I cannot be sure that I recognize this person.')
        count+=1
    invalid=[(1,0,.5,256),(0,2,.5,256),(1,1,float('nan'),256),(1,1,float('inf'),256),(1,1,-.1,256),(1,1,1.1,256),(1,1,.5,8),(1,1,.5,0)]
    for n,k,t,cap in invalid:
        b=C.create_string_buffer(b'untouched',256);before=bytes(b)
        assert fn(n,k,t,b,cap)==-1 and bytes(b)==before
    return dict(valid=count,invalid=len(invalid))


if __name__=='__main__':
    compiler=sys.argv[1] if len(sys.argv)>1 else 'gcc'
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'felt.so'
        subprocess.run([compiler,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(Path(__file__).with_name('social_felt.c')),'-lm','-o',str(p)],check=True)
        print(json.dumps(dict(compiler=compiler,library_bytes=p.stat().st_size,**run(load(p)))))
