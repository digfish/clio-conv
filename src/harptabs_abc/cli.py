from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .audio import write_mp3_file
from .converter import ConversionOptions, convert_text
from .midi import DEFAULT_PROGRAM, play_midi_file, write_midi_file


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="harptabs-to-abc",
        description="Convert simple harmonica harptabs notation files to ABC notation.",
    )
    parser.add_argument("input", type=Path, help="Harptabs text file to convert.")
    parser.add_argument("-o", "--output", type=Path, help="ABC output file. Defaults to stdout.")
    parser.add_argument("--title", default="Converted harptab", help="ABC tune title.")
    parser.add_argument("--reference", type=int, default=1, help="ABC X reference number.")
    parser.add_argument("--meter", default="4/4", help="ABC meter, for example 4/4.")
    parser.add_argument("--unit", default="1/8", help="ABC default note length, for example 1/8.")
    parser.add_argument("--tempo", type=int, default=100, help="Tempo in quarter notes per minute.")
    parser.add_argument("--key", default="C", help="Harmonica and ABC key, for example C, D, F# or Bb.")
    parser.add_argument("--midi", type=Path, help="Also write the generated ABC as a MIDI file.")
    parser.add_argument("--mp3", type=Path, help="Also synthesize the generated ABC as an MP3 file. Requires ffmpeg.")
    parser.add_argument("--play-midi", action="store_true", help="Open the generated MIDI file in the system player.")
    parser.add_argument("--midi-program", type=int, default=DEFAULT_PROGRAM, help="General MIDI program number, zero-based.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        source = args.input.read_text(encoding="utf-8")
        abc = convert_text(
            source,
            ConversionOptions(
                title=args.title,
                reference=args.reference,
                meter=args.meter,
                unit_length=args.unit,
                tempo=args.tempo,
                key=args.key,
            ),
        )
    except OSError as exc:
        parser.error(str(exc))
    except ValueError as exc:
        parser.error(str(exc))

    midi_path = args.midi
    if args.play_midi and midi_path is None:
        midi_path = args.input.with_suffix(".mid")

    if midi_path:
        try:
            write_midi_file(abc, midi_path, program=args.midi_program)
        except OSError as exc:
            parser.error(str(exc))
        if args.play_midi:
            play_midi_file(midi_path)

    if args.mp3:
        try:
            write_mp3_file(abc, args.mp3)
        except (OSError, RuntimeError) as exc:
            parser.error(str(exc))

    if args.output:
        args.output.write_text(abc, encoding="utf-8")
    else:
        sys.stdout.write(abc)

    return 0
