"""Full donor facade mixed read/rest/sleep operations with native recall.
Original and native-backed donor instances reopen on every operation. Compare
all returned packets and all logical persisted JSON members after each step.
No native night composition or canonical BrainStore admission is claimed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
from ph_recall_adapter import install

PIN = '31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8'
HERE = Path(__file__).resolve().parent


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): json.loads(p.read_text(encoding='utf-8'))
            for p in sorted(folder.rglob('*.json'))}


def run(root, library):
    sys.path.insert(0, str(root))
    from phantasmagorium import Phantasmagorium
    class Native(Phantasmagorium):
        pass
    install(Native, library)
    with tempfile.TemporaryDirectory() as tmp:
        a, b = Path(tmp)/'reference', Path(tmp)/'native'
        count = nights = fancy = recalled = absent = 0
        for i in range(36):
            op = ['read', 'rest', 'sleep'][i%3]
            day = i//3+1
            text = {'read': 'I consulted the historical folio in my library.',
                    'rest': 'I rested quietly beside the hearth.',
                    'sleep': 'I retired to my bedchamber and rested until morning.'}[op]
            text += f" I have marked the completion of activity {i} in my notebook."
            seed = int(hashlib.sha256(f'virtual-world:small-tower:fixture:action:{i}'.encode()).hexdigest()[:15], 16)
            results = []
            for cls, folder in ((Phantasmagorium, a), (Native, b)):
                organ = cls(folder, character_id='pretorius')
                organ.observe(text=text, day=day, authorized=True, provenance='firsthand')
                if op == 'sleep':
                    result = organ.night(day=day, seed=seed)
                    recall = organ.recollect(seed=seed)
                    echo = organ.morning_echo(day=day)
                    organ.tick(quiet=False)
                else:
                    scene = {'initial_scene': {'entities': [{'id': op, 'kind': 'activity', 'properties': {'context': text}},
                               {'id': 'impression', 'kind': 'memory', 'properties': {'context': 'I noticed the library.'}}], 'relations': []}, 'max_fragments': 4}
                    result = organ.imagine(scene, seed=seed, mode='mixed')
                    recall = echo = None
                    organ.tick(quiet=True)
                results.append((result, recall, echo))
            assert results[0] == results[1], (i, op)
            sa, sb = snapshot(a), snapshot(b)
            assert sa.keys() == sb.keys()
            assert sa == sb, (i, [k for k in sa if sa[k] != sb[k]])
            if op == 'sleep':
                nights += 1
                recall = results[1][1]
                assert recall['epistemic_status'] == 'dreamed_not_lived'
                assert all(recall[k] is False for k in ('factual_memory_eligible','world_fact_authority','tool_authority'))
                recalled += recall['has_recollection']; absent += not recall['has_recollection']
            else:
                fancy += 1
            count += 1
        # Actual donor's original recall remains unchanged on the base class.
        assert Phantasmagorium.recollect is not Native.recollect
        return dict(operations=count, nights=nights, waking_fancies=fancy,
                    recalled=recalled, no_recollection=absent, full_snapshot_matches=count,
                    reopen_pairs=count, native_composition=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--cc',default='gcc');args=p.parse_args()
    assert hashlib.sha256(args.archive.read_bytes()).hexdigest() == PIN
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);lib=folder/'recall.so'
        with zipfile.ZipFile(args.archive) as z:z.extractall(folder)
        root=folder/'Phantasmagorium_v0.5'
        manifest=json.loads((root/'RELEASE_MANIFEST.json').read_text());assert len(manifest['files'])==141
        for row in manifest['files']:
            data=(root/row['path']).read_bytes();assert len(data)==row['bytes'] and hashlib.sha256(data).hexdigest()==row['sha256']
        subprocess.run([args.cc,'-std=c99','-O2','-Wall','-Wextra','-Werror','-pedantic','-ffp-contract=off','-fno-fast-math','-shared','-fPIC',str(HERE/'ph_recall_native.c'),'-lm','-o',str(lib)],check=True)
        print(json.dumps(run(root,lib),sort_keys=True))
