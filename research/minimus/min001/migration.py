"""Offline MIN-001 B2 bridge; never write an original checkpoint."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile

import numpy as np

from replay import (A, N, D, ACTIONS, DEFAULT_CONFIG, SOURCE_BLOB,
                    PretoriusRecurrentSubstrate, export, source_check)

FIELDS = {'checkpoint_schema_version', 'v', 'rate', 'bias', 'w_data', 'w_indices',
          'w_indptr', 'excitatory', 'eligibility', 'synaptic_tags', 'noise_state',
          'state_gain', 'homeostasis_events', 'last_recurrent_gain', 'motor_w',
          'motor_b', 'cfg_json', 'rng_state_json', 'tick'}
STATIC = ('wr', 'wc', 'ir', 'ic', 'exc', 'in')
MUTABLE = ('w', 'elig', 'v', 'rate', 'bias', 'mw', 'mb')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check(condition, why):
    if not condition:
        raise ValueError(why)


def snapshot(raw):
    check(len(raw) >= 24, 'truncated header')
    magic, nw, ni, tick = struct.unpack_from('<8sIIQ', raw)
    check(magic == b'MINA0001' and 0 < nw <= N*32 and 0 < ni <= N*10+720,
          'unsupported snapshot dimensions or magic')
    check(tick <= (1<<63)-1, 'tick outside reference int64 range')
    pos = 24
    result = {'tick': tick}
    for name, dtype, shape in [('wr','<u4',(N+1,)), ('wc','<u4',(nw,)),
        ('ir','<u4',(N+1,)), ('ic','<u4',(ni,)), ('exc','u1',(N,)),
        ('w','<f4',(nw,)), ('in','<f4',(ni,)), ('elig','<f4',(nw,)),
        ('v','<f4',(N,)), ('rate','<f4',(N,)), ('bias','<f4',(N,)),
        ('mw','<f4',(A,N)), ('mb','<f4',(A,))]:
        dt = np.dtype(dtype); count = int(np.prod(shape)); end = pos+count*dt.itemsize
        check(end <= len(raw), 'truncated '+name)
        arr = np.frombuffer(raw[pos:end], dtype=dt).reshape(shape).copy()
        check(np.all(np.isfinite(arr)), 'nonfinite '+name)
        result[name] = arr; pos = end
    check(pos == len(raw), 'trailing snapshot bytes')
    for row, col, count, dim in [('wr','wc',nw,N), ('ir','ic',ni,D)]:
        r,c = result[row],result[col]
        check(r[0]==0 and r[-1]==count and np.all(r[1:]>=r[:-1]) and np.all(c<dim), 'invalid CSR')
        for i in range(N):
            part=c[r[i]:r[i+1]]
            check(np.all(part[1:]>part[:-1]), 'unsorted or duplicate CSR edge')
    check(np.all(result['exc']<=1), 'invalid excitatory flags')
    check(np.all((result['rate']>=0)&(result['rate']<=1)), 'invalid firing rate')
    exc=result['exc'][result['wc']].astype(bool); w=result['w']
    check(np.all(np.abs(w)<=.75) and np.all(w[exc]>=0) and np.all(w[~exc]<=0), 'invalid weight signs or bounds')
    return result


def source(raw, work):
    # Work with one immutable byte image; no source writes and no second read race.
    p=work/'source-copy.npz'; p.write_bytes(raw)
    with np.load(p, allow_pickle=False) as payload:
        check(set(payload.files)==FIELDS and len(payload.files)==len(FIELDS), 'missing or unknown schema-1 fields')
        arrays={k:payload[k].copy() for k in payload.files}
    for name in ('checkpoint_schema_version','tick','homeostasis_events'):
        check(arrays[name].dtype==np.int64 and arrays[name].shape==(1,), 'invalid '+name)
    check(arrays['checkpoint_schema_version'][0]==1 and arrays['tick'][0]>=0, 'unsupported schema/tick')
    for name in ('cfg_json','rng_state_json'):
        check(arrays[name].shape==() and arrays[name].dtype.kind=='U', 'invalid '+name)
    cfg=json.loads(str(arrays['cfg_json'].item())); rng=json.loads(str(arrays['rng_state_json'].item()))
    check(json.dumps(cfg,sort_keys=True)==json.dumps(DEFAULT_CONFIG,sort_keys=True), 'unsupported config')
    check(isinstance(rng,dict) and rng.get('bit_generator')=='PCG64', 'unsupported RNG')
    check(str(arrays['cfg_json'].item())==json.dumps(cfg,sort_keys=True) and
          str(arrays['rng_state_json'].item())==json.dumps(rng,sort_keys=True), 'noncanonical reference metadata')
    for name in ('v','rate','bias','w_data','eligibility','synaptic_tags','noise_state','motor_w','motor_b'):
        check(arrays[name].dtype==np.float32 and np.all(np.isfinite(arrays[name])), 'invalid '+name)
    check(arrays['excitatory'].dtype==np.bool_, 'invalid excitatory dtype')
    for name in ('w_indices','w_indptr'):
        check(arrays[name].dtype==np.int32, 'invalid '+name)
    for name in ('state_gain','last_recurrent_gain'):
        check(arrays[name].dtype==np.float64 and arrays[name].shape==(1,), 'invalid '+name)
    check(not np.any(arrays['synaptic_tags']) and not np.any(arrays['noise_state']) and
          arrays['state_gain'][0]==1 and arrays['homeostasis_events'][0]==0 and
          np.isnan(arrays['last_recurrent_gain'][0]), 'unsupported inactive latent state')
    net=PretoriusRecurrentSubstrate.load(p)
    # Require the same JSON types as the restored generator, even for 0 and 1.
    check(json.dumps(net.rng.bit_generator.state, sort_keys=True) ==
          json.dumps(rng, sort_keys=True), 'RNG restoration mismatch')
    initial=work/'initial.bin'; export(net,initial)
    snap=snapshot(initial.read_bytes())
    check(snap['tick']==int(arrays['tick'][0]), 'tick restoration mismatch')
    meta=json.loads(initial.with_suffix('.metadata.json').read_text())
    return net, arrays, initial.read_bytes(), meta


def envelope(raw, initial, meta):
    return {'format':'MINUMIG1','source_sha256':digest(raw),'initial_sha256':digest(initial),
            'source_blob':SOURCE_BLOB,'config':meta['config'],'rng':meta['rng'],
            'action_populations':meta['action_populations']}


def export_bundle(source_path, bundle):
    source_check(); raw=source_path.read_bytes()
    with tempfile.TemporaryDirectory(prefix='minimus-migration-') as temp:
        _,_,initial,meta=source(raw,Path(temp))
        receipt=envelope(raw,initial,meta)
    bundle.mkdir() # exclusive: never reuse an existing bundle
    try:
        (bundle/'initial.bin').write_bytes(initial)
        manifest = json.dumps(receipt, sort_keys=True, indent=2) + '\n'
        (bundle/'receipt.json').write_text(manifest, encoding='utf-8', newline='\n')
        check((bundle/'initial.bin').read_bytes() == initial and
              (bundle/'receipt.json').read_bytes() == manifest.encode('utf-8'),
              'bundle readback mismatch')
    except BaseException:
        shutil.rmtree(bundle)
        raise
    return receipt


def receipt_fields(pairs):
    fields = dict(pairs)
    check(len(fields) == len(pairs), 'duplicate migration lineage field')
    return fields


def restore(source_path,bundle,native_path,output, *, replay_exe=None, operations=None):
    """Supply a trusted binary and independent encoded log to verify the branch."""
    check((replay_exe is None) == (operations is None), 'replay requires binary and operations')
    evidence = {}
    source_check(); raw=source_path.read_bytes()
    # Fail closed before publishing. Output can never replace any existing file.
    check(not output.exists() and not output.is_symlink(), 'output already exists')
    receipt=json.loads((bundle/'receipt.json').read_text(), object_pairs_hook=receipt_fields)
    initial=(bundle/'initial.bin').read_bytes()
    final=native_path.read_bytes()
    with tempfile.TemporaryDirectory(prefix='minimus-migration-') as temp:
        work=Path(temp); net,_,expected,meta=source(raw,work)
        # Python equality conflates booleans with integer RNG flags.
        check(json.dumps(receipt, sort_keys=True) ==
              json.dumps(envelope(raw, expected, meta), sort_keys=True),
              'migration lineage mismatch')
        check(initial==expected, 'initial snapshot mismatch')
        a,b=snapshot(initial),snapshot(final)
        check(b['tick']>=a['tick'], 'native tick rollback')
        # Every native operation advances the clock. A zero-step replay
        # must preserve the complete original native snapshot.
        if b['tick'] == a['tick']:
            check(final == initial, 'native state changed without tick advance')
        for name in STATIC:
            check(np.array_equal(a[name],b[name]), 'immutable structure mismatch: '+name)
        if operations is not None:
            from replay import native
            # Replay private copies of the exact bytes checked here.
            origin, log, result = work/'origin.bin', work/'ops.bin', work/'result.bin'
            origin.write_bytes(initial)
            encoded = operations.read_bytes()
            log.write_bytes(encoded)
            native(replay_exe.resolve(strict=True), origin, log, result)
            check(result.read_bytes() == final, 'operation replay mismatch')
            evidence['replayed_operations_sha256'] = digest(encoded)
        # Assign only the dynamic arrays. Reconstructed Win, population map, config,
        # original RNG and disabled legacy fields remain untouched.
        net.tick=b['tick'];net.W.data[:]=b['w'];net.eligibility=b['elig']
        net.v=b['v'];net.rate=b['rate'];net.bias=b['bias'];net.motor_w=b['mw'];net.motor_b=b['mb']
        output_parent=output.parent.resolve(strict=True)
        # Write a verified temporary file on the destination filesystem, then
        # publish via exclusive hard link. No overwrite even under a race.
        with tempfile.TemporaryDirectory(prefix='.minimus-return-',dir=output_parent) as td:
            tmp=Path(td)/'return.npz';net.save(tmp)
            restored=PretoriusRecurrentSubstrate.load(tmp)
            check(restored.rng.bit_generator.state==receipt['rng'], 'returned RNG mismatch')
            reexport=work/'returned.bin';export(restored,reexport)
            check(reexport.read_bytes()==final, 'return snapshot mismatch')
            # Bind the receipt before publication. A consumer can move
            # the destination as soon as the exclusive link succeeds.
            returned_digest = digest(tmp.read_bytes())
            os.link(tmp,output)
    return {'source_sha256':receipt['source_sha256'],'native_sha256':digest(final),
            'returned_sha256':returned_digest,'tick':b['tick'], **evidence}


if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True)
    e=s.add_parser('export');e.add_argument('source',type=Path);e.add_argument('bundle',type=Path)
    i=s.add_parser('restore');i.add_argument('source',type=Path);i.add_argument('bundle',type=Path)
    i.add_argument('native',type=Path);i.add_argument('output',type=Path)
    i.add_argument('--replay-exe', type=Path, help='trusted MIN-001 executable')
    i.add_argument('--operations', type=Path, help='independently retained encoded operation log')
    a=p.parse_args()
    report=export_bundle(a.source,a.bundle) if a.command=='export' else restore(a.source,a.bundle,a.native,a.output, replay_exe=a.replay_exe, operations=a.operations)
    print(json.dumps(report,indent=2))
