"""Fresh-checkout path: flavour run on the synthetic phrase."""

import json
import subprocess
from pathlib import Path

import pretty_midi
import pytest
import soundfile as sf
from typer.testing import CliRunner

from flavour.cli import app
from flavour.fixture import MELODY, write_dorian_phrase
from flavour.pipeline import stage_run

RUNNER = CliRunner()


def test_run_writes_every_artifact(tmp_path: Path):
    source = tmp_path / "dorian.wav"
    write_dorian_phrase(source)
    out = tmp_path / "runs" / "test"
    result = RUNNER.invoke(
        app,
        [
            "run",
            str(source),
            "--transform",
            "invert-bass",
            "--genre",
            "dnb",
            "--out",
            str(out),
        ],
    )
    assert result.exit_code == 0, result.output

    expected = [
        out / "run.json",
        out / "01_ingest" / "source.wav",
        out / "01_ingest" / "source.json",
        out / "02_extract" / "melody.mid",
        out / "02_extract" / "flavour.json",
        out / "03_transform" / "arrangement.mid",
        out / "03_transform" / "transform_notes.json",
        out / "04_render" / "beat.flac",
        out / "04_render" / "stems" / "kick.flac",
        out / "04_render" / "stems" / "snare.flac",
        out / "04_render" / "stems" / "hats.flac",
        out / "04_render" / "stems" / "bass.flac",
        out / "05_export" / "preview.mp4",
        out / "05_export" / "flavour.md",
        out / "05_export" / "piano_roll.png",
    ]
    missing = [str(path) for path in expected if not path.exists()]
    assert not missing, missing

    flavour = json.loads((out / "02_extract" / "flavour.json").read_text())
    assert flavour["key"] == "D"
    assert flavour["mode"] == "dorian"
    melody = pretty_midi.PrettyMIDI(str(out / "02_extract" / "melody.mid"))
    pitches = [note.pitch for note in melody.instruments[0].notes]
    assert pitches == [midi for midi, _beats in MELODY]
    notes = json.loads((out / "03_transform" / "transform_notes.json").read_text())
    assert notes["transform"] == "invert-bass"
    assert 30 <= notes["duration_sec"] <= 60
    assert notes["quantize"] == "1/16"
    assert notes["mappings"][1]["bass_note"] == "B1"
    assert all(28 <= item["bass_midi"] <= 52 for item in notes["mappings"])

    info = sf.info(out / "04_render" / "beat.flac")
    assert info.samplerate == 48000
    assert info.subtype == "PCM_24"
    audio, _sr = sf.read(out / "04_render" / "beat.flac")
    assert float(abs(audio).max()) < 1.0
    assert 30 <= info.duration <= 62

    lesson = (out / "05_export" / "flavour.md").read_text()
    assert "dorian" in lesson
    assert "172" in lesson

    probe = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(out / "05_export" / "preview.mp4"),
        ]
    )
    media = json.loads(probe)
    kinds = {stream["codec_type"] for stream in media["streams"]}
    assert "video" in kinds and "audio" in kinds
    video = next(stream for stream in media["streams"] if stream["codec_type"] == "video")
    assert int(video["width"]) == 1080
    assert int(video["height"]) == 1080
    assert float(media["format"]["duration"]) > 8

    again = RUNNER.invoke(app, ["extract", str(out)])
    assert again.exit_code == 0, again.output


def test_bad_aspect_is_rejected_at_once(tmp_path: Path):
    source = tmp_path / "dorian.wav"
    write_dorian_phrase(source)
    out = tmp_path / "run"
    with pytest.raises(ValueError, match="aspect must be 'square' or 'portrait'"):
        stage_run(str(source), out, aspect="4:5")
    assert not (out / "run.json").exists()
    assert not (out / "01_ingest").exists()


def test_bad_transform_is_rejected_at_once(tmp_path: Path):
    source = tmp_path / "dorian.wav"
    write_dorian_phrase(source)
    out = tmp_path / "run"
    with pytest.raises(ValueError, match="Unknown transform 'nope'"):
        stage_run(str(source), out, transform="nope")
    assert not (out / "run.json").exists()
    assert not (out / "01_ingest").exists()
