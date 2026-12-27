"""IC-010: source-bound social hypotheses; one canonical memory owner."""
import re
from pathlib import Path
import social_knowledge as prior

PIN='9bbb36c38d7bc2bcb1332d5f71dc9b171e38b122'
PEERS=('Ada','Basil')
LABELS=('amber','cobalt')
KEYS=('ask_assignment','clarify_assignment','continue_assignment')
WORDING={'ask_assignment':'ask about the assignment','clarify_assignment':'clarify the assignment','continue_assignment':'continue discussing the assignment'}
REPORT=re.compile(r'I heard (Ada|Basil) say that (she|he) (believes|now believes) the assignment is (amber|cobalt)\.')
FACT=re.compile(r'I see that the assignment is (amber|cobalt)\.')
PRESENT=re.compile(r'I see (Ada|Basil) waiting to talk with me about the assignment\.')

class BeliefWorld(prior.SocialWorld):
    @classmethod
    def create(cls,path,epoch,partner,statements):
        if partner not in PEERS or any(len(s)!=3 or s[2] not in LABELS or (s[0]=='self' and s[1]!='observe') or (s[0]!='self' and (s[0] not in PEERS or s[1] not in ('report','revision'))) for s in statements):raise ValueError('invalid belief fixture')
        with Path(path).open('x') as f:f.write(prior.stable(dict(epoch=epoch,partner=partner,statements=statements,stage=0,actions={})))
        return cls(path)
    def prior(self,i):
        peer,kind,label=self._state['statements'][i]
        if peer=='self':return self.receipt('observation',f'prior-{i}',f'I see that the assignment is {label}.')
        pronoun='she' if peer=='Ada' else 'he';verb='now believes' if kind=='revision' else 'believes'
        return self.receipt('observation',f'prior-{i}',f'I heard {peer} say that {pronoun} {verb} the assignment is {label}.',actor=peer)
    def present(self):return self.receipt('observation','present',f"I see {self._state['partner']} waiting to talk with me about the assignment.")
    def offer_text(self,key):return 'I could '+WORDING[key]+' with '+self._state['partner']+'.'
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
        text={'ask_assignment':'asked about the assignment','clarify_assignment':'began clarifying the assignment','continue_assignment':'continued discussing the assignment'}[key]
        return self.receipt('action',event,'I '+text+' with '+self._state['partner']+'.',key,actor=self._state['partner'])


def hypothesis(rows):
    """Projection only. Explicit revision supersedes prior reports; preserve all source IDs."""
    active=[];retired=[]
    for sequence,mid,kind,label in sorted(rows):
        if kind=='revision':retired.extend(active);active=[]
        active.append((sequence,mid,kind,label))
    values=sorted({r[3] for r in active})
    return dict(status='unknown' if not values else 'reported' if len(values)==1 else 'contested',values=values,active_sources=[r[1] for r in active],superseded_sources=[r[1] for r in retired])


def project(brain,world,admission):
    from doctor_lives.tower_ipseity import TowerIpseity,RECORD
    targets=[PRESENT.fullmatch(e['text']) for e in admission['content'] if e['organ']=='Sensus' and e['mode']=='percept']
    targets=[m[1] for m in targets if m]
    if len(targets)!=1:raise PermissionError('no unique perceived partner')
    history={e['key']:e for e in TowerIpseity(brain).verify_history()};own=[];other=[];seen=set()
    for e in admission['content']:
        if e['organ']!='Mnemosyne' or e['mode']!='recollection' or e['external'] or len(e['source_refs'])!=1:continue
        report=REPORT.fullmatch(e['text']);fact=FACT.fullmatch(e['text'])
        if not fact and (not report or report[1]!=targets[0]):continue
        mid=e['source_refs'][0]
        if mid in seen:continue
        row=brain.store.get_memory(mid)
        if not row or not row['source'].startswith(prior.PREFIX+world.world_epoch+':observation:prior-'):continue
        receipt=world.prior(int(row['source'].rsplit('-',1)[1]));prior.verify_memory(brain,world,mid,receipt)
        if row['text']!=e['text'] or receipt.actor!=(None if fact else targets[0]):raise PermissionError('belief source mismatch')
        seq=history[RECORD+'acquisition:'+mid]['sequence'];seen.add(mid)
        if fact:own.append((seq,mid,'observe',fact[1]))
        else:other.append((seq,mid,'revision' if report[3]=='now believes' else 'report',report[4]))
    a=hypothesis(own);b=hypothesis(other)
    if a['status']=='reported':a['status']='observed'
    # Never infer another person's actual mental state or that they were corrected.
    relation='uncertain'
    if a['status']=='observed' and b['status']=='reported':relation='agreement' if a['values']==b['values'] else 'disagreement'
    return dict(partner=targets[0],own=a,partner_report=b,relation=relation,claim_scope='witnessed_report_not_mind',motor_authority=False)


def contribution(brain,world,admission,key,withhold):
    model=project(brain,world,admission)
    preferred={'agreement':'continue_assignment','disagreement':'clarify_assignment','uncertain':'ask_assignment'}[model['relation']]
    return (prior.WEIGHT if not withhold and key==preferred else 0.),dict(model,withheld=withhold)


def adapted():
    """Reuse pinned IC-009 select and dispatch; only fixture grammar/offer identity differ."""
    env=dict(vars(prior),SocialWorld=BeliefWorld,KEYS=KEYS,contribution=contribution)
    s=prior.checked(prior.select,PIN);exec(compile(s,'<IC010 reuse IC009 selection>','exec'),env)
    d=prior.checked(prior.dispatch,PIN)
    d=prior.splice(d,"'I intend to discuss '+k.split('_')[1]+' with '+world._state['partner']+'.'","'I intend to '+world.offer_text(k)[8:]")
    d=prior.splice(d,"'I could discuss '+key.split('_')[1]+' with '+world._state['partner']+'.'","world.offer_text(key)")
    exec(compile(d,'<IC010 reuse IC009 dispatch>','exec'),env)
    return env['select'],env['dispatch']

select,dispatch=adapted()
