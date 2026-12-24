import sys,pathlib as P,hashlib,json
r=P.Path(__file__).resolve().parent;sys.path.insert(0,str(r/'source'))
from doctor_lives.small_tower import initialize_tower,SmallTowerSource
source=r/'donor';out=r/'guard-legacy';world=r/'guard-legacy.json'
try:initialize_tower(out,source,world,epoch='legacy-test')
except ValueError:pass
else:raise AssertionError('legacy enrollment accepted')
assert not out.exists() and not world.exists()
w=r/'old-founder/world.json';b=hashlib.sha256(w.read_bytes()).hexdigest()
try:SmallTowerSource(source,w).snapshot()
except PermissionError:pass
else:raise AssertionError('legacy world accepted')
assert hashlib.sha256(w.read_bytes()).hexdigest()==b
w=r/'new-founder/world.json';p=SmallTowerSource(source,w);q=p.observe()
assert q.world_epoch=='hunger-v2-test' and p.verify_receipt(q)
print(json.dumps(dict(legacy_enrollment_refused=True,no_partial_state=True,legacy_read_refused=True,legacy_unchanged=True,correct_receipt_verified=True)))
