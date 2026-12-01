"""Matched pre-choice copies, actual original Noesis and virtual world port."""
import json,hashlib,shutil,sys
from pathlib import Path
from contextlib import closing
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
from doctor_lives.tower_ipseity import TowerIpseity
from social_beliefs import *
from social_knowledge import open_runtime

# Predetermined expected outcomes; never passed to selector.
CASES=[('Ada',[('self','observe','amber'),('Ada','report','cobalt')],'clarify_assignment'),('Basil',[('self','observe','cobalt'),('Basil','report','amber')],'clarify_assignment'),('Ada',[('self','observe','amber'),('Ada','report','amber')],'continue_assignment'),('Basil',[('self','observe','cobalt'),('Basil','report','cobalt')],'continue_assignment'),('Ada',[('self','observe','amber'),('Ada','report','cobalt'),('Ada','revision','amber')],'continue_assignment'),('Basil',[('self','observe','cobalt'),('Basil','report','cobalt'),('Basil','revision','amber')],'clarify_assignment'),('Ada',[('self','observe','amber'),('Ada','report','amber'),('Ada','report','cobalt')],'ask_assignment'),('Basil',[('self','observe','cobalt'),('Ada','report','amber')],'ask_assignment'),('Ada',[('Ada','report','amber')],'ask_assignment'),('Basil',[('self','observe','amber'),('self','observe','cobalt'),('Basil','report','amber')],'ask_assignment')]

def hashes(path):return {p.relative_to(path).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(path.rglob('*')) if p.is_file()}
def seed(root,epoch,partner,statements):
    root.mkdir();w=BeliefWorld.create(root/'world.json',epoch,partner,statements);rt=open_runtime(root/'brain',w);port=VirtualWorldEnvironmentPort(rt,w,authorized=True)
    for _ in statements:port.observe();w.advance()
    mid=port.observe().memory_id;rt.checkpoint();return mid

def trial(path,mid,withhold):
    w=BeliefWorld(path/'world.json');rt=open_runtime(path/'brain',w);brain=rt._port.brain
    result=select(brain,w,mid,withhold=withhold);pid=result['policy_decision_id'];f=dispatch(rt,w,pid);digest=brain.store.digest();f2=dispatch(rt,w,pid)
    assert f.status=='admitted' and f2.status=='already_admitted' and f.memory_id==f2.memory_id and digest==brain.store.digest() and len(w._state['actions'])==1
    assert f.memory_id in TowerIpseity(brain).owned_memory_ids();rt.checkpoint()
    cold=open_runtime(path/'brain',BeliefWorld(path/'world.json'))._port.brain
    with closing(cold.store.connect()) as db:assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert f.memory_id in TowerIpseity(cold).owned_memory_ids() and TowerIpseity(cold).verify_history()
    return dict(selected=result['selected_action'],scores=result['action_scores'],appraisals={k:dict(pressure=v['social_knowledge_pressure'],audit=v['social_knowledge']) for k,v in result['appraisals'].items()},receipt=f.first_person,replay=True,cold=True)

if __name__=='__main__':
    root=Path(sys.argv[1]);root.mkdir()
    for i,(peer,statements,expected) in enumerate(CASES):
        base=root/f'base{i}';mid=seed(base,'ic010-'+str(i),peer,statements);pin=hashes(base);arms={}
        for arm in ('intact','withheld','restored'):
            dest=root/f'{i}-{arm}';shutil.copytree(base,dest);assert hashes(dest)==pin
            arms[arm]=trial(dest,mid,arm=='withheld')
        assert hashes(base)==pin
        print(json.dumps(dict(index=i,partner=peer,statements=statements,expected=expected,arms=arms,checkpoint_unchanged=True)),flush=True)
