"""Stage 01. URL or file in, 48 kHz WAV out. Demucs is optional."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from flavour.paths import RunPaths, save_config
from flavour.util import dump_json, run_cmd


def is_url(source: str) -> bool:
    return source.startswith("http://") or source.startswith("https://")


def stage_ingest(
    source: str,
    out: Path,
    *,
    start: float | None = None,
    duration: float | None = None,
    stems: bool = False,
) -> dict:
    paths = RunPaths(out)
    paths.ensure_stage(paths.ingest)
    if is_url(source):
        local = _download(source, paths.ingest / "download")
        kind = "url"
    else:
        local = Path(source).expanduser().resolve()
        if not local.is_file():
            raise FileNotFoundError(f"No such audio file: {local}")
        kind = "file"

    _ffmpeg_to_wav(local, paths.source_wav, start=start, duration=duration)
    analysis = paths.source_wav
    stems_used = ["mix"]
    lead_stem = None
    if stems:
        lead_stem = separate_stems(paths.source_wav, paths.ingest)
        analysis = paths.lead_wav
        stems_used = [lead_stem]

    info = sf.info(str(paths.source_wav))
    meta = {
        "input": source,
        "kind": kind,
        "sample_rate": int(info.samplerate),
        "channels": int(info.channels),
        "duration_sec": round(float(info.duration), 4),
        "start_sec": None if start is None else float(start),
        "slice_duration_sec": None if duration is None else float(duration),
        "analysis_wav": str(analysis.relative_to(paths.root)),
        "stems_used": stems_used,
        "lead_stem": lead_stem,
    }
    dump_json(paths.source_json, meta)
    save_config(
        paths,
        {
            "stage": "ingest",
            "source": source,
            "start": start,
            "duration": duration,
            "stems": stems,
        },
    )
    return meta


def separate_stems(wav_path: Path, ingest_dir: Path) -> str:
    """Run htdemucs and copy the most melodic stem to ``lead.wav``. Returns its name."""
    if shutil.which("demucs") is None:
        raise RuntimeError(
            "demucs is not installed, so --stems cannot run. "
            "Install it with: pip install 'flavour-engine[stems]'"
        )
    out_dir = ingest_dir / "demucs"
    run_cmd(["demucs", "-n", "htdemucs", "-o", str(out_dir), str(wav_path)])
    stem_dir = _find_stem_dir(out_dir, wav_path.stem)
    arrays: dict[str, np.ndarray] = {}
    sample_rate = 44100
    for name in ("vocals", "other", "bass", "drums"):
        path = stem_dir / f"{name}.wav"
        if not path.exists():
            continue
        audio, sample_rate = sf.read(path, always_2d=True)
        arrays[name] = audio.mean(axis=1)
    chosen = choose_lead_stem(arrays, int(sample_rate))
    _ffmpeg_to_wav(stem_dir / f"{chosen}.wav", ingest_dir / "lead.wav", start=None, duration=None)
    return chosen


def choose_lead_stem(stems: dict[str, np.ndarray], sr: int) -> str:
    """Pick the non-drum stem with the most pitched energy in the melody band."""
    best_name = None
    best_score = -1.0
    for name, audio in stems.items():
        if name == "drums" or len(audio) == 0:
            continue
        score = melodic_score(audio, sr)
        if score > best_score:
            best_score = score
            best_name = name
    if best_name is None:
        raise RuntimeError("Demucs produced no non-drum stem to transcribe.")
    return best_name


def melodic_score(audio: np.ndarray, sr: int) -> float:
    n = min(len(audio), max(1, sr * 8))
    windowed = audio[:n] * np.hanning(n)
    spectrum = np.abs(np.fft.rfft(windowed))
    freqs = np.fft.rfftfreq(n, 1.0 / sr)
    total = float(spectrum.sum()) + 1e-9
    band = float(spectrum[(freqs >= 150) & (freqs <= 2000)].sum())
    power = spectrum**2 + 1e-12
    flatness = float(np.exp(np.mean(np.log(power))) / np.mean(power))
    return (band / total) * (1.0 - min(flatness, 1.0))


def _find_stem_dir(out_dir: Path, track_stem: str) -> Path:
    direct = out_dir / "htdemucs" / track_stem
    if direct.is_dir():
        return direct
    found = list(out_dir.rglob("vocals.wav"))
    if not found:
        raise RuntimeError(f"demucs wrote no vocals.wav under {out_dir}.")
    return found[0].parent


def _yt_dlp_command(url: str, template: Path) -> list[str]:
    """yt-dlp argv. YouTube's extractor wants a JS runtime; use node when it is installed."""
    cmd = [sys.executable, "-m", "yt_dlp", "--no-playlist"]
    node = shutil.which("node")
    if node:
        cmd += ["--js-runtimes", f"node:{node}"]
    cmd += ["-x", "--audio-format", "wav", "-o", str(template), url]
    return cmd


def _download(url: str, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    # yt-dlp skips a name that already exists, so an earlier song would be kept.
    for old in folder.glob("download.*"):
        if old.is_file():
            old.unlink()
    run_cmd(_yt_dlp_command(url, folder / "download.%(ext)s"))
    wavs = sorted(folder.glob("download.wav"))
    if wavs:
        return wavs[0]
    others = sorted(path for path in folder.glob("download.*") if path.is_file())
    if not others:
        raise RuntimeError(f"yt-dlp did not produce a file for {url}.")
    return others[0]


def _ffmpeg_to_wav(
    src: Path,
    dest: Path,
    *,
    start: float | None,
    duration: float | None,
) -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is required and was not found on PATH.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-i", str(src)]
    if start is not None:
        cmd += ["-ss", str(start)]
    if duration is not None:
        cmd += ["-t", str(duration)]
    cmd += ["-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(dest)]
    run_cmd(cmd)
