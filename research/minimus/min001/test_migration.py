"""Frozen B2 migration acceptance against the exact certified module."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np

from replay import (HERE, PretoriusRecurrentSubstrate, advance, reader, source_check,
                    ATOL, RTOL, export)
from test_text_replay import TEXT, records, streams, invoke
from migration import export_bundle, restore, snapshot, digest


def compare_arrays(a,b):
    results={}
    for name,x,y in [('v',a.v,b.v),('rate',a.rate,b.rate),('bias',a.bias,b.bias),
                     ('w',a.W.data,b.W.data),('eligibility',a.eligibility,b.eligibility),
                     ('motor_w',a.motor_w,b.motor_w),('motor_b',a.motor_b,b.motor_b),
                     ('probabilities',np.array(list(a.action_scores().values())),np.array(list(b.action_scores().values())))]:
        err=np.abs(x.astype(np.float64)-y)
        assert np.all(np.isfinite(x)) and np.all(np.isfinite(y)) and np.all(err<=ATOL+RTOL*np.abs(y)), name
        results[name]=float(err.max())
        if name=='probabilities': assert np.argmax(x)==np.argmax(y)
    assert a.tick==b.tick
    return results


def equal_npz(a,b):
    with np.load(a,allow_pickle=False) as x,np.load(b,allow_pickle=False) as y:
        assert set(x.files)==set(y.files)
        for k in x.files:
            assert x[k].dtype==y[k].dtype and x[k].shape==y[k].shape
            assert x[k].tobytes()==y[k].tobytes(), k
        return len(x.files)


def changes(a,b):
    return {k:int(np.count_nonzero(a[k]!=b[k])) for k in ('w','elig','mw')}


def run(work):
    source_check()
    exe=work/'minimus';subprocess.run([os.environ.get('CC','cc'),'-std=c99','-O2','-ffp-contract=off',
        '-fno-fast-math','-Wall','-Wextra','-Werror',str(HERE/'minimus.c'),str(HERE/'encoder.c'),'-lm','-o',str(exe)],check=True)
    net=PretoriusRecurrentSubstrate();export(net,work/'founder.bin');founder=snapshot((work/'founder.bin').read_bytes())
    for i in range(96): advance(net,i)
    original=work/'developed.npz';net.save(original);original_hash=digest(original.read_bytes())
    bundle=work/'bundle';receipt=export_bundle(original,bundle)
    initial=bundle/'initial.bin';a=snapshot(initial.read_bytes()); development=changes(founder,a)
    assert all(development.values())
    zero=work/'zero.npz';restore(original,bundle,initial,zero);fields=equal_npz(original,zero)
    ref=PretoriusRecurrentSubstrate.load(original)
    vec,txt=work/'continued.vec',work/'continued.ops';streams(ref.encoder,ref.encoder.scalar_keys,records(TEXT,64,96),vec,txt)
    final,trace=work/'final.bin',work/'trace.bin';invoke(exe,initial,txt,final,trace,True)
    maxima={}
    with trace.open('rb') as fp:
        compare=reader(fp,maxima)
        for i in range(96,160): advance(ref,i,compare)
        assert not fp.read(1)
    b=snapshot(final.read_bytes()); continuation=changes(a,b);assert all(continuation.values())
    returned=work/'returned.npz';result=restore(original,bundle,final,returned)
    resumed=PretoriusRecurrentSubstrate.load(returned);assert resumed.rng.bit_generator.state==ref.rng.bit_generator.state
    compare_arrays(resumed,ref); resumed_max={}
    for i in range(160,192):
        advance(resumed,i);advance(ref,i)
        for k,v in compare_arrays(resumed,ref).items():resumed_max[k]=max(resumed_max.get(k,0),v)
    assert resumed.tick==ref.tick==192
    rejects=[]
    def reject(name,fn):
        try:fn()
        except Exception:rejects.append(name)
        else:raise AssertionError('accepted '+name)
    out=work/'invalid.npz'; rp=bundle/'receipt.json';old=rp.read_text()
    for k in ('source_sha256','initial_sha256'):
        altered=json.loads(old);altered[k]='0'*64;rp.write_text(json.dumps(altered))
        reject(k,lambda:restore(original,bundle,final,out));rp.write_text(old);assert not out.exists()
    raw=final.read_bytes(); bad=work/'bad.bin'
    # Change a static input weight without violating CSR or finiteness.
    nw=len(a['w']); ni=len(a['in']);start=24+8*(4096+1)+4*(nw+ni)+4096+4*nw
    altered=bytearray(raw);struct.pack_into('<f',altered,start,float(a['in'][0])+0.1);bad.write_bytes(altered)
    reject('immutable_input_weight',lambda:restore(original,bundle,bad,out))
    bad.write_bytes(raw[:-1]);reject('truncated',lambda:restore(original,bundle,bad,out))
    altered=bytearray(raw);struct.pack_into('<Q',altered,16,95);bad.write_bytes(altered)
    reject('rollback',lambda:restore(original,bundle,bad,out))
    with np.load(original,allow_pickle=False) as npz: arrays={k:npz[k].copy() for k in npz.files}
    badnpz=work/'bad.npz'
    for name in ('unsupported_config','missing_rng','active_latent'):
        changed={k:v.copy() for k,v in arrays.items()}
        if name=='unsupported_config':
            cfg=json.loads(str(changed['cfg_json'].item()));cfg['seed']=1;changed['cfg_json']=np.asarray(json.dumps(cfg,sort_keys=True))
        elif name=='missing_rng':del changed['rng_state_json']
        else:changed['synaptic_tags'][0]=1
        np.savez_compressed(badnpz,**changed)
        reject(name,lambda:export_bundle(badnpz,work/'badbundle'));assert not (work/'badbundle').exists()
    reject('overwrite',lambda:restore(original,bundle,final,original))
    assert not out.exists() and digest(original.read_bytes())==original_hash
    return {'status':'synthetic_developed_migration_pass','initial_tick':96,'native_final_tick':160,
            'python_resumed_tick':192,'exact_roundtrip_npz_fields':fields,'native_trace_frames':128,
            'development_changed_elements':development,'native_changed_elements':continuation,
            'native_max_abs':maxima,'resumed_python_max_abs':resumed_max,'negative_controls':rejects,
            'source_sha256':original_hash,'source_unchanged':True,'initial_native_sha256':receipt['initial_sha256'],
            'final_native_sha256':result['native_sha256'],'rng_preserved':True,'native_reexport_exact':True}


if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='minimus-b2-') as temp:
        print(json.dumps(run(Path(temp)),indent=2))
