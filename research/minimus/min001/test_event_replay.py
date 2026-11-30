"""Independent step, reinforcement and read-only operation parity."""
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

from replay import HERE, ACTIONS, PretoriusRecurrentSubstrate, advance, stimulus, reader, source_check
from durable import import_npz, return_npz, unpack, pack
from test_migration import compare_arrays
from migration import snapshot, digest


def fixture():
    for j in range(80):
        i=96+j; phase=j%8
        if phase in (0,3,6):
            delta,strength={0:(2,-.75),3:(5,.25),6:(7,0.)}[phase]
            yield 2, ((i+delta)%10,strength)
        elif phase in (1,5): yield 3, ()
        else: yield 1, stimulus(i)


def encode_op(op, keys):
    code,args=op;raw=struct.pack('<I',code)
    if code==1:
        text,scalars,reward,learn,confidence,action=args
        msg=text.encode('utf-8')
        raw+=struct.pack('<I',len(msg))+msg+struct.pack('<12dfi',*(scalars.get(k,0.) for k in keys),reward,int(learn))
    elif code==2: raw+=struct.pack('<if',*args)
    return raw


def stream(ops,keys):
    return struct.pack('<8sI',b'MINE0001',len(ops))+b''.join(encode_op(op,keys) for op in ops)


def run(work):
    source_check();exe=work/'event_replay'
    subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror',str(HERE/'event_replay.c'),str(HERE/'encoder.c'),'-lm','-o',str(exe)],check=True)
    net=PretoriusRecurrentSubstrate()
    for i in range(96):advance(net,i)
    original=work/'original.npz';net.save(original);original_hash=digest(original.read_bytes())
    initial=work/'initial.minp';import_npz(original,initial);initial_bytes=initial.read_bytes();meta,raw=unpack(initial_bytes)
    keys=net.encoder.scalar_keys;ops=list(fixture()); full=work/'full.ops';full.write_bytes(stream(ops,keys))
    final=work/'final.minp';trace=work/'trace.bin'
    def invoke(checkpoint,operations,output,trace='none',check=True):
        return subprocess.run([str(exe),str(checkpoint),str(operations),str(output),str(trace)],capture_output=True,check=check)
    invoke(initial,full,final,trace)
    maxima={};counts={1:0,2:0,3:0};prev=None
    # One trace record per event. A read-only observation must exactly match the preceding trace.
    frame_bytes=trace.stat().st_size//len(ops);assert trace.stat().st_size==frame_bytes*len(ops)
    with trace.open('rb') as fp,trace.open('rb') as raw_trace:
        compare=reader(fp,maxima)
        for j,(code,args) in enumerate(ops):
            tick=net.tick;counts[code]+=1
            if code==1:
                text,scalars,reward,learn,confidence,action=args
                net.step(text,scalars,reward=reward,learn=learn,confidence=confidence)
            elif code==2:
                action,strength=args;net.capture_outcome(strength);net.reinforce_action(ACTIONS[action],strength)
            else:net.action_scores()
            assert net.tick==tick+(code==1)
            compare(net,j,str(code));record=raw_trace.read(frame_bytes)
            assert struct.unpack_from('<Q',record)[0]==net.tick
            if code==3:assert record==prev, j
            prev=record
        assert not fp.read(1) and not raw_trace.read(1)
    assert counts=={1:30,2:30,3:20} and net.tick==126
    final_bytes=final.read_bytes();fm,fr=unpack(final_bytes);assert fm==meta and snapshot(fr)['tick']==126
    for at in (16,17):
        first,rest=work/f'first-{at}',work/f'rest-{at}'
        first.write_bytes(stream(ops[:at],keys));rest.write_bytes(stream(ops[at:],keys))
        split=work/f'split-{at}.minp';invoke(initial,first,split);invoke(split,rest,split)
        assert split.read_bytes()==final_bytes
    zero=work/'zero.ops';zero.write_bytes(stream([],keys));z=work/'zero.minp';invoke(final,zero,z);assert z.read_bytes()==final_bytes
    returned=work/'returned.npz';return_npz(original,final,returned);errors=compare_arrays(PretoriusRecurrentSubstrate.load(returned),net)
    def one(payload):return struct.pack('<8sI',b'MINE0001',1)+payload
    good_step=next(encode_op(op,keys) for op in ops if op[0]==1)
    bad_cases={'unknown_opcode':one(struct.pack('<I',99)), 'truncated':one(good_step[:-1]),
               'utf8':one(struct.pack('<II',1,1)+b'\xff'+struct.pack('<12dfi',*([0.]*12),0.,1)),
               'learn':one(good_step[:-4]+struct.pack('<i',2)), 'action':one(struct.pack('<Iif',2,10,.25)),
               'strength':one(struct.pack('<Iif',2,0,float('nan'))),
               'reward':one(good_step[:-8]+struct.pack('<fi',float('inf'),1)), 'trailing':stream([],keys)+b'x'}
    rejected=[];badops=work/'bad.ops';out=work/'invalid.minp'
    for name,payload in bad_cases.items():
        badops.write_bytes(payload);assert invoke(initial,badops,out,check=False).returncode!=0 and not out.exists();rejected.append(name)
    overflow=work/'overflow.minp';modified=bytearray(raw);struct.pack_into('<Q',modified,16,2**63-1);overflow.write_bytes(pack(meta,bytes(modified)))
    badops.write_bytes(one(good_step));assert invoke(overflow,badops,out,check=False).returncode!=0 and not out.exists();rejected.append('tick_overflow')
    badops.write_bytes(full.read_bytes()[:-1]);assert invoke(initial,badops,initial,check=False).returncode!=0 and initial.read_bytes()==initial_bytes;rejected.append('malformed_inplace')
    assert digest(original.read_bytes())==original_hash
    return {'status':'independent_operation_component_pass','initial_tick':96,'final_tick':126,'operations':80,'steps':30,'reinforcements':30,'observations':20,'trace_frames':80,'trace_bytes':trace.stat().st_size,'max_abs':maxima,'returned_max_abs':errors,'split_exact':[16,17],'zero_restart_exact':True,'metadata_exact':True,'source_unchanged':True,'negative_controls':rejected,'executable_bytes':exe.stat().st_size,'final_sha256':digest(final_bytes)}

if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='minimus-event-') as tmp:print(json.dumps(run(Path(tmp)),indent=2))
