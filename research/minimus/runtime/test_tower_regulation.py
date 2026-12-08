"""Differential against original regulation source; no host or motor authority."""
import argparse, ast, ctypes as C, hashlib, itertools, random, subprocess
from pathlib import Path
from collections import deque

def oracle(root):
    ns={'deque':deque}
    for path, names in [('tower_prospective.py',{'ROOMS','_room','_edges','first_step','deferred_need','KITCHEN_RECHECK','unavailable_activity'}),('tower_regulation.py',{'appraisal','SUPPLY_CUES','supply_appraisal','trade_appraisal','supply_route'})]:
        tree=ast.parse((root/'doctor_lives'/path).read_text(encoding='utf-8'))
        nodes=[n for n in tree.body if (isinstance(n,ast.FunctionDef) and n.name in names) or (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in n.targets))]
        exec(compile(ast.Module(body=nodes,type_ignores=[]),path,'exec'),ns)
    return ns

def run(lib, ref):
    ref=ref['appraisal']
    f=lib.minimus_tower_regulation
    P=C.POINTER(C.c_char_p); f.argtypes=[C.c_char_p,P,C.c_size_t,P,C.c_size_t,C.POINTER(C.c_double)]; f.restype=C.c_int
    labels={'bedchamber':'bedchamber','garden':'garden path','kitchen':'kitchen and hearth','laboratory':'laboratory','library':'library'}
    rooms=list(labels); actions=['rest','sleep','eat','cook','read','study','inspect','work','tea','diary']
    def scene(r,edges=()):return 'I am in my '+labels[r]+'. '+ ' '.join('I can make my way to my '+labels[x]+'.' for x in edges)
    def call(text,offers,history):
        a=(C.c_char_p*len(offers))(*(x.encode() for x in offers)); b=(C.c_char_p*len(history))(*(x.encode() for x in history)); out=(C.c_double*len(offers))(*([99]*len(offers)))
        rc=f(text.encode(),a,len(a),b,len(b),out);return rc,list(out)
    rng=random.Random(1842); count=0
    needs=[('', 'I am getting tired.', 'I feel worn out.'),('', 'I could do with something to eat.', 'I am painfully hungry.'),('', 'I long for something to occupy my mind.')]
    for r in rooms:
        for t,h,m in itertools.product(*needs):
            for _ in range(20):
                hist=[scene(k,[v for v in rooms if v!=k and rng.random()<.45]) for k in rooms]
                offers=[x for x in actions+['move_'+x for x in rooms if x!=r] if rng.random()<.35] or ['tea']
                text=' '.join([scene(r,rooms),t,h,m]); expected=ref([text],[{'key':x} for x in offers],hist)
                rc,got=call(text,offers,hist);assert rc==0 and got==[expected.get(x,0.) for x in offers],(text,offers,hist,got,expected)
                count+=1
    for text,offers,hist in [('bad',['tea'],[]),(scene('garden'),['tea','tea'],[]),(scene('garden'),[],[]),(scene('garden'),['tea'],['x']*129)]:
        rc,got=call(text,offers,hist);assert rc==-1 and got==[99]*len(offers)
    print(f'{count} matched appraisal cases; 4 refusal controls; no authority or state mutation')


def supply_controls(lib, refs):
    f=lib.minimus_tower_supply
    P=C.POINTER(C.c_char_p)
    f.argtypes=[C.c_char_p,C.c_uint,P,C.c_size_t,C.POINTER(C.c_double)]
    f.restype=C.c_int
    cues=refs['SUPPLY_CUES']
    keys=['gather_fuel','draw_water','tend','trade','move_garden','eat']
    count=0
    for shelf in (False,True):
        for shortages in range(16):
            text=('I can see Stores shelf. ' if shelf else 'I am in my garden path. ')
            text+=' '.join(cue for i,(cue,_,_,_) in enumerate(cues) if shortages & (1<<i))
            if shortages & 8:text+=' tea is running low'
            for completed in range(8):
                finished={cue[2] for i,cue in enumerate(cues) if completed & (1<<i)}
                for offers in (keys,keys[:3],['trade'],['move_garden','eat']):
                    expected=refs['supply_appraisal'](text,finished,set(offers))
                    expected.update(refs['trade_appraisal'](text,set(offers)))
                    arr=(C.c_char_p*len(offers))(*(s.encode() for s in offers))
                    out=(C.c_double*len(offers))(*([99]*len(offers)))
                    assert f(text.encode(),completed,arr,len(offers),out)==0
                    assert list(out)==[expected.get(k,0.) for k in offers],(text,finished,offers,list(out),expected)
                    count+=1
    arr=(C.c_char_p*1)(b'trade')
    out=(C.c_double*1)(99.)
    assert f(None,8,arr,1,out)==-1 and out[0]==99.
    assert f(None,0,arr,1,out)==0 and out[0]==0.
    print(f'{count} original direct supply/trade comparisons; invalid-mask refusal; no-shelf control')


