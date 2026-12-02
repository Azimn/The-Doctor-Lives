"""Controlled original Noesis social feeling admission; no new score pressure."""
import hashlib,json,shutil,sys
from pathlib import Path
from contextlib import closing
from dataclasses import replace
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
from doctor_lives.tower_ipseity import TowerIpseity
import social_knowledge as prior
from social_integration import World,KEYS
from test_social_felt import load,realize
PIN='9bbb36c38d7bc2bcb1332d5f71dc9b171e38b122'
class FeltWorld(World):
    def prior(self,i):
        return replace(super().prior(i),social_valence=1. if self.world_epoch=='ic013-positive' else -1.)

def hashes(path):
    return {f.relative_to(path).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(path.rglob('*')) if f.is_file()}

def derive(brain,world,mid,fn):
    current=world.present();prior.verify_memory(brain,world,mid,current)
    peer=brain._slug_actor(current.actor)
    owned=[r for r in TowerIpseity(brain).owned_state_rows('relationships') if r['peer_id']==peer and r['display_name']==current.actor]
    if len(owned)!=1:raise PermissionError('unresolved owned relationship')
    with closing(brain.store.connect()) as db:
        event_ids={r[0] for r in db.execute('SELECT source_event_id FROM relationship_events WHERE peer_id=?',(peer,)) if r[0]}
    seen=set();refs=[]
    for row in brain.store.memories(False):
        if not row['source'].startswith(prior.PREFIX+world.world_epoch+':observation:prior-') or row['source_event_id'] not in event_ids:continue
        receipt=world.prior(int(row['source'].rsplit('-',1)[1]))
        if receipt.actor!=current.actor:continue
        prior.verify_memory(brain,world,row['id'],receipt)
        if receipt.event_id not in seen:refs.append(row['id']);seen.add(receipt.event_id)
    rank,line=realize(fn,len(seen),1,float(owned[0]['trust']))
    return dict(rank=rank,line=line,encounters=len(seen),trust=owned[0]['trust'],state_ref=owned[0]['owned_entry_key'],memory_refs=sorted(refs))

def select(brain,world,mid,lines):
    def contribution(brain,world,admission,key,withhold):return 0.,{'no_new_numeric_pressure':True}
    env=dict(vars(prior),SocialWorld=FeltWorld,KEYS=KEYS,contribution=contribution,_felt_lines=lines)
    s=prior.checked(prior.select,PIN)
    s=prior.splice(s,'regulatory_pressure={},tower_provider=world,subject=subject)','regulatory_pressure={},tower_provider=world,subject=subject,affective_lines=_felt_lines)')
    exec(compile(s,'<IC013 original Noesis adapter>','exec'),env)
    return env['select'](brain,world,mid)

def trial(root,label,fn):
    base=root/label;base.mkdir();peer={'positive':'Harriet','negative':'Soren','stranger':'Visitor_17'}[label]
    statements=[(peer,'garden gate','open',True)]*(0 if label=='stranger' else 6)
    w=FeltWorld.create(base/'world.json','ic013-'+label,peer,'garden gate','open',statements)
    rt=prior.open_runtime(base/'brain',w);port=VirtualWorldEnvironmentPort(rt,w,authorized=True)
    for _ in statements:port.observe();w.advance()
    mid=port.observe().memory_id;rt.checkpoint();pin=hashes(base);arms={}
    for arm in ('intact','withheld','restored'):
        p=root/(label+'-'+arm);shutil.copytree(base,p);assert hashes(p)==pin
        w=FeltWorld(p/'world.json');rt=prior.open_runtime(p/'brain',w);brain=rt._port.brain
        appraisal=derive(brain,w,mid,fn);d=select(brain,w,mid,() if arm=='withheld' else (appraisal['line'],))
        with closing(brain.store.connect()) as db:
            row=db.execute('SELECT state_pressure_json FROM policy_decisions WHERE id=?',(d['policy_decision_id'],)).fetchone()
            ab=db.execute('SELECT state_pressure_json FROM policy_decisions WHERE id=?',(d['abstract_policy_id'],)).fetchone()
        audit=json.loads(row[0]);abstract=json.loads(ab[0]);hist=TowerIpseity(brain).verify_history();entry=next(e for e in hist if e['key']==audit['ipseity']['admission_key'])
        new=[e for e in entry['content'] if e['organ']=='Affectus' and e['text']==appraisal['line']]
        assert len(new)==(0 if arm=='withheld' else 1)
        if new:assert new[0]['source_refs']==[mid] and not new[0]['external'] and new[0]['mode']=='feeling'
        assert audit['ipseity']['conscious_query_sha256']==abstract['raw_decision_text_sha256']
        ctx=next(e for e in hist if e['key']==abstract['ipseity_context']['key']);assert (appraisal['line'] in ctx['content'][0]['text'])==(arm!='withheld')
        assert all(x['social_knowledge_pressure']==0 for x in d['appraisals'].values())
        rt.checkpoint();cold=prior.open_runtime(p/'brain',FeltWorld(p/'world.json'))._port.brain
        assert TowerIpseity(cold).verify_history()
        with closing(cold.store.connect()) as db:assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        arms[arm]=dict(appraisal=appraisal,admitted=len(new),context_sha=audit['ipseity']['conscious_query_sha256'],selected=d['selected_action'],scores=d['action_scores'],reopen=True)
    assert hashes(base)==pin
    assert arms['intact']['scores']==arms['restored']['scores'] and arms['intact']['context_sha']==arms['restored']['context_sha']
    assert arms['intact']['context_sha']!=arms['withheld']['context_sha']
    return dict(label=label,arms=arms,checkpoint_unchanged=True)

if __name__=='__main__':
    root=Path(sys.argv[1]);root.mkdir(exist_ok=True);fn=load(sys.argv[2])
    for label in sys.argv[3:] or ['positive','negative','stranger']:print(json.dumps(trial(root,label,fn)),flush=True)
