"""Ingest converts a local file and refuses stems when demucs is absent."""

import shutil
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf

from flavour.fixture import write_dorian_phrase
from flavour.ingest import choose_lead_stem, stage_ingest


def test_ingest_resamples_and_slices(tmp_path: Path):
    source = tmp_path / "phrase.wav"
    write_dorian_phrase(source)
    out = tmp_path / "run"
    meta = stage_ingest(str(source), out, start=0.3, duration=2.0)
    info = sf.info(out / "01_ingest" / "source.wav")
    assert info.samplerate == 48000
    assert info.channels == 2
    assert info.duration == 2.0 or abs(info.duration - 2.0) < 0.08
    assert meta["stems_used"] == ["mix"]
    assert meta["kind"] == "file"
    assert (out / "01_ingest" / "source.json").exists()


def test_second_url_replaces_the_first(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    served = tmp_path / "served"
    served.mkdir()
    sr = 16000
    for name, seconds in (("first", 3), ("second", 7)):
        t = np.arange(sr * seconds) / sr
        sf.write(served / f"{name}.wav", 0.4 * np.sin(2 * np.pi * 440 * t), sr)

    out = tmp_path / "run"
    handler = partial(SimpleHTTPRequestHandler, directory=str(served))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_port}"
            stage_ingest(f"{base}/first.wav", out)
            first = sf.info(out / "01_ingest" / "source.wav").duration
            meta = stage_ingest(f"{base}/second.wav", out)
        finally:
            server.shutdown()

    assert abs(first - 3.0) < 0.1
    assert meta["input"] == f"{base}/second.wav"
    second = sf.info(out / "01_ingest" / "source.wav").duration
    assert abs(second - 7.0) < 0.1


def test_stems_flag_explains_a_missing_demucs(tmp_path: Path, monkeypatch):
    source = tmp_path / "phrase.wav"
    write_dorian_phrase(source)
    real_which = shutil.which

    def which(name: str):
        if name == "demucs":
            return None
        return real_which(name)

    monkeypatch.setattr("flavour.ingest.shutil.which", which)
    try:
        stage_ingest(str(source), tmp_path / "run", stems=True)
    except RuntimeError as exc:
        assert "demucs" in str(exc)
    else:
        raise AssertionError("missing demucs should fail the stems path")


def test_lead_picker_prefers_a_pitched_stem():
    sr = 16000
    t = np.arange(sr) / sr
    sine = 0.4 * np.sin(2 * np.pi * 440 * t)
    noise = np.random.default_rng(0).standard_normal(sr) * 0.2
    chosen = choose_lead_stem({"vocals": sine, "other": noise, "drums": noise}, sr)
    assert chosen == "vocals"
