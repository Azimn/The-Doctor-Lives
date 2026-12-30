"""07A migration receipt integrity with the certified founder."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from migration import PretoriusRecurrentSubstrate, export_bundle, restore


class ReceiptTest(unittest.TestCase):
    def test_bundle_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'founder.npz'
            PretoriusRecurrentSubstrate().save(source)
            for name, method in [('initial.bin', 'write_bytes'), ('receipt.json', 'write_text')]:
                with self.subTest(name=name):
                    bundle = root / name
                    original = getattr(Path, method)

                    def truncate(path, data, *args, **kwargs):
                        count = original(path, data, *args, **kwargs)
                        if path == bundle / name:
                            with path.open('r+b') as stream:
                                stream.truncate(16)
                        return count

                    with patch.object(Path, method, truncate):
                        with self.assertRaisesRegex(ValueError, 'bundle readback'):
                            export_bundle(source, bundle)
                    self.assertFalse(bundle.exists())
                    export_bundle(source, bundle)
                    restore(source, bundle, bundle / 'initial.bin', root / (name + '.npz'))

    def test_lineage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, bundle = root / 'source.npz', root / 'bundle'
            PretoriusRecurrentSubstrate().save(source)
            export_bundle(source, bundle)
            # Python equality lets a boolean or float impersonate an integer flag.
            with np.load(source, allow_pickle=False) as archive:
                fields = dict(archive)
            rng = json.loads(fields['rng_state_json'].item())
            flag = rng['has_uint32']
            for kind in (bool, float):
                with self.subTest(flag_type=kind.__name__):
                    rng['has_uint32'] = kind(flag)
                    fields['rng_state_json'] = np.array(json.dumps(rng, sort_keys=True))
                    changed = root / (kind.__name__ + '.npz')
                    np.savez(changed, **fields)
                    target = root / kind.__name__
                    with self.assertRaisesRegex(ValueError, 'RNG'):
                        export_bundle(changed, target)
                    self.assertFalse((target / 'receipt.json').exists())
                    self.assertFalse((target / 'initial.bin').exists())
            receipt = bundle / 'receipt.json'
            original = receipt.read_text()
            native = bundle / 'initial.bin'
            altered = json.loads(original)
            altered['rng']['has_uint32'] = bool(altered['rng']['has_uint32'])
            for name, data in [('boolean', json.dumps(altered)),
                               ('duplicate', '{"format":"foreign",' + original[1:])]:
                with self.subTest(name=name):
                    receipt.write_text(data)
                    output = root / (name + '.npz')
                    with self.assertRaisesRegex(ValueError, 'lineage'):
                        restore(source, bundle, native, output)
                    self.assertFalse(output.exists())
            receipt.write_text(json.dumps(json.loads(original)))
            restored = root / 'restored.npz'
            restore(source, bundle, native, restored)
            export_bundle(restored, root / 'control')
            self.assertEqual(native.read_bytes(), (root / 'control/initial.bin').read_bytes())


if __name__ == '__main__':
    unittest.main()
