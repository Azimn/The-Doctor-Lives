"""Fetch pinned public model and MINIMUS kernels. Supply authorized corpus files separately."""
from urllib.request import urlretrieve
from pathlib import Path
from hashlib import sha256
Path('model').mkdir(exist_ok=True)
for line in open('sources.sha256'):
    digest,path=line.split()
    if path.startswith('model/'):
        url='https://huggingface.co/plasmova/Superintelligence-1/resolve/ba4ae3a5e9423f31fd2fe5d1c654ce124374acce/'+Path(path).name
    elif path.startswith('mn_'):
        url='https://raw.githubusercontent.com/Azimn/The-Doctor-Lives/20411088381c7dfedf09a5b0094cd9529cbd27a3/research/minimus/'+('runtime/' if path.endswith('.h') else 'm3/')+path
    else:
        if not Path(path).exists():print('Supply',path);continue
        url=None
    if url and not Path(path).exists():urlretrieve(url,path)
    if sha256(Path(path).read_bytes()).hexdigest()!=digest:raise ValueError(path)
