"""Diatonic inversion dropped into a 172 BPM drum & bass arrangement."""

from __future__ import annotations

import math

from flavour.drums import TARGET_BPM, build_drum_notes, choose_loops, pattern_spec
from flavour.notes import Note
from flavour.theory import (
    BASS_HIGH,
    BASS_LOW,
    OUT_OF_KEY_POLICY,
    diatonic_invert,
    note_name,
    parse_pitch_class,
)
from flavour.transforms.registry import register
from flavour.util import r6


def _tonic_pc(flavour: dict) -> int:
    if "tonic_pc" in flavour:
        return int(flavour["tonic_pc"])
    return parse_pitch_class(str(flavour["key"]))


def _loop(notes: list[Note], phrase_sec: float, loops: int) -> list[Note]:
    looped: list[Note] = []
    for index in range(loops):
        shift = index * phrase_sec
        looped.extend(note.shifted(shift) for note in notes)
    return looped


def check_genre(genre: str) -> None:
    if genre != "dnb":
        raise ValueError(f"Genre {genre!r} has no drum pattern yet. Implemented: dnb.")


@register("invert-bass")
def invert_bass(
    melody: list[Note],
    flavour: dict,
    *,
    pivot: str = "first",
    genre: str = "dnb",
) -> dict:
    check_genre(genre)
    if not melody:
        raise ValueError("The extract stage produced no melody notes.")

    mode = str(flavour["mode"])
    source_bpm = float(flavour["tempo_bpm"])
    tonic_pc = _tonic_pc(flavour)
    inverted = diatonic_invert(
        melody,
        tonic_pc=tonic_pc,
        mode=mode,
        pivot=pivot,
        source_bpm=source_bpm,
        target_bpm=TARGET_BPM,
    )
    mappings = inverted["mappings"]
    content_beats = max(item["start_beat"] + item["duration_beats"] for item in mappings)
    bars = max(1, int(math.ceil(content_beats / 4.0 - 1e-9)))
    phrase_beats = bars * 4.0
    phrase_sec = phrase_beats * 60.0 / TARGET_BPM
    loops = choose_loops(phrase_sec)
    duration_sec = loops * phrase_sec

    phrase_bass: list[Note] = inverted["bass_notes"]
    bass_notes = _loop(phrase_bass, phrase_sec, loops)
    drum_notes = build_drum_notes(bars * loops, bpm=TARGET_BPM)

    document = {
        "transform": "invert-bass",
        "genre": genre,
        "source_tempo_bpm": r6(source_bpm),
        "target_tempo_bpm": TARGET_BPM,
        "key": flavour["key"],
        "mode": mode,
        "tonic_pc": tonic_pc,
        "pivot": inverted["pivot"],
        "quantize": "1/16",
        "bass_range": {
            "low_midi": BASS_LOW,
            "high_midi": BASS_HIGH,
            "low": note_name(BASS_LOW),
            "high": note_name(BASS_HIGH),
        },
        "transpose_semitones": -24,
        "group_shift_semitones": inverted["group_shift_semitones"],
        "out_of_key_policy": OUT_OF_KEY_POLICY,
        "content_beats": r6(content_beats),
        "phrase_beats": r6(phrase_beats),
        "phrase_bars": bars,
        "loops": loops,
        "duration_sec": r6(duration_sec),
        "mappings": mappings,
        "drums": pattern_spec(),
    }
    return {
        "bass_notes": bass_notes,
        "drum_notes": drum_notes,
        "phrase_bass_notes": phrase_bass,
        "document": document,
    }
