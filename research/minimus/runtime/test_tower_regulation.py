"""Differential against original regulation source; no host or motor authority."""
import argparse, ast, ctypes as C, hashlib, itertools, random, subprocess
from pathlib import Path
from collections import deque

def oracle(root):
    ns={'deque':deque}
    for path, names in [('tower_prospective.py',{'ROOMS','_room','_edges','first_step'}),('tower_regulation.py',{'appraisal'})]:
        tree=ast.parse((root/'doctor_lives'/path).read_text(encoding='utf-8'))
        nodes=[n for n in tree.body if (isinstance(n,ast.FunctionDef) and n.name in names) or (isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in names for t in n.targets))]
        exec(compile(ast.Module(body=nodes,type_ignores=[]),path,'exec'),ns)
    return ns['appraisal']

def run(lib, ref):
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

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--cc',default='gcc');p.add_argument('--lib',type=Path);a=p.parse_args()
    folder=Path(__file__).resolve().parent; lib=(a.lib or folder/('regulation-'+a.cc+'.so')).resolve()
    subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared',str(folder/'tower_regulation.c'),'-o',str(lib)],check=True)
    run(C.CDLL(str(lib)),oracle(a.root))
