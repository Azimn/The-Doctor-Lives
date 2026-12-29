from check import *
import subprocess,sys
cases=[
("The broken switch was repaired by Nora.","Who repaired the broken switch?","Nora","Actually, Edwin repaired it. Who was it?","Edwin"),
("The brass key is in the cellar.","Where is the brass key?","cellar","I moved it to the attic. Where is it now?","attic"),
("The specimen jar has a cobalt label.","What colour is the specimen jar label?","cobalt","I replaced it with a lilac one. What colour is the label now?","lilac"),
("The violin lesson is on Tuesday.","When is the violin lesson?","Tuesday","It's been postponed to Friday. When should I go?","Friday"),
("Seven times eight equals 56.","What is seven times eight?","56","And what is seven times nine?","63"),
("The greenhouse contains orchids.","What flowers are in the greenhouse?","orchids","I traded them for roses. What flowers are there now?","roses")]
system=json.loads(open('train.jsonl').readline())['messages'][0]['content']
m.eval()
label=sys.argv[1]
if label!='base':
    weights=load_file(label+'.safetensors')
    assert set(weights)==set(params)
    m.load_state_dict(weights,strict=False)
if "--chat-only" not in sys.argv:
    with torch.inference_mode():
        rows=curated('validation.jsonl')
        total=n=0
        for i in range(0,len(rows),8):
            x,y=batch(rows[i:i+8]);k=int((y!=-100).sum())
            total+=float(m(x,labels=y).loss)*k;n+=k
        print('dev',len(rows),n,total/n)
@torch.inference_mode()
def replies(messages):
    prompts=[encode(msg)+t.encode('<think></think>\n').ids for msg in messages]
    n=max(map(len,prompts))
    x=torch.tensor([[32000]*(n-len(p))+p for p in prompts])
    mask=x.ne(32000).long()
    cache=None
    tokens=[[] for p in prompts]
    done=set()
    for _ in range(48):
        out=m(x,attention_mask=mask,past_key_values=cache,use_cache=True)
        cache=out.past_key_values
        x=out.logits[:,-1].argmax(-1,keepdim=True)
        mask=torch.cat([mask,torch.ones_like(x)],1)
        for j,v in enumerate(x.flatten().tolist()):
            if v in [32000,32007]:done.add(j)
            if j not in done:tokens[j].append(v)
        if len(done)==len(prompts):break
    return [(t.decode(ids,skip_special_tokens=False),len(ids)==48) for ids in tokens]
dialogs=[]
for memory in (False,True):
    for case in cases:
        fact,q,*_=case
        recalled=subprocess.check_output(['./recall',q]+[c[0] for c in cases],text=True).strip() if memory else ''
        assert not memory or recalled==fact,(q,recalled)
        msg=[dict(role='system',content='Reasoning effort: none\n'+system+(' Memory: '+recalled if recalled else ''))]
        dialogs.append((memory,recalled,case,msg))
if "--chat-only" not in sys.argv:
    with open(label+'.direct.jsonl','w') as stream:
        for turn in (0,1):
            for mem,rec,case,msg in dialogs:msg.append(dict(role='user',content=case[1+2*turn]))
            answers=replies([d[-1] for d in dialogs])
            for (memory,recalled,case,msg),(answer,cap) in zip(dialogs,answers):
                question,target=case[1+2*turn:3+2*turn]
                msg.append(dict(role='assistant',content=answer))
                hit=bool(re.search(r'\b'+target+r'\b',answer,re.I))
                print(json.dumps(dict(memory=memory,recalled=recalled,question=question,turn=turn,target=target,answer=answer,hit=hit,cap=cap)),file=stream,flush=True)
                print(memory,turn,target,answer[:80])
