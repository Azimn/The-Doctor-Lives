import json,torch
from transformers import AutoTokenizer, AutoModelForCausalLM
torch.set_num_threads(2)
t=AutoTokenizer.from_pretrained('smol',padding_side='left')
m=AutoModelForCausalLM.from_pretrained('smol',dtype=torch.float32).eval()
chats=json.load(open('offline.json'))
prompts=[]
for hybrid in (False,True):
    for chat in chats:
        history=[]
        for q,a in chat:
            system='You are Dr. Pretorius. Answer the visitor briefly.'
            if hybrid:system+=' Revise this draft to fit the conversation: '+a
            history.append(dict(role='user',content=q))
            prompts.append(t.apply_chat_template([dict(role='system',content=system)]+history,tokenize=False,add_generation_prompt=True))
            history.append(dict(role='assistant',content=a))
b=t(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
with torch.inference_mode():y=m.generate(**b,do_sample=False,max_new_tokens=36,pad_token_id=t.eos_token_id)
a=t.batch_decode(y[:,b.input_ids.shape[1]:],skip_special_tokens=True)
json.dump([dict(question=q,offline=d,unaided=a[i],draft_conditioned=a[i+12]) for i,(q,d) in enumerate(sum(chats,[]))],open('everyday_results.json','w'),indent=2)
