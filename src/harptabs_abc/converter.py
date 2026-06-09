from __future__ import annotations

from dataclasses import dataclass
import re


NOTE_TO_SEMITONE = {
    "C": 0,
    "C#": 1,
    "DB": 1,
    "D": 2,
    "D#": 3,
    "EB": 3,
    "E": 4,
    "F": 5,
    "F#": 6,
    "GB": 6,
    "G": 7,
    "G#": 8,
    "AB": 8,
    "A": 9,
    "A#": 10,
    "BB": 10,
    "B": 11,
}

SEMITONE_TO_ABC = {
    0: "C",
    1: "^C",
    2: "D",
    3: "^D",
    4: "E",
    5: "F",
    6: "^F",
    7: "G",
    8: "^G",
    9: "A",
    10: "^A",
    11: "B",
}

# MIDI notes for a standard Richter tuned C diatonic harmonica.
C_HARP = {
    ("blow", 1): 60,
    ("draw", 1): 62,
    ("blow", 2): 64,
    ("draw", 2): 67,
    ("blow", 3): 67,
    ("draw", 3): 71,
    ("blow", 4): 72,
    ("draw", 4): 74,
    ("blow", 5): 76,
    ("draw", 5): 77,
    ("blow", 6): 79,
    ("draw", 6): 81,
    ("blow", 7): 84,
    ("draw", 7): 83,
    ("blow", 8): 88,
    ("draw", 8): 86,
    ("blow", 9): 91,
    ("draw", 9): 89,
    ("blow", 10): 96,
    ("draw", 10): 93,
}

TOKEN_RE = re.compile(
    r"^(?P<sign>[+-]?)(?P<hole>10|[1-9])(?P<bends>'+)?(?P<duration>(?::\d+|/?\d*)?)$"
)


@dataclass(frozen=True)
class ConversionOptions:
    title: str = "Converted harptab"
    reference: int = 1
    meter: str = "4/4"
    unit_length: str = "1/8"
    tempo: int = 100
    key: str = "C"


def convert_text(text: str, options: ConversionOptions | None = None) -> str:
    opts = options or ConversionOptions()
    body_lines = [_convert_line(line, opts.key) for line in text.splitlines()]
    body = "\n".join(line for line in body_lines if line.strip())
    header = [
        f"X:{opts.reference}",
        f"T:{opts.title}",
        f"M:{opts.meter}",
        f"L:{opts.unit_length}",
        f"Q:1/4={opts.tempo}",
        f"K:{opts.key}",
    ]
    return "\n".join(header + [body, ""])


def _convert_line(line: str, key: str) -> str:
    converted: list[str] = []
    for raw_token in line.split():
        token = raw_token.strip()
        if not token:
            continue
        converted.append(convert_token(token, key))
    return " ".join(converted)


def convert_token(token: str, key: str = "C") -> str:
    if token == "|":
        return "|"
    if token.lower().startswith("z"):
        return token.lower()

    match = TOKEN_RE.match(token)
    if not match:
        raise ValueError(f"Unsupported harptab token: {token!r}")

    sign = match.group("sign")
    hole = int(match.group("hole"))
    breath = "draw" if sign == "-" else "blow"
    bends = match.group("bends") or ""
    duration = _normalise_duration(match.group("duration") or "")

    midi = C_HARP[(breath, hole)] + _transpose_from_c(key) - len(bends)
    return midi_to_abc(midi) + duration


def midi_to_abc(midi: int) -> str:
    semitone = midi % 12
    octave = (midi // 12) - 1
    base = SEMITONE_TO_ABC[semitone]

    accidental = ""
    note = base
    if base.startswith("^"):
        accidental = "^"
        note = base[1:]

    if octave < 4:
        suffix = "," * (4 - octave)
        letter = note.upper()
    elif octave == 4:
        suffix = ""
        letter = note.upper()
    else:
        suffix = "'" * (octave - 5)
        letter = note.lower()

    return f"{accidental}{letter}{suffix}"


def _transpose_from_c(key: str) -> int:
    normalised = key.strip().upper()
    if normalised not in NOTE_TO_SEMITONE:
        raise ValueError(f"Unsupported key: {key!r}")
    return NOTE_TO_SEMITONE[normalised]


def _normalise_duration(duration: str) -> str:
    if not duration:
        return ""
    if duration.startswith(":"):
        return duration[1:]
    return duration
