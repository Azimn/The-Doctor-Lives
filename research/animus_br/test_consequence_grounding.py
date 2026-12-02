"""Actual mutable simulated-world effects, canonical admissions and SR-N04.
No autonomous action selection; host schedules the actions. No new brain state.
"""
from dataclasses import replace
import ctypes as C
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from doctor_lives.organs import SixOrganRuntime
from doctor_lives.neural import DEFAULT_CONFIG
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort, VirtualWorldReceipt
from research.animus_br.consequence_grounding import EffectLink,ground

class CabinetWorld:
    world_id="causal-cabinet"
    def __init__(self,epoch):
        self.world_epoch=epoch
        self.state="closed"
        self.receipts={}
        self.links={}
        self.sequence=0
        self.current="initial"
    def observe(self):
        event="view-"+self.current
        if ("observation",event) not in self.receipts:
            self.receipts["observation",event]=VirtualWorldReceipt(self.world_id,self.world_epoch,event,
                "observation","I see that the cabinet is "+self.state+".")
        return self.receipts["observation",event]
    def act(self,op,*,event_id,**args):
        if ("action",event_id) in self.receipts:
            r=self.receipts["action",event_id]
            if r.operation!=op or args:raise PermissionError("conflicting replay")
            return r
        if args or op not in ("open","close"):raise PermissionError("unknown operation")
        after="open" if op=="open" else "closed"
        if after==self.state:raise PermissionError("no state transition")
        before=self.state
        self.state=after
        self.sequence+=1
        self.current=event_id
        receipt=VirtualWorldReceipt(self.world_id,self.world_epoch,event_id,"action",
            "I "+("open" if op=="open" else "close")+" the cabinet.",operation=op)
        self.receipts["action",event_id]=receipt
        outcome=self.observe()
        self.links[event_id]=EffectLink(self.world_id,self.world_epoch,event_id,outcome.event_id,
            "pretorius","cabinet",op,before,after,self.sequence)
        return receipt
    def verify_receipt(self,receipt):
        return self.receipts.get((receipt.kind,receipt.event_id))==receipt
    def verify_effect_link(self,link):
        return self.links.get(link.action_event)==link

class Receipt(C.Structure):
    _fields_=[(n,C.c_uint32) for n in ("world","epoch","event","operation","memory")]+[("tick",C.c_uint64)]+[(n,C.c_uint8) for n in ("kind","successful","verified","admitted")]
class Link(C.Structure):
    _fields_=[(n,C.c_uint32) for n in ("world","epoch","action","outcome","operation","actor","object","before","after")]+[("sequence",C.c_uint64),("verified",C.c_uint8)]

def native(lib,env,a,b,af,bf,l):
    # Test adapter derives flags from original source verifier and canonical
    # memory validation; no untrusted flag or ID is accepted as authorization.
    from research.animus_br.consequence_grounding import memory_for
    ids={}
    def intern(x):
        if not x:return 0
        return ids.setdefault(x,len(ids)+1)
    def rec(r,f):
        row=memory_for(env._runtime._port.brain,r,f)
        return Receipt(*map(intern,(r.world_id,r.world_epoch,r.event_id,r.operation,f.memory_id)),
            row["created_tick"] if row else 0,1 if r.kind=="action" else 2,int(r.successful),
            int(env._provider.verify_receipt(r) and (r.world_id,r.world_epoch)==(env._world_id,env._epoch)),int(row is not None))
    x,y=rec(a,af),rec(b,bf)
    z=Link(*map(intern,(l.world,l.epoch,l.action_event,l.outcome_event,l.operation,l.actor,l.object_id,l.before,l.after)),
        l.sequence,int(env._provider.verify_effect_link(l) and (l.world,l.epoch)==(env._world_id,env._epoch)))
    return bool(lib.cr_eligible(C.byref(x),C.byref(y),C.byref(z)))

class ConsequenceTests(unittest.TestCase):
    def test_grounded_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            source=os.environ.get("SR_N04_C")
            if not source: self.fail("SR_N04_C must name pinned native source")
            so=root/"consequence.so"
            subprocess.run([os.environ.get("CC","cc"),"-std=c99","-pedantic","-Wall","-Wextra","-Werror","-O2","-shared","-fPIC",source,"-o",str(so)],check=True)
            lib=C.CDLL(str(so))
            lib.cr_eligible.argtypes=[C.POINTER(Receipt),C.POINTER(Receipt),C.POINTER(Link)]
            lib.cr_eligible.restype=C.c_int
            runtime=SixOrganRuntime.open(root/"brain",neural_config=dict(DEFAULT_CONFIG,seed=1842))
            world=CabinetWorld("epoch-a")
            env=VirtualWorldEnvironmentPort(runtime,world,authorized=True)
            first=env.observe()
            events=[]
            for i,op in enumerate(("open","close","open")):
                eid="act-"+str(i)
                af=env.act(op,event_id=eid)
                bf=env.observe()
                events.append((world.receipts["action",eid],world.observe(),af,bf,world.links[eid]))
            runtime.checkpoint()
            del env,runtime
            runtime=SixOrganRuntime.open(root/"brain")
            env=VirtualWorldEnvironmentPort(runtime,world,authorized=True)
            before=(runtime._port.brain.store.digest(),runtime._port.brain.store.tick,runtime._port.brain.neural.tick)
            counts={"positive":0,"negative":0,"parity":0}
            def check(args,expected):
                result=ground(env,*args)
                self.assertEqual(result is not None,expected)
                self.assertEqual(native(lib,env,*args),expected)
                counts["positive" if expected else "negative"]+=1
                counts["parity"]+=1
                if result:
                    self.assertEqual(result.action_memory,args[2].memory_id)
                    self.assertEqual(result.outcome_memory,args[3].memory_id)
                    self.assertTrue(result.first_person.startswith("I remember"))
            for args in events:check(args,True)
            a,b,af,bf,l=events[0]
            a2,b2,af2,bf2,l2=events[2]
            self.assertEqual(a.first_person,a2.first_person)
            self.assertEqual(b.first_person,b2.first_person)
            check((a,b2,af,bf2,l),False) # identical text, different occurrence
            check((a2,b,af2,bf,l2),False)
            check((a,b,af2,bf,l),False)
            check((a,b,af,bf2,l),False)
            check((a,b,af,first,l),False)
            check((a,b,af,bf,replace(l,actor="visitor")),False)
            check((a,b,af,bf,replace(l,object_id="other-cabinet")),False)
            check((a,b,af,bf,replace(l,after=l.before)),False)
            check((a,b,af,bf,replace(l,operation="close")),False)
            check((a,b,af,bf,replace(l,epoch="epoch-b")),False)
            check((replace(a,successful=False),b,af,bf,l),False)
            check((a,replace(b,world_epoch="epoch-b"),af,bf,l),False)
            check((a,b,af,bf,replace(l,sequence=2)),False)
            # Exact replay is not another effect or a new memory.
            replay=env.act("open",event_id="act-0")
            self.assertEqual(replay.status,"already_admitted")
            check((a,b,replay,bf,l),True)
            self.assertEqual(world.sequence,3)
            self.assertEqual((runtime._port.brain.store.digest(),runtime._port.brain.store.tick,runtime._port.brain.neural.tick),before)
            print(json.dumps(dict(counts,world_effects=world.sequence,checkpoint_reopen=True,
                canonical_state_unchanged=True,behavioral_qualification=False)))

if __name__=="__main__":unittest.main()
