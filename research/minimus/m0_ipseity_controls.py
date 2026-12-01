"""Reference-only transaction controls on disposable synthetic source rows."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

PINS={'tower_ipseity.py':'e062da66c0970d4a10230fd07ce306d8bac8e2d0','store.py':'921391b1bd78a9bc5335d6dbf09050c293f41974','phenomenology.py':'b7b3afea80187438bef3480bb114880751445599'}

def run(root):
    def verify():
        for name,pin in PINS.items():
            raw=(root/'doctor_lives'/name).read_bytes()
            assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==pin,name
    verify();sys.path.insert(0,str(root))
    from doctor_lives.store import BrainStore
    from doctor_lives.tower_ipseity import TowerIpseity, HEAD, RECORD
    from doctor_lives.phenomenology import PhenomenalMode, SubjectiveSourceKind
    results=[]
    def passed(name):results.append(name)
    def reject(fn):
        try:fn()
        except PermissionError:return
        raise AssertionError('expected rejection')
    with tempfile.TemporaryDirectory(prefix='minimus-ipseity-') as tmp:
        path=Path(tmp)/'brain.sqlite3';store=BrainStore(path)
        brain=SimpleNamespace(store=store,neural=SimpleNamespace(tick=0));subject=TowerIpseity(brain)
        def fixture(label,plane='owned'):
            text='I see a '+label+'.';source='virtual-world:small-tower:research:'+label
            with store.transaction() as db:
                tick=store.advance_tick(db)
                eid=store.event(db,tick,'observation',source,{'text':text},'lived_runtime_memory',False,1.)
                mid=store.add_memory(db,tick,text,source,'observation','lived_runtime_memory',False,1.,True,.5,source_event_id=eid,classification={'autobiographical_class':'lived_runtime_memory','wording':'paraphrased','classification_reasoning':{'fixture':True}},plane=plane)
            event=subject.event('Sensus',text,PhenomenalMode.PERCEPT,(mid,eid),attribution=SubjectiveSourceKind.LIVED)
            return mid,event,text
        def admit(mid,event):
            with store.transaction() as db:return subject.record(db,'acquisition:'+mid,(event,),phase='acquisition',memory_id=mid)
        mid,event,text=fixture('lamp')
        assert mid not in subject.owned_memory_ids();passed('declaration_not_ownership')
        entry=admit(mid,event);assert subject.owned_memory_ids()=={mid};passed('typed_binding')
        before=store.digest();assert admit(mid,event)==entry and store.digest()==before;passed('exact_replay')
        other=subject.event('Sensus','I see another lamp.',PhenomenalMode.PERCEPT,event[1].source_state_refs,attribution=SubjectiveSourceKind.LIVED)
        reject(lambda:admit(mid,other));assert store.digest()==before;passed('conflicting_replay')
        evidence,ev,_=fixture('book','evidence');before=store.digest();reject(lambda:admit(evidence,ev));assert store.digest()==before;passed('evidence_plane')
        with store.transaction() as db:db.execute('UPDATE memories SET text=? WHERE id=?',('I see a clock.',mid))
        assert mid not in subject.owned_memory_ids()
        with store.transaction() as db:db.execute('UPDATE memories SET text=? WHERE id=?',(text,mid))
        assert subject.owned_memory_ids()=={mid};passed('fingerprint_loss_and_restore')
        transient,ev,_=fixture('chair');assert subject.owned_memory_ids()=={mid}
        before=store.digest();head=store.meta(HEAD)
        try:
            with store.transaction() as db:
                subject.record(db,'acquisition:'+transient,(ev,),phase='acquisition',memory_id=transient)
                raise RuntimeError('fixture rollback')
        except RuntimeError as exc:assert str(exc)=='fixture rollback'
        assert store.digest()==before and store.meta(HEAD)==head and subject.owned_memory_ids()=={mid};passed('rollback_and_cache')
        reopened=TowerIpseity(SimpleNamespace(store=BrainStore(path),neural=SimpleNamespace(tick=0)))
        assert reopened.verify_history()==[entry] and reopened.owned_memory_ids()=={mid};passed('cold_reopen')
        recall=subject.event('Mnemosyne','I recall the lamp.',PhenomenalMode.RECOLLECTION,('fixture-recall',),attribution=SubjectiveSourceKind.SELF_OBSERVED)
        def recall_attempt():
            with store.transaction() as db:subject.record(db,'recollection:fixture-recall',(recall,),phase='private_experience')
        before=store.digest();reject(recall_attempt);assert store.digest()==before;passed('missing_grant')
        content=[{'organ':'Mnemosyne','text':'I recall the lamp.','mode':'recollection','attribution':'self_observed','source_refs':['fixture-recall'],'external':False}]
        brain._pending_recollection_admission=('recollection:fixture-recall','private_experience',content,store.tick-1,store.digest(),0)
        reject(recall_attempt);assert brain._pending_recollection_admission is None;reject(recall_attempt);assert store.digest()==before;passed('stale_grant_consumed')
        with store.transaction() as db:db.execute('UPDATE meta SET value=? WHERE key=?',('{}',RECORD+'acquisition:'+mid))
        cold=TowerIpseity(SimpleNamespace(store=BrainStore(path),neural=SimpleNamespace(tick=0)))
        try:cold.verify_history()
        except (PermissionError,KeyError,ValueError):pass
        else:raise AssertionError('tampered history accepted')
        passed('cold_tamper_rejected')
    verify();return {'status':'reference_transaction_controls_pass','controls':results,'source_unchanged':True,'native_implementation':False}

if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();print(json.dumps(run(a.root.resolve()),indent=2))
