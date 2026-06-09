from __future__ import annotations

from array import array
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

from .midi import PPQ, _events_from_body, _split_abc


SAMPLE_RATE = 44_100
MAX_AMPLITUDE = 32_767


def write_wav_file(abc: str, path: str | Path, sample_rate: int = SAMPLE_RATE) -> None:
    samples = abc_to_wav_samples(abc, sample_rate=sample_rate)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(samples.tobytes())


def write_mp3_file(abc: str, path: str | Path, sample_rate: int = SAMPLE_RATE) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("MP3 generation requires ffmpeg to be installed and available in PATH.")

    with tempfile.TemporaryDirectory() as directory:
        wav_path = Path(directory) / "harptabs_abc.wav"
        write_wav_file(abc, wav_path, sample_rate=sample_rate)
        command = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(wav_path),
            "-codec:a",
            "libmp3lame",
            "-q:a",
            "4",
            str(path),
        ]
        completed = subprocess.run(command, check=False)
        if completed.returncode != 0:
            raise RuntimeError("ffmpeg failed while generating the MP3 file.")


def abc_to_wav_samples(abc: str, sample_rate: int = SAMPLE_RATE) -> array:
    options, body = _split_abc(abc, program=0)
    events = _events_from_body(body, options.unit_length)
    if not events:
        return array("h")

    seconds_per_tick = 60 / options.tempo / PPQ
    total_ticks = max(event.start + event.duration for event in events)
    total_samples = int(total_ticks * seconds_per_tick * sample_rate) + sample_rate // 8
    mix = [0.0] * total_samples

    for event in events:
        start = int(event.start * seconds_per_tick * sample_rate)
        length = max(1, int(event.duration * seconds_per_tick * sample_rate))
        frequency = 440.0 * (2 ** ((event.note - 69) / 12))
        _add_tone(mix, start, length, frequency, sample_rate)

    peak = max(abs(sample) for sample in mix) or 1.0
    scale = MAX_AMPLITUDE * 0.85 / peak
    return array("h", (round(sample * scale) for sample in mix))


def _add_tone(mix: list[float], start: int, length: int, frequency: float, sample_rate: int) -> None:
    attack = max(1, int(length * 0.04))
    release = max(1, int(length * 0.12))
    sustain_end = max(attack, length - release)

    for index in range(length):
        target = start + index
        if target >= len(mix):
            break

        if index < attack:
            envelope = index / attack
        elif index > sustain_end:
            envelope = max(0.0, (length - index) / release)
        else:
            envelope = 1.0

        phase = 2 * math.pi * frequency * index / sample_rate
        value = (
            math.sin(phase)
            + 0.32 * math.sin(phase * 2)
            + 0.18 * math.sin(phase * 3)
            + 0.08 * math.sin(phase * 5)
        )
        mix[target] += value * envelope * 0.35
