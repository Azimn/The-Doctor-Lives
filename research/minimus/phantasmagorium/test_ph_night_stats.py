"""Differential checks for native Undertow v2 recall/impact, not full dream fidelity."""
import argparse, ctypes as C, hashlib, pathlib, random, subprocess, sys, tempfile, zipfile
HERE = pathlib.Path(__file__).resolve().parent
PIN = '31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'

def run(cc, donor=None, rng=None):
    with tempfile.TemporaryDirectory() as tmp:
        root=pathlib.Path(tmp); so=root/'stats.so'
        subprocess.run([cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-fno-fast-math','-shared','-fPIC',str(HERE/'ph_night_stats.c'),str(rng or HERE/'ph_fancy_native.c'),'-lm','-o',str(so)],check=True)
        lib=C.CDLL(str(so)); f=lib.ph_night_stats
        f.argtypes=[C.c_uint64,C.c_int,C.POINTER(C.c_double),C.POINTER(C.c_double)]
        f.restype=C.c_int
        def native(seed,bizarre):
            r=C.c_double();i=C.c_double()
            assert f(seed,bizarre,C.byref(r),C.byref(i))==0
            return r.value,i.value
        seeds=random.Random(84022)
        for seed in [0,1,2**63-1]+[seeds.randrange(2**63) for _ in range(10000)]:
            for bizarre in (0,1):
                r=random.Random(seed^0xFEED)
                expected=(round(r.betavariate(2.3,2.8),4),round(min(1.,.12+.18*bizarre+.7*r.random()),4))
                assert native(seed,bizarre)==expected,(seed,bizarre,native(seed,bizarre),expected)
        print(f'{cc}: 20006 seeded statistic comparisons passed')
        if donor:
            donor=pathlib.Path(donor)
            assert hashlib.sha256(donor.read_bytes()).hexdigest()==PIN
            with zipfile.ZipFile(donor) as z:z.extractall(root/'donor')
            sys.path.insert(0,str(root/'donor'/'Phantasmagorium_v0.5'))
            from undertow.v2 import UndertowV2
            d=UndertowV2(root/'dreams')
            for day in range(64):
                seed=seeds.randrange(2**63)
                packet=d.run_night(day=day,seed=seed)
                assert native(seed,int(packet['rhythm_state']=='bizarre'))==(packet['recall_strength'],packet['impact'])
            print(f'{cc}: 64 actual pinned donor nights matched')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cc',default='cc');p.add_argument('--donor');p.add_argument('--rng',type=pathlib.Path)
    a=p.parse_args();run(a.cc,a.donor,a.rng)
