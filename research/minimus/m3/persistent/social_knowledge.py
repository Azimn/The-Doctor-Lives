"""IC-009 bounded social research fixture. No production social or speech authority."""
from contextlib import closing
import hashlib, inspect, json, os, re, textwrap
from pathlib import Path
from unittest.mock import patch

PREFIX='virtual-world:minimus-social:'
TOPICS=('books','music')
KEYS=tuple('discuss_'+x for x in TOPICS)
WEIGHT=.10
PIN_SELECT='cca88920ef90f0b3e609f5a674cfc5b36899bd0d'
PIN_SUBJECT='e062da66c0970d4a10230fd07ce306d8bac8e2d0'
PATTERN=re.compile(r'I heard (Ada|Basil) say that (?:she|he) would rather talk about (books|music)\.')

def stable(x):return json.dumps(x,sort_keys=True,separators=(',',':'))

def splice(s,a,b):
    if s.count(a)!=1:raise RuntimeError('reference drift: '+a)
    return s.replace(a,b)

def checked(fn,pin):
    raw=Path(inspect.getsourcefile(fn)).read_bytes()
    if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=pin:raise RuntimeError('reference drift')
    return textwrap.dedent(inspect.getsource(fn))

class SocialWorld:
    world_id='minimus-social'
    def __init__(self,path):
        self.path=Path(path);self._state=json.loads(self.path.read_text());self.world_epoch=self._state['epoch']
    @classmethod
    def create(cls,path,epoch,partner,statements):
        if partner not in ('Ada','Basil') or any(p not in ('Ada','Basil') or t not in TOPICS for p,t in statements):raise ValueError('bad fixture')
        p=Path(path)
        with p.open('x') as f:f.write(stable(dict(epoch=epoch,partner=partner,statements=statements,stage=0,actions={})))
        return cls(p)
    def save(self):
        p=self.path.with_suffix('.tmp');p.write_text(stable(self._state));os.replace(p,self.path)
    def receipt(self,kind,event,text,op='',actor=None):
        from doctor_lives.virtual_world_port import VirtualWorldReceipt
        return VirtualWorldReceipt(self.world_id,self.world_epoch,event,kind,text,op,True,actor,0.,'social' if actor else None)
    def prior(self,i):
        p,t=self._state['statements'][i];pronoun='she' if p=='Ada' else 'he'
        return self.receipt('observation',f'prior-{i}',f'I heard {p} say that {pronoun} would rather talk about {t}.',actor=p)
    def present(self):
        return self.receipt('observation','present',f"I see {self._state['partner']} waiting to talk with me about books or music.")
    def observe(self):
        i=self._state['stage'];return self.prior(i) if i<len(self._state['statements']) else self.present()
    def advance(self):
        if self._state['stage']>=len(self._state['statements']):raise PermissionError('already present')
        self._state['stage']+=1;self.save()
    def offers(self):
        if self._state['stage']!=len(self._state['statements']) or self._state['actions']:return ()
        return tuple(dict(key=k,text='I could discuss '+k.split('_')[1]+' with '+self._state['partner']+'.') for k in KEYS)
    def action_receipt(self,event,key):
        return self.receipt('action',event,'I began discussing '+key.split('_')[1]+' with '+self._state['partner']+'.',key,actor=self._state['partner'])
    def act(self,op,*,event_id,**args):
        if op not in KEYS or args or event_id!='social-turn-1':raise PermissionError('invalid social act')
        prior=self._state['actions'].get(event_id)
        if prior:
            if prior!=op:raise PermissionError('conflicting social replay')
        else:
            if op not in {o['key'] for o in self.offers()}:raise PermissionError('unavailable offer')
            self._state['actions'][event_id]=op;self.save()
        return self.action_receipt(event_id,op)
    def verify_receipt(self,r):
        if r.kind=='observation':
            return any(r==self.prior(i) for i in range(min(self._state['stage']+1,len(self._state['statements'])))) or (self._state['stage']==len(self._state['statements']) and r==self.present())
        k=self._state['actions'].get(r.event_id);return bool(k and r==self.action_receipt(r.event_id,k))
    def alignment(self):
        # Evaluation only; never used by the selector. Either action is feasible.
        t={t for p,t in self._state['statements'] if p==self._state['partner']};k=self._state['actions'].get('social-turn-1')
        return None if len(t)!=1 or not k else k=='discuss_'+next(iter(t))