def route_controls(lib,refs):
    f=lib.minimus_tower_supply_route
    P=C.POINTER(C.c_char_p)
    f.argtypes=[C.c_char_p,C.c_uint,C.c_int,C.c_uint,C.c_uint64,P,C.c_size_t,C.POINTER(C.c_double)]
    f.restype=C.c_int
    cues=refs['SUPPLY_CUES']
    count=0
    for shelf,shortages,completed in itertools.product((False,True),range(8),range(8)):
        store=('I can see Stores shelf. ' if shelf else 'I am in my garden path. ')
        store+=' '.join(c[0] for i,c in enumerate(cues) if shortages & (1<<i))
        finished={c[2] for i,c in enumerate(cues) if completed & (1<<i)}
        for known,mask,elapsed in [(0,0,0)]+list(itertools.product((1,),range(8),(0,1,99,100,101,1000))):
            garden={c[1] for i,c in enumerate(cues) if mask & (1<<i)} if known else None
            for offers in (['move_garden','eat'],['eat']):
                expected=refs['supply_route'](store,finished,set(offers),garden,elapsed)
                arr=(C.c_char_p*len(offers))(*(k.encode() for k in offers))
                out=(C.c_double*len(offers))(*([99.]*len(offers)))
                assert f(store.encode(),completed,known,mask,elapsed,arr,len(arr),out)==0
                assert list(out)==[expected.get(k,0.) for k in offers],(store,finished,garden,elapsed,offers,expected,list(out))
                count+=1
    arr=(C.c_char_p*1)(b'move_garden')
    out=(C.c_double*1)(99.)
    for completed,known,mask,elapsed in ((8,1,0,0),(0,2,0,0),(0,1,8,0),(0,0,1,0),(0,0,0,1),(0,1,0,2**53)):
        assert f(b'I can see Stores shelf.',completed,known,mask,elapsed,arr,1,out)==-1
        assert out[0]==99.
    print(f'{count} original supply-route comparisons; 6 refusal controls; no independent clock')


