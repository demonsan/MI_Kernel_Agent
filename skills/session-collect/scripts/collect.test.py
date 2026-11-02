import unittest
from types import SimpleNamespace

from collect import read_text, parse


class FakePath:
    suffix = ".zstd"
    def stat(self):
        raise AssertionError("captured data must not be re-read from a growing session")
    def read_bytes(self):
        raise AssertionError("captured data must not be re-read from a growing session")


class RawCaptureTests(unittest.TestCase):
    def test_derived_events_decode_exactly_the_captured_raw_snapshot(self):
        source = b'{"type":"prompt","value":"exact optimization prompt"}\n'
        text, note = read_text(FakePath(), lambda value: value, captured=source,
                               before=SimpleNamespace(st_size=len(source)),
                               after=SimpleNamespace(st_size=len(source), st_mtime=0))
        self.assertEqual(note['bytes'], len(source))
        self.assertEqual(note['decompress'], 'complete')
        self.assertEqual(parse(text)[0][0]['value'], 'exact optimization prompt')

    def test_truncated_derived_view_does_not_erase_raw_bytes(self):
        raw = b'{"type":"prompt","value":"incomplete"}\n{broken-tail'
        text, note = read_text(FakePath(), lambda value: value, captured=raw,
                               before=SimpleNamespace(st_size=len(raw) - 1),
                               after=SimpleNamespace(st_size=len(raw), st_mtime=0))
        events, bad = parse(text)
        self.assertEqual(note['bytes'], len(raw))
        self.assertTrue(note['grew_while_reading'])
        self.assertEqual(len(events), 1)
        self.assertEqual(bad, 1)  # convenience JSONL cannot be the raw original



if __name__ == '__main__':
    unittest.main()
