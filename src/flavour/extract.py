"""Stage 02. Tempo, key, and a monophonic melody.

Spotify basic-pitch is used when it is installed. Otherwise librosa.pyin
tracks pitch and onsets cut that contour into notes. Ghost notes — blips
shorter than a 32nd — are dropped, then what remains is quantized to 1/16.
"""

from __future__ import annotations

from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

from flavour.midiio import write_melody
from flavour.notes import Note
from flavour.paths import RunPaths, require, save_config
from flavour.theory import (
    detect_key,
    estimate_tempo_from_notes,
    estimate_time_signature,
    guess_chords,
    motif_lengths_beats,
    note_name,
    phrase_lengths_beats,
    pitch_class_histogram,
    quantize_beat_span,
    scale_degrees_used,
    swing_ratio,
    top_intervals,
)
from flavour.util import dump_json, load_json


def stage_extract(out: Path) -> dict:
    paths = RunPaths(out)
    require(paths.source_wav, "Run `flavour ingest` first.")
    meta = load_json(paths.source_json) if paths.source_json.exists() else {}
    wav_path = paths.root / meta.get("analysis_wav", "01_ingest/source.wav")
    audio, sr = sf.read(wav_path, always_2d=True)
    mono = audio.mean(axis=1)
    notes, flavour = extract_audio(mono, int(sr), meta.get("stems_used") or ["mix"])
    paths.ensure_stage(paths.extract)
    write_melody(paths.melody_mid, notes, flavour["tempo_bpm"])
    dump_json(paths.flavour_json, flavour)
    save_config(paths, {"stage": "extract"})
    return flavour


def extract_audio(
    audio: np.ndarray, sr: int, stems_used: list[str] | None = None
) -> tuple[list[Note], dict]:
    audio = np.asarray(audio, dtype=np.float64)
    if len(audio) < int(0.2 * sr):
        raise RuntimeError("Audio is too short to transcribe (under 0.2 s).")
    raw, method = transcribe(audio, int(sr))
    raw = [note for note in raw if note.duration >= 0.05]
    raw = fix_isolated_octaves(raw)
    if len(raw) < 1:
        raise RuntimeError("Transcription found no melody notes.")
    # Beats count from the first note; the returned notes keep their time in the file.
    lead = min(note.start for note in raw)
    raw = [note.shifted(-lead) for note in raw]
    tempo = estimate_tempo_from_notes(raw) if len(raw) >= 2 else 120.0
    swing = swing_ratio((note.start for note in raw), tempo) if len(raw) >= 2 else 0.5
    notes = quantize_notes(raw, tempo)
    notes = drop_ghosts(notes, tempo)
    if not notes:
        raise RuntimeError("Every transcribed note was shorter than a 32nd and was dropped.")
    flavour = build_flavour(
        np.asarray(audio, dtype=np.float64),
        int(sr),
        notes,
        tempo,
        swing,
        stems_used or ["mix"],
        method,
    )
    return [note.shifted(lead) for note in notes], flavour


def transcribe(audio: np.ndarray, sr: int) -> tuple[list[Note], str]:
    basic = _try_basic_pitch(audio, sr)
    if basic:
        return basic, "basic-pitch"
    return transcribe_pyin(audio, sr), "pyin"


def transcribe_pyin(audio: np.ndarray, sr: int) -> list[Note]:
    hop = 256
    frame = 2048  # librosa's default window, for pitch and onsets alike
    if len(audio) == 0:
        return []
    f0, voiced_flag, voiced_prob = librosa.pyin(
        audio,
        fmin=librosa.note_to_hz("C3"),
        fmax=librosa.note_to_hz("C6"),
        sr=sr,
        frame_length=frame,
        hop_length=hop,
        fill_na=np.nan,
    )
    times = librosa.times_like(f0, sr=sr, hop_length=hop)
    midi = np.full(len(f0), np.nan)
    voiced = voiced_flag.astype(bool) & (voiced_prob >= 0.4) & np.isfinite(f0)
    midi[voiced] = np.round(librosa.hz_to_midi(f0[voiced]))
    midi = _median_midi(midi, width=5)

    onsets = librosa.onset.onset_detect(
        y=audio, sr=sr, units="time", hop_length=hop, backtrack=True
    )
    boundaries = _onset_boundaries(onsets, times, midi, reach=frame / 2 / sr)
    onset_notes = _notes_between(boundaries, midi, times)
    run_notes = _notes_from_runs(midi, times)
    if len(onset_notes) >= len(run_notes) and len(onset_notes) >= 2:
        return onset_notes
    return run_notes or onset_notes


