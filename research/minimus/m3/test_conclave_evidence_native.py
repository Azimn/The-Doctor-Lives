"""Native C99 Conclave consequence classifier, with strict causal controls.

Caller must first authenticate all canonical IDs and physical receipts. This
kernel cannot establish semantic truth or grant custody over those records.
"""
import ctypes as C
import json
import pathlib
import subprocess
import tempfile

HERE = pathlib.Path(__file__).resolve().parent

class Receipt(C.Structure):
    _fields_ = [(n,C.c_uint32) for n in ('world','epoch','event','operation','memory')] + [('tick',C.c_uint64)] + [(n,C.c_uint8) for n in ('kind','successful','verified','admitted')]

class Link(C.Structure):
    _fields_ = [(n,C.c_uint32) for n in ('world','epoch','action','outcome','operation','actor','object','before','after')] + [('sequence',C.c_uint64),('verified',C.c_uint8)]

class Prediction(C.Structure):
    _fields_ = [(n,C.c_uint32) for n in ('world','epoch','reading','source_memory','action','operation','actor','object','before','expected_after')] + [('created_tick',C.c_uint64)] + [(n,C.c_uint8) for n in ('source_kind','verified','admitted')]

def change(x, **fields):
    data={name:getattr(x,name) for name,_ in x._fields_};data.update(fields)
    return type(x)(**data)

def run(cc='gcc'):
    with tempfile.TemporaryDirectory(prefix='minimus-evidence-') as td:
        libpath=pathlib.Path(td)/'evidence.so'
        subprocess.run([cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(HERE/'consequence_relation.c'),'-o',str(libpath)],check=True)
        lib=C.CDLL(str(libpath))
        lib.cr_eligible.argtypes=[C.POINTER(Receipt),C.POINTER(Receipt),C.POINTER(Link)]
        lib.cr_conclave_direction.argtypes=[C.POINTER(Prediction),C.POINTER(Receipt),C.POINTER(Receipt),C.POINTER(Link)]
        a=Receipt(1,2,3,4,5,20,1,1,1,1)
        b=Receipt(1,2,6,0,7,21,2,1,1,1)
        l=Link(1,2,3,6,4,8,9,10,11,12,1)
        p=Prediction(1,2,13,14,3,4,8,9,10,11,19,1,1,1)
        assert lib.cr_eligible(C.byref(a),C.byref(b),C.byref(l))==1
        def direction(pred=p,act=a,out=b,link=l):
            return lib.cr_conclave_direction(C.byref(pred),C.byref(act),C.byref(out),C.byref(link))
        intact=direction();lesion=direction(change(p,verified=0))
        sham=direction(change(p));restored=direction(change(p))
        assert (intact,lesion,sham,restored)==(1,0,1,1)
        assert direction(change(p,expected_after=12))==2
        assert direction(change(p,expected_after=11),link=change(l,after=12))==2
        cases=0
        for field in ('world','epoch','reading','source_memory','action','operation','actor','object','before','expected_after','created_tick','source_kind','verified','admitted'):
            invalid=5 if field=='source_memory' else 10 if field=='expected_after' else 20 if field=='created_tick' else 0
            assert direction(change(p,**{field:invalid}))==0,(field,invalid);cases+=1
        for field,val in [('source_kind',2),('created_tick',21),('source_memory',7)]:
            assert direction(change(p,**{field:val}))==0;cases+=1
        for field,val in [('world',3),('epoch',3),('action',33),('operation',44),('actor',80),('object',90),('before',20)]:
            assert direction(link=change(l,**{field:val}))==0;cases+=1
        for field,val in [('world',3),('epoch',3),('event',33),('operation',44),('memory',7),('kind',2),('successful',0),('verified',0),('admitted',0),('tick',21)]:
            assert direction(act=change(a,**{field:val}))==0;cases+=1
        for field,val in [('world',3),('epoch',3),('event',33),('operation',44),('memory',5),('kind',1),('successful',0),('verified',0),('admitted',0),('tick',20)]:
            assert direction(out=change(b,**{field:val}))==0;cases+=1
        for field,val in [('verified',0),('sequence',0),('after',10),('outcome',33)]:
            assert direction(link=change(l,**{field:val}))==0;cases+=1
        print(json.dumps({'compiler':cc,'native_c99':True,'intact':intact,'lesion':lesion,'sham':sham,'restored':restored,'negative_controls':cases,'library_bytes':libpath.stat().st_size,'prediction_bytes':C.sizeof(Prediction),'receipt_bytes':C.sizeof(Receipt),'link_bytes':C.sizeof(Link)},sort_keys=True))
if __name__=='__main__':
    assert __debug__
    import sys
    run(sys.argv[1] if len(sys.argv)>1 else 'gcc')
