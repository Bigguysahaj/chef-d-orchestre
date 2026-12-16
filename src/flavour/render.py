"""Stage 04. Arrangement MIDI to 24-bit / 48 kHz FLAC, plus stems."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from flavour.midiio import read_notes
from flavour.paths import RunPaths, require, save_config
from flavour.synth import SR, synthesize
from flavour.util import dump_json, load_json


def stage_render(out: Path) -> dict:
    paths = RunPaths(out)
    require(paths.arrangement_mid, "Run `flavour transform` first.")
    require(paths.transform_json, "Run `flavour transform` first.")
    document = load_json(paths.transform_json)
    bass = read_notes(paths.arrangement_mid, drums=False)
    drums = read_notes(paths.arrangement_mid, drums=True)
    rendered = synthesize(
        bass,
        drums,
        bpm=float(document.get("target_tempo_bpm", 172)),
        duration_sec=float(document["duration_sec"]),
        sr=SR,
    )
    paths.ensure_stage(paths.stems)
    write_flac(paths.beat_flac, rendered["mix"], SR)
    for name in ("kick", "snare", "hats", "bass"):
        write_flac(paths.stems / f"{name}.flac", rendered[name], SR)
    mix = rendered["mix"]
    peak = float(np.max(np.abs(mix))) if mix.size else 0.0
    rms = float(np.sqrt(np.mean(mix**2))) if mix.size else 0.0
    info = {
        "sample_rate": SR,
        "subtype": "PCM_24",
        "channels": 2,
        "duration_sec": round(len(mix) / SR, 4),
        "musical_duration_sec": document["duration_sec"],
        "peak_db": round(20.0 * np.log10(peak + 1e-12), 3),
        "rms_db": round(20.0 * np.log10(rms + 1e-12), 3),
        "limiter_threshold_db": -1.0,
        "stems": ["kick.flac", "snare.flac", "hats.flac", "bass.flac"],
    }
    dump_json(paths.render_json, info)
    save_config(paths, {"stage": "render"})
    return info


def write_flac(path: Path, audio: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = np.asarray(audio, dtype=np.float64)
    if data.ndim == 1:
        data = data[:, None]
    sf.write(path, np.clip(data, -1.0, 1.0), sr, subtype="PCM_24", format="FLAC")
