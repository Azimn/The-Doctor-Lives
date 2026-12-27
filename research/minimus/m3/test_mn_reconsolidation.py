"""Differential P6 kernel qualification; requires original pinned source."""
import argparse, ast, ctypes as C, hashlib, itertools, pathlib, random, subprocess, tempfile
def run(root,cc):
    raw=(root/'doctor_lives/reconsolidation.py').read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()=='ac13a669dcb897383688634c00fa40cc3232c2ea'
    tree=ast.parse(raw); ns={}
    for name in ('_bounded_delta','_bounded_loss'):
        node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
        exec(compile(ast.Module(body=[node],type_ignores=[]),'oracle','exec'),ns)
    with tempfile.TemporaryDirectory() as tmp:
        lib=pathlib.Path(tmp)/'p6.so'
        subprocess.run([cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-shared','-fPIC',str(pathlib.Path(__file__).with_name('mn_reconsolidation.c')),'-lm','-o',str(lib)],check=True)
        d=C.CDLL(str(lib)); D=C.c_double; I=C.c_int; P=C.POINTER(D); U=C.c_uint
        d.mn_p6_delta.argtypes=[D,D,D,D,I,P]
        d.mn_p6_eligibility.argtypes=[P,P]+[I]*6+[C.POINTER(U),P]
        d.mn_p6_detail.argtypes=[D]*5+[I]*4+[P]
        out=D(); reason=U(); count=0
        rng=random.Random(603)
        for v in itertools.chain(itertools.product((0.,.05,.35,.95,1.),repeat=4),(tuple(rng.random() for _ in range(4)) for _ in range(4096))):
            x,b,cap,drive=v
            for loss in (0,1):
                expected=ns['_bounded_loss'](x,floor=b,max_loss=cap,drive=drive) if loss else ns['_bounded_delta'](x,ceiling=b,max_delta=cap,drive=drive)
                assert d.mn_p6_delta(x,b,cap,drive,loss,C.byref(out))==0 and out.value==expected
                count+=1
        for c in itertools.product((0.,.15,.35,.4,1.),repeat=4):
            p=(.35,.15,.4)
            for flags in itertools.product((0,1),repeat=6):
                en,con,mod,blend,single,reh=flags
                bits=sum(1<<i for i,x in enumerate((not en,not con,not mod,blend,not single,c[0]<p[0],not(c[1]>=p[1] or c[2]>=p[2] or reh))) if x)
                expected=0. if bits else min(1.,.45*c[0]+.25*c[1]+.15*c[2]+.15*c[3]+(.1 if reh else 0.))
                assert d.mn_p6_eligibility((D*4)(*c),(D*3)(*p),*flags,C.byref(reason),C.byref(out))==0
                assert (reason.value,out.value)==(bits,expected)
                count+=1
        for x,drive,eligible,enabled,cause,field in itertools.product((0.,.05,.2,.8,1.),(0.,.34,.35,1.),(0,1),(0,1),range(4),range(3)):
            floor=.05 if field==0 else .2
            loss=ns['_bounded_loss'](x,floor=floor,max_loss=.1,drive=drive)
            active=bool(eligible and enabled and cause and (field==0 or cause!=1) and drive>=.35 and loss>0)
            assert d.mn_p6_detail(x,floor,.1,drive,.35,eligible,enabled,cause,field,C.byref(out))==int(active)
            assert out.value==(max(0.,x-loss) if active else x)
            count+=1
        assert d.mn_p6_delta(float('nan'),1.,1.,1.,0,C.byref(out))==-1
        assert d.mn_p6_detail(.5,.1,.1,.5,.35,1,1,4,0,C.byref(out))==-1
        print(cc,count,'comparisons; 2 malformed controls')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args();run(a.root,a.cc)