def quantize_notes(notes: list[Note], bpm: float) -> list[Note]:
    beat = 60.0 / bpm
    quantized: list[Note] = []
    for note in notes:
        start_beat, end_beat = quantize_beat_span(note.start / beat, note.end / beat)
        quantized.append(
            Note(start_beat * beat, (end_beat - start_beat) * beat, int(note.midi), int(note.velocity))
        )
    quantized.sort(key=lambda note: (note.start, -note.duration, note.midi))
    merged: list[Note] = []
    for note in quantized:
        if not merged:
            merged.append(note)
            continue
        previous = merged[-1]
        same_start = abs(previous.start - note.start) < 1e-4
        if same_start and previous.midi == note.midi:
            continue
        if note.start < previous.end - 1e-4 and previous.midi == note.midi:
            end = max(previous.end, note.end)
            merged[-1] = Note(
                previous.start,
                end - previous.start,
                previous.midi,
                max(previous.velocity, note.velocity),
            )
            continue
        merged.append(note)
    return merged


def drop_ghosts(notes: list[Note], bpm: float) -> list[Note]:
    minimum = 60.0 / bpm / 8.0  # a 32nd note
    return [note for note in notes if note.duration >= minimum * 0.9 and note.velocity >= 12]


def fix_isolated_octaves(notes: list[Note]) -> list[Note]:
    if len(notes) < 3:
        return notes
    midis = [note.midi for note in notes]
    fixed = midis[:]
    for index in range(1, len(midis) - 1):
        before = midis[index] - midis[index - 1]
        after = midis[index] - midis[index + 1]
        shift = 12 * round(before / 12)
        # Two semitones of slack for a neighbour a step away. One side must still
        # span a full octave, so a leap of a seventh and back is kept.
        near_both = abs(before - shift) <= 2 and abs(after - shift) <= 2
        if near_both and max(abs(before), abs(after)) >= 12:
            fixed[index] = midis[index] - shift
    return [
        Note(note.start, note.duration, midi, note.velocity)
        for note, midi in zip(notes, fixed)
    ]


def build_flavour(
    audio: np.ndarray,
    sr: int,
    notes: list[Note],
    tempo: float,
    swing: float,
    stems_used: list[str],
    method: str,
) -> dict:
    key = detect_key(notes)
    meter = estimate_time_signature(notes, tempo)
    low = min(note.midi for note in notes)
    high = max(note.midi for note in notes)
    return {
        "tempo_bpm": round(float(tempo), 2),
        "key": key["key"],
        "mode": key["mode"],
        "key_confidence": key["key_confidence"],
        "tonic_pc": key["tonic_pc"],
        "time_signature": meter,
        "swing_ratio": round(float(swing), 4),
        "note_range": {
            "low_midi": int(low),
            "high_midi": int(high),
            "low": note_name(low),
            "high": note_name(high),
        },
        "pitch_class_histogram": pitch_class_histogram(notes),
        "top_intervals": top_intervals(notes),
        "motif_lengths": motif_lengths_beats(notes, tempo),
        "phrase_lengths": phrase_lengths_beats(notes, tempo),
        "scale_degrees_used": scale_degrees_used(notes, key["tonic_pc"], key["mode"]),
        "chord_guesses": guess_chords(notes, tempo, key["tonic_pc"], key["mode"], meter),
        "sections": _sections(audio, sr, tempo, meter),
        "stems_used": list(stems_used),
        "transcription_method": method,
        "note_count": len(notes),
    }


def _sections(audio: np.ndarray, sr: int, bpm: float, meter: str) -> list[dict]:
    beats_per_bar = 3 if str(meter).startswith("3") else 4
    window = 4 * beats_per_bar * 60.0 / max(bpm, 1.0)
    duration = len(audio) / sr
    onsets = librosa.onset.onset_detect(y=audio, sr=sr, units="time")
    sections: list[dict] = []
    start = 0.0
    index = 1
    while start < duration - 1e-3 and index <= 64:
        end = min(duration, start + window)
        chunk = audio[int(start * sr) : int(end * sr)]
        energy = float(np.sqrt(np.mean(chunk**2))) if len(chunk) else 0.0
        count = sum(1 for onset in onsets if start <= onset < end)
        only = duration <= window + 1e-3
        sections.append(
            {
                "name": "phrase" if only else f"section_{index}",
                "start_sec": round(start, 4),
                "end_sec": round(end, 4),
                "energy": round(energy, 6),
                "onset_density": round(count / max(end - start, 1e-6), 4),
            }
        )
        start = end
        index += 1
    return sections


