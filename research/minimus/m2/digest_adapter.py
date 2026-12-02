"""IP-N03 differential bridge; native digest is returned, original is test oracle."""
import contextlib,hashlib,pathlib
from unittest.mock import patch
from ipseity_adapter import load
PIN='2c502cfa66e37d3dff7010e1ef76e0d11f3b2e97'

@contextlib.contextmanager
def installed(lib,counts,*,shadow=True):
    from doctor_lives import store
    raw=pathlib.Path(store.__file__).read_bytes()
    if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=PIN:raise RuntimeError('original store source drift')
    original=store.BrainStore.digest
    def digest(self):
        with contextlib.closing(self.connect()) as db:
            db.execute('PRAGMA query_only=ON');db.execute('BEGIN');load(db,lib)
            value=db.execute('SELECT minimus_state_digest()').fetchone()[0]
        if shadow and value!=original(self):raise AssertionError('native canonical digest mismatch')
        counts['digest']+=1
        return value
    with patch.object(store.BrainStore,'digest',digest):yield
