import json,hashlib,re
from collections import Counter
def read(p):return [json.loads(x)['messages'] for x in open(p+'.jsonl')]
rows=read('train')
used=[rows[i-1] for i in json.load(open('selected.json'))]
dev=read('validation')
norm=lambda s:re.sub('[^a-z0-9]','',s.lower())
answers=lambda rows:{norm(x['content']) for row in rows for x in row if x['role']=='assistant'}
print('training rows',len(used),'by message count',Counter(map(len,used)))
print('normalized answer overlap with dev',len(answers(used)&answers(dev)))
print('distinct final replies',len(set(norm(row[-1]['content']) for row in used)))
if __import__('os').path.exists('base.direct.jsonl'):
    prompts=[json.loads(l)['question'] for l in open('base.direct.jsonl')]
    print('test exact prompt overlaps',len(set(map(norm,prompts))&{norm(x['content']) for row in used for x in row if x['role']=='user'}))
