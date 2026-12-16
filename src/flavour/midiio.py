"""Read and write MIDI with pretty_midi. Note times are seconds."""

from __future__ import annotations

from pathlib import Path

import pretty_midi

from flavour.notes import Note


def _add(instrument: pretty_midi.Instrument, notes: list[Note]) -> None:
    for note in notes:
        end = note.end
        if end <= note.start:
            end = note.start + 0.01
        instrument.notes.append(
            pretty_midi.Note(
                velocity=int(min(127, max(1, note.velocity))),
                pitch=int(min(127, max(0, note.midi))),
                start=float(note.start),
                end=float(end),
            )
        )


def write_melody(path: Path, notes: list[Note], bpm: float) -> None:
    midi = pretty_midi.PrettyMIDI(initial_tempo=float(bpm))
    instrument = pretty_midi.Instrument(program=0, name="Melody")
    _add(instrument, notes)
    midi.instruments.append(instrument)
    path.parent.mkdir(parents=True, exist_ok=True)
    midi.write(str(path))


def write_arrangement(
    path: Path, bass: list[Note], drums: list[Note], bpm: float
) -> None:
    midi = pretty_midi.PrettyMIDI(initial_tempo=float(bpm))
    bass_inst = pretty_midi.Instrument(program=38, name="Inverted bass")
    drum_inst = pretty_midi.Instrument(program=0, is_drum=True, name="Drums")
    _add(bass_inst, bass)
    _add(drum_inst, drums)
    midi.instruments.extend([bass_inst, drum_inst])
    path.parent.mkdir(parents=True, exist_ok=True)
    midi.write(str(path))


def read_notes(path: Path, *, drums: bool) -> list[Note]:
    midi = pretty_midi.PrettyMIDI(str(path))
    chosen = [inst for inst in midi.instruments if bool(inst.is_drum) == drums]
    if not chosen:
        if drums:
            return []
        chosen = [inst for inst in midi.instruments if not inst.is_drum]
    notes: list[Note] = []
    for inst in chosen:
        for note in inst.notes:
            duration = max(1e-4, float(note.end) - float(note.start))
            notes.append(Note(float(note.start), duration, int(note.pitch), int(note.velocity)))
    notes.sort(key=lambda note: (note.start, note.midi))
    return notes
