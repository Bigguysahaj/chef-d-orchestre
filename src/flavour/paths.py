"""Where each stage writes its artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from flavour.util import dump_json, load_json


@dataclass(frozen=True)
class RunPaths:
    root: Path

    def __post_init__(self) -> None:
        object.__setattr__(self, "root", Path(self.root))

    @property
    def run_json(self) -> Path:
        return self.root / "run.json"

    @property
    def ingest(self) -> Path:
        return self.root / "01_ingest"

    @property
    def extract(self) -> Path:
        return self.root / "02_extract"

    @property
    def transform(self) -> Path:
        return self.root / "03_transform"

    @property
    def render(self) -> Path:
        return self.root / "04_render"

    @property
    def export(self) -> Path:
        return self.root / "05_export"

    @property
    def source_wav(self) -> Path:
        return self.ingest / "source.wav"

    @property
    def source_json(self) -> Path:
        return self.ingest / "source.json"

    @property
    def lead_wav(self) -> Path:
        return self.ingest / "lead.wav"

    @property
    def melody_mid(self) -> Path:
        return self.extract / "melody.mid"

    @property
    def flavour_json(self) -> Path:
        return self.extract / "flavour.json"

    @property
    def arrangement_mid(self) -> Path:
        return self.transform / "arrangement.mid"

    @property
    def transform_json(self) -> Path:
        return self.transform / "transform_notes.json"

    @property
    def beat_flac(self) -> Path:
        return self.render / "beat.flac"

    @property
    def stems(self) -> Path:
        return self.render / "stems"

    @property
    def render_json(self) -> Path:
        return self.render / "render.json"

    @property
    def preview_mp4(self) -> Path:
        return self.export / "preview.mp4"

    @property
    def flavour_md(self) -> Path:
        return self.export / "flavour.md"

    @property
    def piano_roll_png(self) -> Path:
        return self.export / "piano_roll.png"

    def ensure_stage(self, folder: Path) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        return folder


def load_config(paths: RunPaths) -> dict:
    if paths.run_json.exists():
        return load_json(paths.run_json)
    return {}


def save_config(paths: RunPaths, updates: dict) -> dict:
    cfg = load_config(paths)
    cfg.update(updates)
    stages = list(cfg.get("stages") or [])
    new_stage = updates.get("stage")
    if new_stage and new_stage not in stages:
        stages.append(new_stage)
    cfg["stages"] = stages
    cfg.pop("stage", None)
    paths.root.mkdir(parents=True, exist_ok=True)
    dump_json(paths.run_json, cfg)
    return cfg


def require(path: Path, hint: str) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. {hint}")
