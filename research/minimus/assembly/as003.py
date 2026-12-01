"""AS-003: combine the exact existing ten-faculty hybrid participants.
Research only: no new subject, clock, policy, storage or motor authority.
"""
import argparse, contextlib, hashlib, json, os, pathlib, sqlite3, subprocess, sys, tempfile
from unittest.mock import patch
HERE=pathlib.Path(__file__).resolve().parent
PINS={'as002.py':'34f1c447d18fdcbb17116392facf596fc4298b2a','test_as002.py':'c5be784e04cf4e1cabfd9c97eac2b8e6d0662ebe','ipseity_adapter.py':'4d3a2deece688002fc8dcf444b046efca5e665e6','ipseity_append.c':'da09175c0f77d951a940d22ca8988b54161aac78','knowledge_task.py':'0d278a7a52fd197842fb14a5123cc4fe09aa6734','knowledge_competition.py':'815244e1fe762bad6412173032512306a30eadf6','test_ic007.py':'3800b7b110bcaf4dabdec4ca894ccd5e5d59f78d','test_ic008.py':'a6ed7fd6649585608e3d3f209d889952c48b368f'}
BASE_PINS={'build.py':'1277aa61f16646c253edb776b93e6974d645fe93','runtime.py':'84e272941b4dc97e0c9a8ab4d518a67c66170c6e','trial.py':'e3aba4d41230a8d162d0647546db38d15cdaa501'}
FLAGS=['-std=c99','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC']
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def blob(path):
    b=path.read_bytes();return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def verify_sources():
    for name,pin in PINS.items():
        if blob(HERE/name)!=pin:raise ValueError('source drift '+name)
def build_subject(out,cc='gcc'):
    verify_sources();out=out.resolve();out.mkdir(exist_ok=False,parents=True);lib=out/'ipseity_append.so'
    subprocess.run([cc,*FLAGS,str(HERE/'ipseity_append.c'),'-o',str(lib)],check=True)
    manifest=dict(pin=PINS['ipseity_append.c'],flags=FLAGS,binary=sha(lib),compiler=subprocess.check_output([cc,'--version'],text=True).splitlines()[0]);(out/'subject.json').write_text(json.dumps(manifest,sort_keys=True)+'\n');return manifest

def setup(a):
    verify_sources()
    for name,pin in BASE_PINS.items():
        if blob(a.assembly/name)!=pin:raise ValueError('assembly source drift '+name)
    sys.path[:0]=[str(a.root/'pinned-ipseity'/'src'),str(a.root),str(a.assembly)]
    os.environ['PRETORIUS_PHANTA_DONOR']=str(a.archive)
    from build import verify_build
    import as002,ic_integrated
    verify_build(a.assembly);as002.verify(a.root,a.library);ic_integrated.verify(a.root,a.archive)
    m=json.loads((a.subject/'subject.json').read_text());lib=a.subject/'ipseity_append.so'
    if m['pin']!=PINS['ipseity_append.c'] or m['flags']!=FLAGS or lib.is_symlink() or sha(lib)!=m['binary']:raise ValueError('subject build drift')
    return lib

@contextlib.contextmanager
def installed(a):
    import runtime,as002,ipseity_adapter
    counts=dict(append=0)
    with runtime.assembled() as base,as002.installed(a.root,a.library) as extra,ipseity_adapter.installed(a.subject/'ipseity_append.so',counts):
        yield dict(base=base,extra=extra,subject=counts)

def state(work):
    from doctor_lives.tower_ipseity import verify_subject_history
    with contextlib.closing(sqlite3.connect(work/'state'/'brain.sqlite3')) as db:
        db.row_factory=sqlite3.Row;assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok';h=verify_subject_history(db)
        rev=db.execute("SELECT value FROM meta WHERE key='state_version'").fetchone()[0]
        return dict(revision=rev,history=[{k:r[k] for k in ('key','phase','tick','sequence','content')} for r in h])

def worker(a):
    lib=setup(a);import runtime,test_as002 as prior,ipseity_adapter
    native=a.worker=='native';counts=dict(append=0)
    # Reuse AS-002's original ordinary and speech workers. It already installs
    # the AS-001 and AS-002 contexts. Only add native admission around them.
    if a.stage=='ordinary' or a.stage=='speech':
        with ipseity_adapter.installed(lib,counts) if native else contextlib.nullcontext():
            result=prior.worker(a)
        return dict(result=result,subject=counts,history=state(a.work))
    import test_ic007 as acquisition,test_ic008 as choice
    from doctor_lives import mnemosyne_reconstruction as mn
    original=mn.reconstruct_recollection;verified=[]
    with installed(a) if native else contextlib.nullcontext({}) as calls:
        if a.stage=='recall':
            native_reconstruct=mn.reconstruct_recollection
            def oracle(traces,episode,*,config=None):
                result=native_reconstruct(traces,episode,config=config);assert result==original(traces,episode,config=config),'P4 mismatch';verified.append(result.candidate_id);return result
            with patch.object(mn,'reconstruct_recollection',oracle) if native else contextlib.nullcontext():
                result=acquisition.worker(a.root,a.archive,a.work,'recall',a.label,a.epoch,'base')
        else:result=choice.worker(a.root,a.archive,a.work,'choice',a.label,a.epoch,'intact')
    return dict(result=result,calls=calls,verified=verified,history=state(a.work))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('root','archive','assembly','library','subject','work','build-subject'):p.add_argument('--'+k,type=pathlib.Path)
    p.add_argument('--cc',default='gcc');p.add_argument('--worker',choices=['reference','native']);p.add_argument('--stage',choices=['ordinary','speech','recall','choice'],default='ordinary');p.add_argument('--index',type=int,default=1);p.add_argument('--case',choices=['ascii']);p.add_argument('--resume',action='store_true');p.add_argument('--label');p.add_argument('--epoch');a=p.parse_args()
    if a.build_subject:print(json.dumps(build_subject(a.build_subject,a.cc)))
    else:
        for k in ('root','archive','assembly','library','subject','work'):setattr(a,k,getattr(a,k).resolve())
        print(json.dumps(worker(a),allow_nan=False))
