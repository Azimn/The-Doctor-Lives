"""Run the pinned original P6 suite with native participants, require actual calls."""
import argparse, collections, ctypes as C, pathlib, subprocess, sys, tempfile, unittest
from mn_reconsolidation_adapter import installed, Bytes, span

def run(root,cc):
    root=root.resolve()
    sys.path.insert(0,str(root))
    sys.path.insert(0,str(root/'tests'))
    import test_reconsolidation
    here=pathlib.Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as t:
        lib=pathlib.Path(t)/'p6.so'
        subprocess.run([cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-shared','-fPIC',str(here/'mn_reconsolidation.c'),str(here/'mn_version_guard.c'),'-lm','-o',str(lib)],check=True)
        d=C.CDLL(str(lib)); f=d.mn_version_guard
        f.argtypes=[C.c_uint64,C.c_uint64]+[Bytes]*14;f.restype=C.c_int
        v=['parent','parent','parent','child','lineage','lineage','evidence','evidence','digest','digest','decision','decision','event','event']
        def check(a,b,values):return f(a,b,*map(span,values))
        assert check(0,1,v)==1
        for i in range(len(v)):
            w=v.copy();w[i]='';assert check(0,1,w)==0
            if i!=3:
                w=v.copy();w[i]='wrong';assert check(0,1,w)==0
        assert check(0,0,v)==0 and check(0,2,v)==0 and check(2**64-1,0,v)==0
        w=v.copy();w[3]='parent';assert check(0,1,w)==0
        counts=collections.Counter()
        with installed(lib,counts):
            suite=unittest.defaultTestLoader.loadTestsFromModule(test_reconsolidation)
            result=unittest.TextTestRunner(verbosity=2).run(suite)
        assert result.wasSuccessful()
        assert counts['delta']>0 and counts['loss']>0 and counts['guard']>0,counts
        print('Native calls:',dict(counts),'library bytes:',lib.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=pathlib.Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args();run(a.root,a.cc)
