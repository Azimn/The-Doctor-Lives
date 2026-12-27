"""Matched original-runtime trials of generic typed social projection."""
import hashlib,json,shutil,sys
from pathlib import Path
from contextlib import closing
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
from doctor_lives.tower_ipseity import TowerIpseity
from social_knowledge import open_runtime
from social_integration import World,choose,dispatch,comparator,KEYS

# Independently specified fixture labels, never passed to choice.
CASES=[('Mireille','greenhouse door','locked',[(None,'greenhouse door','locked',True),('Mireille','greenhouse door','locked',True)],'continue',False),('Oren','parcel','delivered',[(None,'parcel','delivered',True),('Oren','parcel','delivered',False)],'clarify',False),('Visitor_783','rehearsal','scheduled',[(None,'rehearsal','scheduled',True),('Visitor_783','rehearsal','scheduled',False),('Visitor_783','rehearsal','scheduled',True)],'ask',False),('Nadia','garden gate','open',[(None,'garden gate','open',True),('Quill','garden gate','open',False)],'ask',False),('Stranger_42','manuscript','finished',[], 'ask',False),('Inez','lamp','lit',[(None,'lamp','lit',True),('Inez','lamp','lit',False)],'defer',True),('Ravi','tea kettle','warm',[(None,'tea kettle','warm',True),('Ravi','tea kettle','warm',True),('Ravi','library window','open',False)],'continue',False),('Visitor_991','workbench','clean',[(None,'workbench','painted',True),('Visitor_991','workbench','painted',True)],'ask',False)]

def hashes(p):return {f.relative_to(p).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob('*')) if f.is_file()}

def run(root,i,compare):
    peer,sub,prop,statements,expected,competing=CASES[i];base=root/f'base{i}';base.mkdir();w=World.create(base/'world.json',f'ic012-{i}',peer,sub,prop,statements);rt=open_runtime(base/'brain',w);port=VirtualWorldEnvironmentPort(rt,w,authorized=True)
    for _ in statements:port.observe();w.advance()
    mid=port.observe().memory_id;rt.checkpoint();pin=hashes(base);arms={}
    for name in ('intact','withheld','restored'):
        p=root/f'{i}-{name}';shutil.copytree(base,p);assert hashes(p)==pin
        w=World(p/'world.json');rt=open_runtime(p/'brain',w);brain=rt._port.brain;d=choose(brain,w,mid,compare,withhold=name=='withheld',competing=competing)
        f=dispatch(rt,w,d['policy_decision_id']);digest=brain.store.digest();again=dispatch(rt,w,d['policy_decision_id'])
        assert f.status=='admitted' and again.status=='already_admitted' and f.memory_id==again.memory_id and digest==brain.store.digest() and len(w._state['actions'])==1
        rt.checkpoint();cold=open_runtime(p/'brain',World(p/'world.json'))._port.brain
        with closing(cold.store.connect()) as db:assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
        assert f.memory_id in TowerIpseity(cold).owned_memory_ids() and TowerIpseity(cold).verify_history()
        arms[name]=dict(selected=d['selected_action'],scores=d['action_scores'],appraisals={k:dict(pressure=v['social_knowledge_pressure'],model=v['social_knowledge']) for k,v in d['appraisals'].items()},receipt=f.first_person,replay=True,reopen=True)
    assert hashes(base)==pin
    return dict(index=i,peer=peer,subject=sub,expected=expected,competing=competing,arms=arms,checkpoint_unchanged=True)
if __name__=='__main__':
    root=Path(sys.argv[1]);root.mkdir(exist_ok=True);compare=comparator(sys.argv[2]);indices=list(map(int,sys.argv[3:])) or list(range(len(CASES)))
    for i in indices:print(json.dumps(run(root,i,compare)),flush=True)
