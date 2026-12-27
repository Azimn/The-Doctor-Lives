"""07A offline differential. Supply an existing trusted, nonzero-tick NPZ."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path.cwd() / "research/minimus/min001"))
from test_migration import compare_arrays, equal_npz, changes
from migration import export_bundle, restore, snapshot, digest
from replay import advance, reader, source_check, SOURCE_BLOB, PretoriusRecurrentSubstrate
from test_text_replay import records, streams, invoke, TEXT

def run(src, work):
    if not __debug__:
        raise RuntimeError("reference controls require assertions")
    source_check()
    fingerprint = digest(src.read_bytes())
    ref = PretoriusRecurrentSubstrate.load(src)
    start = ref.tick
    assert start > 0 and ref.v.shape == (4096,)
    cc = os.environ.get("CC", "gcc")
    exe = work/"minimus"
    here = Path("research/minimus/min001")
    subprocess.run([cc,"-std=c99","-O2","-pedantic-errors","-ffp-contract=off",
                    "-fno-fast-math","-Wall","-Wextra","-Werror",here/"minimus.c",
                    here/"encoder.c","-lm","-o",exe],check=True)
    bundle = work/"bundle"
    export_bundle(src,bundle)
    initial = bundle/"initial.bin"
    restored = work/"zero.npz"
    restore(src,bundle,initial,restored)
    fields = equal_npz(src,restored)
    maxima = {}
    current = initial
    for part in range(2):
        offset = start + part*32
        final = work/f"segment{part}.bin"
        trace = work/f"segment{part}.trace"
        vec, ops = work/f"{part}.vec", work/f"{part}.ops"
        streams(ref.encoder,ref.encoder.scalar_keys,records(TEXT,32,offset),vec,ops)
        invoke(exe,current,ops,final,trace,True)
        with trace.open("rb") as fp:
            compare = reader(fp,maxima)
            for i in range(offset,offset+32):
                advance(ref,i,compare)
            assert not fp.read(1)
        current = final
    changed = changes(snapshot(initial.read_bytes()),snapshot(current.read_bytes()))
    assert all(changed.values())
    path = work/"return.npz"
    restore(src,bundle,current,path)
    resumed = PretoriusRecurrentSubstrate.load(path)
    errors = compare_arrays(resumed,ref)
    for i in range(start+64,start+96):
        advance(resumed,i)
        advance(ref,i)
        for k,e in compare_arrays(resumed,ref).items():
            errors[k] = max(errors[k],e)
    assert resumed.rng.bit_generator.state == ref.rng.bit_generator.state
    assert ref.tick == start+96 and digest(src.read_bytes()) == fingerprint
    return dict(source_sha256=fingerprint,oracle_blob=SOURCE_BLOB,neurons=len(ref.v),
                compiler=subprocess.check_output([cc,"--version"],text=True).splitlines()[0],
                initial_tick=int(start),exact_fields=fields,native_segments=[32,32],
                trace_maxima=maxima,changed=changed,resumed_maxima=errors,
                final_tick=int(ref.tick),rng_equal=True,source_unchanged=True)

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        print(json.dumps(run(Path(sys.argv[1]),Path(folder)),indent=2))
