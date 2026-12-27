"""Paired exact original worker protocol, actual pinned donor, native recall.
Each operation launches a fresh process with only the preceding continuity.
Fixture cues are not autonomous Tower receipts or canonical admissions.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from phanta_native_worker import PIN, REFERENCE, run_worker

HERE = Path(__file__).resolve().parent


def test(archive, library, source):
    files_a, files_b = {}, {}
    nights = fancy = recalled = absent = 0
    for i in range(9):
        op = ['read','rest','sleep'][i%3]
        day = i//3+1
        cue = {'read':'I consulted the historical folio in my library.',
               'rest':'I rested quietly beside the hearth.',
               'sleep':'I retired to my bedchamber and rested until morning.'}[op]
        cue += f' I have marked the completion of activity {i} in my notebook.'
        seed = int(hashlib.sha256(f'virtual-world:small-tower:fixture:action:{i}'.encode()).hexdigest()[:15],16)
        packet = dict(pin=PIN,day=day,seed=seed,cues=[cue],op='night' if op=='sleep' else 'fancy')
        if op!='sleep':
            packet['scene'] = {'initial_scene':{'entities':[{'id':op,'kind':'activity','properties':{'context':cue}},
                                 {'id':'impression','kind':'memory','properties':{'context':'I noticed the library.'}}], 'relations':[]},'max_fragments':4}
        a = run_worker(archive,dict(packet,files=files_a),source=source)
        b = run_worker(archive,dict(packet,files=files_b),source=source,library=library)
        assert a == b, (i,op,[k for k in a if a[k]!=b[k]])
        files_a,files_b = a['files'],b['files']
        assert files_a
        if op=='sleep':
            nights+=1; r=b['recall'];recalled+=r['has_recollection'];absent+=not r['has_recollection']
            assert r['epistemic_status']=='dreamed_not_lived' and r['marked'] is True
            assert all(r[k] is False for k in ('factual_memory_eligible','world_fact_authority','tool_authority'))
        else:
            fancy+=1;assert b['recall'] is None
    # Invalid source and unsupported operation refuse without new continuity.
    for library_choice in (None,library):
        try:run_worker(archive,dict(packet,files=files_b,op='invalid'),source=source,library=library_choice)
        except RuntimeError:pass
        else:raise AssertionError('invalid operation accepted')
    with tempfile.TemporaryDirectory() as tmp:
        bad=Path(tmp)/'worker.py';bad.write_text('WORKER = "print(1)"')
        try:run_worker(archive,dict(packet,files=files_b),source=bad,library=library)
        except PermissionError:pass
        else:raise AssertionError('unreviewed worker accepted')
    return dict(matched_full_packets=9,process_reopen_pairs=9,nights=nights,waking_fancies=fancy,
                recalled=recalled,no_recollection=absent,refusal_controls=3,final_snapshot_files=len(files_b),native_composition=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--source',type=Path,default=REFERENCE);p.add_argument('--cc',default='gcc');a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        lib=Path(tmp)/'recall.so'
        subprocess.run([a.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-fno-fast-math','-shared','-fPIC',str(HERE/'ph_recall_native.c'),'-lm','-o',str(lib)],check=True)
        print(json.dumps(test(a.archive,lib,a.source),sort_keys=True))
