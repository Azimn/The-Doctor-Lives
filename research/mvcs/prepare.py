"""Run with paths to local clones containing the frozen objects."""
from pathlib import Path
import subprocess,sys,hashlib
m,l=sys.argv[1:]
pins = {'M':(m,'641b50daefb23f4c9886d2c0ea3a457099ca8ba1','research/minima/'),
        'T':('.','fb75b93aa0bd268a499afe72dcf249018554560c','research/tic-tac-talk/'),
        'L':(l,'2e649dfdd17645e716deb5584fae68186d984805','minimal/'),
        'R':(m,'853b84dee286e708c7080e04e2ff82b157ed8685','')}
Path('donors').mkdir(exist_ok=True)
for k,name in [('M','minima.c'),('T','pilot.py'),('R','topic_reachability.py'),
               ('L','repay_min.c'),('L','repay_min.h'),('L','results/repay-min-summary.csv')]:
    repo,rev,base=pins[k]
    raw=subprocess.check_output(['git','-C',repo,'show',rev+':'+base+name]).rstrip()+b'\n'
    dest=Path('donors')/('expected.csv' if name.endswith('csv') else name)
    dest.write_bytes(raw)
subprocess.run(['sha256sum','-c','donors.sha256'],check=True)
