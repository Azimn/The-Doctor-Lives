import json,collections
data=collections.defaultdict(list)
for line in open('hybrid.jsonl'):
    x=json.loads(line);data[x['mode']].append(x)
for mode,rows in data.items():
    print(mode,len(rows),[sum(x['hit'] for x in rows if x['turn']==k) for k in range(2)])
    print(' | '.join(x['answer'].strip().replace('\n',' ')[:40] for x in rows if x['turn']==0))