def open_runtime(path,world):
    from doctor_lives.organs import SixOrganRuntime
    from doctor_lives.tower_ipseity import TowerIpseity,LABORATORY_OWNERSHIP
    runtime=SixOrganRuntime.open(path);brain=runtime._port.brain
    key='minimus:ic009:world-binding';binding=stable(dict(epoch=world.world_epoch,world=world.world_id))
    old=brain.store.meta(key)
    if old is None:
        if brain.store.tick!=0:raise PermissionError('fresh fixture required')
        with brain.store.transaction() as db:
            brain.store.set_meta(key,binding,db);brain.store.set_meta(LABORATORY_OWNERSHIP,'required',db)
            subject=TowerIpseity(brain);subject.initialize_owned_state(db);subject.admit_pinned_preawakening(db)
            brain.store.bump_state_version(db)
    elif old!=binding:raise PermissionError('foreign world')
    return runtime


def verify_memory(brain,world,mid,receipt):
    from doctor_lives.tower_ipseity import TowerIpseity,RECORD
    row=brain.store.get_memory(mid);subject=TowerIpseity(brain)
    source=PREFIX+world.world_epoch+':'+receipt.kind+':'+receipt.event_id
    hist={e['key']:e for e in subject.verify_history()};entry=hist.get(RECORD+'acquisition:'+mid)
    if (not row or not entry or not row['active'] or row['external'] or row['evidence_class']!='lived_runtime_memory' or row['source']!=source or row['text']!=receipt.first_person or not world.verify_receipt(receipt) or mid not in subject.owned_memory_ids()):raise PermissionError('unverified owned memory')
    return row


def contribution(brain,world,admission,key,withhold):
    # Current target comes from the admitted present perception, not hidden preference.
    target=[re.fullmatch(r'I see (Ada|Basil) waiting to talk with me about books or music\.',e['text']) for e in admission['content'] if e['organ']=='Sensus' and e['mode']=='percept']
    targets=[m[1] for m in target if m]
    if len(targets)!=1:raise PermissionError('no unique perceived partner')
    matches=[]
    for e in admission['content']:
        if e['organ']!='Mnemosyne' or e['mode']!='recollection' or e['external'] or len(e['source_refs'])!=1:continue
        m=PATTERN.fullmatch(e['text'])
        if not m or m[1]!=targets[0]:continue
        mid=e['source_refs'][0];row=brain.store.get_memory(mid)
        if not row or not row['source'].startswith(PREFIX+world.world_epoch+':observation:prior-'):continue
        idx=int(row['source'].rsplit('-',1)[1]);receipt=world.prior(idx)
        verify_memory(brain,world,mid,receipt)
        if receipt.actor!=targets[0] or row['text']!=e['text']:raise PermissionError('partner attribution mismatch')
        matches.append((mid,m[2]))
    topics={t for _,t in matches}
    # No preference inference on missing or contradictory working-memory evidence.
    pressure=WEIGHT if not withhold and len(topics)==1 and key=='discuss_'+next(iter(topics)) else 0.
    return pressure,dict(partner=targets[0],sources=[m for m,_ in matches],topics=sorted(topics),withheld=withhold,claim_scope='witnessed_self_report',motor_authority=False)


