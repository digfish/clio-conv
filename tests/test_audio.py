import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from harptabs_abc.audio import abc_to_wav_samples, write_mp3_file, write_wav_file


ABC = "Q:1/4=120\nL:1/8\nK:C\nc d e z\n"


class AudioTests(unittest.TestCase):
    def test_abc_to_wav_samples_returns_pcm_audio(self):
        samples = abc_to_wav_samples(ABC)

        self.assertGreater(len(samples), 1000)
        self.assertGreater(max(samples), 0)

    def test_write_wav_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.wav"

            write_wav_file(ABC, path)

            with wave.open(str(path), "rb") as wav:
                self.assertEqual(wav.getnchannels(), 1)
                self.assertEqual(wav.getsampwidth(), 2)
                self.assertEqual(wav.getframerate(), 44_100)

    def test_write_mp3_file_requires_ffmpeg(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.mp3"

            with patch("harptabs_abc.audio.shutil.which", return_value=None):
                with self.assertRaisesRegex(RuntimeError, "ffmpeg"):
                    write_mp3_file(ABC, path)


if __name__ == "__main__":
    unittest.main()
