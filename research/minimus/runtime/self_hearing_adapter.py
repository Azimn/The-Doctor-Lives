"""Research-only native receipt substitution at the pinned subject boundary.

The original host retains linguistic validation, source authority, record_ingress,
canonical transactions and autobiographical acquisition. No fallback after a
native result. All other ingress paths remain the original implementation.
"""
from contextlib import contextmanager
import ctypes as C
import hashlib
from pathlib import Path
from unittest.mock import patch

PINS = {'tower_ipseity.py': 'ccc6f4a00578034fe301dc1b09accad8896b795d',
        'speech_emission.py': '5de59a67172b9c5b3b1d09ad323f81a0ffcc89b2',
        'first_person_governance.py': 'ff670a5be57ca80cb4ffa6d646f843a1ba9d89a9'}

class Span(C.Structure):
    _fields_ = [('p', C.c_char_p), ('n', C.c_int)]

def span(text):
    raw = text.encode('utf-8')
    if len(raw) > 2**31-1:
        raise ValueError('Native UTF-8 span exceeds signed integer domain')
    return Span(raw, len(raw))

def blob(path):
    raw = path.read_bytes()
    return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()

def bind(libpath):
    lib = C.CDLL(str(Path(libpath).resolve()))
    check = lib.min_speech_self_hearing
    check.argtypes = [C.c_char_p, Span, Span, Span, C.c_int, C.c_int64, C.c_int64]
    check.restype = C.c_int
    return check

def verify_host(host):
    root = Path(host.__file__).resolve().parent
    for name, pin in PINS.items():
        if blob(root/name) != pin:
            raise ValueError('Pinned reference source drift: '+name)

def validate_local(check, owner, exp, projected, host):
    """Return False for other paths; True only after the original lexical gate
    and native corroboration of the original acknowledged local-emission path.
    This is not an authorization source independent of TowerIpseity.
    """
    if (projected is not None or not exp.source.startswith('local-emission:')
            or exp.kind not in ('confirmed_written_utterance', 'perceived_utterance')
            or owner.store.meta(host.LABORATORY_OWNERSHIP) is None):
        return False
    if host.first_person_line(exp.text) != exp.text or not host._FIRST.match(exp.text):
        raise PermissionError('Tower input must be natural first-person experience')
    path = owner.brain.state_dir/'speech_emission.sqlite3'
    if not path.is_file():
        raise PermissionError('Missing acknowledged local emission')
    tick, neural = owner.store.tick, owner.brain.neural.tick
    if not (type(tick) is int and type(neural) is int and 0 <= tick < 2**63 and 0 <= neural < 2**63):
        raise PermissionError('Unsupported canonical clock domain')
    rc = check(bytes(path), span(exp.source), span(exp.kind), span(exp.text), int(bool(exp.external)), tick, neural)
    if rc != 1:
        raise PermissionError('Local emission lacks matching native acknowledged source')
    return True

@contextmanager
def installed(libpath):
    from doctor_lives import tower_ipseity as host
    verify_host(host)
    check = bind(libpath)
    original = host.TowerIpseity.validate_ingress
    counts = {'native_checks': 0, 'native_accepted': 0, 'other_paths': 0}
    def validate(owner, exp, projected):
        if (projected is None and exp.source.startswith('local-emission:')
                and exp.kind in ('confirmed_written_utterance', 'perceived_utterance')
                and owner.store.meta(host.LABORATORY_OWNERSHIP) is not None):
            counts['native_checks'] += 1
        if validate_local(check, owner, exp, projected, host):
            counts['native_accepted'] += 1
            return None
        counts['other_paths'] += 1
        return original(owner, exp, projected)
    with patch.object(host.TowerIpseity, 'validate_ingress', validate):
        yield counts
