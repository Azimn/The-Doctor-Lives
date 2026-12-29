"""Interactive local CPU demo for the experimental LoRA files."""
import sys
from check import *
label=sys.argv[1] if len(sys.argv)>1 else 'epoch2'
if label!='base':
    weights=load_file(label+'.safetensors')
    assert set(weights)==set(params)
    m.load_state_dict(weights,strict=False)
m.eval()
history=[dict(role='system',content='Reasoning effort: none\nYou are Dr. Septimius Pretorius. Converse as an individual in your own period-appropriate vernacular. Respond naturally to the visitor and use supplied memories or circumstances only when relevant.')]
with torch.inference_mode():
    while True:
        try:q=input('Visitor> ').strip()
        except EOFError:break
        if not q or q=='/quit':break
        history.append(dict(role='user',content=q))
        prefix=t.encode('<think></think>\n').ids
        while len(history)>2 and len(encode(history))>1900:del history[1:3]
        if len(encode(history))>1900:
            history.pop();print('Please shorten that turn.');continue
        x=torch.tensor([encode(history)+prefix])
        cache=None;ids=[]
        for _ in range(48):
            out=m(x,past_key_values=cache,use_cache=True)
            cache=out.past_key_values
            x=out.logits[:,-1].argmax(-1,keepdim=True)
            if x.item() in [32000,32007]:break
            ids.append(x.item())
        answer=t.decode(ids,skip_special_tokens=False).strip()
        history.append(dict(role='assistant',content=answer))
        print('Pretorius>',answer)
