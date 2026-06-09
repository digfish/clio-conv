import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from harptabs_abc.midi import abc_to_midi_bytes, write_midi_file


class MidiTests(unittest.TestCase):
    def test_abc_to_midi_bytes_writes_standard_chunks(self):
        midi = abc_to_midi_bytes("Q:1/4=120\nL:1/8\nK:C\nc d z e\n")

        self.assertTrue(midi.startswith(b"MThd"))
        self.assertIn(b"MTrk", midi)
        self.assertIn(b"\xff\x51\x03", midi)
        self.assertIn(bytes([0xC0, 22]), midi)

    def test_write_midi_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.mid"

            write_midi_file("Q:1/4=100\nL:1/8\nK:C\nc d e\n", path)

            self.assertGreater(path.stat().st_size, 32)


if __name__ == "__main__":
    unittest.main()