def _try_basic_pitch(audio: np.ndarray, sr: int) -> list[Note] | None:
    try:
        from basic_pitch.inference import predict
    except ImportError:
        return None
    import tempfile

    try:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "audio.wav"
            sf.write(path, audio, sr)
            _model, _midi, events = predict(str(path))
    except Exception as exc:  # basic-pitch is optional and must not take the run down
        print(f"basic-pitch failed ({exc}); falling back to librosa.pyin.")
        return None
    notes: list[Note] = []
    for event in events:
        if hasattr(event, "start_time"):
            start = float(event.start_time)
            end = float(event.end_time)
            pitch = int(round(event.pitch))
            amp = float(getattr(event, "amplitude", 0.8))
        else:
            start, end, pitch, amp = float(event[0]), float(event[1]), int(round(event[2])), float(event[3])
        if end - start < 0.03:
            continue
        velocity = int(np.clip(round(amp * 127), 1, 127))
        notes.append(Note(start, end - start, pitch, velocity))
    notes = _skyline(notes)
    return notes or None


def _skyline(notes: list[Note]) -> list[Note]:
    ordered = sorted(notes, key=lambda note: (note.start, -note.midi))
    chosen: list[Note] = []
    for note in ordered:
        if not chosen or note.start >= chosen[-1].end - 1e-3:
            chosen.append(note)
            continue
        previous = chosen[-1]
        if note.midi > previous.midi and note.start - previous.start > 0.04:
            chosen[-1] = Note(previous.start, note.start - previous.start, previous.midi, previous.velocity)
            chosen.append(note)
        elif note.midi > previous.midi:
            chosen[-1] = note
        elif note.end > previous.end + 0.04:
            chosen.append(Note(previous.end, note.end - previous.end, note.midi, note.velocity))
    return chosen


def _median_midi(midi: np.ndarray, width: int) -> np.ndarray:
    out = midi.copy()
    radius = width // 2
    for index in range(len(midi)):
        if not np.isfinite(midi[index]):
            continue
        window = midi[max(0, index - radius) : index + radius + 1]
        finite = window[np.isfinite(window)]
        if len(finite):
            out[index] = float(np.median(finite))
    return out


def _onset_boundaries(
    onsets: np.ndarray, times: np.ndarray, midi: np.ndarray, reach: float
) -> list[float]:
    boundaries = [0.0]
    for onset in onsets:
        if float(onset) - boundaries[-1] >= 0.08:
            boundaries.append(float(onset))
    end = float(times[-1]) if len(times) else 0.0
    if end - boundaries[-1] > 0.05:
        boundaries.append(end)
    if len(boundaries) >= 2 and not np.any(np.isfinite(_slice(midi, times, boundaries[0], boundaries[1]))):
        boundaries = boundaries[1:]
    elif len(boundaries) >= 2:
        # Windows are centred, so a frame hears `reach` seconds ahead. Pitch can show up that
        # much before its attack, and an onset no later than that may be sound from time 0.
        pitched = times[np.isfinite(midi)][0]
        attacks = onsets[(onsets > reach) & (onsets - reach < pitched) & (onsets < boundaries[1])]
        if len(attacks):
            boundaries[0] = float(attacks[-1])
    return boundaries


def _notes_between(boundaries: list[float], midi: np.ndarray, times: np.ndarray) -> list[Note]:
    notes: list[Note] = []
    for index, start in enumerate(boundaries[:-1]):
        end = boundaries[index + 1]
        segment = _slice(midi, times, start, end)
        voiced = segment[np.isfinite(segment)]
        if voiced.size < 2:
            continue
        pitch = int(np.median(voiced))
        duration = _voiced_duration(midi, times, start, end)
        if duration < 0.05:
            continue
        notes.append(Note(float(start), float(duration), pitch, 92))
    return notes


def _notes_from_runs(midi: np.ndarray, times: np.ndarray) -> list[Note]:
    notes: list[Note] = []
    current = None
    start_i = 0
    for index, value in enumerate(midi):
        pitch = None if not np.isfinite(value) else int(value)
        if pitch != current:
            if current is not None:
                _append_run(notes, times, start_i, index, current)
            current = pitch
            start_i = index
    if current is not None:
        _append_run(notes, times, start_i, len(midi), current)
    return notes


def _append_run(notes: list[Note], times: np.ndarray, start_i: int, end_i: int, pitch: int) -> None:
    if end_i <= start_i:
        return
    start = float(times[start_i])
    hop = float(times[1] - times[0]) if len(times) > 1 else 0.01
    end = float(times[min(end_i, len(times) - 1)]) + hop
    if end - start >= 0.05:
        notes.append(Note(start, end - start, pitch, 90))


def _slice(midi: np.ndarray, times: np.ndarray, start: float, end: float) -> np.ndarray:
    mask = (times >= start) & (times < end)
    return midi[mask]


def _voiced_duration(midi: np.ndarray, times: np.ndarray, start: float, end: float) -> float:
    mask = (times >= start) & (times < end) & np.isfinite(midi)
    if not np.any(mask):
        return 0.0
    last = float(times[mask][-1])
    hop = float(times[1] - times[0]) if len(times) > 1 else 0.01
    return max(0.0, min(end, last + hop) - start)
