"""IC-014: distinct original tendencies and simulated effects, no new pressure."""
import json, shutil, sys, hashlib
from pathlib import Path
from contextlib import closing
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
from doctor_lives.tower_ipseity import TowerIpseity
import social_knowledge as prior
from test_felt_integration import FeltWorld, derive, hashes
from test_social_felt import load

PINS={'social_knowledge.py':'9bbb36c38d7bc2bcb1332d5f71dc9b171e38b122','social_integration.py':'fd5ee4087a052832a61e2538e83e92630cfd7887','social_projection.py':'d46c5dcd9d10e27b0c9de71f3138310e3d641909','social_felt.c':'676ecc2ba83989951cc01f4af51c06803a48db95','test_felt_integration.py':'e3c03a2e657bf9eb2074f2dfd0f04a77d34ce18d'}
KEYS=('ask','clarify','continue','defer')
TENDENCIES=dict(zip(KEYS,('explore','challenge','cooperate','persist')))

class SocialOpportunity(FeltWorld):
    def offer_text(self,key):
        peer=self._state['partner']
        return {'ask':f'I could ask {peer} about the garden gate.',
                'clarify':f'I could challenge {peer} about the garden gate.',
                'continue':f'I could cooperate with {peer} on the garden gate.',
                'defer':'I could return to my work.'}[key]

    def action_receipt(self,event,key):
        peer=self._state['partner']
        text={'ask':f'I asked {peer} about the garden gate.',
              'clarify':f'I challenged {peer} about the garden gate.',
              'continue':f'I began cooperating with {peer} on the garden gate.',
              'defer':'I returned to my work.'}[key]
        return self.receipt('action',event,text,key,actor=None if key=='defer' else peer)


def select(brain,world,mid,lines):
    def contribution(brain,world,admission,key,withhold):
        return 0.,{'no_new_numeric_pressure':True}
    env=dict(vars(prior),SocialWorld=SocialOpportunity,KEYS=KEYS,contribution=contribution,_felt_lines=lines,_tendencies=TENDENCIES)
    s=prior.checked(prior.select,PINS['social_knowledge.py'])
    s=prior.splice(s,"affordance_map=dict.fromkeys(KEYS,'approach')","affordance_map=dict(_tendencies)")
    s=prior.splice(s,'regulatory_pressure={},tower_provider=world,subject=subject)','regulatory_pressure={},tower_provider=world,subject=subject,affective_lines=_felt_lines)')
    exec(compile(s,'<IC014 original Noesis adapter>','exec'),env)
    return env['select'](brain,world,mid)


def dispatch(runtime,world,pid):
    env=dict(vars(prior),SocialWorld=SocialOpportunity,KEYS=KEYS)
    s=prior.checked(prior.dispatch,PINS['social_knowledge.py'])
    s=prior.splice(s,"'I intend to discuss '+k.split('_')[1]+' with '+world._state['partner']+'.'","'I intend to '+world.offer_text(k)[8:]")
    s=prior.splice(s,"'I could discuss '+key.split('_')[1]+' with '+world._state['partner']+'.'","world.offer_text(key)")
    exec(compile(s,'<IC014 original dispatch adapter>','exec'),env)
    return env['dispatch'](runtime,world,pid)


def trial(root,label,fn):
    base=root/label;base.mkdir();peer={'positive':'Harriet','negative':'Soren','stranger':'Visitor_17'}[label]
    statements=[(peer,'garden gate','open',True)]*(0 if label=='stranger' else 6)
    w=SocialOpportunity.create(base/'world.json','ic013-'+label,peer,'garden gate','open',statements)
    rt=prior.open_runtime(base/'brain',w);port=VirtualWorldEnvironmentPort(rt,w,authorized=True)
    for _ in statements:port.observe();w.advance()
    mid=port.observe().memory_id;rt.checkpoint();pin=hashes(base);arms={}
    for arm in ('intact','withheld','sham','restored'):
        p=root/(label+'-'+arm);shutil.copytree(base,p);assert hashes(p)==pin
        w=SocialOpportunity(p/'world.json');rt=prior.open_runtime(p/'brain',w);brain=rt._port.brain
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
        assert {k:v['tendency'] for k,v in d['appraisals'].items()}==TENDENCIES
        f=dispatch(rt,w,d['policy_decision_id']);digest=brain.store.digest();again=dispatch(rt,w,d['policy_decision_id'])
        assert f.status=='admitted' and again.status=='already_admitted' and f.memory_id==again.memory_id and digest==brain.store.digest() and len(w._state['actions'])==1
        rt.checkpoint();cold=prior.open_runtime(p/'brain',SocialOpportunity(p/'world.json'))._port.brain
        assert f.memory_id in TowerIpseity(cold).owned_memory_ids() and TowerIpseity(cold).verify_history()
        with closing(cold.store.connect()) as db:assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        arms[arm]=dict(appraisal=appraisal,admitted=len(new),context_sha=audit['ipseity']['conscious_query_sha256'],selected=d['selected_action'],scores=d['action_scores'],appraisals=d['appraisals'],receipt=f.first_person,replay=True,reopen=True)
    assert hashes(base)==pin
    for arm in ('sham','restored'):
        assert arms['intact']['scores']==arms[arm]['scores'] and arms['intact']['context_sha']==arms[arm]['context_sha']
    assert arms['intact']['context_sha']!=arms['withheld']['context_sha']
    return dict(label=label,arms=arms,checkpoint_unchanged=True)

if __name__=='__main__':
    for name,pin in PINS.items():
        raw=Path(__file__).with_name(name).read_bytes();assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==pin,name
    root=Path(sys.argv[1]);root.mkdir(exist_ok=True);fn=load(sys.argv[2])
    for label in sys.argv[3:] or ['positive','negative','stranger']:print(json.dumps(trial(root,label,fn)),flush=True)
