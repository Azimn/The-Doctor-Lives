"""Research-only native recipe adapter. Original donor owns scene validation and output."""
import ctypes as C
import json
import random
from imagination_engine.core import ImaginationError, parse_scene
from phantasmagorium import fancy

U=C.c_uint32
class State(C.Structure):
    _fields_=[('w',U*624),('index',U)]

class NativeRandom(random.Random):
    def __init__(self,lib,seed):
        self.lib=lib;self.state=State();super().__init__(seed)
    def seed(self,a=None,version=2):
        if type(a) is not int or not 0<=a<2**63:raise ValueError('native seed domain')
        if self.lib.ph_rng_seed(C.byref(self.state),a):raise ValueError('native seed')
        self.gauss_next=None
    def random(self):
        x=C.c_double()
        if self.lib.ph_rng_random(C.byref(self.state),C.byref(x)):raise ValueError('native state')
        return x.value
    def getrandbits(self,k):
        if type(k) is not int or k<0:raise ValueError('native bit count')
        result=0;shift=0
        while k:
            word=U();n=min(k,32)
            if self.lib.ph_rng_bits(C.byref(self.state),n,C.byref(word)):raise ValueError('native state')
            result|=word.value<<shift;shift+=32;k-=n
        return result
    def getstate(self):return (3,tuple(self.state.w)+(self.state.index,),self.gauss_next)
    def setstate(self,state):
        version,words,gauss=state
        if version!=3 or len(words)!=625 or any(type(x) is not int or not 0<=x<2**32 for x in words) or words[-1]>624:raise ValueError('native MT state')
        if self.lib.ph_rng_restore(C.byref(self.state),(U*624)(*words[:-1]),624,words[-1]):raise ValueError('native MT state')
        self.gauss_next=gauss

def bind(path):
    lib=C.CDLL(str(path));lib.ph_rng_seed.argtypes=[C.POINTER(State),C.c_uint64]
    lib.ph_rng_restore.argtypes=[C.POINTER(State),C.POINTER(U),C.c_size_t,U]
    lib.ph_rng_bits.argtypes=[C.POINTER(State),U,C.POINTER(U)]
    lib.ph_rng_random.argtypes=[C.POINTER(State),C.POINTER(C.c_double)]
    lib.ph_recipe_order.argtypes=[C.POINTER(State),C.POINTER(C.c_char_p),U,C.c_int,C.POINTER(U),C.c_size_t,C.POINTER(U)]
    return lib

def recipes(rng,ids,extra):
    labels=[' '.join(fancy._label(x).split()).encode('ascii') for x in ids]
    out=(U*512)();count=U()
    k=rng.lib.ph_recipe_order(C.byref(rng.state),(C.c_char_p*len(ids))(*labels),len(ids),extra,out,512,C.byref(count))
    if k<0:raise RuntimeError('native recipe failure')
    return list(out[:k]),count.value

def draft(ids,code,extra):
    if code==2**32-1:return extra
    pair,k=divmod(code,4);t,a=divmod(pair,len(ids));target=ids[t];source=ids[a]
    if t==a:
        prop,value,phrase=fancy.SOLO[k];motif=fancy._short_motif(f'a {fancy._label(target)} {phrase}')
        return ([{'type':'set_property','entity':target,'property':prop,'value':value}],motif,[f'entity:{target}'],'impossible_quality')
    prop,phrase=fancy.TEMPLATES[k];motif=fancy._short_motif(f'a {fancy._label(target)} {phrase} {fancy._label(source)}')
    return ([{'type':'set_property','entity':target,'property':prop,'value':source}],motif,[f'entity:{target}',f'entity:{source}'],'cross_domain')

def free_fancy_native(request,lib):
    if not isinstance(request,dict):raise ImaginationError('fancy request must be an object')
    scene=parse_scene(request.get('initial_scene'));seed=request.get('seed',0);limit=request.get('max_fragments',8)
    if type(seed) is not int or not 0<=seed<2**63:raise ImaginationError('invalid fancy seed')
    if type(limit) is not int or not 1<=limit<=32:raise ImaginationError('invalid fancy candidate limit')
    if type(request.get('use_correspondences',False)) is not bool:raise ImaginationError('use_correspondences must be boolean')
    ids=sorted(scene.entities)
    if len(ids)>512:return fancy.free_fancy(request)
    rng=NativeRandom(lib,seed);extra=None
    if request.get('use_correspondences',False):
        graph=fancy.CorrespondenceGraph();cues=graph.extract(json.dumps(scene.as_dict(),ensure_ascii=False));suggestion=graph.correspond(cues,rng) if cues else None
        if suggestion and ids:
            target=rng.choice(ids);image=fancy._short_motif(suggestion['image'])
            if image:
                extra=([{'type':'set_property','entity':target,'property':'imagined_association','value':image}],image,[f'entity:{target}',f'correspondence:{suggestion["node_id"]}'],'fictional_correspondence')
    order,count=recipes(rng,ids,extra is not None);selected=[];seen=set()
    for code in order:
        edits,motif,refs,kind=draft(ids,code,extra)
        if motif is None:raise RuntimeError('native motif eligibility mismatch')
        candidate=fancy._candidate(scene,edits,motif,refs,kind)
        if candidate and candidate['fragment_id'] not in seen:
            seen.add(candidate['fragment_id']);selected.append(candidate)
            if len(selected)>=limit:break
    return {'schema_version':'0.5','engine':'cabinet_of_fancy','workspace':'hypothetical_only','mode':'free_fancy',
            'fragments':selected,'base_scene_unchanged':scene.as_dict(),
            'diagnostics':{'drafts':min(count,512),'emitted':len(selected),'rejected':min(count,512)-len(selected),'candidate_pool_cap':512},
            'limitations':['Novelty is deliberately symbolic and may be nonsensical','No real-world physical or causal validation','No authority to promote hypotheses to observations']}
