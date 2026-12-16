"""Numpy one-shot drums, sub + detuned Reese, and a small mix chain.

Drums are synthesized. There is no General MIDI soundfont. The Reese is two
band-limited saws detuned by ±12 cents sitting on a sine sub. A moving
one-pole-per-block low-pass, light tanh saturation, kick sidechain, a short
reverb send, and a -1 dB limiter finish the master.
"""

from __future__ import annotations

import numpy as np

from flavour.notes import Note

SR = 48000
TAIL_SEC = 0.7
CEILING = 10 ** (-1.0 / 20.0)

_SAMPLES: dict[tuple[str, int], np.ndarray] = {}


def synthesize(
    bass_notes: list[Note],
    drum_notes: list[Note],
    bpm: float,
    duration_sec: float,
    sr: int = SR,
) -> dict[str, np.ndarray]:
    """Return stereo stems and a limited master, each shaped (frames, 2)."""
    n = int(round((duration_sec + TAIL_SEC) * sr))
    kick = np.zeros(n, dtype=np.float64)
    snare = np.zeros(n, dtype=np.float64)
    hats = np.zeros(n, dtype=np.float64)
    bass = np.zeros(n, dtype=np.float64)

    for note in drum_notes:
        kind = _drum_kind(note.midi)
        sample = _one_shot(kind, sr)
        target = {"kick": kick, "snare": snare, "hat": hats, "open-hat": hats}[kind]
        gain = (note.velocity / 127.0) * (0.55 if kind == "open-hat" else 1.0)
        _place(target, sample, note.start, sr, gain)

    for note in bass_notes:
        sample = _bass_note(note.midi, note.duration, note.velocity, sr)
        _place(bass, sample, note.start, sr, 0.85)

    bass = moving_lowpass(bass, sr, bpm)
    bass = saturate(bass, drive=1.4)
    bass = sidechain(bass, kick, sr)

    send = snare * 0.5 + hats * 0.35
    wet = _reverb(send, sr)
    if len(wet) < n:
        wet = np.pad(wet, (0, n - len(wet)))
    wet = wet[:n]

    kick_b = kick * 1.05
    snare_b = snare * 0.68
    hat_b = hats * 0.3
    bass_b = bass * 0.78
    delayed = np.zeros_like(hat_b)
    delay = 14
    if n > delay:
        delayed[delay:] = hat_b[:-delay] * 0.85

    left = kick_b + snare_b + hat_b + bass_b + wet * 0.18
    right = kick_b + snare_b + delayed + bass_b + wet * 0.18
    mix = np.column_stack([left, right])
    mix = _highpass(mix, sr, 28.0)
    mix = _limit(mix, sr)
    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    if peak > CEILING:
        mix *= CEILING / peak
    _fade(mix, sr, fade_in=0.008, fade_out=0.04)

    stems = {
        "kick": _audition(kick_b),
        "snare": _audition(snare_b),
        "hats": _audition(np.column_stack([hat_b, delayed if delayed.any() else hat_b])),
        "bass": _audition(bass_b),
        "mix": mix,
    }
    return stems


def one_shot(kind: str, sr: int = SR) -> np.ndarray:
    return _one_shot(kind, sr)


def moving_lowpass(audio: np.ndarray, sr: int, bpm: float) -> np.ndarray:
    """Low-pass whose cutoff opens and closes over two bars.

    Each block is filtered on its own (stable) and crossfaded with the next,
    so the cutoff can move without retuning a live recurrence.
    """
    from scipy.signal import butter, sosfilt

    n = len(audio)
    if n == 0:
        return audio
    period = max(8.0 * 60.0 / max(bpm, 1.0), 0.25)
    t = np.arange(n) / sr
    lfo = 0.5 - 0.5 * np.cos(2 * np.pi * t / period)
    cutoff = 300.0 + lfo * 1800.0
    hop = 4096
    fade = 256
    mixed = np.zeros(n, dtype=np.float64)
    for start in range(0, n, hop):
        end = min(n, start + hop + fade)
        fc = float(np.clip(cutoff[start], 120.0, sr * 0.45))
        sos = butter(2, fc, btype="low", fs=sr, output="sos")
        segment = sosfilt(sos, audio[start:end])
        env = np.ones(end - start, dtype=np.float64)
        if start > 0:
            nfade = min(fade, end - start)
            env[:nfade] = np.linspace(0.0, 1.0, nfade)
        if end < n:
            nfade = min(fade, end - start)
            env[-nfade:] = np.minimum(env[-nfade:], np.linspace(1.0, 0.0, nfade))
        mixed[start:end] += segment * env
    if not np.isfinite(mixed).all():
        sos = butter(2, 1200.0, btype="low", fs=sr, output="sos")
        return sosfilt(sos, audio)
    return mixed


def saturate(audio: np.ndarray, drive: float = 1.4) -> np.ndarray:
    return np.tanh(audio * drive) / np.tanh(drive)


