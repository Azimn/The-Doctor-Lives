import sys, pathlib, hashlib, sqlite3, json
root, donor, dest, epoch, exe = map(str,sys.argv[1:])
root=pathlib.Path(root); dest=pathlib.Path(dest);dest.mkdir()
sys.path.insert(0,str(root));sys.path.insert(0,str(root/'research/minimus/runtime'))
from doctor_lives.small_tower import initialize_tower
from doctor_lives.organs import SixOrganRuntime
from doctor_lives.neural import ACTIONS
from test_rt_n01 import envelope
from test_rt_n06 import frozen_copy
import subprocess
world=dest/'world.json';founder=dest/'founder'
initialize_tower(founder,donor,world,epoch=epoch)
runtime=SixOrganRuntime.open(founder);brain=runtime._port.brain
source=dest/'source.sqlite3';frozen_copy(brain.store.path,source)
with sqlite3.connect(source) as db:
 db.execute('CREATE TABLE minimus_native_sources(source_id TEXT PRIMARY KEY NOT NULL,source_type TEXT NOT NULL,key_hex TEXT NOT NULL)')
 db.execute("INSERT INTO minimus_native_sources VALUES('small-tower','world',?)",('33'*32,))
pack=dest/'start.minp';pack.write_bytes(envelope(brain.neural,brain.neural_path.read_bytes(),ACTIONS))
db=dest/'native.sqlite3';key=dest/'source.key';key.write_text('33'*32);key.chmod(0o600)
def n(*args):
 p=subprocess.run([exe,*map(str,args)],capture_output=True,text=True,check=True);return json.loads(p.stdout)
n('init-certified-quiet',db,source,pack,hashlib.sha256(pack.read_bytes()).hexdigest(),n('certified-quiet-source-digest',source)['custody_sha256'])
print(json.dumps(n('certified-quiet-inspect',db)))
