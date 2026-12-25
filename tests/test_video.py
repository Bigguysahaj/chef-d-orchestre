"""Seven-part listening preview. All sources are synthesized in this test."""

from fractions import Fraction
import json
import subprocess

import numpy as np
import pytest
import soundfile as sf
from typer.testing import CliRunner

from flavour import video
from flavour.cli import app
from flavour.fixture import render_audio, write_dorian_phrase
from flavour.notes import Note
from flavour.synth import SR


ORDER = ("original", "midi", "bass", "drums", "full", "a", "b")
TITLES = (
    "Original melody", "Transcribed MIDI", "Inverted bass", "Drums",
    "Full rebuild", "A/B · original", "A/B · rebuild",
)


@pytest.mark.parametrize("last", [9217, 11001, 12500])
def test_timeline_sample_boundaries(last):
    lengths = [8021, 12007, 14243, 16117, 23513, 8021, last]
    pieces = [(name, np.ones((n, 2))) for name, n in zip(ORDER, lengths)]
    audio, sections, frames = video._timeline(pieces)

    assert tuple(s["kind"] for s in sections) == ORDER
    cursor = 0
    for section, n in zip(sections, lengths):
        assert section["start"] == cursor / SR
        assert video._section_at(sections, cursor / SR) is section
        cursor += n
        assert section["end"] == cursor / SR
        assert video._section_at(sections, (cursor - 1) / SR) is section
    assert cursor == len(audio)
    assert abs(frames / video.FPS - cursor / SR) <= 0.5 / video.FPS + 1e-12
    assert not audio[-1].any()  # B keeps its entire fade


# A4 uses the actual pluck renderer. Its harmonics do not collide with the probes.
TONES = {"original": 220, "midi": 440, "bass": 110, "kick": 90,
         "snare": 660, "hats": 1550, "full": 990}
EXPECTED = ({"original"}, {"midi"}, {"bass"}, {"kick", "snare", "hats"},
            {"full"}, {"original"}, {"full"})