def prospective_controls(lib, refs):
    # Only pure appraisal is compared here. Physical evidence and ownership
    # must be established by the actual native lifecycle before integration.
    f=lib.minimus_tower_prospective_defer
    f.argtypes=[C.c_char_p,C.c_char_p,C.c_char_p,C.c_char_p,C.c_int,C.c_int,
                C.c_int,C.c_uint64,C.c_int,C.c_int,C.c_uint64,C.c_char_p,C.c_int]
    f.restype=C.c_int
    reasons=[None,'appetite_satisfied','last_observed_supply_not_low',
             'recently_observed_unavailable','currently_unavailable',
             'awaiting_observed_replenishment']
    labels={'bedchamber':'bedchamber','garden':'garden path','kitchen':'kitchen and hearth',
            'laboratory':'laboratory','library':'library'}
    actions=['read','work','study','inspect','diary','tea','cook','eat','rest',
             'sleep','tend','prepare','gather_fuel','draw_water','preserve']
    def scene(r, edges=()):
        return 'I am in my '+labels[r]+'. '+ ' '.join('I can make my way to my '+labels[x]+'.' for x in edges)
    def enc(s):
        return None if s is None else s.encode()
    rng=random.Random(61207)
    count=0
    # Exercise every task and all source-observed boundary cases, including
    # exact elapsed=99/100, absence of a prior observation, and rechecking
    # only after actual replenishment evidence.
    for action in actions:
        for r,dest in itertools.product(labels,repeat=2):
            for _ in range(160):
                narrative=scene(r)+rng.choice(['',' I am painfully hungry.',' I could do with something to eat.'])
                store=rng.choice([None,'','I can see Stores shelf.',
                    'I can see Stores shelf. fuel is running low water is running low edible provisions are running low'])
                feasible=bool(rng.getrandbits(1))
                gknown=bool(rng.getrandbits(1))
                goffer=bool(rng.getrandbits(1)) if gknown else False
                ge=rng.choice([0,1,99,100,101,1000]) if gknown else 0
                known=bool(rng.getrandbits(1))
                offered=bool(rng.getrandbits(1)) if known else False
                elapsed=rng.choice([0,1,99,100,101,1000]) if known else 0
                observed=rng.choice(['','I can see Stores shelf. I can see Kettle. I can see that my tea is running low.',
                    'I can see Stores shelf. I can see Stove.','I can see Stove.']) if known else None
                rechecked=bool(rng.getrandbits(1)) if known else False
                garden={'offers':[action] if goffer else [],'elapsed':ge} if gknown else None
                prior={dest:{'offers':[action] if offered else [],'elapsed':elapsed,
                    'observed_text':observed,'recheck_memory_ids':{action:['actual'] if rechecked else []}}} if known else {}
                offers={action} if feasible else set()
                want=refs['deferred_need'](action,narrative,store,garden,r,offers) or refs['unavailable_activity'](action,dest,r,offers,prior)
                got=f(enc(action),enc(dest),enc(narrative),enc(store),feasible,gknown,goffer,ge,known,offered,elapsed,enc(observed),rechecked)
                assert got==reasons.index(want),(action,r,dest,got,want,narrative,store,garden,prior)
                count+=1
    for bad in (b'unknown',b'',None):
        assert f(bad,b'library',enc(scene('garden')),None,0,0,0,0,0,0,0,None,0)==-1
    assert f(b'tea',b'library',enc(scene('garden')),None,0,0,1,0,0,0,0,None,0)==-1
    assert f(b'tea',b'library',enc(scene('garden')),None,0,0,0,0,0,0,100,None,0)==-1
    print(f'{count} original prospective deferral comparisons; 5 refusal controls')

    route=lib.minimus_tower_prospective_step
    P=C.POINTER(C.c_char_p)
    route.argtypes=[C.c_char_p,C.c_char_p,C.c_char_p,P,C.c_size_t,P,C.c_size_t]
    route.restype=C.c_int
    count=0
    for r,dest in itertools.product(labels,repeat=2):
        for _ in range(200):
            action=rng.choice(actions)
            hist=[scene(k,[v for v in labels if k!=v and rng.random()<.45]) for k in labels]
            offers=[x for x in [action]+['move_'+k for k in labels if k!=r] if rng.random()<.5] or ['diary']
            current=scene(r,labels)
            graph={}
            for text in hist:
                room=refs['_room'](text)
                if room:
                    graph.setdefault(room,set()).update(refs['_edges'](text))
            graph[r]={k.removeprefix('move_') for k in offers if k.startswith('move_')}
            want=action if r==dest else refs['first_step'](graph,r,dest)
            expected=offers.index(want) if want in offers else -1
            arr=(C.c_char_p*len(offers))(*(enc(x) for x in offers))
            memories=(C.c_char_p*len(hist))(*(enc(x) for x in hist))
            assert route(enc(current),enc(dest),enc(action),arr,len(arr),memories,len(memories))==expected
            count+=1
    print(f'{count} original prospective route comparisons; no independent world map or motor authority')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--cc',default='gcc');p.add_argument('--lib',type=Path);a=p.parse_args()
    folder=Path(__file__).resolve().parent; lib=(a.lib or folder/('regulation-'+a.cc+'.so')).resolve()
    subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared',str(folder/'tower_regulation.c'),'-o',str(lib)],check=True)
    refs=oracle(a.root)
    native=C.CDLL(str(lib))
    run(native,refs)
    supply_controls(native,refs)
    route_controls(native,refs)
    prospective_controls(native,refs)
