"""The master is 24-bit / 48 kHz FLAC and does not clip."""

from pathlib import Path

import numpy as np
import soundfile as sf

from flavour.drums import build_drum_notes
from flavour.notes import Note
from flavour.render import write_flac
from flavour.synth import SR, one_shot, synthesize


def _low_fraction(audio: np.ndarray, sr: int) -> float:
    spectrum = np.abs(np.fft.rfft(audio))
    freqs = np.fft.rfftfreq(len(audio), 1.0 / sr)
    total = float(spectrum.sum()) + 1e-9
    return float(spectrum[freqs < 150].sum()) / total


def test_kick_carries_more_low_end_than_the_hat():
    kick = one_shot("kick", SR)
    hat = one_shot("hat", SR)
    assert _low_fraction(kick, SR) > _low_fraction(hat, SR)


def test_flac_is_24_bit_48k_and_does_not_clip(tmp_path: Path):
    bass = [Note(0.0, 1.4, 38, 110), Note(1.4, 1.0, 35, 100)]
    drums = build_drum_notes(2, bpm=172, seed=172)
    rendered = synthesize(bass, drums, bpm=172, duration_sec=60 / 172 * 8)
    path = tmp_path / "beat.flac"
    write_flac(path, rendered["mix"], SR)
    info = sf.info(path)
    assert info.samplerate == 48000
    assert info.subtype == "PCM_24"
    assert info.channels == 2
    audio, sr = sf.read(path, always_2d=True)
    assert sr == 48000
    assert np.isfinite(audio).all()
    peak_db = 20.0 * np.log10(float(np.max(np.abs(audio))) + 1e-12)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(audio**2))) + 1e-12)
    assert peak_db <= -0.9
    assert rms_db > -30
    for name in ("kick", "snare", "hats", "bass"):
        stem = tmp_path / f"{name}.flac"
        write_flac(stem, rendered[name], SR)
        stem_audio, stem_sr = sf.read(stem)
        assert stem_sr == 48000
        assert sf.info(stem).subtype == "PCM_24"
        assert np.max(np.abs(stem_audio)) <= 10 ** (-0.9 / 20)


def test_sidechain_ducks_the_bass_after_the_kick():
    bass = [Note(0.0, 1.6, 40, 112)]
    drums = build_drum_notes(1, bpm=172, seed=172)
    rendered = synthesize(bass, drums, bpm=172, duration_sec=1.5)
    mono = rendered["bass"][:, 0]
    early = mono[int(0.012 * SR) : int(0.04 * SR)]
    later = mono[int(0.22 * SR) : int(0.32 * SR)]
    early_rms = float(np.sqrt(np.mean(early**2)))
    later_rms = float(np.sqrt(np.mean(later**2)))
    assert later_rms > early_rms
