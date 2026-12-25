"""Run the five stages, or any one of them, against a run directory."""

from __future__ import annotations

from pathlib import Path

import flavour.transforms  # noqa: F401  (registers invert-bass)
from flavour.explain import render_markdown
from flavour.extract import stage_extract
from flavour.ingest import stage_ingest
from flavour.midiio import read_notes, write_arrangement
from flavour.paths import RunPaths, load_config, require, save_config
from flavour.render import stage_render
from flavour.theory import check_pivot
from flavour.transforms.invert_bass import check_genre
from flavour.transforms.registry import get
from flavour.util import dump_json, load_json
from flavour.video import check_aspect, render_video


def stage_transform(
    out: Path,
    *,
    transform: str | None = None,
    genre: str | None = None,
    pivot: str | None = None,
) -> dict:
    paths = RunPaths(out)
    require(paths.flavour_json, "Run `flavour extract` first.")
    require(paths.melody_mid, "Run `flavour extract` first.")
    cfg = load_config(paths)
    transform = transform or cfg.get("transform") or "invert-bass"
    genre = genre or cfg.get("genre") or "dnb"
    pivot = pivot or cfg.get("pivot") or "first"
    check_pivot(pivot)
    flavour = load_json(paths.flavour_json)
    melody = read_notes(paths.melody_mid, drums=False)
    if melody:  # beat 0 is the first note, not the start of the file
        lead = melody[0].start
        melody = [note.shifted(-lead) for note in melody]
    result = get(transform)(melody, flavour, pivot=pivot, genre=genre)
    paths.ensure_stage(paths.transform)
    write_arrangement(
        paths.arrangement_mid,
        result["bass_notes"],
        result["drum_notes"],
        float(result["document"]["target_tempo_bpm"]),
    )
    dump_json(paths.transform_json, result["document"])
    save_config(
        paths,
        {"stage": "transform", "transform": transform, "genre": genre, "pivot": pivot},
    )
    return result["document"]


def stage_export(out: Path, *, aspect: str | None = None) -> Path:
    paths = RunPaths(out)
    require(paths.beat_flac, "Run `flavour render` first.")
    require(paths.flavour_json, "Run `flavour extract` first.")
    require(paths.transform_json, "Run `flavour transform` first.")
    cfg = load_config(paths)
    aspect = aspect or cfg.get("aspect") or "square"
    flavour = load_json(paths.flavour_json)
    transform = load_json(paths.transform_json)
    paths.ensure_stage(paths.export)
    paths.flavour_md.write_text(render_markdown(flavour, transform), encoding="utf-8")
    melody = read_notes(paths.melody_mid, drums=False)
    render_video(
        source_wav=paths.source_wav,
        melody=melody,
        beat_flac=paths.beat_flac,
        stem_dir=paths.stems,
        transform=transform,
        flavour=flavour,
        out_mp4=paths.preview_mp4,
        piano_png=paths.piano_roll_png,
        aspect=aspect,
    )
    save_config(paths, {"stage": "export", "aspect": aspect})
    return paths.preview_mp4


def _check_options(*, transform: str, genre: str, pivot: str, aspect: str) -> None:
    try:
        get(transform)
    except KeyError as exc:  # str(KeyError) would wrap the message in quotes
        raise ValueError(exc.args[0]) from exc
    check_genre(genre)
    check_pivot(pivot)
    check_aspect(aspect)


def stage_run(
    source: str,
    out: Path,
    *,
    transform: str = "invert-bass",
    genre: str = "dnb",
    pivot: str = "first",
    start: float | None = None,
    duration: float | None = None,
    stems: bool = False,
    aspect: str = "square",
) -> RunPaths:
    _check_options(transform=transform, genre=genre, pivot=pivot, aspect=aspect)
    paths = RunPaths(out)
    paths.root.mkdir(parents=True, exist_ok=True)
    save_config(
        paths,
        {
            "source": source,
            "transform": transform,
            "genre": genre,
            "pivot": pivot,
            "start": start,
            "duration": duration,
            "stems": stems,
            "aspect": aspect,
        },
    )
    stage_ingest(source, out, start=start, duration=duration, stems=stems)
    stage_extract(out)
    stage_transform(out, transform=transform, genre=genre, pivot=pivot)
    stage_render(out)
    stage_export(out, aspect=aspect)
    return paths
