import json,sys,time
from llama_cpp import Llama
sys.path.insert(0,'pretorius-2015-main')
from pach import Individual
from pach_unified import RecollectionVisit
from pach_notice_correction import NoticeCorrectionVisit
brain=Individual()
rows=[]
def visit(name,script,kind=RecollectionVisit):
    v=kind(brain,name)
    for q in script:
        answer,trace=v.turn(q)
        assert not trace.get('calls')
        rows.append(dict(person=name,question=q,decision=answer,route=trace.get('route')))
visit('Henry',['I borrowed a microscope.'])
visit('Elizabeth',['I borrowed a book.'])
visit('Henry',['Actually, I borrowed a lens.','What did I borrow?'])
visit('Elizabeth',['What did I borrow?'])
visit('Stranger',['What did I borrow?'])
visit('James',['Could you recommend a play?', "I haven't seen it."])
visit('Victor',['My colleague asked me to attend a reception, but I feel obliged to go.','I promised to go.','I sent word that I must cancel.','My host received my note.','I was mistaken; my host has not received my note.','Has my host received it?','My host says I need not come.','Am I still expected to attend?'],NoticeCorrectionVisit)
assert 'lens' in rows[3]['decision'] and 'book' in rows[4]['decision']
json.dump(rows,open('decisions.json','w'),indent=2)
solo='--solo' in sys.argv
for size in [arg for arg in sys.argv[1:] if arg!='--solo']:
    model=Llama(model_path=size+'.gguf',n_ctx=1024,n_threads=4,n_threads_batch=4,verbose=False,seed=42)
    with open(('solo-' if solo else 'render-')+size+'.jsonl','w') as out:
        for i,r in enumerate(rows):
            prompt='''<|im_start|>system
You are Dr. Pretorius. Rephrase your chosen reply in natural spoken English. Keep every fact, question, uncertainty and point of view. Add nothing. Output only the reply.<|im_end|>
<|im_start|>user
Visitor: '''+r['question']+'\nChosen reply: '+r['decision']+'<|im_end|>\n<|im_start|>assistant\n'
            if solo:
                prompt=('<|im_start|>system\nYou edit dialogue. Return one faithful paraphrase only.<|im_end|>\n'
                        '<|im_start|>user\nReword the following line slightly. Preserve the speaker, the facts, uncertainty and any questions. Do not answer the line.\n\n'
                        +r['decision']+'<|im_end|>\n<|im_start|>assistant\n')
            start=time.monotonic()
            a=model(prompt,max_tokens=55,temperature=0,stop=['<|im_end|>','<|im_start|>'])['choices'][0]
            print(json.dumps(dict(i=i,reply=a['text'].strip(),stop=a['finish_reason'],seconds=round(time.monotonic()-start,3))),file=out,flush=True)
    model.close()
