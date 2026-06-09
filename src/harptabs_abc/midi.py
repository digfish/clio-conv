from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import os
from pathlib import Path
import re
import subprocess
import sys


PPQ = 480
DEFAULT_VELOCITY = 88
DEFAULT_PROGRAM = 22  # General MIDI harmonica, zero-based.

HEADER_RE = re.compile(r"^(?P<field>[A-Z]):(?P<value>.*)$")
NOTE_RE = re.compile(
    r"(?P<accidental>\^{1,2}|_{1,2}|=)?"
    r"(?P<note>[A-Ga-gzZ])"
    r"(?P<octave>[',]*)"
    r"(?P<duration>\d*(?:/\d*)?)"
)

NOTE_BASE = {
    "C": 0,
    "D": 2,
    "E": 4,
    "F": 5,
    "G": 7,
    "A": 9,
    "B": 11,
}


@dataclass(frozen=True)
class MidiOptions:
    tempo: int = 100
    unit_length: Fraction = Fraction(1, 8)
    program: int = DEFAULT_PROGRAM


@dataclass(frozen=True)
class MidiEvent:
    start: int
    duration: int
    note: int
    velocity: int = DEFAULT_VELOCITY


def write_midi_file(abc: str, path: str | Path, program: int = DEFAULT_PROGRAM) -> None:
    Path(path).write_bytes(abc_to_midi_bytes(abc, program=program))


def abc_to_midi_bytes(abc: str, program: int = DEFAULT_PROGRAM) -> bytes:
    options, body = _split_abc(abc, program)
    events = _events_from_body(body, options.unit_length)
    return _build_midi(events, options.tempo, options.program)


def play_midi_file(path: str | Path) -> None:
    midi_path = Path(path)
    if sys.platform.startswith("win"):
        os.startfile(midi_path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(midi_path)])
    else:
        subprocess.Popen(["xdg-open", str(midi_path)])


def _split_abc(abc: str, program: int) -> tuple[MidiOptions, str]:
    tempo = 100
    unit_length = Fraction(1, 8)
    body_lines: list[str] = []

    for line in abc.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        match = HEADER_RE.match(stripped)
        if match:
            field = match.group("field")
            value = match.group("value").strip()
            if field == "Q":
                tempo = _parse_tempo(value)
            elif field == "L":
                unit_length = Fraction(value)
            continue
        body_lines.append(stripped)

    return MidiOptions(tempo=tempo, unit_length=unit_length, program=program), " ".join(body_lines)


def _parse_tempo(value: str) -> int:
    if "=" in value:
        value = value.rsplit("=", 1)[1]
    return int(value.strip())


def _events_from_body(body: str, unit_length: Fraction) -> list[MidiEvent]:
    cursor = 0
    events: list[MidiEvent] = []

    for match in NOTE_RE.finditer(body):
        duration = _duration_to_ticks(unit_length, match.group("duration"))
        note_name = match.group("note")
        if note_name.lower() != "z":
            events.append(
                MidiEvent(
                    start=cursor,
                    duration=duration,
                    note=_abc_note_to_midi(
                        match.group("accidental") or "",
                        note_name,
                        match.group("octave") or "",
                    ),
                )
            )
        cursor += duration

    return events


def _abc_note_to_midi(accidental: str, note_name: str, octave_marks: str) -> int:
    upper = note_name.upper()
    octave = 5 if note_name.islower() else 4
    octave += octave_marks.count("'")
    octave -= octave_marks.count(",")

    semitone = NOTE_BASE[upper]
    if accidental.startswith("^"):
        semitone += len(accidental)
    elif accidental.startswith("_"):
        semitone -= len(accidental)

    return (octave + 1) * 12 + semitone


def _duration_to_ticks(unit_length: Fraction, duration: str) -> int:
    multiplier = _duration_multiplier(duration)
    ticks = Fraction(PPQ * 4) * unit_length * multiplier
    return max(1, round(ticks))


def _duration_multiplier(duration: str) -> Fraction:
    if not duration:
        return Fraction(1, 1)
    if "/" not in duration:
        return Fraction(int(duration), 1)

    numerator_text, denominator_text = duration.split("/", 1)
    numerator = int(numerator_text) if numerator_text else 1
    denominator = int(denominator_text) if denominator_text else 2
    return Fraction(numerator, denominator)


def _build_midi(events: list[MidiEvent], tempo: int, program: int) -> bytes:
    track = bytearray()
    microseconds_per_quarter = round(60_000_000 / tempo)

    track.extend(_varlen(0))
    track.extend(b"\xff\x51\x03")
    track.extend(microseconds_per_quarter.to_bytes(3, "big"))

    track.extend(_varlen(0))
    track.extend(bytes([0xC0, _clamp(program, 0, 127)]))

    previous_tick = 0
    midi_messages: list[tuple[int, bytes]] = []
    for event in events:
        midi_messages.append((event.start, bytes([0x90, _clamp(event.note, 0, 127), event.velocity])))
        midi_messages.append((event.start + event.duration, bytes([0x80, _clamp(event.note, 0, 127), 0])))

    for tick, message in sorted(midi_messages, key=lambda item: item[0]):
        track.extend(_varlen(tick - previous_tick))
        track.extend(message)
        previous_tick = tick

    track.extend(_varlen(0))
    track.extend(b"\xff\x2f\x00")

    header = b"MThd" + (6).to_bytes(4, "big") + (0).to_bytes(2, "big") + (1).to_bytes(2, "big") + PPQ.to_bytes(2, "big")
    return header + b"MTrk" + len(track).to_bytes(4, "big") + bytes(track)


def _varlen(value: int) -> bytes:
    buffer = value & 0x7F
    value >>= 7
    while value:
        buffer <<= 8
        buffer |= (value & 0x7F) | 0x80
        value >>= 7

    result = bytearray()
    while True:
        result.append(buffer & 0xFF)
        if buffer & 0x80:
            buffer >>= 8
        else:
            break
    return bytes(result)


def _clamp(value: int, minimum: int, maximum: int) -> int:
    return min(max(value, minimum), maximum)
