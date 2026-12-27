"""REL-001: recoverable IC-005 research pairs; not a cognitive state authority."""
import argparse, fcntl, hashlib, json, os, pathlib, shutil, subprocess, sys, tempfile

ARMS=('reference','first')
BASE_INDEX=4
BASE_JOURNAL='f716b4d9f19e4e86bd628a33f0f834c669a181ac2d34576001fee04f68bd2da6'
PINS={'activation_v3.py':'e3b49d712ce35334c4f14978291061b0f8c28223',
      'test_ic005.py':'2e4804110cc0c1787fe82ac5382a292687d4d7bb',
      'individual_continuity.py':'759ed4a7fea53311106f1dc1601b55fd3cea776d'}

def sha(data):return hashlib.sha256(data).hexdigest()
def stable(value):return (json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n').encode()
def inventory(root):
    if not root.is_dir() or root.is_symlink():raise ValueError('not a regular directory')
    result={}
    for p in sorted(root.rglob('*')):
        if p.is_symlink():raise ValueError('symlink in boundary')
        if p.is_file():
            h=hashlib.sha256()
            with p.open('rb') as f:
                for data in iter(lambda:f.read(65536),b''):h.update(data)
            result[str(p.relative_to(root))]=h.hexdigest()
        elif not p.is_dir():raise ValueError('nonregular boundary entry')
    return result

def sync_dir(p):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def sync_tree(p):
    for f in sorted(p.rglob('*'),key=lambda x:len(x.parts),reverse=True):
        if f.is_file():
            with f.open('rb') as fd:os.fsync(fd.fileno())
        elif f.is_dir():sync_dir(f)
    sync_dir(p)

def verify_pins(worker):
    for name,pin in PINS.items():
        b=(worker/name).read_bytes()
        if hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()!=pin:raise ValueError('worker drift: '+name)
    sys.path.insert(0,str(worker))
    import individual_continuity as ic
    return ic

def chain(root,identity):
    records=[];parent=None
    for i,p in enumerate(sorted(root.glob('pair-*')),BASE_INDEX):
        if p.name!=f'pair-{i:03d}' or p.is_symlink() or not p.is_dir():raise ValueError('boundary gap')
        if {x.name for x in p.iterdir()}!=set(ARMS)|{'receipt.json'}:raise ValueError('unexpected boundary entry')
        raw=(p/'receipt.json').read_bytes();r=json.loads(raw)
        if r['index']!=i or r['parent']!=parent or r['identity']!=identity:raise ValueError('boundary identity or chain mismatch')
        if r['files']!={a:inventory(p/a) for a in ARMS}:raise ValueError('boundary inventory mismatch')
        parent=sha(raw);records.append(r)
    return records,parent

def publish(root,stage,index,parent,identity,results,fault=None):
    r=dict(index=index,parent=parent,identity=identity,results=results,files={a:inventory(stage/a) for a in ARMS})
    (stage/'receipt.json').write_bytes(stable(r));sync_tree(stage)
    if fault=='before_publish':os._exit(91)
    target=root/f'pair-{index:03d}'
    if target.exists():raise FileExistsError(target)
    stage.rename(target);sync_dir(root)
    if fault=='after_publish':os._exit(91)

def run(a):
    if not __debug__:raise RuntimeError('assertions required by pinned worker')
    root,base,worker,source,archive=(p.resolve() for p in (a.run,a.base,a.worker,a.source,a.archive))
    for p in (base,worker,source,archive):
        if root==p or root in p.parents or p in root.parents:raise ValueError('overlapping paths')
    ic=verify_pins(worker);ic.verify(source,archive)
    journal=(base/'journal.jsonl').read_bytes()
    if sha(journal)!=BASE_JOURNAL:raise ValueError('wrong frozen source journal')
    rows=[json.loads(x) for x in journal.splitlines()];pairs=[r for r in rows if r['kind']=='pair']
    if [r['index'] for r in pairs]!=list(range(1,BASE_INDEX+1)):raise ValueError('invalid base journal')
    basefiles={k:inventory(base/k) for k in ARMS}
    for arm in ARMS:
        if basefiles[arm]['state/pretorius_recurrent.npz']!=pairs[-1][arm]['neural_checkpoint_sha256']:raise ValueError('base neural state differs from journal')
    identity=dict(base_journal=BASE_JOURNAL,base_files=basefiles,worker_blobs=PINS,source_manifest=sha((source/'source-sha256.txt').read_bytes()),archive=ic.DONOR)
    root.mkdir(parents=True,exist_ok=True)
    with (root/'writer.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        records,parent=chain(root,identity)
        if not records:
            stage=pathlib.Path(tempfile.mkdtemp(prefix='.stage-',dir=root))
            for arm in ARMS:shutil.copytree(base/arm,stage/arm)
            publish(root,stage,BASE_INDEX,None,identity,{k:pairs[-1][k] for k in ARMS});records,parent=chain(root,identity)
        if a.until<records[-1]['index']:raise ValueError('requested boundary precedes committed head')
        while records[-1]['index']<a.until:
            idx=records[-1]['index']+1;prev=root/f'pair-{idx-1:03d}';stage=pathlib.Path(tempfile.mkdtemp(prefix='.stage-',dir=root));results={}
            for arm in ARMS:
                shutil.copytree(prev/arm,stage/arm)
                cmd=[sys.executable,str(worker/'test_ic005.py'),'--root',str(source),'--archive',str(archive),'--work',str(stage/arm),'--arm',arm,'--index',str(idx),'--worker','pulse']
                child=subprocess.run(cmd,capture_output=True,text=True,timeout=a.timeout,check=False)
                if child.returncode:raise RuntimeError(f'{arm} worker failed: {child.stderr[-4000:]}')
                row=json.loads(child.stdout)
                if row['pulse']['source_receipt']['deceased']:raise RuntimeError('subject died; preserve preceding boundary and investigate unpublished stage')
                if row['neural_checkpoint_sha256']!=sha((stage/arm/'state/pretorius_recurrent.npz').read_bytes()):raise ValueError('worker checkpoint mismatch')
                results[arm]=row
                if arm==ARMS[0] and a.fault=='first_arm':os._exit(91)
            if records[-1]['files']!={k:inventory(prev/k) for k in ARMS}:raise ValueError('prior boundary changed')
            ic.verify(source,archive);verify_pins(worker)
            publish(root,stage,idx,parent,identity,results,a.fault);records,parent=chain(root,identity)
            print('committed',idx,*(results[k]['pulse']['choice'] for k in ARMS),flush=True,file=sys.stderr)
        if basefiles!={k:inventory(base/k) for k in ARMS}:raise ValueError('base changed')
        ic.verify(source,archive)
        return dict(head=records[-1]['index'],receipt_sha256=parent,unpublished_stages=len(list(root.glob('.stage-*'))),results={k:records[-1]['results'][k]['pulse']['choice'] for k in ARMS})

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('run','base','worker','source','archive'):p.add_argument('--'+key,type=pathlib.Path,required=True)
    p.add_argument('--until',type=int,choices=(4,5,6),required=True);p.add_argument('--timeout',type=float,default=120);p.add_argument('--fault',choices=('first_arm','before_publish','after_publish'));a=p.parse_args()
    print(json.dumps(run(a),sort_keys=True))
