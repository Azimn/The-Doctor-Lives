"""AS-001 sequential adapter: original host owns state and every action."""
import contextlib, ctypes as C, hashlib, json, os, pathlib, struct, sys, tempfile
from unittest.mock import patch
import numpy as np
from build import git_blob, verify_build
HERE=pathlib.Path(__file__).resolve().parent
NEURAL_PIN='a6c3125917062c07b923c17e27bc82cbaabbfaa5'
ROOMS=('bedchamber','garden','kitchen','laboratory','library')

def state(net):
    from doctor_lives.neural import DEFAULT_CONFIG
    if net.cfg!=DEFAULT_CONFIG or net.n!=4096 or net.encoder.input_dim!=534:raise ValueError('unsupported neural configuration')
    if np.any(net.synaptic_tags) or np.any(net.noise_state) or net.state_gain!=1 or net.homeostasis_events or net.last_recurrent_gain is not None:raise ValueError('unsupported latent state')
    fields=[(net.W.indptr,'<u4'),(net.W.indices,'<u4'),(net.Win.indptr,'<u4'),(net.Win.indices,'<u4'),(net.excitatory,'u1'),(net.W.data,'<f4'),(net.Win.data,'<f4'),(net.eligibility,'<f4'),(net.v,'<f4'),(net.rate,'<f4'),(net.bias,'<f4'),(net.motor_w,'<f4'),(net.motor_b,'<f4')]
    raw=struct.pack('<8sIIQ',b'MINA0001',net.W.nnz,net.Win.nnz,net.tick)+b''.join(np.asarray(x,dtype=d).tobytes() for x,d in fields)
    return raw,fields

class NeuralBridge:
    def __init__(self,scratch):
        self.infile=scratch/'in.bin';self.outfile=scratch/'out.bin';self.lib=C.CDLL(str(HERE/'tower_bridge.so'));self.fn=self.lib.bridge_call
        self.fn.argtypes=[C.c_char_p,C.c_char_p,C.c_int,C.c_char_p,C.c_size_t,C.POINTER(C.c_double),C.c_float,C.c_int,C.POINTER(C.c_double)];self.fn.restype=C.c_int
        self.counts=dict(step=0,scores=0,reinforce=0)
    def call(self,net,op,text='',scalars=None,value=0.,flag=0):
        from doctor_lives.neural import ACTIONS
        raw,fields=state(net);self.infile.write_bytes(raw);data=text.encode('utf8');values=(C.c_double*12)(*((scalars or {}).get(k,0.) for k in net.encoder.scalar_keys));result=(C.c_double*10)()
        if self.fn(os.fsencode(self.infile),os.fsencode(self.outfile),op,data,len(data),values,value,flag,result)!=1:raise RuntimeError('native neural operation rejected')
        if op!=3:
            updated=self.outfile.read_bytes();magic,nw,ni,tick=struct.unpack_from('<8sIIQ',updated)
            if len(updated)!=len(raw) or (magic,nw,ni,tick)!=(b'MINA0001',net.W.nnz,net.Win.nnz,net.tick+(op==1)):raise RuntimeError('bad native checkpoint')
            pos=24;arrays=[]
            for i,(old,dtype) in enumerate(fields):
                dt=np.dtype(dtype);end=pos+old.size*dt.itemsize;arr=np.frombuffer(updated[pos:end],dtype=dt).reshape(old.shape).copy();pos=end
                if not np.all(np.isfinite(arr)) or (i in (0,1,2,3,4,6) and not np.array_equal(arr,old)):raise RuntimeError('native graph or value drift')
                arrays.append(arr)
            net.W.data[:]=arrays[5];net.eligibility=arrays[7];net.v=arrays[8];net.rate=arrays[9];net.bias=arrays[10];net.motor_w=arrays[11];net.motor_b=arrays[12];net.tick=tick
        return dict(zip(ACTIONS,result))
    @contextlib.contextmanager
    def installed(self):
        from doctor_lives.neural import PretoriusRecurrentSubstrate as Net,ACTIONS
        def step(net,text,scalars=None,reward=0.,learn=True,confidence=1.):
            result=self.call(net,1,text,scalars,reward,int(learn));self.counts['step']+=1
            net.last_diagnostics=dict(plastic_gate=1.,state_saturation=float(np.mean((net.rate<.01)|(net.rate>.99))),state_gain=1.,synaptic_tag_norm=0.,recurrent_gain=None,homeostasis_events=0);return result
        def scores(net):
            r=self.call(net,3);self.counts['scores']+=1;return r
        def reinforce(net,action,strength=1.):
            if action in ACTIONS:self.call(net,2,value=strength,flag=ACTIONS.index(action));self.counts['reinforce']+=1
        with patch.object(Net,'step',step),patch.object(Net,'action_scores',scores),patch.object(Net,'reinforce_action',reinforce):yield

