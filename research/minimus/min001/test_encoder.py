"""MIN-001 B1 component parity; exact checkout by default."""
import argparse
import ctypes as C
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unicodedata

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BLOB = 'a6c3125917062c07b923c17e27bc82cbaabbfaa5'
EXCERPT_FNV = 0x075e7d156022caf5c
ATOL, RTOL = 2e-6, 2e-5


def oracle(excerpt=None):
    if excerpt is None:
        data = (ROOT / 'doctor_lives/neural.py').read_bytes()
        data = data.replace(b'\r\n', b'\n')
        assert hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() == BLOB
        sys.path.insert(0, str(ROOT))
        from doctor_lives.neural import ExperienceEncoder, ACTIONS, SCALAR_KEYS
        return ExperienceEncoder(), ACTIONS, SCALAR_KEYS, 'certified_full_module'
    data = excerpt.read_bytes()
    fnv = 14695981039346656037
    for byte in data:
        fnv = ((fnv ^ byte) * 1099511628211) & ((1 << 64) - 1)
    assert len(data) == 1832 and fnv == EXCERPT_FNV
    env = {'np': np, 'hashlib': hashlib}
    exec(compile(data, str(excerpt), 'exec'), env)
    return env['ExperienceEncoder'](), env['ACTIONS'], env['SCALAR_KEYS'], 'verified_encoder_excerpt_only'


def run(lib, excerpt=None):
    enc, actions, keys, provenance = oracle(excerpt)
    hash8 = lib.minimus_hash8
    hash8.argtypes = [C.c_void_p, C.c_size_t, C.POINTER(C.c_uint64)]
    hash8.restype = C.c_int
    encode = lib.minimus_encode
    encode.argtypes = [C.c_void_p, C.c_size_t, C.POINTER(C.c_double), C.c_int, C.POINTER(C.c_float)]
    encode.restype = C.c_int
    rng = random.Random(1842)
    lower_ascii = [(i, chr(i).lower()) for i in range(128, 0x110000)
                   if any(c in "abcdefghijklmnopqrstuvwxyz0123456789'" for c in chr(i).lower())]
    assert lower_ascii == [(0x130, 'i\u0307'), (0x212a, 'k')], lower_ascii
    hash_count = 0
    for n in [0,1,127,128,129,255,256,257] + [rng.randrange(0, 4097) for _ in range(200)]:
        raw = rng.randbytes(n)
        h = C.c_uint64()
        assert hash8(raw, len(raw), C.byref(h)) == 0
        assert h.value == int.from_bytes(hashlib.blake2b(raw, digest_size=8).digest(), 'little')
        hash_count += 1
    texts = ['', '!!!', "I CAN'T DO THAT", 'alpha alpha alpha beta', '123 0 9',
             'a\nb\x00c', 'İA KELVIN', 'Éléphant café naïve', 'a😀b', 'ΣΟΣ sigma Σ',
             '漢字 A 中 B', "''' 123'45", 'a A a a', 'İİKKa']
    for n in [127,128,129,255,256,257]:
        texts.extend(['a'*n, 'a'*n+' '+ 'B'*(n+1)])
    alphabet = "abcXYZ0123'!? \t\n\x00İKÉßΣ漢😀\u0307"
    texts += [''.join(rng.choice(alphabet) for _ in range(rng.randrange(0, 513))) for _ in range(200)]
    # Ensure collisions are present rather than assuming that the selected words collide.
    bins = {}
    for i in range(10000):
        token = f'collision{i}'
        h = int.from_bytes(hashlib.blake2b(token.encode(), digest_size=8).digest(), 'little')
        idx = h % 512
        if idx in bins:
            texts.append(bins[idx]+' '+token+' '+bins[idx])
            break
        bins[idx] = token
    else:
        raise AssertionError('no hash collision')
    arr = (C.c_float*534)()
    max_err = 0.; cases = 0
    for i, text in enumerate(texts):
        raw = text.encode('utf-8')
        values = [(-2., 2., 0., .125, -.7, .99)[(i+j)%6] for j in range(12)]
        scalars = (C.c_double*12)(*values)
        for action in range(-1,10):
            assert encode(raw,len(raw),scalars,action,arr) == 0
            actual = np.ctypeslib.as_array(arr).copy()
            expected = enc.encode(text, dict(zip(keys,values)), None if action<0 else actions[action])
            err = np.abs(actual.astype(np.float64)-expected)
            assert np.all(err <= ATOL+RTOL*np.abs(expected)), (i, action, err.max())
            assert np.array_equal(actual!=0, expected!=0), (i, action, 'support')
            assert np.array_equal(actual[512:], expected[512:]), (i, action, 'channels')
            max_err = max(max_err, float(err.max())); cases += 1
    assert encode(None,0,None,-1,arr)==0 and not any(arr)
    invalid = [(b'\xc0\x80',2,None,-1),(b'\xe2\x82',2,None,-1),
               (b'\xed\xa0\x80',3,None,-1),(b'\xf4\x90\x80\x80',4,None,-1),
               (b'\x80',1,None,-1),(b'a',1,None,10),(b'a',1,None,-2),
               (b'a',1,(C.c_double*12)(float('nan')),-1),
               (b'a',1,(C.c_double*12)(float('inf')),-1),(None,1,None,-1)]
    for raw,n,scalars,action in invalid:
        for i in range(534): arr[i]=123.
        assert encode(raw,n,scalars,action,arr)!=0 and all(v==123. for v in arr)
    return {'status':'component_pass', 'oracle':provenance, 'hash_cases':hash_count,
            'texts':len(texts), 'encoder_cases':cases,'max_abs_error':max_err,
            'negative_controls':len(invalid),'unicode_version':unicodedata.unidata_version,
            'python':sys.version,'numpy':np.__version__}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--excerpt', type=Path, help='limited component evidence, not full oracle qualification')
    args = p.parse_args()
    with tempfile.TemporaryDirectory(prefix='minimus-encoder-') as tmp:
        lib = Path(tmp)/'encoder.so'
        subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-ffp-contract=off',
                        '-fno-fast-math','-Wall','-Wextra','-Werror','-shared','-fPIC',
                        str(HERE/'encoder.c'),'-lm','-o',str(lib)],check=True)
        print(json.dumps(run(C.CDLL(str(lib)),args.excerpt),indent=2))
