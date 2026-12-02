import json
from pathlib import Path
import tempfile
import unittest

from context_pilot import validate, read_records, SOURCE_RUN, build_prompt


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        self.text = 'Müller wird fehlen.'
        self.item = dict(player_id='1', status='out', speaker='trainer', next_game='yes', evidence=self.text)

    def check(self, value, text=None):
        return validate(json.dumps(value), text or self.text, 0, len(text or self.text), ['1'])

    def test_chatml_newlines(self):
        prompt = build_prompt('Hallo')
        self.assertIn('<|im_start|>user\nHallo<|im_end|>\n', prompt)
        self.assertNotIn(r'<|im_start|>user\n', prompt)

    def test_valid_and_empty(self):
        valid, errors = self.check([self.item])
        self.assertFalse(errors)
        self.assertEqual(valid[0]['evidence_end'], len(self.text))
        self.assertEqual(self.check([]), ([], []))

    def test_invalid_fields(self):
        for field in ['player_id', 'status', 'speaker', 'next_game', 'evidence']:
            with self.subTest(field=field):
                item = {**self.item, field: 'invalid'}
                self.assertTrue(self.check([item])[1])
        self.assertTrue(self.check({})[1])
        self.assertTrue(self.check([None])[1])
        self.assertTrue(self.check([{**self.item, 'evidence_start': 5}])[1])
        self.assertTrue(self.check([self.item], self.text * 2)[1])

    def test_historical_truncation(self):
        for line in (SOURCE_RUN / 'pilot_v2.jsonl').read_text().splitlines():
            self.assertTrue(validate(json.loads(line)['raw'], self.text, 0, len(self.text), ['1'])[1])

    def test_interrupted_log(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'attempts.jsonl'
            path.write_bytes(b'{"success": true}\n{"partial"')
            self.assertEqual(read_records(path), [{'success': True}])
            self.assertEqual(path.read_bytes(), b'{"success": true}\n')
            self.assertTrue(path.with_suffix('.interrupted').exists())
            self.assertEqual(read_records(path), [{'success': True}])


if __name__ == '__main__':
    unittest.main()
