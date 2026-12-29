"""Optional rendering for one attributed report. Only the offline host owns memory."""
import json,sys,re
from llama_cpp import Llama
sys.path.insert(0,'pretorius-2015-main')
from pach import Individual
from pach_unified import RecollectionVisit

def render(source,trace,model):
    match=re.fullmatch(r'You told me that you borrowed ([a-z -]+)\.',source)
    if not (match and trace.get('route')=='procedural_memory' and trace.get('retrieved')):
        return source,None
    item=match[1]
    prompt=('<|im_start|>system\nYou edit dialogue. Return one faithful paraphrase only.<|im_end|>\n'
            '<|im_start|>user\nReword the following line slightly. Preserve the speaker, the facts, uncertainty and any questions. Do not answer the line.\n\n'
            +source+'<|im_end|>\n<|im_start|>assistant\n')
    raw=model(prompt,max_tokens=55,temperature=0,stop=['<|im_end|>','<|im_start|>'])['choices'][0]['text'].strip()
    return (raw if valid(raw,item) else source),raw

def valid(raw,item):
    return bool(re.fullmatch(r'You (?:told me|said|mentioned)(?: that)? you borrowed '+re.escape(item)+r'\.',raw))

if __name__=='__main__':
    for bad in ['I borrowed a key.','You borrowed a key.','You said you borrowed a book.','You said you borrowed a key. I sold it.']:
        assert not valid(bad,'a key')
    for size in sys.argv[1:]:
        m=Llama(model_path=size+'.gguf',n_ctx=1024,n_threads=3,n_threads_batch=3,verbose=False,seed=42)
        b=Individual()
        items=['a brass compass','an ivory comb','the silver watch','a red scarf','an atlas','a glass prism']
        for i,item in enumerate(items):
            v=RecollectionVisit(b,'person'+str(i))
            v.turn('I borrowed a pencil.')
            v.turn('Actually, I borrowed '+item+'.')
        with open('guarded-'+size+'.jsonl','w') as f:
            for i,item in enumerate(items+[None]):
                v=RecollectionVisit(b,'person'+str(i))
                source,trace=v.turn('What did I borrow?')
                assert source==('You told me that you borrowed '+item+'.' if item else "I don't recollect what you borrowed.")
                final,raw=render(source,trace,m)
                assert valid(final,item) if item else raw is None
                print(json.dumps(dict(source=source,proposal=raw,delivered=final)),file=f,flush=True)
        m.close()
