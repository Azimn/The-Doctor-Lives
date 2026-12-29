import sys,subprocess,tempfile,json,re,pathlib,torch
from probes import cases
from transformers import AutoTokenizer,AutoModelForCausalLM
sys.path.insert(0,'The-Doctor-Lives-main')
from doctor_lives import SixOrganRuntime
torch.set_num_threads(3)
t=AutoTokenizer.from_pretrained('smol',padding_side='left')
m=AutoModelForCausalLM.from_pretrained('smol',dtype=torch.float32).eval()
system='You are Dr. Pretorius. Answer the visitor briefly. Use relevant reports. Prefer the latest correction.'
output=open('hybrid.jsonl','w')
def record(mode,i,k,a):
    target=cases[i][2+2*k]
    print(json.dumps(dict(mode=mode,case=i,turn=k,target=target,answer=a,hit=bool(re.search(r'\b'+target+r'\b',a,re.I)))),file=output,flush=True)
@torch.inference_mode()
def run(mode,contexts):
    h=[[] for c in cases]
    for k in range(2):
        prompts=[]
        for i,c in enumerate(cases):
            h[i].append(dict(role='user',content=c[1+2*k]))
            prompts.append(t.apply_chat_template([dict(role='system',content=system+contexts[i][k])]+h[i],tokenize=False,add_generation_prompt=True))
        b=t(prompts,padding=True,return_tensors='pt',add_special_tokens=False)
        y=m.generate(**b,do_sample=False,max_new_tokens=48,pad_token_id=t.eos_token_id)
        for i,a in enumerate(t.batch_decode(y[:,b.input_ids.shape[1]:],skip_special_tokens=True)):
            record(mode,i,k,a)
            h[i].append(dict(role='assistant',content=a))
        print(mode,k,flush=True)
mem=[['\nReport: '+subprocess.check_output(['./recall',c[1]]+[x[0] for x in cases],text=True).strip()]*2 for c in cases]
run('alone',[['',''] for c in cases])
run('memory',mem)
frames=[];drafts=[]
for i,c in enumerate(cases):
    with tempfile.TemporaryDirectory() as d:
        path=pathlib.Path(d)/'visit.jsonl'
        subprocess.run([sys.executable,'chat.py','--output',str(path)],cwd='pretorius-2015-main',input='\n'.join([c[0],c[1],c[3],'/quit','']),text=True,stdout=subprocess.DEVNULL,check=True)
        draft=[json.loads(x)['reply'] for x in path.read_text().splitlines() if json.loads(x).get('event')=='visitor_turn'][1:]
        drafts.append([])
        p=SixOrganRuntime.open(d)._port
        for fact,*_ in cases:p.ingest(dict(text=fact,source='visitor'))
        frames.append([])
        for k in range(2):
            record('offline',i,k,draft[k])
            drafts[-1].append(mem[i][k]+'\nDraft from Pretorius: '+draft[k]+'\nRevise if needed.')
            q=c[1+2*k]
            p.ingest(dict(text=q,source='visitor'))
            p.cognition()
            frames[-1].append(p.render_request(q))
json.dump(frames,open('frames.json','w'))
run('2015+memory',drafts)
run('six+memory',[[mem[i][k]+'\n'+json.dumps(r,ensure_ascii=False) for k,r in enumerate(pair)] for i,pair in enumerate(frames)])
