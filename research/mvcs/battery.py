from controller import Agent, N, pilot
from interpret import people,places
import csv,sys

def exchange(alt):
    item,vehicle,num,digit,name,pronoun,habit,policy = (
        ('bag','train','seven',7,'Ada','she','always helps','coordinate') if alt else
        ('umbrella','bus','twelve',12,'George','he','usually forgets','contact'))
    key = name.lower()
    return [
        ('M','I used to prefer tea.','prefer/tea'),
        ('M','Now I prefer coffee.','prefer/coffee'),
        ('T',f'I lost my {item}.','seek/'+item),
        ('M+T','Actually, do you remember what my favorite drink is?','recall/coffee/tea'),
        ('T+prior',f'Right. Anyway, probably on the {vehicle}.',f'route/{item}/{vehicle}/1'),
        ('prior+helper',f"The number {num}. {name} said {pronoun}\'d look for it.",f'ask/{digit}/{key}'),
        ('bit+policy',f'{pronoun.title()} {habit}.',f'{policy}/{key}/{vehicle}/{digit}/{item}')]

probes = [('social',x,y) for x,y in zip(
    ['trust George','why George','source George','when George','trust Ada',
     'George always helps','trust George'],
    ['trust/unreliable','why/forgets','source/speaker','when/7','trust/unknown',
     'update/1','trust/reliable'])]
resume = [('T','I lost my coat.','seek/coat'),('M','I prefer tea.','prefer/tea'),
          ('T','Back to my question.','seek/coat')]
cases = {'U':exchange(False)+probes, 'B':exchange(True),'R':resume}

def run(a,tag,w):
    scores = {}
    for case,seq in cases.items():
        state = bytes(a.size)
        for n,(carrier,x,target) in enumerate(seq,1):
            old = state
            state,act,reply = a.step(state,x)
            assert len(state)==a.size
            h = list(state[a.f:a.f+a.p])
            ok = act==target
            if case in 'UB' and n<=7:
                alt = int(case=='B')
                obj,p,d,i = (2,2,7,2) if alt else (1,1,12,1)
                want = ([0]*5 if n in (1,2,7) else [obj,0,0,0,0] if n<=4 else
                        [obj,p,1,0,0] if n==5 else [obj,p,1,d,i])
                if n in (1,2):
                    expect = 'recall/tea' if n==1 else 'recall/coffee/tea'
                    ok &= a.step(state,'favorite drink')[1]==expect
                if n in (3,4,5,6):
                    ok &= h==want and old[:a.f]==state[:a.f]
                if n==7:
                    ok &= not any(h) and a.step(state,'trust '+people[i-1])[1]==(
                        'trust/reliable' if alt else 'trust/unreliable')
            label = case+str(n)
            scores[label]=(act,ok)
            w.writerow([tag,label,carrier,x,target,act,int(ok),h,reply,state.hex()])
    return scores

def conflicts():
    s = pilot.fresh()
    for x in ('where is my bag','where is my coat','i found my coat','back to my question'):
        s,act,_ = pilot.turn(s,x)
    print('pilot isolated',s['pending'],act)
    a = Agent()
    for seq in [['I lost my bag','I lost my coat','I found my coat','back to my question'],
                ['I lost my coat','I prefer tea','favorite drink','May','on the bus'],
                ['on the bus'], ['I prefer tea','now I prefer coffee','favorite drink'],
                ['George usually forgets','Ada always helps','trust George','trust Ada'],
                ['I lost my hat','on the train','back to my question']]:
        b = bytes(a.size)
        for x in seq:
            b,act,_ = a.step(b,x)
            print(x,act,list(b[N:N+5]))

if __name__=='__main__':
    baseline=sys.argv[1]=='compose'
    if baseline: conflicts()
    with open('results/'+sys.argv[1]+'.csv','w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('arm id carrier input expected actual pass pending reply image'.split())
        ref = run(Agent(),'full',w)
        print('full',Agent().size,len(ref),[k for k in ref if not ref[k][1]])
        if not baseline:
            for name,a in [('relationship',Agent('relation')),('judgment',Agent('judgment')),
                           ('bit',Agent('bit')),('none',Agent('none')),('noP',Agent(pending=False)),
                           ('noF',Agent(facts=False)),('noPF',Agent('full',False,False)),
                           ('noPS',Agent('none',False)),('noFS',Agent('none',True,False))]:
                r=run(a,name,w)
                print(name,a.size,sum(ok for _,ok in r.values()),
                      'actions',[k for k in r if r[k][0]!=ref[k][0]],
                      'fail',[k for k in r if not r[k][1]])
