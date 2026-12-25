"""Key, scale, and diatonic inversion.

Inversion here is a reflection of scale degrees, not a chromatic mirror.
For a pivot scale-index ``P`` and a note scale-index ``N`` (octave included):

    inverted = 2P - N

Scale index counts diatonic steps up from the tonic pitch class at MIDI 0's
octave, so an ascending second becomes a descending second and the pitch
stays inside the detected mode.

Out-of-key notes: a seven-note scale leaves five chromatic pitch classes, and
each of those sits one semitone from two scale tones. There is no unique
nearest neighbour. Flavour treats the chromatic tone as a raised lower
neighbour (snap down one semitone), records that offset, and inverts the
snapped scale degree. The bassline that comes out is always diatonic.
"""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np

from flavour.notes import Note
from flavour.util import r6

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# Intervals above the tonic, in semitones.
MODE_INTERVALS: dict[str, tuple[int, ...]] = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "locrian": (0, 1, 3, 5, 6, 8, 10),
}

DEGREE_NAMES: dict[str, tuple[str, ...]] = {
    "major": ("1", "2", "3", "4", "5", "6", "7"),
    "dorian": ("1", "2", "b3", "4", "5", "6", "b7"),
    "phrygian": ("1", "b2", "b3", "4", "5", "b6", "b7"),
    "lydian": ("1", "2", "3", "#4", "5", "6", "7"),
    "mixolydian": ("1", "2", "3", "4", "5", "6", "b7"),
    "minor": ("1", "2", "b3", "4", "5", "b6", "b7"),
    "locrian": ("1", "b2", "b3", "4", "b5", "b6", "b7"),
}

# Colour tone that distinguishes the mode from its relatives, as a semitone
# interval above the tonic, plus the weight added when that pitch class is heard.
CHARACTER_INTERVAL = {
    "major": (11, 0.28),
    "dorian": (9, 0.45),
    "phrygian": (1, 0.45),
    "lydian": (6, 0.45),
    "mixolydian": (10, 0.38),
    "minor": (8, 0.38),
    "locrian": (6, 0.32),
}

BASS_LOW = 28  # E1
BASS_HIGH = 52  # E3

OUT_OF_KEY_POLICY = (
    "Chromatic tones are snapped to the scale tone one semitone below "
    "(the lower neighbour; every non-scale pitch in a seven-note scale is "
    "equidistant from two scale tones) and that snapped degree is what gets "
    "reflected. The original pitch and the +1 semitone offset are kept on the "
    "mapping. The inverted bassline only uses notes from the detected scale."
)

