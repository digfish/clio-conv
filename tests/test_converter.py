import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from harptabs_abc.converter import ConversionOptions, convert_text, convert_token


class ConvertTokenTests(unittest.TestCase):
    def test_blow_and_draw_notes_on_c_harp(self):
        self.assertEqual(convert_token("4"), "c")
        self.assertEqual(convert_token("+4"), "c")
        self.assertEqual(convert_token("-4"), "d")

    def test_bends_lower_pitch_by_one_semitone_each(self):
        self.assertEqual(convert_token("-3'"), "^A")
        self.assertEqual(convert_token("-3''"), "A")

    def test_duration_suffixes_are_preserved_as_abc(self):
        self.assertEqual(convert_token("4/2"), "c/2")
        self.assertEqual(convert_token("-4:2"), "d2")

    def test_key_transposes_from_c_harp(self):
        self.assertEqual(convert_token("4", key="D"), "d")


class ConvertTextTests(unittest.TestCase):
    def test_writes_abc_header_and_body(self):
        abc = convert_text("4 -4 | 5", ConversionOptions(title="Teste"))
        self.assertIn("T:Teste\n", abc)
        self.assertIn("K:C\n", abc)
        self.assertIn("c d | e\n", abc)


if __name__ == "__main__":
    unittest.main()