def sidechain(
    bass: np.ndarray,
    kick: np.ndarray,
    sr: int,
    depth: float = 0.7,
    release_ms: float = 130.0,
) -> np.ndarray:
    n = min(len(bass), len(kick))
    if n == 0:
        return bass
    kernel_n = max(8, int(release_ms / 1000.0 * sr))
    kernel = np.exp(-np.linspace(0.0, 5.0, kernel_n))
    envelope = np.convolve(np.abs(kick[:n]), kernel, mode="full")[:n]
    peak = float(np.max(envelope))
    if peak < 1e-8:
        return bass
    envelope /= peak
    gain = np.clip(1.0 - depth * envelope, 1.0 - depth, 1.0)
    ducked = bass.copy()
    ducked[:n] *= gain
    return ducked


def _bass_note(midi: int, duration: float, velocity: int, sr: int) -> np.ndarray:
    freq = 440.0 * 2.0 ** ((int(midi) - 69) / 12.0)
    n = max(1, int((duration + 0.02) * sr))
    t = np.arange(n, dtype=np.float64) / sr
    sub = np.sin(2 * np.pi * freq * t)
    saw_a = _saw(freq * 2.0 ** (-12.0 / 1200.0), n, sr)
    saw_b = _saw(freq * 2.0 ** (12.0 / 1200.0), n, sr)
    reese = 0.5 * (saw_a + saw_b)
    env = _adsr(n, sr, attack=0.005, decay=0.06, sustain=0.82, release=0.018)
    signal = (0.82 * sub + 0.5 * reese) * env
    return signal * (velocity / 127.0)


def _saw(freq: float, n: int, sr: int, harmonics: int = 16) -> np.ndarray:
    if n <= 0 or freq <= 0:
        return np.zeros(max(n, 0), dtype=np.float64)
    t = np.arange(n, dtype=np.float64) / sr
    signal = np.zeros(n, dtype=np.float64)
    kmax = max(1, min(harmonics, int((sr * 0.45) / freq)))
    for k in range(1, kmax + 1):
        signal += np.sin(2 * np.pi * freq * k * t) / k
    peak = float(np.max(np.abs(signal))) or 1.0
    return signal / peak


def _adsr(n: int, sr: int, attack: float, decay: float, sustain: float, release: float) -> np.ndarray:
    env = np.full(n, sustain, dtype=np.float64)
    a = min(n, max(1, int(attack * sr)))
    d = min(n - a, max(1, int(decay * sr)))
    r = min(n, max(1, int(release * sr)))
    env[:a] = np.linspace(0.0, 1.0, a, endpoint=False)
    if d:
        env[a : a + d] = np.linspace(1.0, sustain, d, endpoint=False)
    env[-r:] *= np.linspace(1.0, 0.0, r, endpoint=False)
    return env


def _one_shot(kind: str, sr: int) -> np.ndarray:
    key = (kind, sr)
    if key not in _SAMPLES:
        if kind == "kick":
            _SAMPLES[key] = _make_kick(sr)
        elif kind == "snare":
            _SAMPLES[key] = _make_snare(sr)
        elif kind == "open-hat":
            _SAMPLES[key] = _make_hat(sr, open_hat=True)
        else:
            _SAMPLES[key] = _make_hat(sr, open_hat=False)
    return _SAMPLES[key]


def _make_kick(sr: int) -> np.ndarray:
    n = int(0.34 * sr)
    t = np.arange(n) / sr
    freq = 40.0 + 155.0 * np.exp(-t * 22.0)
    phase = 2 * np.pi * np.cumsum(freq) / sr
    body = np.sin(phase) * np.exp(-t * 6.2)
    click_n = int(0.003 * sr)
    click = np.zeros(n)
    noise = np.random.default_rng(7).standard_normal(click_n)
    click[:click_n] = noise * np.hanning(click_n * 2)[:click_n]
    signal = 0.95 * body + 0.22 * click
    return _normalize(_fade_1d(signal, sr, 0.001, 0.012))


def _make_snare(sr: int) -> np.ndarray:
    n = int(0.22 * sr)
    t = np.arange(n) / sr
    noise = np.random.default_rng(11).standard_normal(n)
    high = np.diff(noise, prepend=0.0)
    high = np.diff(high, prepend=0.0)
    body = np.sin(2 * np.pi * 196.0 * t) * np.exp(-t * 26.0)
    snap = np.sin(2 * np.pi * 320.0 * t) * np.exp(-t * 42.0)
    signal = 0.72 * high * np.exp(-t * 18.0) + 0.42 * body + 0.18 * snap
    return _normalize(_fade_1d(signal, sr, 0.001, 0.01))


def _make_hat(sr: int, open_hat: bool) -> np.ndarray:
    dur = 0.16 if open_hat else 0.04
    n = int(dur * sr)
    t = np.arange(n) / sr
    rng = np.random.default_rng(23 if open_hat else 19)
    noise = rng.standard_normal(n)
    high = noise
    for _ in range(3):
        high = np.diff(high, prepend=0.0)
    decay = 14.0 if open_hat else 70.0
    env = np.exp(-t * decay)
    metal = np.zeros(n)
    for freq, amp in ((6400.0, 0.35), (8600.0, 0.28), (10900.0, 0.22), (13200.0, 0.16)):
        metal += amp * np.sin(2 * np.pi * freq * t)
    signal = (0.75 * high + 0.3 * metal) * env
    return _normalize(_fade_1d(signal, sr, 0.0006, 0.004))


