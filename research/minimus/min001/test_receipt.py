"""07A migration receipt integrity with the certified founder."""
import json
from pathlib import Path
import tempfile
import unittest

from migration import PretoriusRecurrentSubstrate, export_bundle, restore


class ReceiptTest(unittest.TestCase):
    def test_lineage(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source, bundle = root / 'source.npz', root / 'bundle'
            PretoriusRecurrentSubstrate().save(source)
            export_bundle(source, bundle)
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