PITCH_CLASS = {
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

INTERVAL_NAMES = {
    0: "P1",
    1: "m2",
    2: "M2",
    3: "m3",
    4: "M3",
    5: "P4",
    6: "TT",
    7: "P5",
    8: "m6",
    9: "M6",
    10: "m7",
    11: "M7",
}


def note_name(midi: int) -> str:
    pc = int(midi) % 12
    octave = int(midi) // 12 - 1
    return f"{NOTE_NAMES[pc]}{octave}"


def parse_pitch_class(name: str) -> int:
    key = name.strip().upper().replace("♯", "#").replace("♭", "B")
    if key not in PITCH_CLASS:
        raise ValueError(f"Unknown pitch class {name!r}.")
    return PITCH_CLASS[key]


def degree_name(mode: str, degree: int) -> str:
    return DEGREE_NAMES[mode][int(degree) % 7]


def is_in_scale(midi: int, tonic_pc: int, mode: str) -> bool:
    rel = (int(midi) - int(tonic_pc)) % 12
    return rel in MODE_INTERVALS[mode]


def snap_to_scale(midi: int, tonic_pc: int, mode: str) -> tuple[int, int, int, bool]:
    """Return snapped MIDI, scale degree, chromatic offset, and whether we snapped.

    ``chromatic_offset`` is original minus snapped, in semitones. In-scale notes
    return offset 0 and snapped False.
    """
    intervals = MODE_INTERVALS[mode]
    rel = (int(midi) - int(tonic_pc)) % 12
    if rel in intervals:
        return int(midi), intervals.index(rel), 0, False

    best: tuple[int, int, int, int] | None = None
    for degree, interval in enumerate(intervals):
        # Semitones the chromatic pitch sits above this scale tone, on the clock.
        down = (rel - interval) % 12
        circ = min(down, 12 - down)
        # On a tie, the smaller `down` is the lower neighbour.
        candidate = (circ, down, degree, interval)
        if best is None or candidate < best:
            best = candidate
    assert best is not None
    _circ, down, degree, _interval = best
    if down <= 6:
        snapped = int(midi) - down
        offset = down
    else:
        snapped = int(midi) + (12 - down)
        offset = -(12 - down)
    return snapped, degree, offset, True


def scale_index(midi: int, tonic_pc: int, mode: str) -> int:
    """Diatonic steps from the tonic pitch class, octave included."""
    intervals = MODE_INTERVALS[mode]
    rel = (int(midi) - int(tonic_pc)) % 12
    if rel not in intervals:
        raise ValueError(f"MIDI {midi} is not in {mode} on tonic {tonic_pc}.")
    degree = intervals.index(rel)
    octaves = (int(midi) - int(tonic_pc)) // 12
    return octaves * 7 + degree


def midi_from_index(index: int, tonic_pc: int, mode: str) -> int:
    intervals = MODE_INTERVALS[mode]
    octaves, degree = divmod(int(index), 7)
    return int(tonic_pc) + octaves * 12 + intervals[degree]


def check_pivot(policy: str) -> None:
    if policy not in {"first", "tonic"}:
        raise ValueError("pivot must be 'first' or 'tonic'.")


def resolve_pivot(
    notes: list[Note], tonic_pc: int, mode: str, policy: str
) -> tuple[int, int]:
    """Return an in-key pivot MIDI and its scale degree."""
    check_pivot(policy)
    if not notes:
        raise ValueError("Cannot invert an empty melody.")
    if policy == "tonic":
        octave = (notes[0].midi - int(tonic_pc)) // 12
        return int(tonic_pc) + octave * 12, 0
    snapped, degree, _offset, _was = snap_to_scale(notes[0].midi, tonic_pc, mode)
    return snapped, degree


def place_in_bass(inverted_midis: list[int]) -> tuple[list[int], list[bool], int]:
    """Drop inverted pitches two octaves and fold them into E1–E3.

    Returns bass MIDIs, a flag per note for an extra per-note octave fold,
    and the extra group transposition in semitones applied on top of -24
    (0 when the line already sits in range).
    """
    if not inverted_midis:
        return [], [], 0
    shifted = [int(m) - 24 for m in inverted_midis]
    group = 0

    def median(values: list[int]) -> int:
        ordered = sorted(values)
        return ordered[(len(ordered) - 1) // 2]

    med = median(shifted)
    while med > BASS_HIGH and group > -48:
        shifted = [m - 12 for m in shifted]
        med -= 12
        group -= 12
    while med < BASS_LOW and group < 48:
        shifted = [m + 12 for m in shifted]
        med += 12
        group += 12

    bass: list[int] = []
    folded: list[bool] = []
    for midi in shifted:
        folded_midi = midi
        while folded_midi > BASS_HIGH:
            folded_midi -= 12
        while folded_midi < BASS_LOW:
            folded_midi += 12
        bass.append(folded_midi)
        folded.append(folded_midi != midi)
    return bass, folded, group


def quantize_beat_span(
    start_beat: float, end_beat: float, subdivisions: int = 4
) -> tuple[float, float]:
    """Snap a note to the 1/16 grid (``subdivisions`` per beat) and keep it sounding."""

    def quantize(beat: float) -> float:
        return math.floor(beat * subdivisions + 0.5 + 1e-9) / subdivisions

    start = max(0.0, quantize(start_beat))
    end = quantize(end_beat)
    if end <= start:
        end = start + 1.0 / subdivisions
    return start, end


def diatonic_invert(
    notes: list[Note],
    *,
    tonic_pc: int,
    mode: str,
    pivot: str = "first",
    source_bpm: float,
    target_bpm: float = 172.0,
) -> dict:
    """Invert ``notes`` inside the key, then lay them on the target tempo grid.

    Rhythm is preserved in beats: a quarter note stays a quarter note, now
    counted at ``target_bpm``. Starts and ends quantize to a sixteenth.
    """
    if mode not in MODE_INTERVALS:
        raise ValueError(f"Unknown mode {mode!r}.")
    if source_bpm <= 0 or target_bpm <= 0:
        raise ValueError("Tempo must be positive.")
    pivot_midi, pivot_degree = resolve_pivot(notes, tonic_pc, mode, pivot)
    pivot_index = scale_index(pivot_midi, tonic_pc, mode)

    inverted_midis: list[int] = []
    prepared: list[tuple] = []
    for note in notes:
        snapped, degree, offset, was = snap_to_scale(note.midi, tonic_pc, mode)
        inv_index = 2 * pivot_index - scale_index(snapped, tonic_pc, mode)
        inv_midi = midi_from_index(inv_index, tonic_pc, mode)
        inv_degree = inv_index % 7
        inverted_midis.append(inv_midi)
        prepared.append((note, snapped, degree, offset, was, inv_degree, inv_midi))

    bass_midis, folded_flags, group_shift = place_in_bass(inverted_midis)
    source_beat = 60.0 / source_bpm
    target_beat = 60.0 / target_bpm
    mappings: list[dict] = []
    bass_notes: list[Note] = []
    for index, (row, bass_midi, folded) in enumerate(
        zip(prepared, bass_midis, folded_flags)
    ):
        note, snapped, degree, offset, was, inv_degree, inv_midi = row
        start_beat, end_beat = quantize_beat_span(
            note.start / source_beat, note.end / source_beat
        )
        duration_beats = end_beat - start_beat
        velocity = int(min(120, max(70, note.velocity)))
        start_sec = start_beat * target_beat
        duration_sec = duration_beats * target_beat
        mappings.append(
            {
                "index": index,
                "original_midi": int(note.midi),
                "original_note": note_name(note.midi),
                "original_degree": int(degree),
                "original_degree_name": degree_name(mode, degree),
                "chromatic_offset": int(offset),
                "snapped": bool(was),
                "snap_to_midi": int(snapped),
                "snap_to_note": note_name(snapped),
                "inverted_degree": int(inv_degree),
                "inverted_degree_name": degree_name(mode, inv_degree),
                "inverted_midi": int(inv_midi),
                "inverted_note": note_name(inv_midi),
                "bass_midi": int(bass_midi),
                "bass_note": note_name(bass_midi),
                "folded": bool(folded),
                "start_beat": r6(start_beat),
                "duration_beats": r6(duration_beats),
                "start_sec": r6(start_sec),
                "duration_sec": r6(duration_sec),
                "velocity": velocity,
            }
        )
        bass_notes.append(Note(start_sec, duration_sec, int(bass_midi), velocity))

    return {
        "pivot": {
            "policy": pivot,
            "midi": int(pivot_midi),
            "note": note_name(pivot_midi),
            "degree": int(pivot_degree),
            "degree_name": degree_name(mode, pivot_degree),
        },
        "mappings": mappings,
        "bass_notes": bass_notes,
        "group_shift_semitones": int(group_shift),
        "source_bpm": float(source_bpm),
        "target_bpm": float(target_bpm),
    }


def _mode_profile(mode: str) -> np.ndarray:
    intervals = MODE_INTERVALS[mode]
    profile = np.full(12, 0.05, dtype=float)
    for degree, interval in enumerate(intervals):
        profile[interval] = 1.0
    profile[intervals[0]] = 1.9
    profile[intervals[2]] = 1.45
    profile[intervals[4]] = 1.3
    colour, _weight = CHARACTER_INTERVAL[mode]
    profile[colour] = max(profile[colour], 1.35)
    return profile


def _pearson(left: np.ndarray, right: np.ndarray) -> float:
    a = left - left.mean()
    b = right - right.mean()
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom < 1e-12:
        return 0.0
    return float(np.dot(a, b) / denom)


def detect_key(notes: Iterable[Note]) -> dict:
    """Pick a tonic and mode.

    Profile correlation is the Krumhansl-style half. A cadence prior then
    prefers the pitch class the phrase starts and ends on, which is what
    separates relative modes that share a pitch-class set (C major, D dorian,
    A minor, and the rest).
    """
    items = [n for n in notes if n.duration > 0]
    if not items:
        return {"key": "C", "mode": "major", "key_confidence": 0.0, "tonic_pc": 0}

    histogram = np.zeros(12, dtype=float)
    for note in items:
        histogram[int(note.midi) % 12] += note.duration
    total = float(histogram.sum())
    if total <= 0:
        return {"key": "C", "mode": "major", "key_confidence": 0.0, "tonic_pc": 0}
    histogram /= total
    first_pc = int(items[0].midi) % 12
    last_pc = int(items[-1].midi) % 12

    scores: dict[tuple[int, str], float] = {}
    for mode, intervals in MODE_INTERVALS.items():
        profile = _mode_profile(mode)
        colour_iv, colour_weight = CHARACTER_INTERVAL[mode]
        for tonic in range(12):
            rotated = np.roll(profile, tonic)
            score = _pearson(histogram, rotated)
            if first_pc == tonic:
                score += 0.8
            if last_pc == tonic:
                score += 0.7
            score += 0.35 * float(histogram[tonic])
            third = (tonic + intervals[2]) % 12
            fifth = (tonic + intervals[4]) % 12
            score += 0.12 * float(histogram[third] + histogram[fifth])
            score += colour_weight * float(histogram[(tonic + colour_iv) % 12])
            scores[(tonic, mode)] = score

    ranking = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    (tonic, mode), best = ranking[0]
    second = ranking[1][1]
    gap = best - second
    confidence = float(max(0.0, min(1.0, 1.0 - math.exp(-2.2 * gap))))
    return {
        "key": NOTE_NAMES[tonic],
        "mode": mode,
        "key_confidence": round(confidence, 4),
        "tonic_pc": int(tonic),
    }


def estimate_tempo_from_notes(notes: list[Note]) -> float:
    """Choose a BPM in 70–160 whose sixteenth grid best fits the note rhythm.

    The grid error is not enough on its own: a run of quarter notes also
    lands on the sixteenths of other tempos. Those get penalised unless the
    inter-onset interval is a plain eighth, quarter, or half.
    """
    if len(notes) < 2:
        return 120.0
    starts = np.array([n.start for n in notes], dtype=float)
    iois = np.diff(starts)
    iois = iois[iois > 1e-3]
    if len(iois) == 0:
        return 120.0
    median_ioi = float(np.median(iois))
    durations = np.array([n.duration for n in notes], dtype=float)
    durations = durations[durations > 1e-3]
    median_dur = float(np.median(durations)) if len(durations) else median_ioi
    rel_starts = starts - starts[0]
    # Gaps between articulated notes pull the offsets off the grid, so the
    # fit is scored on onsets. Durations still contribute a weaker pulse hint.
    preferences = {1: 0.22, 2: 0.0, 4: 0.0, 8: 0.05, 16: 0.12, 3: 0.3, 6: 0.24, 12: 0.24}

    best_bpm = 120.0
    best_score = 1e9
    for bpm in np.arange(70.0, 160.01, 0.5):
        step = (60.0 / bpm) / 4.0

        def grid_error(times: np.ndarray) -> float:
            quantized = np.round(times / step) * step
            return float(np.mean(np.abs(times - quantized) / step))

        err = grid_error(rel_starts)
        multiples = np.rint(iois / step)
        simple = float(
            np.mean([preferences.get(int(value), 0.5) for value in multiples])
        )
        beat = 60.0 / bpm
        pulse_options = (0.5 * beat, beat, 2 * beat)
        pulse = min(abs(math.log2(median_ioi / option)) for option in pulse_options)
        pulse_d = min(abs(math.log2(median_dur / option)) for option in pulse_options)
        score = err * 4.0 + simple + 0.35 * pulse + 0.2 * pulse_d
        if score < best_score:
            best_score = score
            best_bpm = float(bpm)
    return best_bpm


def swing_ratio(starts: Iterable[float], bpm: float) -> float:
    """Where off-beat eighths sit inside the beat. 0.5 is straight."""
    if bpm <= 0:
        return 0.5
    beat = 60.0 / bpm
    positions: list[float] = []
    for start in starts:
        pos = (float(start) / beat) % 1.0
        if 0.3 <= pos <= 0.75:
            positions.append(pos)
    if len(positions) < 3:
        return 0.5
    return float(np.median(positions))


def estimate_time_signature(notes: list[Note], bpm: float) -> str:
    """Bar length from the phrase length in beats.

    A monophonic phrase rarely carries a reliable accent pattern, so this is
    a hint: 3/4 when the length is a multiple of 3 and not of 4, otherwise 4/4.
    """
    if not notes or bpm <= 0:
        return "4/4"
    end_beat = max(note.end for note in notes) / (60.0 / bpm)
    rounded = round(end_beat)
    if abs(end_beat - rounded) < 0.2 and rounded % 3 == 0 and rounded % 4 != 0:
        return "3/4"
    return "4/4"


def pitch_class_histogram(notes: list[Note]) -> list[float]:
    hist = np.zeros(12, dtype=float)
    for note in notes:
        if note.duration > 0:
            hist[int(note.midi) % 12] += note.duration
    total = float(hist.sum())
    if total > 0:
        hist /= total
    return [round(float(value), 6) for value in hist]


def top_intervals(notes: list[Note], limit: int = 5) -> list[dict]:
    counts: dict[int, int] = {}
    for left, right in zip(notes, notes[1:]):
        semitones = abs(int(right.midi) - int(left.midi)) % 12
        counts[semitones] = counts.get(semitones, 0) + 1
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]
    return [
        {"semitones": semis, "name": INTERVAL_NAMES[semis], "count": count}
        for semis, count in ranked
    ]


def phrase_lengths_beats(notes: list[Note], bpm: float) -> list[float]:
    if not notes or bpm <= 0:
        return []
    beat = 60.0 / bpm
    phrases: list[float] = []
    start = notes[0].start
    previous_end = notes[0].end
    for note in notes[1:]:
        if note.start - previous_end > beat:
            phrases.append(round((previous_end - start) / beat, 4))
            start = note.start
        previous_end = max(previous_end, note.end)
    phrases.append(round((previous_end - start) / beat, 4))
    return phrases


def motif_lengths_beats(notes: list[Note], bpm: float) -> list[float]:
    """Lengths, in beats, of interval patterns (3–6 notes long) that repeat.

    When nothing repeats, the first four-note cell is reported so the field
    still describes the opening gesture.
    """
    if not notes or bpm <= 0:
        return []
    beat = 60.0 / bpm
    if len(notes) < 3:
        return [round(sum(n.duration for n in notes) / beat, 4)]
    intervals = [int(notes[i + 1].midi) - int(notes[i].midi) for i in range(len(notes) - 1)]
    found: list[float] = []
    for length in range(3, 7):
        seen: dict[tuple[int, ...], list[int]] = {}
        for index in range(len(intervals) - length + 1):
            key = tuple(intervals[index : index + length])
            seen.setdefault(key, []).append(index)
        for indexes in seen.values():
            if len(indexes) < 2 or indexes[1] - indexes[0] < length:
                continue
            start_i = indexes[0]
            end_i = start_i + length
            span = (notes[end_i].end - notes[start_i].start) / beat
            found.append(round(span, 4))
    if found:
        return sorted(set(found))
    last = min(3, len(notes) - 1)
    return [round((notes[last].end - notes[0].start) / beat, 4)]


def guess_chords(
    notes: list[Note],
    bpm: float,
    tonic_pc: int,
    mode: str,
    time_signature: str = "4/4",
) -> list[dict]:
    qualities = {
        "maj": (0, 4, 7),
        "min": (0, 3, 7),
        "dim": (0, 3, 6),
        "aug": (0, 4, 8),
    }
    suffixes = {"maj": "", "min": "m", "dim": "dim", "aug": "aug"}
    beats_per_bar = 3 if time_signature.startswith("3") else 4
    if bpm <= 0 or not notes:
        return []
    bar_sec = beats_per_bar * 60.0 / bpm
    end = max(note.end for note in notes)
    n_bars = max(1, int(math.ceil(end / bar_sec - 1e-6)))
    diatonic = {(tonic_pc + interval) % 12 for interval in MODE_INTERVALS[mode]}
    guesses: list[dict] = []
    for bar in range(n_bars):
        t0 = bar * bar_sec
        t1 = t0 + bar_sec
        hist = np.zeros(12, dtype=float)
        for note in notes:
            overlap = min(note.end, t1) - max(note.start, t0)
            if overlap > 0:
                hist[int(note.midi) % 12] += overlap
        if float(hist.sum()) <= 0:
            guesses.append({"bar": bar + 1, "chord": "N.C.", "root": None, "quality": None})
            continue
        best_score = -1e9
        best: tuple[int, str] = (tonic_pc, "min")
        for root in range(12):
            for quality, intervals in qualities.items():
                tones = {(root + interval) % 12 for interval in intervals}
                present = float(sum(hist[tone] for tone in tones))
                extra = float(sum(hist[pc] for pc in range(12) if pc not in tones))
                score = present - 0.35 * extra
                if root in diatonic:
                    score += 0.12 * float(hist.sum())
                if score > best_score:
                    best_score = score
                    best = (root, quality)
        root, quality = best
        guesses.append(
            {
                "bar": bar + 1,
                "chord": NOTE_NAMES[root] + suffixes[quality],
                "root": NOTE_NAMES[root],
                "quality": quality,
            }
        )
    return guesses


def scale_degrees_used(notes: list[Note], tonic_pc: int, mode: str) -> list[int]:
    degrees: set[int] = set()
    for note in notes:
        snapped, degree, _offset, _was = snap_to_scale(note.midi, tonic_pc, mode)
        del snapped
        degrees.add(int(degree))
    return sorted(degrees)