def _check_tones(chunks):
    for section, samples, expected in zip(ORDER, chunks, EXPECTED, strict=True):
        # A 400 ms slice safely inside each section gives exact bins for all probes.
        middle = samples[SR // 10:SR // 2]
        spectrum = np.abs(np.fft.rfft(middle * np.hanning(len(middle))))
        powers = {key: spectrum[round(freq * len(middle) / SR)] for key, freq in TONES.items()}
        assert spectrum.max() > 1
        for name, value in powers.items():
            relative = value / spectrum.max()
            if name in expected:
                assert relative > 0.5, (section, name, relative)
            else:
                assert relative < 0.005, (section, name, relative)


def test_soundtrack_seven_sources_and_ab_order(tmp_path, monkeypatch):
    t = np.arange(3 * SR) / SR
    for name, frequency in TONES.items():
        if name != "midi":
            file = "source.wav" if name == "original" else f"{name}.flac"
            sf.write(tmp_path / file, 0.2 * np.sin(2 * np.pi * frequency * t), SR)

    captured = []

    def inspect(path, audio, frames, width, height, sections, *args):
        assert tuple(s["kind"] for s in sections) == ORDER
        assert [round((s["end"] - s["start"]) * SR) for s in sections] == [
            50400, 50400, 48000, 48000, 96000, 50400, 48000,
        ]
        for s in sections:
            captured.append(audio[round(s["start"] * SR):round(s["end"] * SR)])

    monkeypatch.setattr(video, "_encode", inspect)
    monkeypatch.setattr(video, "write_piano_roll", lambda *args: None)
    video.render_video(
        source_wav=tmp_path / "source.wav", melody=[Note(0, 1, 69)],
        beat_flac=tmp_path / "full.flac", stem_dir=tmp_path,
        transform={"source_tempo_bpm": 120, "target_tempo_bpm": 120,
                   "phrase_beats": 2, "mappings": []},
        flavour={"key": "A", "mode": "minor"},
        out_mp4=tmp_path / "preview.mp4", piano_png=tmp_path / "roll.png",
    )
    assert len(captured) == 7
    np.testing.assert_array_equal(captured[0], captured[5])
    for channel in (0, 1):
        chunks = [part[:, channel] for part in captured]
        _check_tones(chunks)
        with pytest.raises(AssertionError):
            _check_tones([*chunks[:5], chunks[6], chunks[5]])


def _probe_clip(path, height, frames, expected, sections):
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-of", "json", "-show_streams", str(path),
    ]))
    tracks = {s["codec_type"]: s for s in info["streams"]}
    picture, sound = tracks["video"], tracks["audio"]
    assert (picture["width"], picture["height"]) == (1080, height)
    assert Fraction(picture["avg_frame_rate"]) == 10
    assert int(picture["nb_frames"]) == frames
    assert abs(float(picture["duration"]) - float(sound["duration"])) <= 0.1
    assert abs(float(picture["duration"]) - len(expected) / SR) <= 0.05 + 1e-9
    assert int(sound["sample_rate"]) == SR and int(sound["channels"]) == 2
    # Decode both streams, then compare AAC across each transition, including the lead-in.
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path),
                    "-map", "0:v", "-f", "null", "-"], check=True)
    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-xerror", "-i", str(path),
                                   "-map", "0:a", "-f", "f32le", "-"])
    decoded = np.frombuffer(pcm, dtype="<f4").reshape(-1, 2)
    assert abs(len(decoded) - len(expected)) <= 1024
    for section in sections:
        i = round(section["start"] * SR)
        window = slice(max(0, i - SR // 4), i + SR // 4)
        ref = expected[window].ravel()
        actual = decoded[window].ravel()
        assert np.corrcoef(ref, actual)[0, 1] > 0.95, section["kind"]


def test_export_caption_transitions_and_decodable_streams(tmp_path, monkeypatch):
    runner = CliRunner()
    source = write_dorian_phrase(tmp_path / "dorian.wav")
    out = tmp_path / "fixture"
    draw, encode = video._draw_frame, video._encode
    labels = []
    captured = {}

    def observe_frame(width, height, caption, *args):
        labels.append(caption)
        return draw(width, height, caption, *args)

    def observe_audio(path, samples, frames, width, height, sections, *args):
        captured.update(expected=samples, frames=frames, sections=sections)
        return encode(path, samples, frames, width, height, sections, *args)

    monkeypatch.setattr(video, "_draw_frame", observe_frame)
    monkeypatch.setattr(video, "_encode", observe_audio)
    for aspect, height in (("square", 1080), ("portrait", 1350)):
        labels.clear()
        captured.clear()
        args = ["run", str(source), "--out", str(out)] if aspect == "square" else ["export", str(out)]
        result = runner.invoke(app, [*args, "--aspect", aspect])
        assert result.exit_code == 0, result.output
        assert len(labels) == captured["frames"]
        sections = captured["sections"]
        assert tuple(s["kind"] for s in sections) == ORDER
        assert labels[0] == TITLES[0] and labels[-1] == TITLES[-1]
        for i, section in enumerate(sections[1:], start=1):
            # First frame at or after the sample boundary, computed in integers.
            sample = round(section["start"] * SR)
            frame = (sample * 10 + SR - 1) // SR
            assert labels[frame - 1:frame + 1] == [TITLES[i-1], TITLES[i]]
            assert 0 <= frame * SR - sample * 10 < SR
        _probe_clip(out / "05_export" / "preview.mp4", height, **captured)


@pytest.mark.parametrize("kind, melody, bass", [
    ("original", True, False), ("midi", True, False), ("bass", False, True),
    ("drums", False, False), ("full", True, True), ("a", True, False), ("b", True, True),
])
def test_panels_light_only_for_audible_parts(kind, melody, bass):
    mappings = [{"start_beat": 0, "duration_beats": 1, "original_midi": 62, "bass_midi": 38}]
    image = video._draw_frame(1080, 1080, "", "", 0, 4, mappings, kind, 0)
    # Skip the header, whose progress dots share the melody colour.
    colours = {c for _, c in image.crop((0, 230, 1080, 1080)).getcolors(1 << 20)}
    assert ((0xFF, 0xB7, 0x03) in colours) is melody
    assert ((0x2E, 0xE6, 0xA6) in colours) is bass


def _check_sections_align_after_silence(seconds, tmp_path, monkeypatch):
    source = tmp_path / "late.wav"
    phrase = render_audio()
    sf.write(source, np.concatenate([np.zeros(int(seconds * SR)), phrase]), SR)
    onsets = {}

    def inspect(path, audio, frames, width, height, sections, *args):
        for s in sections:
            part = np.abs(audio[round(s["start"] * SR):round(s["end"] * SR), 0])
            onsets[s["kind"]] = np.argmax(part > 0.1 * part.max()) / SR

    monkeypatch.setattr(video, "_encode", inspect)
    monkeypatch.setattr(video, "write_piano_roll", lambda *args: None)
    result = CliRunner().invoke(app, ["run", str(source), "--out", str(tmp_path / "late")])
    assert result.exit_code == 0, result.output
    assert abs(onsets["original"] - onsets["midi"]) <= 0.03


def test_leading_silence_keeps_original_and_midi_aligned(tmp_path, monkeypatch):
    _check_sections_align_after_silence(0.225, tmp_path, monkeypatch)


def test_short_leading_silence_keeps_original_and_midi_aligned(tmp_path, monkeypatch):
    _check_sections_align_after_silence(0.075, tmp_path, monkeypatch)