def _drum_kind(midi: int) -> str:
    if midi == 46:
        return "open-hat"
    if midi in {42, 44}:
        return "hat"
    if midi in {38, 40}:
        return "snare"
    if midi in {35, 36}:
        return "kick"
    if midi >= 42:
        return "hat"
    if midi >= 37:
        return "snare"
    return "kick"


def _place(buffer: np.ndarray, sample: np.ndarray, start_sec: float, sr: int, gain: float) -> None:
    if gain == 0 or len(sample) == 0:
        return
    index = int(round(start_sec * sr))
    if index >= len(buffer):
        return
    if index < 0:
        sample = sample[-index:]
        index = 0
    end = min(len(buffer), index + len(sample))
    buffer[index:end] += sample[: end - index] * gain


def _reverb(mono: np.ndarray, sr: int) -> np.ndarray:
    try:
        import pedalboard

        effect = pedalboard.Reverb(
            room_size=0.28, damping=0.55, wet_level=1.0, dry_level=0.0, width=0.85
        )
        return _effect_mono(effect, mono, sr)
    except Exception:
        kernel = np.exp(-np.linspace(0.0, 6.0, int(0.25 * sr)))
        wet = np.convolve(mono, kernel, mode="full")[: len(mono)]
        peak = float(np.max(np.abs(wet))) or 1.0
        return wet / peak * (float(np.max(np.abs(mono))) or 1.0)


def _highpass(stereo: np.ndarray, sr: int, cutoff: float) -> np.ndarray:
    try:
        import pedalboard

        effect = pedalboard.HighpassFilter(cutoff_frequency_hz=cutoff)
        return _effect_stereo(effect, stereo, sr)
    except Exception:
        from scipy.signal import butter, sosfilt

        sos = butter(2, cutoff, btype="high", fs=sr, output="sos")
        return np.column_stack([sosfilt(sos, stereo[:, 0]), sosfilt(sos, stereo[:, 1])])


def _limit(stereo: np.ndarray, sr: int) -> np.ndarray:
    try:
        import pedalboard

        effect = pedalboard.Limiter(threshold_db=-1.0, release_ms=80.0)
        return _effect_stereo(effect, stereo, sr)
    except Exception:
        peak = float(np.max(np.abs(stereo))) or 1.0
        if peak > CEILING:
            return stereo * (CEILING / peak)
        return stereo


def _fit_rows(audio: np.ndarray, n: int, channels: int) -> np.ndarray:
    if len(audio) < n:
        pad = np.zeros((n - len(audio), channels), dtype=np.float64)
        return np.vstack([audio, pad])
    return audio[:n]


def _effect_mono(effect, audio: np.ndarray, sr: int) -> np.ndarray:
    incoming = np.ascontiguousarray(audio, dtype=np.float32)[np.newaxis, :]
    out = np.asarray(effect(incoming, sr), dtype=np.float64)
    if out.ndim == 1:
        mono = out
    else:
        mono = out[0]
    if len(mono) < len(audio):
        mono = np.pad(mono, (0, len(audio) - len(mono)))
    return mono[: len(audio)]


def _effect_stereo(effect, stereo: np.ndarray, sr: int) -> np.ndarray:
    incoming = np.ascontiguousarray(stereo.T, dtype=np.float32)
    out = np.asarray(effect(incoming, sr), dtype=np.float64)
    if out.ndim == 1:
        rendered = np.column_stack([out, out])
    elif out.shape[0] == 2:
        rendered = out.T
    else:
        rendered = out
    if rendered.ndim == 1:
        rendered = np.column_stack([rendered, rendered])
    return _fit_rows(rendered, len(stereo), 2)


def _audition(audio: np.ndarray) -> np.ndarray:
    if audio.ndim == 1:
        stereo = np.column_stack([audio, audio])
    else:
        stereo = audio
    peak = float(np.max(np.abs(stereo))) or 1.0
    if peak > CEILING:
        stereo = stereo * (CEILING / peak)
    return stereo


def _normalize(audio: np.ndarray) -> np.ndarray:
    peak = float(np.max(np.abs(audio))) or 1.0
    return audio / peak


def _fade_1d(audio: np.ndarray, sr: int, fade_in: float, fade_out: float) -> np.ndarray:
    out = audio.copy()
    a = min(len(out), max(1, int(fade_in * sr)))
    b = min(len(out), max(1, int(fade_out * sr)))
    out[:a] *= np.linspace(0.0, 1.0, a)
    out[-b:] *= np.linspace(1.0, 0.0, b)
    return out


def _fade(stereo: np.ndarray, sr: int, fade_in: float, fade_out: float) -> None:
    a = min(len(stereo), max(1, int(fade_in * sr)))
    b = min(len(stereo), max(1, int(fade_out * sr)))
    stereo[:a] *= np.linspace(0.0, 1.0, a)[:, None]
    stereo[-b:] *= np.linspace(1.0, 0.0, b)[:, None]
