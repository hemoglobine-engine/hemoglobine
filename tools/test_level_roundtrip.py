"""Run from the repository root with python3 -m unittest tools.test_level_roundtrip."""

import json
from pathlib import Path
import tempfile
import unittest

from tools import level_roundtrip


class LevelRemarks(unittest.TestCase):
    def test_flooded_ruin(self):
        sample = level_roundtrip.ENGINE / "samples/flooded_ruin"
        with tempfile.TemporaryDirectory() as folder:
            for source in [sample / "level.json", sample / "prefabs/torch.prefab"]:
                with self.subTest(file=source.name):
                    original = source.read_text(encoding="utf-8")
                    first = '    {"id": 1,'
                    text = original.replace(first, '    # first object\n' + first, 1)
                    text = text.replace('"objects": [', '"objects": [ # list', 1)
                    text = '# header\n' + text + '\n# end'
                    path = Path(folder) / source.name
                    path.write_text(text, encoding="utf-8")
                    expected = json.loads(original)
                    self.assertEqual(level_roundtrip.read_level(path), expected)
                    self.assertEqual(level_roundtrip.parse_level(text), expected)
                    with self.assertRaises(json.JSONDecodeError):
                        level_roundtrip.read(path)  # Other harness data stays strict.

    def test_hash_inside_string(self):
        name = 'A "quote" #2 \\'
        text = '[\r\n  ' + json.dumps(name) + ' # " ]\r\n]'
        self.assertEqual(level_roundtrip.parse_level(text), [name])

    def test_missing_comma(self):
        with self.assertRaises(json.JSONDecodeError):
            level_roundtrip.parse_level('[1 # still missing a comma\n2]')
