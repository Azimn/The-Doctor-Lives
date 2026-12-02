"""MN-N05: scoped native arithmetic and successor guard in original P6 authority.
Original factories, P3/P5 chain, P6D, audit and ledger remain authoritative.
"""
import contextlib, ctypes as C, hashlib, inspect, pathlib
from unittest.mock import patch
D=C.c_double; I=C.c_int; P=C.POINTER(D)
class Bytes(C.Structure):
    _fields_=[('p',C.c_char_p),('n',C.c_size_t)]
def span(s):
    b=s.encode('utf8');return Bytes(b,len(b))
@contextlib.contextmanager
def installed(libpath,counts):
    from doctor_lives import reconsolidation as r
    raw=pathlib.Path(inspect.getfile(r)).read_bytes()
    assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()=='ac13a669dcb897383688634c00fa40cc3232c2ea'
    lib=C.CDLL(str(libpath))
    lib.mn_p6_delta.argtypes=[D,D,D,D,I,P];lib.mn_p6_delta.restype=I
    lib.mn_version_guard.argtypes=[C.c_uint64,C.c_uint64]+[Bytes]*14
    lib.mn_version_guard.restype=I
    old_delta=r._bounded_delta;old_loss=r._bounded_loss
    old_append=r.TraceVersionLedger._append_verified
    def calc(current,bound,cap,drive,loss):
        out=D()
        if lib.mn_p6_delta(current,bound,cap,drive,loss,C.byref(out)):raise ValueError('native P6 rejected')
        counts['loss' if loss else 'delta']+=1
        return out.value
    def delta(current,*,ceiling,max_delta,drive):
        v=calc(current,ceiling,max_delta,drive,0)
        assert v==old_delta(current,ceiling=ceiling,max_delta=max_delta,drive=drive)
        return v
    def loss(current,*,floor,max_loss,drive):
        v=calc(current,floor,max_loss,drive,1)
        assert v==old_loss(current,floor=floor,max_loss=max_loss,drive=drive)
        return v
    def append(self,*,parent,successor,decision_json):
        import json
        from dataclasses import asdict
        audit=json.loads(decision_json)
        latest=self.latest(parent.trace_lineage_id)
        if not (0<=parent.version<2**64 and 0<=successor.version<2**64):raise ValueError('unsupported native version')
        values=(latest.trace_id,parent.trace_id,successor.parent_trace_id,successor.trace_id,
            parent.trace_lineage_id,successor.trace_lineage_id,
            r._stable_json([asdict(e) for e in parent.protected_evidence]),
            r._stable_json([asdict(e) for e in successor.protected_evidence]),
            parent.snapshot_digest,audit.get('old_trace_digest'),
            successor.reconsolidation_decision_fingerprint,audit.get('decision_fingerprint'),
            successor.reconsolidation_event_id,audit.get('recollection_event_id'))
        if any(not isinstance(x,str) or not x for x in values):raise ValueError('missing native lineage field')
        if not lib.mn_version_guard(parent.version,successor.version,*map(span,values)):raise ValueError('native lineage rejected')
        counts['guard']+=1
        return old_append(self,parent=parent,successor=successor,decision_json=decision_json)
    with patch.object(r,'_bounded_delta',delta),patch.object(r,'_bounded_loss',loss),patch.object(r.TraceVersionLedger,'_append_verified',append):
        yield
