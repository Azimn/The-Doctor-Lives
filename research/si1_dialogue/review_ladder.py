import json,glob
source=json.load(open('decisions.json'))
for name in sorted(glob.glob('render-*.jsonl')+glob.glob('solo-*.jsonl')):
    rows=list(map(json.loads,open(name)))
    print(name,len(rows))
    for i,x in enumerate(rows):
        assert x['i']==i
        a=x['reply']
        if a!=source[i]['decision']:
            print(i,a.replace('\n','/')[:157])