@contextlib.contextmanager
def leaves(counts):
    from doctor_lives import tower_sensus as se,tower_corpus as co,tower_prospective as tp,dream_retention as dr,dream_resurfacing as ds
    lib=C.CDLL(str(HERE/'organ_kernels.so'));D=C.c_double;I=C.c_int;P=C.c_char_p;L=C.c_int64
    lib.m3_line_kind.argtypes=[P];lib.m3_fatigue.argtypes=[C.POINTER(P),C.c_size_t,I,D,C.POINTER(D),C.POINTER(D)]
    lib.m3_first_step.argtypes=[C.POINTER(C.c_uint32),I,I];lib.m3_dream_strength.argtypes=[I,L,L,L,L,D,C.POINTER(D),C.POINTER(D)]
    def line(text):
        if '\0' in text:raise ValueError('invalid source line')
        k=lib.m3_line_kind(text.encode());counts['sensus']+=1
        if 0<=k<5:return 'interoception',('hunger','fatigue','comfort','affiliation','stimulation')[k],'body',(('type','body'),)
        if k==5:return 'spatial','location','room',(('type','room'),('label',text))
        if k in (6,7,8,9):
            ch,attr,typ=(('spatial','adjacent_route','route'),('vision','appearance','visible'),('hearing','sound','sound'),('spatial','situated_context','context'))[k-6]
            return ch,attr,text,(('type',typ),('label',text))
        raise ValueError('native line rejected')
    def fatigue(lines,*,complete):
        if any('\0' in s for s in lines):raise ValueError('invalid source line')
        arr=(P*len(lines))(*(s.encode() for s in lines));target=D();felt=D();band=lib.m3_fatigue(arr,len(lines),int(complete),.5,C.byref(target),C.byref(felt));counts['corpus']+=1
        if not 0<=band<=3:raise ValueError('native fatigue rejected')
        return ('unknown','no_reported_fatigue','tired','worn_out')[band],target.value if band else None
    def route(graph,start,target):
        if not start or not target or start==target:return None
        if start not in ROOMS or target not in ROOMS or any(k not in ROOMS or any(x not in ROOMS for x in v) for k,v in graph.items()):raise ValueError('noncanonical route graph')
        edges=(C.c_uint32*5)(*(sum(1<<ROOMS.index(x) for x in set(graph.get(k,()))) for k in ROOMS));r=lib.m3_first_step(edges,ROOMS.index(start),ROOMS.index(target));counts['route']+=1
        if r==-1:return None
        if not 0<=r<5:raise ValueError('native route rejected')
        return 'move_'+ROOMS[r]
    def decay(row,now):
        if not dr.is_dream_recollection(row):return 1.,1.
        s=D();a=D();last=row['last_rehearsed_tick'];r=lib.m3_dream_strength(1,int(row['created_tick']),int(now),max(0,int(row['rehearsal_count'])),-1 if last is None else int(last),float(row['base_salience']),C.byref(s),C.byref(a));counts['dream_decay']+=1
        if r:raise ValueError('native decay rejected')
        return s.value,a.value
    def strength(row,now):return decay(row,now)[0]
    def access(row,now):return decay(row,now)[1]
    with patch.object(se,'_line_spec',line),patch.object(co,'fatigue_target',fatigue),patch.object(tp,'first_step',route),patch.object(dr,'dream_strength',strength),patch.object(dr,'dream_accessibility',access),patch.object(ds,'dream_strength',strength),patch.object(ds,'dream_accessibility',access):yield

@contextlib.contextmanager
def assembled():
    import ic_integrated
    from doctor_lives import tower_prospective as tp
    original_reserve=tp.reserve
    counts=dict(sensus=0,corpus=0,route=0,dream_decay=0,reference_origin_reserve=0)
    with tempfile.TemporaryDirectory(prefix='minimus-bridge-') as tmp:
        bridge=NeuralBridge(pathlib.Path(tmp))
        with bridge.installed(),leaves(counts),ic_integrated.installed() as native:
            native_reserve=tp.reserve
            def reserve(store,db,request,*,subject=None):
                pid=request['policyRef']
                if pid:
                    row=db.execute('SELECT selected_action,state_pressure_json FROM policy_decisions WHERE id=?',(pid,)).fetchone()
                    if row:
                        p=json.loads(row[1]).get('prospective_goals') or {};c=p.get('candidates',{}).get(row[0])
                        if c and (c.get('origin_kind') is not None or row[0]!='move_'+c['room']):
                            counts['reference_origin_reserve']+=1;return original_reserve(store,db,request,subject=subject)
                return native_reserve(store,db,request,subject=subject)
            with patch.object(tp,'reserve',reserve):yield {'neural':bridge.counts,'leaf':counts,'participant':native}

def worker(root,archive,work,index,profile):
    verify_build(HERE);sys.path.insert(0,str(root));os.environ['PRETORIUS_PHANTA_DONOR']=str(archive)
    if git_blob((root/'doctor_lives/neural.py').read_bytes())!=NEURAL_PIN:raise ValueError('neural reference drift')
    import ic_integrated as ic, individual_continuity as lifecycle, activation_v3 as activation
    from doctor_lives.small_tower import run_tower_pulse
    from doctor_lives.store import BrainStore
    import uuid
    counts=dict(candidate=0,reserved=0,reacquired=0);ids=(uuid.UUID(int=(index+1)*100000+n+1) for n in range(99999))
    with patch('uuid.uuid4',side_effect=lambda:next(ids)),(assembled() if profile=='native' else contextlib.nullcontext({})) as calls,activation.installed(counts):
        p=run_tower_pulse(work/'state',root/'pinned-tower',work/'world.json',authorize=True,steps=100,_background_lease=lifecycle.LEASE,_background_every_ticks=10,_background_during_activity=True,require_phantasmagorium=True)
        s=ic.inspect(work/'state',work/'world.json',root/'pinned-tower')
        with contextlib.closing(BrainStore(work/'state'/'brain.sqlite3').connect()) as db:
            policies=[dict(r) for r in db.execute('SELECT id,base_action_scores_json,action_scores_json FROM policy_decisions ORDER BY rowid')]
            for row in policies:
                for k in ('base_action_scores_json','action_scores_json'):row[k]=json.loads(row[k])
        receipt=p['source_receipt']
        return dict(choice=p['choice'],policy=p['policy_id'],elapsed=receipt['elapsed'],state=s,scores=policies,calls=calls,activation=counts)
