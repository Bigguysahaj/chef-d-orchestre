"""Diatonic inversion: stays in key, respects the pivot, keeps the rhythm."""

from flavour.drums import SNARE, build_drum_notes
from flavour.explain import render_markdown
from flavour.fixture import BPM, musical_notes
from flavour.notes import Note
from flavour.theory import (
    BASS_HIGH,
    BASS_LOW,
    MODE_INTERVALS,
    detect_key,
    diatonic_invert,
    estimate_tempo_from_notes,
    motif_lengths_beats,
    swing_ratio,
)
from flavour.transforms.invert_bass import invert_bass
from flavour.transforms.registry import available, get, register, unregister

DORIAN = {(2 + interval) % 12 for interval in MODE_INTERVALS["dorian"]}

# Hand-checked against the scale, not against the implementation's helpers.
# Pivot D4. Two scale steps up (F) reflects to two scale steps down (B).
# Two octaves down from that B is B1 (MIDI 35).
EXPECTED_BASS = [
    38,  # D4 -> D2
    35,  # F4 -> B1
    33,  # G4 -> A1
    31,  # A4 -> G1
    31,  # A4 -> G1
    33,  # G4 -> A1
    35,  # F4 -> B1
    36,  # E4 -> C2
    38,  # D4 -> D2
    35,  # F4 -> B1
    33,  # G4 -> A1
    31,  # A4 -> G1
    29,  # B4 -> F1
    31,  # A4 -> G1
    33,  # G4 -> A1
    38,  # D4 -> D2
]


def _invert(notes=None, pivot="first", source_bpm=BPM):
    return diatonic_invert(
        notes if notes is not None else musical_notes(),
        tonic_pc=2,
        mode="dorian",
        pivot=pivot,
        source_bpm=source_bpm,
        target_bpm=172,
    )


def test_inversion_stays_in_key_and_in_bass_range():
    result = _invert()
    assert [item["bass_midi"] for item in result["mappings"]] == EXPECTED_BASS
    for item in result["mappings"]:
        assert item["bass_midi"] % 12 in DORIAN
        assert BASS_LOW <= item["bass_midi"] <= BASS_HIGH
        assert item["snapped"] is False


def test_minor_third_up_reflects_to_minor_third_down():
    notes = [Note(0.0, 0.6, 62, 100), Note(0.6, 0.6, 65, 100)]
    mapping = _invert(notes)["mappings"][1]
    assert mapping["original_degree"] == 2  # F, two steps up
    assert mapping["inverted_degree"] == 5  # B, two steps down
    assert mapping["inverted_midi"] % 12 == 11
    assert mapping["inverted_midi"] < 62
    assert mapping["bass_midi"] == 35


def test_pivot_first_note_maps_to_itself():
    result = _invert()
    pivot = result["pivot"]
    first = result["mappings"][0]
    assert pivot["policy"] == "first"
    assert pivot["degree"] == 0
    assert first["inverted_degree"] == pivot["degree"]
    assert first["bass_midi"] % 12 == pivot["midi"] % 12


def test_pivot_tonic_differs_when_the_melody_starts_off_the_tonic():
    notes = [Note(0.0, 0.6, 65, 90), Note(0.6, 0.6, 62, 90)]
    around_first = _invert(notes, pivot="first")
    around_tonic = _invert(notes, pivot="tonic")
    assert around_first["mappings"][0]["inverted_degree"] == around_first["mappings"][0]["original_degree"]
    assert around_tonic["pivot"]["degree"] == 0
    assert around_tonic["pivot"]["midi"] % 12 == 2
    assert around_first["mappings"][0]["bass_midi"] != around_tonic["mappings"][0]["bass_midi"]


def test_rhythm_is_preserved_on_the_new_grid():
    result = _invert()
    for index, item in enumerate(result["mappings"]):
        assert item["start_beat"] == index
        assert item["duration_beats"] == 1
        assert item["start_sec"] == round(index * 60.0 / 172.0, 6)


def test_off_grid_notes_quantize_to_sixteenths():
    # 0.05 s at 100 BPM is under half a sixteenth, so the attack snaps to beat 0.
    notes = [Note(0.05, 0.55, 62, 80)]
    item = _invert(notes)["mappings"][0]
    assert item["start_beat"] == 0
    assert item["duration_beats"] == 1
    assert item["duration_beats"] * 4 == int(item["duration_beats"] * 4)


