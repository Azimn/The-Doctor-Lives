"""AS-001: build a pinned, research-only hybrid, not a release executable."""
import argparse, hashlib, json, pathlib, shutil, subprocess

# Reuse the exact tested implementations, without copying them into the repo.
PINS = {
    'min001/minimus.c':'854ed6f2c7e3afbc61ecd1c38b91731876945a30',
    'min001/durable.h':'2449b1d1c89bcd08f0ba22eccc713224a7f4dac6',
    'min001/encoder.c':'4e1b180587513988fa0eb5f23ebd7a3e9d081cea',
    'min001/tower_bridge.c':'dc843af905624733149346db130ad002501d88f4',
    'm3/organ_kernels.c':'042bbf13e9fdc5ac343709b3613c31ac537eaa19',
    'm3/mn_reconstruct.c':'73c4cf7db8d362ec62c3c21fbbb2c8574c0b5f90',
    'm3/mn_reconstruct_adapter.py':'e3c656e8937cf5f6da3be01353b610da66b54875',
    'm3/tl_completion.c':'1fdd957d5f50b1d1cabcec96df1b3a0c087e47c3',
    'm3/tl_completion_adapter.py':'0de98b29c01ea42cdf576eb37295def6f708c9ba',
    'm3/persistent/pf_telos.c':'ee67601611587fd5d1844d85ec52e3a643910a61',
    'm3/persistent/pf_extension.c':'397673a29508f2ca2587f40913fe8782c99119d1',
    'm3/persistent/ic_integrated.py':'4b506da8161191bf476744a0c0585548c890db47',
    'm3/persistent/ic_donor.py':'5f3050002bb6efb6f2a7e77c385c74e9396348cf',
    'm3/persistent/individual_continuity.py':'759ed4a7fea53311106f1dc1601b55fd3cea776d',
    'm3/persistent/activation_v3.py':'e3b49d712ce35334c4f14978291061b0f8c28223',
    'phantasmagorium/ph_native.c':'389e9706a7b07f8d20eb16ced6baada369eb3d9f',
    'phantasmagorium/ph_fancy_native.c':'fe5d3cb42cb35ed08820f907e6c16412e62ddb1a',
    'phantasmagorium/ph_fancy_adapter.py':'d81420548d73bc65924a358c5dac6ed056d0d12e',
}
TARGETS = {'tower_bridge': ['tower_bridge.c','encoder.c'], 'organ_kernels':['organ_kernels.c'],
           **{k:[k+'.c'] for k in ('mn_reconstruct','tl_completion','pf_extension','ph_native','ph_fancy_native')}}
FLAGS = ['-std=c99','-O2','-Wall','-Wextra','-Werror','-ffp-contract=off','-fno-fast-math','-shared','-fPIC']

def git_blob(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def build(src,out,cc):
    src,out=src.resolve(),out.resolve()
    if src==out or src in out.parents or out in src.parents:raise ValueError('overlapping source and build paths')
    for p,pin in PINS.items():
        if git_blob((src/p).read_bytes())!=pin:raise ValueError('source drift: '+p)
    out.mkdir(parents=True,exist_ok=False)
    for p in PINS:shutil.copyfile(src/p,out/pathlib.Path(p).name)
    for p in ('build.py','runtime.py','trial.py'):shutil.copyfile(pathlib.Path(__file__).with_name(p),out/p)
    for target,files in TARGETS.items():subprocess.run([cc,*FLAGS,*files,'-lm','-o',target+'.so'],cwd=out,check=True)
    manifest={'profile':'AS-001-hybrid','compiler':subprocess.check_output([cc,'--version'],text=True).splitlines()[0],
              'flags':FLAGS,'pins':PINS,'files':{p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file()}}
    (out/'build.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    return manifest

def verify_build(root):
    m=json.loads((root/'build.json').read_text())
    if m['profile']!='AS-001-hybrid' or m['pins']!=PINS or m['flags']!=FLAGS:raise ValueError('invalid build profile')
    required={pathlib.Path(p).name for p in PINS}|{k+'.so' for k in TARGETS}|{'build.py','runtime.py','trial.py'}
    if set(m['files'])!=required:raise ValueError('incomplete build')
    for name,h in m['files'].items():
        p=root/name
        if p.is_symlink() or digest(p)!=h:raise ValueError('build drift: '+name)
    for p,pin in PINS.items():
        if git_blob((root/pathlib.Path(p).name).read_bytes())!=pin:raise ValueError('source drift: '+p)
    return m

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--src',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);p.add_argument('--cc',default='gcc');a=p.parse_args();print(json.dumps(build(a.src,a.out,a.cc),indent=2))
