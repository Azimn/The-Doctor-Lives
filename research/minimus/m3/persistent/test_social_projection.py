"""Synthetic typed claim tests using the exact pinned SR-N01 implementation."""
import ctypes as C
from dataclasses import replace
from pathlib import Path
import hashlib
import json
import random
import subprocess
import sys
import tempfile
from social_projection import Claim, project

PIN = '261cf66963d45ec586bd4dbf1484e0c1ab61482a'
FIELDS = ('subject', 'predicate', 'object', 'speaker', 'attitude_owner', 'polarity', 'modality', 'tense', 'act', 'object_class', 'resolved')


class NativeClaim(C.Structure):
    _fields_ = [(k, C.c_uint32 if i < 5 else C.c_uint8) for i, k in enumerate(FIELDS)]


def run(lib):
    lib.sr_compare.argtypes = [C.POINTER(NativeClaim), C.POINTER(NativeClaim)]
    lib.sr_compare.restype = C.c_int
    def compare(a, b):
        def native(c):
            values = [getattr(c, k) for k in FIELDS]
            if any(type(v) is not int or not 0 <= v <= (0xffffffff if i < 5 else 255) for i, v in enumerate(values)):
                return None
            return NativeClaim(*values)
        x, y = native(a), native(b)
        return lib.sr_compare(C.byref(x), C.byref(y)) if x is not None and y is not None else 0
    rng = random.Random(1011)
    scenarios = 0
    guards = 0
    for _ in range(128):
        me, peer, stranger, subject, predicate, context, obj, other, context2, pred2 = rng.sample(range(1, 1000000), 10)
        scope = (context, subject, predicate, 1)
        a = Claim('a', 1, context, subject, predicate, obj, me, 0, 1, 1, 1, 1, 0, 1, 'observation')
        b = Claim('b', 2, context, subject, predicate, obj, peer, peer, 1, 1, 1, 3, 0, 1, 'self_report')
        c = replace(b, source='c', sequence=3, polarity=0)
        def check(rows, relation, own, reported, **kw):
            nonlocal scenarios
            rows = list(rows); rng.shuffle(rows)
            x = project(me, peer, scope, rows, admitted=lambda c: True, compare=compare)
            assert (x['relation'], x['own']['status'], x['peer']['status']) == (relation, own, reported), x
            assert x['actor'] == peer and x['motor_authority'] is False
            for k, v in kw.items(): assert x['peer'][k] == v
            scenarios += 1
        check([a,b], 'agreement', 'observed','reported')
        check([a,c], 'disagreement', 'observed','reported')
        check([a,b,c], 'uncertain', 'observed','contested')
        check([a,b,replace(c,supersedes=('b',))], 'disagreement','observed','reported',superseded=('b',))
        check([a,c,replace(b,source='d',sequence=4,supersedes=('c',))], 'agreement','observed','reported',superseded=('c',))
        check([a,replace(b,speaker=stranger,attitude_owner=stranger)],'uncertain','observed','unknown')
        check([a,replace(b,speaker=stranger)],'uncertain','observed','unknown')
        check([a,replace(b,context=context2),replace(b,predicate=pred2),replace(b,tense=2)],'uncertain','observed','unknown')
        check([b], 'uncertain','unknown','reported')
        check([a,replace(b,modality=2)],'uncertain','observed','uncertain')
        check([a,replace(b,object=other)],'uncertain','observed','reported')
        check([a,b,b], 'agreement','observed','reported',sources=('b',))
        check([a,replace(b,polarity=0,object_class=0),replace(a,source='e',sequence=5,polarity=0)],'uncertain','contested','reported')
        check([], 'uncertain','unknown','unknown')
        for rows, admitted in [([a,b],lambda c:c.source!='b'),([a,b,replace(b,polarity=0)],lambda c:True),([a,replace(b,supersedes=('a',))],lambda c:True),([a,replace(b,supersedes=('missing',))],lambda c:True),([a,replace(b,resolved=2)],lambda c:True)]:
            try: project(me,peer,scope,rows,admitted=admitted,compare=compare)
            except PermissionError: guards+=1
            else: raise AssertionError('invalid claim accepted')
    return dict(identity_permutations=128,scenario_comparisons=scenarios,negative_controls=guards,semantic_source=PIN)


if __name__ == '__main__':
    source=Path(sys.argv[1]); raw=source.read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==PIN
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'sr.so'
        subprocess.run([sys.argv[2] if len(sys.argv)>2 else 'gcc','-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(source),'-o',str(path)],check=True)
        print(json.dumps(run(C.CDLL(str(path))),indent=2))
