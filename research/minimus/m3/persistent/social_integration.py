"""IC-012: generic typed social fixture through original Noesis, research only."""
import ctypes as C
import re
from pathlib import Path
import social_knowledge as prior
from social_projection import Claim, project

PIN='9bbb36c38d7bc2bcb1332d5f71dc9b171e38b122'
KEYS=('ask','clarify','continue','defer')
WORDING={'ask':'ask about','clarify':'clarify','continue':'continue discussing','defer':'defer discussing'}
TERM=r'[a-z]+(?: [a-z]+){0,3}'
CONTENT=re.compile(rf'the (?P<subject>{TERM}?) is (?P<negative>not )?(?P<object>{TERM})\.')
ACTOR=re.compile(r'[A-Za-z][A-Za-z0-9_]{0,39}')

class World(prior.SocialWorld):
    @classmethod
    def create(cls,path,epoch,partner,subject,prop,statements):
        if not ACTOR.fullmatch(partner) or not re.fullmatch(TERM,subject) or not re.fullmatch(TERM,prop):raise ValueError('invalid fixture scope')
        for actor,sub,obj,positive in statements:
            if (actor is not None and not ACTOR.fullmatch(actor)) or not re.fullmatch(TERM,sub) or not re.fullmatch(TERM,obj) or type(positive) is not bool:raise ValueError('invalid fixture statement')
        with Path(path).open('x') as f:f.write(prior.stable(dict(epoch=epoch,partner=partner,subject=subject,prop=prop,statements=statements,stage=0,actions={})))
        return cls(path)
    def prior(self,i):
        actor,sub,obj,positive=self._state['statements'][i]
        text=('I see that ' if actor is None else f'I heard {actor} say that ')+f'the {sub} is '+('' if positive else 'not ')+obj+'.'
        return self.receipt('observation',f'prior-{i}',text,actor=actor)
    def present(self):
        from doctor_lives.virtual_world_port import VirtualWorldReceipt
        s=self._state;return VirtualWorldReceipt(self.world_id,self.world_epoch,'present','observation',f"I see {s['partner']} waiting to discuss whether the {s['subject']} is {s['prop']}.",actor=s['partner'])
    def offer_text(self,key):return f"I could {WORDING[key]} whether the {self._state['subject']} is {self._state['prop']} with {self._state['partner']}."
    def offers(self):
        if self._state['stage']!=len(self._state['statements']) or self._state['actions']:return ()
        return tuple(dict(key=k,text=self.offer_text(k)) for k in KEYS)
    def act(self,op,*,event_id,**args):
        if op not in KEYS or args or event_id!='social-turn-1':raise PermissionError('invalid act')
        old=self._state['actions'].get(event_id)
        if old is not None and old!=op:raise PermissionError('conflicting replay')
        if old is None:
            if op not in {o['key'] for o in self.offers()}:raise PermissionError('unavailable offer')
            self._state['actions'][event_id]=op;self.save()
        return self.action_receipt(event_id,op)
    def action_receipt(self,event,key):
        verb={'ask':'asked about','clarify':'began clarifying','continue':'continued discussing','defer':'deferred discussing'}[key]
        return self.receipt('action',event,f"I {verb} whether the {self._state['subject']} is {self._state['prop']} with {self._state['partner']}.",key,actor=self._state['partner'])

class NativeClaim(C.Structure):
    _fields_=[(k,C.c_uint32) for k in ('subject','predicate','object','speaker','attitude_owner')]+[(k,C.c_uint8) for k in ('polarity','modality','tense','act','object_class','resolved')]

def comparator(path):
    lib=C.CDLL(str(Path(path).resolve()));fn=lib.sr_compare;fn.argtypes=[C.POINTER(NativeClaim)]*2;fn.restype=C.c_int
    def compare(a,b):
        def pack(c):return NativeClaim(*(getattr(c,k) for k,_ in NativeClaim._fields_))
        return fn(C.byref(pack(a)),C.byref(pack(b)))
    return compare

