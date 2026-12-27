"""Pre-action Conclave binding, not a whole-brain custody test."""
import ctypes as C
import json
import pathlib
import subprocess
import sys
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

def run(cc):
    with tempfile.TemporaryDirectory() as td:
        so=pathlib.Path(td)/'binding.so'
        subprocess.run([cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC',str(HERE/'consequence_relation.c'),'-o',str(so)],check=True)
        lib=C.CDLL(str(so))
        ptr=[C.POINTER(Prediction),C.POINTER(Receipt),C.POINTER(Receipt),C.POINTER(Link)]
        lib.cr_conclave_direction.argtypes=ptr
        lib.cr_conclave_bind.argtypes=ptr+[C.POINTER(Prediction)]
        a=Receipt(1,2,3,4,5,20,1,1,1,1)
        b=Receipt(1,2,6,0,7,21,2,1,1,1)
        l=Link(1,2,3,6,4,8,9,10,11,12,1)
        p=Prediction(1,2,13,14,0,4,8,9,10,11,19,1,1,1)
        original=bytes(p)
        def bind(pred=p,act=a,out=b,link=l):
            dst=Prediction();C.memset(C.byref(dst),0xA5,C.sizeof(dst));before=bytes(dst)
            result=lib.cr_conclave_bind(C.byref(pred),C.byref(act),C.byref(out),C.byref(link),C.byref(dst))
            if not result: assert bytes(dst)==before
            return result,dst
        intact,first=bind();lesion,_=bind(change(p,verified=0))
        sham,sham_record=bind(change(p));restored,restored_record=bind(change(p))
        assert (intact,lesion,sham,restored)==(1,0,1,1)
        assert bytes(first)==bytes(sham_record)==bytes(restored_record)
        assert bytes(p)==original and first.action==a.event
        assert all(getattr(first,n)==getattr(p,n) for n,_ in p._fields_ if n!='action')
        assert lib.cr_conclave_direction(C.byref(p),C.byref(a),C.byref(b),C.byref(l))==0
        assert lib.cr_conclave_direction(C.byref(first),C.byref(a),C.byref(b),C.byref(l))==1
        contradiction,contrary=bind(change(p,expected_after=12))
        assert contradiction==2 and contrary.action==a.event
        # A bound record cannot be rebound to a later otherwise matching edge.
        a2=change(a,event=30,memory=31,tick=22);b2=change(b,event=32,memory=33,tick=23)
        l2=change(l,action=30,outcome=32,sequence=13)
        assert bind(first,a2,b2,l2)[0]==0
        assert lib.cr_conclave_direction(C.byref(first),C.byref(a2),C.byref(b2),C.byref(l2))==0
        controls=0
        for field,value in [('world',3),('epoch',3),('reading',0),('source_memory',5),('source_memory',7),('action',3),('operation',5),('actor',9),('object',8),('before',12),('expected_after',10),('created_tick',20),('source_kind',2),('verified',2),('admitted',0)]:
            assert bind(change(p,**{field:value}))[0]==0,(field,value);controls+=1
        for field,value in [('verified',0),('sequence',0),('after',10),('outcome',33)]:
            assert bind(link=change(l,**{field:value}))[0]==0;controls+=1
        for field,value in [('verified',0),('admitted',0),('successful',0)]:
            assert bind(act=change(a,**{field:value}))[0]==0;controls+=1
            assert bind(out=change(b,**{field:value}))[0]==0;controls+=1
        assert lib.cr_conclave_bind(C.byref(p),C.byref(a),C.byref(b),C.byref(l),None)==0
        print(json.dumps(dict(compiler=cc,intact=intact,lesion=lesion,sham=sham,restored=restored,contradiction=contradiction,negative_controls=controls+4,prediction_bytes=C.sizeof(Prediction),library_bytes=so.stat().st_size),sort_keys=True))

if __name__=='__main__':
    assert __debug__
    run(sys.argv[1] if len(sys.argv)>1 else 'gcc')
