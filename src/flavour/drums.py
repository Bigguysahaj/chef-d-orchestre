"""Parametric two-step drum & bass pattern at 172 BPM.

Even bars kick on beat 1 and the & of 2. Odd bars move the second kick to
the & of 3 so the loop breathes. Snares stay on 2 and 4. Ghost snares and
hat velocities are humanized; the timing stays on the sixteenth grid.
"""

from __future__ import annotations

import math

import numpy as np

from flavour.notes import Note

TARGET_BPM = 172.0

EVEN_KICKS = (0, 6)
ODD_KICKS = (0, 10)
SNARES = (4, 12)
EVEN_GHOSTS = (3, 7, 14)
ODD_GHOSTS = (7, 11, 15)
OPEN_HAT_STEP = 14

KICK = 36
SNARE = 38
CLOSED_HAT = 42
OPEN_HAT = 46


def pattern_spec() -> dict:
    return {
        "style": "two-step",
        "bpm": TARGET_BPM,
        "steps_per_bar": 16,
        "kick_steps_even_bars": list(EVEN_KICKS),
        "kick_steps_odd_bars": list(ODD_KICKS),
        "snare_steps": list(SNARES),
        "ghost_snare_steps_even": list(EVEN_GHOSTS),
        "ghost_snare_steps_odd": list(ODD_GHOSTS),
        "hats": "closed sixteenths; open hat on the & of 4 in odd bars",
        "humanization": "velocity only, seed 172, timing stays quantized",
    }


def _human(base: int, rng: np.random.Generator, spread: int) -> int:
    return int(np.clip(base + int(rng.integers(-spread, spread + 1)), 1, 127))


def build_drum_notes(
    n_bars: int, bpm: float = TARGET_BPM, seed: int = 172
) -> list[Note]:
    if n_bars < 1:
        raise ValueError("Need at least one bar of drums.")
    rng = np.random.default_rng(seed)
    step = 60.0 / bpm / 4.0
    notes: list[Note] = []
    for bar in range(n_bars):
        origin = bar * 16
        kicks = EVEN_KICKS if bar % 2 == 0 else ODD_KICKS
        kick_vels = (118, 104)
        for index, step_i in enumerate(kicks):
            notes.append(
                Note(
                    (origin + step_i) * step,
                    step * 0.9,
                    KICK,
                    _human(kick_vels[index], rng, 7),
                )
            )
        for index, step_i in enumerate(SNARES):
            base = 116 if index == 0 else 108
            notes.append(
                Note(
                    (origin + step_i) * step,
                    step * 1.1,
                    SNARE,
                    _human(base, rng, 6),
                )
            )
        ghosts = EVEN_GHOSTS if bar % 2 == 0 else ODD_GHOSTS
        for step_i in ghosts:
            notes.append(
                Note(
                    (origin + step_i) * step,
                    step * 0.45,
                    SNARE,
                    _human(34, rng, 6),
                )
            )
        for step_i in range(16):
            if bar % 2 == 1 and step_i == OPEN_HAT_STEP:
                notes.append(
                    Note(
                        (origin + step_i) * step,
                        step * 2.2,
                        OPEN_HAT,
                        _human(74, rng, 6),
                    )
                )
                continue
            base = 90 if step_i % 2 == 0 else 48
            notes.append(
                Note(
                    (origin + step_i) * step,
                    step * 0.4,
                    CLOSED_HAT,
                    _human(base, rng, 8),
                )
            )
    return notes


def choose_loops(phrase_sec: float) -> int:
    """Repeat a phrase until the beat is between 30 and 60 seconds."""
    if phrase_sec <= 0:
        raise ValueError("Phrase length must be positive.")
    if phrase_sec >= 30.0:
        return 1
    loops = int(math.ceil(30.0 / phrase_sec))
    if loops * phrase_sec > 60.0:
        loops = max(1, int(math.floor(60.0 / phrase_sec)))
    return max(1, loops)
