import json,sys
for label in sys.argv[1:]:
    rows=[json.loads(x) for x in open(label+'.jsonl')]
    assert len(rows)==24
    for mem in [False,True]:
        data=[x for x in rows if x['memory']==mem]
        print(label,mem, 'hits',*[sum(x['hit'] for x in data if x['turn']==k) for k in [0,1]],'capped',sum(x['cap'] for x in data),'unique',len(set(x['answer'] for x in data)))
        for x in data:
            if x['hit']:print(x['target'],x['answer'][:130])
