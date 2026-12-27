"""Frozen B3 regression and abrupt-process-exit fault injection."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import time
import zlib

from replay import HERE, PretoriusRecurrentSubstrate, advance, export, source_check
from test_text_replay import TEXT, records, streams, invoke
from durable import import_npz, return_npz, unpack
from migration import digest


def run(work):
    source_check();exe=work/'minimus';fault_exe=work/'minimus-fault'
    flags=[os.environ.get('CC','cc'),'-std=c99','-O2','-ffp-contract=off','-fno-fast-math','-Wall','-Wextra','-Werror']
    for path,extra in [(exe,[]),(fault_exe,['-DMINIMUS_FAULT_TEST'])]:
        subprocess.run(flags+extra+[str(HERE/'minimus.c'),str(HERE/'encoder.c'),'-lm','-o',str(path)],check=True)
    net=PretoriusRecurrentSubstrate()
    for i in range(96):advance(net,i)
    original=work/'original.npz';net.save(original);src_hash=digest(original.read_bytes())
    raw=work/'raw.bin';export(net,raw)
    initial=work/'initial.minp';import_npz(original,initial);meta,initial_raw=unpack(initial.read_bytes());assert initial_raw==raw.read_bytes()
    for name,start,count in [('full',96,64),('first',96,31),('rest',127,33),('zero',96,0)]:
        streams(net.encoder,net.encoder.scalar_keys,records(TEXT,count,start),work/(name+'.vec'),work/(name+'.ops'))
    raw_final=work/'raw-final.bin';invoke(exe,raw,work/'full.ops',raw_final,'none',True)
    final=work/'final.minp';invoke(exe,initial,work/'full.ops',final,'none',True)
    final_bytes=final.read_bytes();fm,fr=unpack(final_bytes);assert fm==meta and fr==raw_final.read_bytes()
    pack_initial=initial.read_bytes()
    split=work/'split.minp';invoke(exe,initial,work/'first.ops',split,'none',True)
    invoke(exe,split,work/'rest.ops',split,'none',True);assert split.read_bytes()==final_bytes
    zero=work/'zero.minp';invoke(exe,final,work/'zero.ops',zero,'none',True);assert zero.read_bytes()==final_bytes
    returned=work/'returned.npz';return_npz(original,final,returned)
    export(PretoriusRecurrentSubstrate.load(returned),work/'returned.bin');assert (work/'returned.bin').read_bytes()==fr
    crash={}
    for stage in ('partial','synced','renamed'):
        target=work/(stage+'.minp');shutil.copyfile(initial,target)
        result=subprocess.run([str(fault_exe),str(target),str(work/'full.ops'),str(target),'none','--text'],env={**os.environ,'MINIMUS_FAULT':stage},capture_output=True)
        assert result.returncode==91, (stage,result.returncode,result.stderr)
        expected=final_bytes if stage=='renamed' else initial.read_bytes()
        assert target.read_bytes()==expected
        loaded=work/(stage+'-loaded.minp');invoke(exe,target,work/'zero.ops',loaded,'none',True);assert loaded.read_bytes()==expected
        crash[stage]='new' if stage=='renamed' else 'prior'
    bad=work/'bad.minp';out=work/'invalid.minp';rejects=[]
    def reject(name,checkpoint,ops,output,trace='none'):
        p=subprocess.run([str(exe),str(checkpoint),str(ops),str(output),str(trace),'--text'],capture_output=True)
        assert p.returncode!=0,name;rejects.append(name)
    def re_crc(data):
        struct.pack_into('<I',data,len(data)-4,zlib.crc32(data[:-4]));return data
    mutations={'truncated':final_bytes[:-1]}
    b=bytearray(final_bytes);b[-100]^=1;mutations['crc']=b
    b=bytearray(final_bytes);b[16]^=1;mutations['profile']=re_crc(b)
    b=bytearray(final_bytes);b[160:162]=b[162:164];mutations['population']=re_crc(b)
    b=bytearray(final_bytes);b[16+120]&=254;mutations['rng']=re_crc(b)
    b=bytearray(final_bytes);struct.pack_into('<Q',b,16+1584+16,2**63);mutations['tick']=re_crc(b)
    for name,data in mutations.items():
        bad.write_bytes(data);reject(name,bad,work/'zero.ops',out);assert not out.exists()
    badops=work/'bad.ops';badops.write_bytes((work/'full.ops').read_bytes()[:-1])
    reject('malformed_ops',initial,badops,out);assert not out.exists()
    reject('malformed_inplace',initial,badops,initial);assert initial.read_bytes()==pack_initial
    reject('output_exists',initial,work/'full.ops',final);assert final.read_bytes()==final_bytes
    reject('output_ops_alias',initial,work/'full.ops',work/'full.ops')
    reject('trace_checkpoint_alias',initial,work/'full.ops',out,initial)
    reject('trace_output_alias',initial,work/'full.ops',out,str(work)+'/./invalid.minp');assert not out.exists()
    other=work/'link.minp';other.hardlink_to(initial);reject('hardlink_alias',initial,work/'full.ops',other)
    assert digest(original.read_bytes())==src_hash
    times=[]
    for i in range(6):
        out=work/f'timed-{i}.minp';start=time.perf_counter();invoke(exe,initial,work/'full.ops',out,'none',True);times.append(time.perf_counter()-start)
        assert out.read_bytes()==final_bytes;out.unlink()
    import statistics
    return {'status':'posix_durable_component_pass','initial_tick':96,'final_tick':160,'raw_bytes':len(fr),
        'envelope_bytes':len(final_bytes),'metadata_bytes':len(meta),'overhead_bytes':len(final_bytes)-len(fr),
        'executable_bytes':exe.stat().st_size,'raw_payload_exact':True,'metadata_exact':True,'split_exact':True,
        'zero_restart_exact':True,'return_npz_reexport_exact':True,'crash_controls':crash,'negative_controls':rejects,
        'source_unchanged':True,'source_sha256':src_hash,'native_sha256':digest(final_bytes),
        'durable_wall_runs':times[1:],'durable_wall_median':statistics.median(times[1:]),
        'orphan_staging_files':len(list(work.glob('*.minimus.*')))}


if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='minimus-b3-') as temp:
        print(json.dumps(run(Path(temp)),indent=2))
