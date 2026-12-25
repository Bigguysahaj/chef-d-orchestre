"""flavour.json has the fields the rest of the pipeline teaches from."""

import numpy as np

from flavour.extract import build_flavour, extract_audio, fix_isolated_octaves
from flavour.fixture import MELODY, musical_notes, render_audio
from flavour.notes import Note
from flavour.theory import phrase_lengths_beats

REQUIRED = [
    "tempo_bpm",
    "key",
    "mode",
    "key_confidence",
    "time_signature",
    "swing_ratio",
    "note_range",
    "pitch_class_histogram",
    "top_intervals",
    "motif_lengths",
    "phrase_lengths",
    "scale_degrees_used",
    "chord_guesses",
    "sections",
    "stems_used",
]


def _after_octave_fix(midis):
    notes = [Note(index * 0.5, 0.5, midi) for index, midi in enumerate(midis)]
    return [note.midi for note in fix_isolated_octaves(notes)]


def test_leaps_of_a_fifth_and_sixth_are_kept():
    assert _after_octave_fix([62, 69, 62, 69, 62]) == [62, 69, 62, 69, 62]
    assert _after_octave_fix([62, 70, 62]) == [62, 70, 62]


def test_octave_spikes_are_still_corrected():
    assert _after_octave_fix([62, 74, 62]) == [62, 62, 62]
    assert _after_octave_fix([62, 74, 64]) == [62, 62, 64]


def test_schema_on_the_known_phrase():
    audio = render_audio()
    flavour = build_flavour(audio, 48000, musical_notes(), 100.0, 0.5, ["mix"], "fixture")
    for key in REQUIRED:
        assert key in flavour
    assert flavour["key"] == "D"
    assert flavour["mode"] == "dorian"
    assert flavour["time_signature"] == "4/4"
    assert flavour["tempo_bpm"] == 100
    assert 0 <= flavour["key_confidence"] <= 1
    assert flavour["swing_ratio"] == 0.5
    assert flavour["note_range"]["low"] == "D4"
    assert flavour["note_range"]["high"] == "B4"
    assert len(flavour["pitch_class_histogram"]) == 12
    assert abs(sum(flavour["pitch_class_histogram"]) - 1) < 1e-3
    assert flavour["top_intervals"][0]["name"] == "M2"
    assert flavour["top_intervals"][0]["count"] >= 1
    assert all(isinstance(value, float) for value in flavour["motif_lengths"])
    assert phrase_lengths_beats(musical_notes(), 100) == [16.0]
    assert flavour["phrase_lengths"] == [16.0]
    assert flavour["scale_degrees_used"] == [0, 1, 2, 3, 4, 5]
    assert len(flavour["chord_guesses"]) == 4
    assert all(item["chord"] for item in flavour["chord_guesses"])
    assert flavour["chord_guesses"][0]["bar"] == 1
    section = flavour["sections"][0]
    assert section["name"] == "phrase"
    assert "energy" in section and "onset_density" in section
    assert section["energy"] > 0
    assert section["onset_density"] > 0
    assert flavour["stems_used"] == ["mix"]


def test_transcription_recovers_the_synthetic_melody():
    audio = render_audio()
    notes, flavour = extract_audio(audio, 48000, ["mix"])
    assert flavour["transcription_method"] in {"pyin", "basic-pitch"}
    assert flavour["tempo_bpm"] == 100
    assert flavour["key"] == "D"
    assert flavour["mode"] == "dorian"
    assert [note.midi for note in notes] == [midi for midi, _beats in MELODY]
    assert len(flavour["pitch_class_histogram"]) == 12
    assert np.isfinite(flavour["key_confidence"])


def _extract_after_silence(seconds):
    audio = np.concatenate([np.zeros(int(seconds * 48000)), render_audio()])
    return extract_audio(audio, 48000, ["mix"])


def _assert_even_gaps(notes, flavour):
    beat = 60.0 / flavour["tempo_bpm"]
    gaps = np.diff([note.start for note in notes]) / beat
    np.testing.assert_allclose(gaps, np.ones(len(MELODY) - 1), atol=1e-6)


def test_leading_silence_keeps_rhythm_even():
    notes, flavour = _extract_after_silence(0.225)
    _assert_even_gaps(notes, flavour)
    assert abs(flavour["swing_ratio"] - 0.5) <= 0.02


def test_short_leading_silence_keeps_tempo():
    notes, flavour = _extract_after_silence(0.075)
    assert flavour["tempo_bpm"] == 100
    _assert_even_gaps(notes, flavour)


def test_no_leading_silence_starts_at_zero():
    notes, _flavour = extract_audio(render_audio(), 48000, ["mix"])
    assert notes[0].start == 0
    assert [note.midi for note in notes] == [midi for midi, _beats in MELODY]
