import csv, statistics, random
rng=random.Random(485)
# One byte = protected flag, 3-bit lookup key, 4-bit payload.
with open('results/capacity.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['length','protect','slots','pending','uniform'])
    scores={}
    for length in range(1,9):
        keys=rng.sample(range(8),length)
        stream=[(128 if i==0 else 0)+16*k+rng.randrange(16) for i,k in enumerate(keys)]
        for protect in [False,True]:
            for n in [2,4]:
                state=bytes()
                for token in stream:
                    if len(state)==n:
                        pos=int(protect and state[0]>=128)
                        state=state[:pos]+state[pos+1:]
                    state+=bytes([token])
                def probe(key):
                    return next((x%16 for x in state if x//16%8==key),None)
                hits=[probe(k)==v%16 for k,v in zip(keys,stream)]
                w.writerow([length,protect,n,int(hits[0]),statistics.mean(hits)])
                scores.setdefault((protect,n),[]).append((hits[0],statistics.mean(hits)))
    for j in (0,1):
        a,b,c,d=[statistics.mean(x[j] for x in scores[key]) for key in sorted(scores)]
        print(['pending','uniform'][j],a,b,c,d,'selection',(c+d-a-b)/2,'capacity',(b+d-a-c)/2)
