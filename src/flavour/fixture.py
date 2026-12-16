"""Synthetic D Dorian phrase used by tests and `flavour write-fixture`.

The line starts and ends on D, outlines D–F–A, and uses B (the dorian major
sixth) rather than B-flat. Nothing here is taken from a recording.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from flavour.notes import Note

BPM = 100.0

# (midi, length in beats). Four bars of 4/4. The opening D–F–G–A cell repeats.
MELODY: list[tuple[int, float]] = [
    (62, 1.0),  # D4
    (65, 1.0),  # F4
    (67, 1.0),  # G4
    (69, 1.0),  # A4
    (69, 1.0),  # A4
    (67, 1.0),  # G4
    (65, 1.0),  # F4
    (64, 1.0),  # E4
    (62, 1.0),  # D4
    (65, 1.0),  # F4
    (67, 1.0),  # G4
    (69, 1.0),  # A4
    (71, 1.0),  # B4
    (69, 1.0),  # A4
    (67, 1.0),  # G4
    (62, 1.0),  # D4
]


def musical_notes(velocity: int = 96) -> list[Note]:
    beat = 60.0 / BPM
    clock = 0.0
    notes: list[Note] = []
    for midi, beats in MELODY:
        notes.append(Note(clock, beats * beat, midi, velocity))
        clock += beats * beat
    return notes


def render_audio(sr: int = 48000) -> np.ndarray:
    """Soft saw phrase. A short gap between notes keeps repeated pitches separate."""
    beat = 60.0 / BPM
    total_beats = sum(beats for _midi, beats in MELODY)
    n = int(round(total_beats * beat * sr))
    audio = np.zeros(n, dtype=np.float64)
    clock = 0.0
    gap = int(0.055 * sr)
    for midi, beats in MELODY:
        start = int(round(clock * sr))
        length = int(round(beats * beat * sr))
        sound_n = max(1, length - gap)
        tone = _tone(midi, sound_n, sr)
        end = min(n, start + len(tone))
        audio[start:end] += tone[: end - start]
        clock += beats * beat
    peak = float(np.max(np.abs(audio))) or 1.0
    return audio * (0.45 / peak)


def write_dorian_phrase(path: Path | str, sr: int = 48000) -> Path:
    import soundfile as sf

    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    mono = render_audio(sr)
    stereo = np.column_stack([mono, mono])
    sf.write(dest, stereo, sr, subtype="PCM_16")
    return dest


def _tone(midi: int, n: int, sr: int) -> np.ndarray:
    if n <= 0:
        return np.zeros(0, dtype=np.float64)
    freq = 440.0 * 2.0 ** ((midi - 69) / 12.0)
    t = np.arange(n, dtype=np.float64) / sr
    signal = (
        np.sin(2 * np.pi * freq * t)
        + 0.38 * np.sin(2 * np.pi * 2 * freq * t)
        + 0.18 * np.sin(2 * np.pi * 3 * freq * t)
        + 0.08 * np.sin(2 * np.pi * 4 * freq * t)
    )
    env = np.ones(n, dtype=np.float64)
    attack = min(int(0.01 * sr), max(1, n // 5))
    release = min(int(0.03 * sr), max(1, n // 5))
    env[:attack] = np.linspace(0.0, 1.0, attack, endpoint=False)
    env[-release:] *= np.linspace(1.0, 0.0, release, endpoint=False)
    env *= np.exp(-t * 0.8)
    # A short click at the fundamental gives the onset detector a real attack.
    click = min(int(0.008 * sr), n)
    env[:click] *= np.linspace(1.4, 1.0, click, endpoint=False)
    return signal * env
