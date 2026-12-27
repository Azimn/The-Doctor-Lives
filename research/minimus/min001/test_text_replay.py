"""Native text vs encoded-vector replay; same topology and operations."""
import argparse
import filecmp
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from test_encoder import oracle

HERE = Path(__file__).resolve().parent
TEXT = ['I inspect the apparatus.', 'The lamp is cold.', 'I recall a former experiment.',
        'A visitor contradicts me.', '', 'I return to the notebook.']
HELD = ['İA KELVIN', 'Éléphant café naïve', 'a😀b', 'a\nb\x00c',
        '', 'a'*129+' '+'B'*257, 'ΣΟΣ sigma Σ', "I CAN'T DO THAT"]
REWARD = [-1, 0, 1, .25]


def records(texts, count, start=0):
    for i in range(start, start+count):
        yield (texts[i%len(texts)], {'novelty': (i%5)/4, 'valence': ((i%7)-3)/3,
               'threat': (i%3)/2, 'autonomy': .25}, REWARD[i%4], i%5!=0,
               i%10 if i%3==0 else -1)


def streams(enc, keys, ops, vector, text):
    ops = list(ops)
    with vector.open('wb') as v, text.open('wb') as t:
        v.write(struct.pack('<I',len(ops)))
        t.write(struct.pack('<8sI',b'MINT0001',len(ops)))
        for msg, scalars, reward, learn, action in ops:
            raw = msg.encode('utf-8')
            tail = struct.pack('<fiif',reward,int(learn),action,reward)
            v.write(enc.encode(msg,scalars).astype('<f4').tobytes()+tail)
            t.write(struct.pack('<I',len(raw))+raw+struct.pack('<12d',*(scalars.get(k,0.) for k in keys))+tail)


def invoke(exe, checkpoint, ops, final, trace, text=False, check=True):
    args = [str(exe),str(checkpoint),str(ops),str(final),str(trace)]
    if text: args.append('--text')
    return subprocess.run(args, capture_output=True, text=True, check=check)


def run(work, excerpt, initial):
    enc, _, keys, provenance = oracle(excerpt)
    exe = work/'minimus'
    subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-ffp-contract=off',
                    '-fno-fast-math','-Wall','-Wextra','-Werror',str(HERE/'minimus.c'),
                    str(HERE/'encoder.c'),'-lm','-o',str(exe)],check=True)
    if initial is None:
        from replay import export, source_check, PretoriusRecurrentSubstrate
        source_check()
        initial = work/'initial.bin'
        export(PretoriusRecurrentSubstrate(),initial)
    before=hashlib.sha256(initial.read_bytes()).hexdigest()
    finals=[]
    for name,texts,count in [('frozen',TEXT,64),('held',HELD,32)]:
        vec, txt = work/(name+'.vec'),work/(name+'.txtops')
        streams(enc,keys,records(texts,count),vec,txt)
        vfinal,tfinal = work/(name+'.vbin'),work/(name+'.tbin')
        vtrace,ttrace = work/(name+'.vtrace'),work/(name+'.ttrace')
        invoke(exe,initial,vec,vfinal,vtrace)
        invoke(exe,initial,txt,tfinal,ttrace,True)
        assert filecmp.cmp(vfinal,tfinal,shallow=False)
        assert filecmp.cmp(vtrace,ttrace,shallow=False)
        finals.append({'fixture':name,'steps':count,'trace_bytes':vtrace.stat().st_size,
                       'checkpoint_sha256':hashlib.sha256(tfinal.read_bytes()).hexdigest()})
        vtrace.unlink();ttrace.unlink()
    for start,count,name in [(0,31,'part1'),(31,33,'part2')]:
        streams(enc,keys,records(TEXT,count,start),work/(name+'.vec'),work/(name+'.txtops'))
    invoke(exe,initial,work/'part1.txtops',work/'split.bin','none',True)
    invoke(exe,work/'split.bin',work/'part2.txtops',work/'end.bin','none',True)
    assert filecmp.cmp(work/'end.bin',work/'frozen.tbin',shallow=False)
    raw=(work/'frozen.txtops').read_bytes()
    bad=[]
    altered=bytearray(raw);altered[16]=0xff;bad.append(altered)
    bad.append(raw[:20]);altered=bytearray(raw)
    length=struct.unpack_from('<I',raw,12)[0]
    struct.pack_into('<d',altered,16+length,float('nan'));bad.append(altered)
    bad.append(raw+b'x')
    for payload in bad:
        p=work/'bad.txtops';p.write_bytes(payload);out=work/'invalid.bin'
        assert invoke(exe,initial,p,out,'none',True,False).returncode!=0 and not out.exists()
    assert hashlib.sha256(initial.read_bytes()).hexdigest()==before
    return {'status':'text_vector_integration_pass','oracle':provenance,
            'initial_checkpoint_sha256':before,'fixtures':finals,'split_exact':True,
            'negative_controls':len(bad),'executable_bytes':exe.stat().st_size}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--excerpt',type=Path);p.add_argument('--initial',type=Path)
    args=p.parse_args()
    if (args.excerpt is None)!=(args.initial is None):p.error('excerpt and external smoke checkpoint must be supplied together')
    with tempfile.TemporaryDirectory(prefix='minimus-text-') as tmp:
        print(json.dumps(run(Path(tmp),args.excerpt,args.initial),indent=2))
