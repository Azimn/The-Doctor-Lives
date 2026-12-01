"""Use the unmodified B1 oracle through a binary process adapter."""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import tempfile
from types import SimpleNamespace
from test_encoder import run, HERE

PINS={'encoder.c':'4e1b180587513988fa0eb5f23ebd7a3e9d081cea','test_encoder.py':'cdc43bc4528ba22c157f39e6fb39b0dcbf2ee1e5'}


def verify():
    for name,sha in PINS.items():
        raw=(HERE/name).read_bytes();assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==sha,name


def build(path,smoke):
    flags=['-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror']
    if smoke:flags+=['-DLEGACY_HOST_SMOKE']
    else:flags+=['-m32','-march=pentium3','-mfpmath=387','-fexcess-precision=standard','-ffreestanding','-fno-builtin','-fno-pie','-no-pie','-fno-stack-protector','-nostdlib','-static','-I'+str(HERE/'legacy-shim')]
    subprocess.run([os.environ.get('CC','gcc'),*flags,str(HERE/'encoder.c'),str(HERE/'legacy_encoder_driver.c'),*(['-lm'] if smoke else []),'-o',str(path)],check=True)


def evaluate(path,runner):
    p=subprocess.Popen([*runner,str(path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def exchange(request,n):
        p.stdin.write(request);p.stdin.flush();result=p.stdout.read(n)
        assert len(result)==n,'truncated response';return result
    def hash8(raw,n,out):
        result=exchange(struct.pack('<5I',0,n,int(raw is not None),0,0)+(raw or b''),12)
        C.memmove(out,result[4:],8);return struct.unpack_from('<i',result)[0]
    def encode(raw,n,scalars,action,out):
        request=struct.pack('<5I',1,n,int(raw is not None),int(scalars is not None),action&0xffffffff)+(raw or b'')+(bytes(scalars) if scalars is not None else b'')+bytes(out)
        result=exchange(request,4+C.sizeof(out));C.memmove(out,result[4:],C.sizeof(out));return struct.unpack_from('<i',result)[0]
    try:
        result=run(SimpleNamespace(minimus_hash8=hash8,minimus_encode=encode))
        p.stdin.close();assert p.wait(timeout=10)==0;return result
    finally:
        if p.poll() is None:p.kill();p.wait()
        p.stdout.close();p.stdin.close()


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    parser=argparse.ArgumentParser();parser.add_argument('--host-smoke',action='store_true');parser.add_argument('--runner',nargs='*',default=[]);parser.add_argument('--build-only',type=Path);a=parser.parse_args()
    verify()
    with tempfile.TemporaryDirectory(prefix='minimus-legacy-encoder-') as tmp:
        exe=a.build_only.resolve() if a.build_only else Path(tmp)/'encoder';build(exe,a.host_smoke)
        report={'target':'host_smoke' if a.host_smoke else 'pentium3_elf32_diagnostic','host':platform.machine(),'bytes':exe.stat().st_size,'sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'elf_class':exe.read_bytes()[4]}
        if not a.build_only:report.update(evaluate(exe,a.runner))
        else:report['status']='build_only'
        verify();print(json.dumps(report,indent=2))