def projection(brain,world,admission,mid,compare):
    from doctor_lives.tower_ipseity import TowerIpseity,RECORD
    current=world.present();prior.verify_memory(brain,world,mid,current)
    if not any(e['organ']=='Sensus' and e['mode']=='percept' and not e['external'] and e['source_refs']==[mid] and e['text']==current.first_person for e in admission['content']):raise PermissionError('no admitted interlocutor')
    # Scope extracted from verified perception, not an answer or hidden mental state.
    m=re.fullmatch(rf'I see {re.escape(current.actor)} waiting to discuss whether the ({TERM}?) is ({TERM})\.',current.first_person)
    if not m:raise PermissionError('unresolved topic')
    ids={}
    def intern(kind,value):
        key=(kind,value)
        if key not in ids:ids[key]=len(ids)+1
        return ids[key]
    me=intern('self',world.world_epoch);peer=intern('actor',current.actor);context=intern('context',world.world_epoch)
    scope=(context,intern('subject',m[1]),intern('predicate','is'),1)
    history={e['key']:e for e in TowerIpseity(brain).verify_history()};claims=[]
    for e in admission['content']:
        if e['organ']!='Mnemosyne' or e['mode']!='recollection' or e['external'] or len(e['source_refs'])!=1:continue
        rid=e['source_refs'][0];row=brain.store.get_memory(rid)
        if not row or not row['source'].startswith(prior.PREFIX+world.world_epoch+':observation:prior-'):continue
        receipt=world.prior(int(row['source'].rsplit('-',1)[1]));prior.verify_memory(brain,world,rid,receipt)
        if row['text']!=e['text']:raise PermissionError('recollection text mismatch')
        actor=receipt.actor;prefix='I see that ' if actor is None else f'I heard {actor} say that '
        match=CONTENT.fullmatch(e['text'][len(prefix):]) if e['text'].startswith(prefix) else None
        # This grammar does not establish exclusivity between different properties.
        if not match or match['object']!=m[2]:continue
        who=me if actor is None else intern('actor',actor)
        claims.append(Claim(rid,history[RECORD+'acquisition:'+rid]['sequence'],context,intern('subject',match['subject']),scope[2],intern('object',match['object']),who,0 if actor is None else who,int(not match['negative']),1,1,1 if actor is None else 3,0,1,'observation' if actor is None else 'self_report'))
    model=project(me,peer,scope,claims,admitted=lambda c:c in claims,compare=compare)
    return dict(model,partner=current.actor,subject=m[1],claim_scope='witnessed_report_not_mind')

def choose(brain,world,mid,compare,*,withhold=False,competing=False):
    def contribution(brain,world,admission,key,withhold):
        model=projection(brain,world,admission,mid,compare)
        target={'agreement':'continue','disagreement':'clarify','uncertain':'ask'}[model['relation']]
        return (prior.WEIGHT if not withhold and key==target else 0.),dict(model,withheld=withhold)
    env=dict(vars(prior),SocialWorld=World,KEYS=KEYS,contribution=contribution,_competing=competing)
    s=prior.checked(prior.select,PIN);s=prior.splice(s,'regulatory_pressure={},tower_provider=world','regulatory_pressure={"defer":.18} if _competing else {},tower_provider=world')
    exec(compile(s,'<IC012 pinned original Noesis adapter>','exec'),env)
    return env['select'](brain,world,mid,withhold=withhold)

def dispatch(runtime,world,pid):
    env=dict(vars(prior),SocialWorld=World,KEYS=KEYS)
    s=prior.checked(prior.dispatch,PIN)
    s=prior.splice(s,"'I intend to discuss '+k.split('_')[1]+' with '+world._state['partner']+'.'","'I intend to '+world.offer_text(k)[8:]")
    s=prior.splice(s,"'I could discuss '+key.split('_')[1]+' with '+world._state['partner']+'.'","world.offer_text(key)")
    exec(compile(s,'<IC012 pinned dispatch>','exec'),env)
    return env['dispatch'](runtime,world,pid)
