import csv
from interpret import interpret
from collections import Counter

with open('results/interpret.csv','w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['split','expected','text','value','prior','output','score'])
    for row in csv.reader(open('answers.tsv'),delimiter='\t'):
        kind,*answers=row
        for prior in (None,kind):
            counts=Counter()
            for i,entry in enumerate(answers):
                text,value=entry.split('=')
                out=interpret(text,prior)
                split='dev' if i<2 else 'fresh'
                score=('abstain' if not out else 'type' if out[0]!=kind else
                       'value' if out[1]!=value else 'hit')
                counts[split,score]+=1
                w.writerow([split,kind,text,value,prior,out,score])
            print(kind,prior,dict(counts))
    for kind,text in zip('location time person polarity reason selection'.split(),
                         ('No','On the train','Because it broke','Option two','At noon','My friend Ada')):
        for prior in (None,kind):
            out=interpret(text,prior)
            w.writerow(['reject',kind,text,'',prior,out,'accepted' if out else 'reject'])
            print('mismatch',kind,prior,out)
