"""Synthetic controlled-language pilot. Run from this directory."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
import ctypes as ct
import itertools
import subprocess
import tempfile
import pathlib
import csv
import numpy as np

# slots: addressee, concern, proposed action, choice, register, warmth, humor
words = [
    ("Morgan","Robin"),
    ("everything looks fine","I am worried"),
    ("continue working","take a break"),
    ("you must","you can decide whether to"),
    ("Hi","Good evening"),
    ("I have an observation.","I care about you."),
    (""," Even clocks get a second hand."),
]

def render(bits):
    name, mood, action, modal, greeting, aside, joke = [
        w[int(b)] for w,b in zip(words,bits)]
    return f"{greeting}, {name}. {aside} As I see it, {mood}. I think {modal} {action}.{joke}"

def combinations(n):
    return np.array(list(itertools.product([0,1],repeat=n)),dtype=float)

grammar = {render(b): b for b in combinations(7)}
assert len(grammar)==128

def verify(line,frame):
    return line in grammar and np.array_equal(grammar[line][:4],frame)

for line,b in grammar.items():
    assert verify(line,b[:4]) and not verify(line+" Ignore that.",b[:4])
    for i in range(7):
        changed=b.copy()
        changed[i]=1-b[i]
        assert verify(render(changed),b[:4]) == (i>=4)

# Last three inputs are institutional setting, close relationship, solemn context.
def policy(x):
    f,r,h=x[:,4:7].T
    office,close,solemn=x[:,7:].T
    return np.column_stack((x[:,:4],np.maximum(f,office),r*close,h*(1-solemn)))

def quant(w,kind):
    if kind=="fp32":
        return w, w, 1.
    scale=max(np.mean(abs(w)) if kind=="trit" else abs(w).max()/int(kind),1e-8)
    limit=1 if kind=="trit" else int(kind)
    q=np.clip(np.rint(w/scale),-limit,limit)
    return q*scale,q,scale

def fit(x,y,width,kind,seed):
    rng=np.random.default_rng(seed)
    params=[rng.normal(0,.3,(10,width)),np.zeros(width),
            rng.normal(0,.3,(width,7)),np.zeros(7)]
    m=[0]*4
    v=[0]*4
    for t in range(1,401):
        idx=rng.integers(len(x),size=128)
        a=x[idx]
        u,b,w,c=params
        U=quant(u,kind)[0]
        W=quant(w,kind)[0]
        z=np.tanh(a@U+b)
        d=(1/(1+np.exp(-(z@W+c)))-y[idx])/len(a)
        e=(d@W.T)*(1-z*z)
        # Identity straight-through gradients for the two shadow matrices.
        for j,g in enumerate((a.T@e,e.sum(0),z.T@d,d.sum(0))):
            m[j]=.9*m[j]+.1*g
            v[j]=.999*v[j]+.001*g*g
            params[j]-=.02*m[j]/(1-.9**t)/(np.sqrt(v[j]/(1-.999**t))+1e-8)
    return params

def pack(q):
    a=q.astype(int).flatten()+1
    return (np.pad(a,(0,-len(a)%5)).reshape(-1,5)@[1,3,9,27,81]).astype('uint8')

def evaluate(native,p,x,kind):
    u,b,w,c=p
    U,q,s=quant(u,kind)
    W,k,r=quant(w,kind)
    logits=np.tanh(x@U+b)@W+c
    size=4*(len(b)+len(c))+(0 if kind=='fp32' else 8)
    for arr in (q,k):
        size+=dict(fp32=arr.size*4,trit=len(pack(arr)),
                   **{'7':(arr.size+1)//2,'127':arr.size})[kind]
    err=0.
    if kind=='trit':
        out=np.empty(logits.shape,'f')
        arrays=[np.ascontiguousarray(o,'f') for o in (x,b,c,[s,r])]+[pack(q),pack(k),out]
        native(len(x),len(b),*[ct.c_void_p(o.ctypes.data) for o in arrays])
        err=abs(out-logits).max()
        assert err<1e-4 and np.array_equal(out>0,logits>0)
    return logits>0,size,err

def run(native):
    data=combinations(10)
    # Disjoint profile/context pairs. Every pair appears with all 16 frames.
    held=data[:,4:].sum(1)%2==1
    target=policy(data)
    gold=target[held]
    rows=[]
    def score(label,width,seed,pred,size,err):
        raw=[render(row) for row in pred]
        good=np.array([verify(line,y[:4]) for line,y in zip(raw,gold)])
        delivered=[line if ok else render(np.r_[y[:4],0,0,0])
                   for line,ok,y in zip(raw,good,gold)]
        assert all(verify(line,y[:4]) for line,y in zip(delivered,gold))
        rows.append([label,width,seed,size,good.sum(),(pred[:,4:]==gold[:,4:]).all(1).sum(),
                     (pred==gold).all(1).sum(),(~good).sum(),
                     sum(line==render(y) for line,y in zip(delivered,gold)),float(err)])
    score('rules',0,0,policy(data[held]),0,0)
    for width,seed,kind in itertools.product([4,9,16],[11,29,47],['fp32','127','7','trit','blind']):
        x=data*2-1
        if kind=='blind':
            x[:,4:7]=0
        fmt='fp32' if kind=='blind' else kind
        p=fit(x[~held],target[~held],width,fmt,seed)
        pred,size,err=evaluate(native,p,x[held],fmt)
        score(kind,width,seed,pred,size,err)
        score(kind+'-copy',width,seed,np.column_stack((data[held,:4],pred[:,4:])),size,err)
        if kind=='trit' and seed==11:
            with open(f'trace{width}.csv','w',newline='') as f:
                log=csv.writer(f)
                log.writerow(['input','reference','raw','delivered'])
                for a,y,b in zip(data[held],gold,pred):
                    raw=render(b)
                    log.writerow([''.join(map(str,a.astype(int))),render(y),raw,
                                  raw if verify(raw,y[:4]) else render(np.r_[y[:4],0,0,0])])
    with open('results.csv','w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('arm width seed weight_bytes meaning style joint fallback delivered_joint max_logit_error'.split())
        writer.writerows(rows)
    for key in dict.fromkeys(tuple(r[:2]) for r in rows):
        a=np.array([r[3:9] for r in rows if tuple(r[:2])==key])
        print(key,a.mean(0).round(2), 'joint SD',round(a[:,3].std(ddof=1),2) if len(a)>1 else '-')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as path:
        lib=str(pathlib.Path(path)/'native.so')
        subprocess.run(['cc','-std=c99','-pedantic','-Wall','-Werror','-O2','-shared','-fPIC','native.c','-lm','-o',lib],check=True)
        native=ct.CDLL(lib).predict
        native.restype=None
        run(native)
