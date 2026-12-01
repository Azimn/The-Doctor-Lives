"""IC-007 controlled virtual specimen task; no production provider or selector."""
from contextlib import contextmanager, closing
from dataclasses import asdict
from hashlib import sha256
import inspect,json,os,pathlib,re,textwrap
from unittest.mock import patch

TASK='minimus:ic007:controlled-task'
GAP='minimus:ic007:missing-assignment'
QUESTION='What do I remember of the specimen calibration assignment?'
ORIGIN='minimus_controlled_task_gap'
LABELS=('amber','cobalt')
PREFIX='virtual-world:minimus-specimen:'
PATTERN=re.compile(r'\bthe (amber|cobalt) specimen is assigned to this trial\b',re.I)

def stable(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(x):return sha256(stable(x).encode()).hexdigest()

class SpecimenWorld:
    """Independent bounded world; hidden assignment used only by world verification.

    Research fixture under a trusted local host, not cryptographic authentication.
    Single writer; whole-file atomic replacement, no power-loss claim.
    """
    world_id='minimus-specimen'
    def __init__(self,path):
        self.path=pathlib.Path(path);self._state=json.loads(self.path.read_text());self.world_epoch=self._state['epoch']
    @classmethod
    def create(cls,path,epoch,assignment):
        if assignment not in LABELS or pathlib.Path(path).exists():raise ValueError('invalid new fixture')
        pathlib.Path(path).write_text(stable(dict(epoch=epoch,assignment=assignment,phase='visible',actions={})))
        return cls(path)
    def _save(self):
        temp=self.path.with_suffix('.tmp');temp.write_text(stable(self._state));os.replace(temp,self.path)
    def _receipt(self,kind,event,text,op='',success=True):
        from doctor_lives.virtual_world_port import VirtualWorldReceipt
        return VirtualWorldReceipt(self.world_id,self.world_epoch,event,kind,text,op,success)
    def note(self):return self._receipt('observation','assignment-note','I read the specimen calibration assignment. I see that the '+self._state['assignment']+' specimen is assigned to this trial.')
    def covered(self):return self._receipt('observation','covered-note','I see two specimens, one amber and one cobalt. I cannot see my note.')
    def observe(self):return self.note() if self._state['phase']=='visible' else self.covered()
    def cover(self):
        if self._state['phase']!='visible':raise PermissionError('note already covered')
        self._state['phase']='covered';self._save()
    def act(self,op,*,event_id,**args):
        if op!='calibrate' or set(args)!={'specimen'} or args['specimen'] not in LABELS:raise PermissionError('invalid fixture action')
        label=args['specimen'];prior=self._state['actions'].get(event_id)
        if prior:
            if prior['label']!=label:raise PermissionError('conflicting physical replay')
            return self._action_receipt(event_id,prior)
        if self._state['phase']!='covered':raise PermissionError('physical task unavailable')
        row=dict(label=label,successful=label==self._state['assignment']);self._state['actions'][event_id]=row
        if row['successful']:self._state['phase']='complete'
        self._save();return self._action_receipt(event_id,row)
    def _action_receipt(self,event,row):
        return self._receipt('action',event,'I calibrated the '+row['label']+' specimen.' if row['successful'] else 'I could not calibrate that specimen.','calibrate',row['successful'])
    def verify_receipt(self,r):
        if r.kind=='observation':return r==self.note() or (self._state['phase']!='visible' and r==self.covered())
        row=self._state['actions'].get(r.event_id);return bool(row and r==self._action_receipt(r.event_id,row))
    def task_open(self):return self._state['phase']=='covered'
    def outcome(self):return dict(phase=self._state['phase'],action_count=len(self._state['actions']))


def load_task(brain,world):
    """Authenticate original acquisition and covered-note perception; no answer returned."""
    from doctor_lives.tower_ipseity import TowerIpseity,RECORD
    raw=brain.store.meta(TASK)
    if not raw or not world.task_open():return None
    t=json.loads(raw);p=t['payload']
    if t['sha256']!=digest(p) or p['epoch']!=world.world_epoch or p['status']!='open':return None
    h={e['key']:e for e in TowerIpseity(brain).verify_history()}
    for key,receipt in [('origin',world.note()),('covered',world.covered())]:
        row=brain.store.get_memory(p[key]);entry=h.get(RECORD+'acquisition:'+p[key]);source=PREFIX+world.world_epoch+':observation:'+receipt.event_id
        if (not row or not entry or not row['active'] or row['external'] or row['evidence_class']!='lived_runtime_memory' or row['source']!=source or row['text']!=receipt.first_person or not world.verify_receipt(receipt) or entry['phase']!='acquisition' or not any(x['organ']=='Sensus' and x['mode']=='percept' and x['text']==row['text'] and x['source_refs']==[p[key],row['source_event_id']] and x['attribution']=='lived' and x['external'] is True for x in entry['content'])):return None
    if h[RECORD+'acquisition:'+p['origin']]['sequence']>=h[RECORD+'acquisition:'+p['covered']]['sequence']:return None
    return p

@contextmanager
def installed(world):
    """Add one real missing-information gap to the original recall competition."""
    from doctor_lives import mnemosyne_pilot as mp,dream_resurfacing as dr
    from doctor_lives.subject_inquiry import validate_subject_inquiry
    validate_subject_inquiry(QUESTION)
    original=mp.MnemosyneEndogenousPilot.deliberate;src=textwrap.dedent(inspect.getsource(original));needle='    candidates.sort(key=lambda row: (-row[0], row[1]))';origin='"origin": "trusted_host_sensus_conflict_preview",'
    if src.count(needle)!=1 or src.count(origin)!=1:raise RuntimeError('original recall source drift')
    def gap(brain):return [(1.,GAP,QUESTION)] if load_task(brain,world) else []
    ns=dict(vars(mp),_ic007_gap=gap,_IC007_GAP=GAP,_IC007_ORIGIN=ORIGIN)
    exec(compile(src.replace(needle,'    candidates.extend(_ic007_gap(brain))\n'+needle).replace(origin,'"origin": (_IC007_ORIGIN if best and best[1]==_IC007_GAP else "trusted_host_sensus_conflict_preview"),'),'<IC-007 original recall competition>','exec'),ns)
    orig=dr.selected_recall_question
    def resolve(brain,rid):
        q=orig(brain,rid)
        if q is not None:return q
        with closing(brain.store.connect()) as db:row=db.execute('SELECT tick,trigger,selected_action,state_pressure_json FROM policy_decisions WHERE id=?',(rid,)).fetchone()
        if not row or row['tick']!=brain.store.tick or row['trigger']!=mp._TRIGGER or row['selected_action']!='recall':return None
        a=json.loads(row['state_pressure_json'])
        if a.get('origin')!=ORIGIN or a.get('selected_gap_ids')!=[GAP] or a.get('question_sha256')!=sha256(QUESTION.encode()).hexdigest() or not load_task(brain,world):return None
        return QUESTION
    with patch.object(mp.MnemosyneEndogenousPilot,'deliberate',ns['deliberate']),patch.object(dr,'selected_recall_question',resolve):yield


def extracted(text):
    """Only a recovered unambiguous detail, not a default or hidden world value."""
    if not isinstance(text,str):return None
    values=PATTERN.findall(text)
    return values[0].lower() if len(values)==1 else None


def recover_choice(brain,world,rid,*,withhold=False):
    """Translate a genuine current reconstruction; the world independently verifies.

    This is a controlled task adapter, not a native/Noesis motor selector.
    """
    from doctor_lives.tower_ipseity import TowerIpseity,RECORD
    from doctor_lives.mnemosyne_pilot import _TRIGGER
    from doctor_lives.mnemosyne_reconstruction import RECALL_PREFIX,PREFIX as TRACE_PREFIX,_root
    from doctor_lives.reconsolidation import TraceVersionLedger
    task=load_task(brain,world)
    if not task or not isinstance(rid,str):return None
    with closing(brain.store.connect()) as db:
        row=db.execute('SELECT tick,trigger,selected_action,state_pressure_json FROM policy_decisions WHERE id=?',(rid,)).fetchone()
    if not row or row['trigger']!=_TRIGGER or row['selected_action']!='recall' or row['tick']!=brain.store.tick:return None
    audit=json.loads(row['state_pressure_json'])
    if audit.get('origin')!=ORIGIN or audit.get('selected_gap_ids')!=[GAP] or audit.get('question_sha256')!=sha256(QUESTION.encode()).hexdigest():return None
    raw=brain.store.meta(RECALL_PREFIX+rid);trace=brain.store.meta(TRACE_PREFIX+task['origin'])
    if not raw or not trace:return None
    receipt=json.loads(raw)
    if receipt.get('source_memory')!=task['origin'] or receipt.get('world_fact_created') is not False:return None
    history={e['key']:e for e in TowerIpseity(brain).verify_history()};entry=history.get(RECORD+'recollection:'+rid);cover=history.get(RECORD+'acquisition:'+task['covered']);decision=history.get(RECORD+'recall-decision:'+rid)
    if not entry or not cover or not decision or not cover['sequence']<decision['sequence']<entry['sequence'] or entry['tick']!=row['tick'] or entry['phase']!='private_experience' or entry['content']!=[dict(organ='Mnemosyne',mode='recollection',text=receipt['subject_text'],source_refs=[rid],attribution='self_observed',external=False)]:return None
    ledger=TraceVersionLedger.from_json(trace);root=_root(brain.store.get_memory(task['origin']));versions=ledger.history(root.trace_lineage_id)
    if not versions or versions[0]!=root or receipt['parent'] not in {v.trace_id for v in versions} or (receipt['successor'] is not None and receipt['successor'] not in {v.trace_id for v in versions}):return None
    return None if withhold else extracted(entry['content'][0]['text'])
