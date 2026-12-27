import os,sys,json,shutil,hashlib,tempfile
from pathlib import Path
from dataclasses import asdict
from social_knowledge import *
from doctor_lives.virtual_world_port import VirtualWorldEnvironmentPort
from doctor_lives.tower_ipseity import TowerIpseity

def seed(root,epoch,partner,statements):
    root.mkdir();world=SocialWorld.create(root/'world.json',epoch,partner,statements);runtime=open_runtime(root/'brain',world);port=VirtualWorldEnvironmentPort(runtime,world,authorized=True)
    for _ in statements:port.observe();world.advance()
    mid=port.observe().memory_id;runtime.checkpoint();return mid

def trial(root,mid,withhold):
    world=SocialWorld(root/'world.json');runtime=open_runtime(root/'brain',world);brain=runtime._port.brain
    d=select(brain,world,mid,withhold=withhold);pid=d['policy_decision_id'];f=dispatch(runtime,world,pid);before=brain.store.digest();f2=dispatch(runtime,world,pid);assert f.memory_id==f2.memory_id and before==brain.store.digest() and len(world._state['actions'])==1
    assert f.status=='admitted' and f2.status=='already_admitted';assert f.memory_id in TowerIpseity(brain).owned_memory_ids()
    return dict(selected=d['selected_action'],scores=d['action_scores'],appraisals={k:dict(pressure=v['social_knowledge_pressure'],audit=v['social_knowledge']) for k,v in d['appraisals'].items()},alignment=world.alignment(),feedback=asdict(f),relationships=brain.store.relationships())

if __name__=='__main__':
    root=Path(sys.argv[1]);root.mkdir();out=[]
    cases=[('Ada',[('Ada','books'),('Basil','music')]),('Ada',[('Ada','music'),('Basil','books')]),('Basil',[('Basil','books'),('Ada','music')]),('Basil',[('Basil','music'),('Ada','books')]),('Ada',[('Basil','music')]),('Ada',[('Ada','books'),('Ada','music')])]
    for i,(partner,statements) in enumerate(cases):
        base=root/f'base{i}';mid=seed(base,'ic009-'+str(i),partner,statements);arms={}
        for arm in ('intact','withheld','restored') if i<4 else ('intact',):
            p=root/f'{i}-{arm}';shutil.copytree(base,p);arms[arm]=trial(p,mid,arm=='withheld')
        result=dict(index=i,partner=partner,statements=statements,arms=arms);out.append(result)
        print(json.dumps(result),flush=True)
