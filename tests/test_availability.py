"""Regression checks for status attribution and the two documented cases."""
import unittest
import lineup as base
from availability import extract


class StatusTests(unittest.TestCase):
    def test_short_examples(self):
        cases = [
            ('Müller wird uns mehrere Wochen fehlen.', {'out'}),
            ('Müller wird fehlen?', set()),
            ('Müller wird nicht fehlen.', set()),
            ('Gestern Müller hat gefehlt.', set()),
            ('Müller ist wieder im Training.', {'return'}),
            ('Der Gegner Müller wird morgen fehlen.', set()),
            ('Müller spricht über Dennis Seimen der wird fehlen.', set()),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                start = text.index('Müller')
                example = {'row': {'text': text}, 'evidence': {'1': [{'start': start, 'end': start+6}]}}
                self.assertEqual({s['status'] for s in extract(example)}, expected)

    def test_known_development_cases(self):
        rows = [r for r in base.load() if base.block(r) < 3]
        for key, player in [('16/3839276', '100986'), ('16/4096084', '370789')]:
            row = next(r for r in rows if r['key'] == key)
            example = base.build(row, rows)
            signals = extract(example)
            self.assertTrue(any(s['player_id'] == player and s['status'] == 'out' for s in signals))


if __name__ == '__main__':
    unittest.main()