def test_out_of_key_note_snaps_to_the_lower_neighbour():
    notes = [Note(0.0, 0.5, 62, 90), Note(0.5, 0.5, 66, 90)]  # D4, F#4
    item = _invert(notes)["mappings"][1]
    assert item["snapped"] is True
    assert item["chromatic_offset"] == 1
    assert item["snap_to_midi"] == 65  # F4
    assert item["bass_midi"] == 35
    assert item["bass_midi"] % 12 in DORIAN


def test_outlier_folds_into_range_without_leaving_the_key():
    notes = [Note(i * 0.5, 0.5, 62, 80) for i in range(8)]
    notes.append(Note(4.0, 0.5, 86, 80))  # D6, two octaves above the pivot
    item = _invert(notes)["mappings"][-1]
    assert item["folded"] is True
    assert BASS_LOW <= item["bass_midi"] <= BASS_HIGH
    assert item["bass_midi"] % 12 == 2


def test_fixture_is_d_dorian_at_100_bpm():
    notes = musical_notes()
    found = detect_key(notes)
    assert found["key"] == "D"
    assert found["mode"] == "dorian"
    assert found["key_confidence"] > 0.2
    assert estimate_tempo_from_notes(notes) == 100
    assert swing_ratio((note.start for note in notes), 100) == 0.5
    assert 4.0 in motif_lengths_beats(notes, 100)


def test_plugin_loops_into_a_30_to_60_second_arrangement():
    flavour = {
        "tempo_bpm": 100,
        "key": "D",
        "mode": "dorian",
        "tonic_pc": 2,
        "time_signature": "4/4",
    }
    result = invert_bass(musical_notes(), flavour, pivot="first", genre="dnb")
    document = result["document"]
    assert document["transform"] == "invert-bass"
    assert 30 <= document["duration_sec"] <= 60
    assert len(document["mappings"]) == 16
    assert document["mappings"][1]["bass_note"] == "B1"
    assert result["bass_notes"]
    assert result["drum_notes"]
    assert "invert-bass" in available()


def test_registry_accepts_another_plugin():
    @register("_test_echo")
    def _echo(**_kwargs):
        return {"echo": True}

    try:
        assert get("_test_echo")()["echo"] is True
        assert "_test_echo" in available()
    finally:
        unregister("_test_echo")
    try:
        get("not-a-transform")
    except KeyError as exc:
        assert "not-a-transform" in str(exc)
    else:
        raise AssertionError("unknown transform should fail")


def test_two_step_kick_and_snare_grid():
    notes = build_drum_notes(2, bpm=172, seed=172)
    step = 60.0 / 172.0 / 4.0
    kicks = [note for note in notes if note.midi == 36]
    assert [round(note.start / step) for note in kicks] == [0, 6, 16, 26]
    snares = [note for note in notes if note.midi == SNARE and note.velocity >= 80]
    assert [round(note.start / step) for note in snares] == [4, 12, 20, 28]
    ghosts = [note for note in notes if note.midi == SNARE and note.velocity < 80]
    assert ghosts
    assert max(note.velocity for note in ghosts) < min(note.velocity for note in snares)


def test_lesson_names_the_pivot_and_the_bass_note():
    flavour = {
        "key": "D",
        "mode": "dorian",
        "tempo_bpm": 100,
        "key_confidence": 0.8,
        "time_signature": "4/4",
        "swing_ratio": 0.5,
        "note_range": {"low": "D4", "high": "B4", "low_midi": 62, "high_midi": 71},
        "top_intervals": [{"semitones": 2, "name": "M2", "count": 10}],
        "scale_degrees_used": [0, 1, 2, 3, 4, 5],
        "motif_lengths": [4.0],
        "phrase_lengths": [16.0],
        "chord_guesses": [{"bar": 1, "chord": "Dm", "root": "D", "quality": "min"}],
        "sections": [
            {"name": "phrase", "start_sec": 0, "end_sec": 9.6, "energy": 0.1, "onset_density": 1.6}
        ],
        "transcription_method": "fixture",
        "stems_used": ["mix"],
    }
    document = invert_bass(
        musical_notes(),
        {"tempo_bpm": 100, "key": "D", "mode": "dorian", "tonic_pc": 2},
        pivot="first",
        genre="dnb",
    )["document"]
    text = render_markdown(flavour, document)
    assert "D dorian" in text
    assert "172" in text
    assert "D4" in text
    assert "B1" in text
    assert "E1" in text
