import torch,json
from model.modeling_reasoning_lm import ReasoningLMConfig,ReasoningLMForCausalLM
from safetensors.torch import load_file
from tokenizers import Tokenizer
torch.set_num_threads(1)
torch.manual_seed(42)
t=Tokenizer.from_file('model/tokenizer.json')
m=ReasoningLMForCausalLM(ReasoningLMConfig.from_json_file('model/config.json'))
print(m.load_state_dict(load_file('model/model.safetensors'),strict=False))
print(t.encode('<|assistant|>\nHello<|end|>').ids)
assert m.inner.lm_head.weight is m.inner.tok_emb.weight
import random,re
from torch import nn
from safetensors.torch import save_file
m.requires_grad_(False)
class Adapter(nn.Module):
    def __init__(self,w):
        super().__init__()
        self.w=w
        self.a=nn.Linear(w.in_features,8,bias=False)
        self.b=nn.Linear(8,w.out_features,bias=False)
        nn.init.zeros_(self.b.weight)
    def forward(self,x):
        return self.w(x)+2*self.b(self.a(x))
for layer in m.inner.layers[-8:]:
    for mod in list(layer.modules()):
        for name in ['q_proj','v_proj','o_proj','down_proj']:
            if hasattr(mod,name): setattr(mod,name,Adapter(getattr(mod,name)))
params={n:p for n,p in m.named_parameters() if p.requires_grad}
print(sum(p.numel() for p in params.values()))
def encode(msg):
    s=''.join('<|'+x['role']+'|>\n'+x['content']+'<|end|>\n' for x in msg)
    return t.encode(s+'<|assistant|>\n').ids
def curated(file):
    examples=[]
    seen=set()
    for i,line in reversed(list(enumerate(open(file)))):
        msg=json.loads(line)['messages']
        q,a=msg[1]['content'],msg[2]['content']
        if not 9<=len(a.split())<=31 or re.search(r'Elizabeth|Henry|Frankenstein|I remember|my childhood|<|@|https|[0-9]',a) or a in seen:continue
        seen.add(a)
        if len(msg)==5:
            b=msg[-1]['content']
            if not 7<=len(b.split())<=27 or b in seen or re.search(r'[0-9<@]|I remember',b):continue
            seen.add(b)
        msg[1]['content']=q.replace('What do you think of ',['What do you think of ','How do you feel about ','What would you say about ','Your opinion on '][i%4])
        examples.append((i+1,msg))
    random.Random(45).shuffle(examples)
    return sorted(examples,key=lambda x:len(x[1]),reverse=True)[:256]
def batch(rows):
    xx=[];yy=[]
    for _,msg in rows:
        x=encode(msg[:-1])
        z=t.encode(msg[-1]['content']+'<|end|>').ids
        xx.append(x+z); yy.append([-100]*len(x)+z)
    n=max(map(len,xx))
    return [torch.tensor([v+[pad]*(n-len(v)) for v in vs]) for vs,pad in [(xx,32000),(yy,-100)]]
if __name__=='__main__':
    rows=curated('train.jsonl')
    print(len(rows),sum(len(x)==5 for _,x in rows))
    json.dump([i for i,x in rows],open('selected.json','w'))
    opt=torch.optim.AdamW(params.values(),lr=.001)
    for epoch in range(2):
        random.Random(epoch).shuffle(rows)
        for i in range(0,len(rows),8):
            x,y=batch(rows[i:i+8])
            loss=m(x,labels=y).loss
            opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(list(params.values()),1.);opt.step()
            print(epoch,i,loss.item())
        save_file(params,f'epoch{epoch+1}.safetensors')