def select(brain,world,mid,*,withhold=False):
    from doctor_lives import noesis_situated_choice as choice
    from doctor_lives.tower_ipseity import TowerIpseity,ownership_required
    if type(world) is not SocialWorld or not ownership_required(brain):raise PermissionError('fixture only')
    row=verify_memory(brain,world,mid,world.present());subject=TowerIpseity(brain)
    capture=splice(checked(TowerIpseity.capture,PIN_SUBJECT),'virtual-world:small-tower:',PREFIX)
    ns=dict(TowerIpseity.capture.__globals__);exec(compile(capture,'<IC009 capture>','exec'),ns)
    src=splice(checked(choice.select_world_affordance,PIN_SELECT),'virtual-world:small-tower:',PREFIX)
    for module in ('tower_development','tower_procedure','tower_prospective'):
        needle='    if tower_provider is not None:\n        from .'+module
        src=splice(src,needle,'    if tower_provider is not None and not _social_fixture:\n        from .'+module)
    src=splice(src,'        local[key] = {"tendency": tendency, "cue": cue,','        knowledge, social_audit = _knowledge(admission,key)\n        scores[key] += knowledge\n        local[key] = {"social_knowledge_pressure":knowledge,"social_knowledge":social_audit,"tendency": tendency, "cue": cue,')
    env=dict(choice.select_world_affordance.__globals__,_social_fixture=True,_knowledge=lambda a,k:contribution(brain,world,a,k,withhold));exec(compile(src,'<IC009 original Noesis>','exec'),env)
    offers=world.offers()
    if tuple(o['key'] for o in offers)!=KEYS:raise PermissionError('no live social offers')
    with patch.object(TowerIpseity,'capture',ns['capture']):
        return env['select_world_affordance'](brain,observation_memory_id=mid,observation_source=row['source'],narrative=(row['text'],),offers=offers,affordance_map=dict.fromkeys(KEYS,'approach'),regulatory_pressure={},tower_provider=world,subject=subject)


def dispatch(runtime,world,pid):
    from doctor_lives.tower_ipseity import TowerIpseity,RECORD
    from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
    brain=runtime._port.brain
    if type(world) is not SocialWorld or brain.store.meta('minimus:ic009:world-binding')!=stable(dict(epoch=world.world_epoch,world=world.world_id)):raise PermissionError('foreign provider')
    with closing(brain.store.connect()) as db:
        p=db.execute('SELECT * FROM policy_decisions WHERE id=?',(pid,)).fetchone();t=db.execute('SELECT id,text FROM thoughts WHERE generated_by=?',('noesis_world_affordance:'+pid,)).fetchone()
    if not p or not t or p['trigger']!='noesis_world_affordance':raise PermissionError('missing decision')
    audit=json.loads(p['state_pressure_json']);scores=json.loads(p['action_scores_json']);k=p['selected_action'];mid=audit['observation_memory_id'];verify_memory(brain,world,mid,world.present())
    history={e['key']:e for e in TowerIpseity(brain).verify_history()};d=history.get(RECORD+'decision:'+pid);a=history.get(audit['ipseity']['admission_key'])
    expected='I intend to discuss '+k.split('_')[1]+' with '+world._state['partner']+'.'
    if (set(scores)!=set(KEYS) or k!=max(sorted(scores),key=scores.get) or audit['candidate_final_scores']!=scores or audit['selector_authority']!='original_noesis' or audit['physical_authority']!='none' or not d or not a or d['sequence']<=a['sequence'] or a['sha256']!=audit['ipseity']['admission_sha256'] or t['text']!=expected or not any(e['organ']=='Noesis' and e['mode']=='intention' and e['text']==expected and e['source_refs']==[pid,t['id']] and not e['external'] for e in d['content'])):raise PermissionError('invalid owned social decision')
    if any(not any(e['organ']=='Corpus' and e['mode']=='expectation' and e['text']=='I could discuss '+key.split('_')[1]+' with '+world._state['partner']+'.' and e['source_refs']==[mid] for e in a['content']) for key in KEYS):raise PermissionError('missing offers')
    prior=world._state['actions'].get('social-turn-1')
    if prior is None and (p['tick']!=brain.store.tick or k not in {o['key'] for o in world.offers()}):raise PermissionError('stale decision')
    if prior is not None and prior!=k:raise PermissionError('conflicting replay')
    return VirtualWorldEnvironmentPort(runtime,world,authorized=True).act(k,event_id='social-turn-1')
