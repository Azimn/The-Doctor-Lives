"""Differential against original regulation source; no host or motor authority."""
import argparse, ast, ctypes as C, hashlib, itertools, random, subprocess
from pathlib import Path
from collections import deque

def oracle(root):
    ns={'deque':deque}
    for path, names in [('tower_prospective.py',{'ROOMS','_room','_edges','first_step'}),('tower_regulation.py',{'appraisal','SUPPLY_CUES','supply_appraisal','trade_appraisal'})]:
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

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--cc',default='gcc');p.add_argument('--lib',type=Path);a=p.parse_args()
    folder=Path(__file__).resolve().parent; lib=(a.lib or folder/('regulation-'+a.cc+'.so')).resolve()
    subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared',str(folder/'tower_regulation.c'),'-o',str(lib)],check=True)
    refs=oracle(a.root)
    native=C.CDLL(str(lib))
    run(native,refs)
    supply_controls(native,refs)
