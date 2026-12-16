"""Command line for flavour-engine."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from flavour import __version__
from flavour.extract import stage_extract
from flavour.fixture import write_dorian_phrase
from flavour.ingest import stage_ingest
from flavour.paths import RunPaths
from flavour.pipeline import stage_export, stage_render, stage_run, stage_transform
from flavour.util import load_json

app = typer.Typer(
    add_completion=False,
    invoke_without_command=True,
    help="Extract a track's musical flavour and render it as a new beat.",
)


def main() -> None:
    app()


def _guard(fn):
    try:
        return fn()
    except (FileNotFoundError, ValueError, RuntimeError, KeyError) as exc:
        typer.secho(str(exc), fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc


def _print_version(value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit()


@app.callback()
def _root(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        help="Print the version and exit.",
        callback=_print_version,
        is_eager=True,
    ),
) -> None:
    if ctx.invoked_subcommand is None and not version:
        typer.echo(ctx.get_help())
        raise typer.Exit()


@app.command()
def run(
    source: str = typer.Argument(..., help="Audio file or URL (YouTube, SoundCloud, X)."),
    transform: str = typer.Option("invert-bass", "--transform", help="Transform plugin name."),
    genre: str = typer.Option("dnb", "--genre", help="Drum pattern. Milestone 1 implements dnb."),
    out: Path = typer.Option(Path("runs/01"), "--out", help="Run directory for the five stage folders."),
    start: Optional[float] = typer.Option(None, "--start", help="Slice start in seconds."),
    duration: Optional[float] = typer.Option(
        None, "--duration", help="Slice length in seconds. 15–30 is the intended phrase."
    ),
    stems: bool = typer.Option(False, "--stems", help="Separate a lead stem with demucs htdemucs first."),
    pivot: str = typer.Option("first", "--pivot", help="Inversion pivot: first note, or tonic."),
    aspect: str = typer.Option("square", "--aspect", help="square is 1080x1080, portrait is 1080x1350."),
) -> None:
    """Ingest, extract, transform, render, and export."""
    if duration is not None and not (15 <= duration <= 30):
        typer.echo(f"Phrase slices are aimed at 15–30 s; got {duration}. Continuing.")

    def _go():
        paths = stage_run(
            source,
            out,
            transform=transform,
            genre=genre,
            pivot=pivot,
            start=start,
            duration=duration,
            stems=stems,
            aspect=aspect,
        )
        flavour = load_json(paths.flavour_json)
        document = load_json(paths.transform_json)
        typer.echo(f"01_ingest   {paths.source_wav}")
        typer.echo(
            f"02_extract  {flavour['key']} {flavour['mode']} @ {flavour['tempo_bpm']} BPM "
            f"({flavour['transcription_method']})"
        )
        typer.echo(
            f"03_transform  {document['transform']} · {document['loops']} loops · "
            f"{document['duration_sec']:.1f}s @ {document['target_tempo_bpm']} BPM"
        )
        typer.echo(f"04_render   {paths.beat_flac}")
        typer.echo(f"05_export   {paths.preview_mp4}")
        typer.echo(f"lesson      {paths.flavour_md}")

    _guard(_go)


@app.command()
def ingest(
    source: str = typer.Argument(..., help="Audio file or URL."),
    out: Path = typer.Argument(..., help="Run directory."),
    start: Optional[float] = typer.Option(None, "--start"),
    duration: Optional[float] = typer.Option(None, "--duration"),
    stems: bool = typer.Option(False, "--stems"),
) -> None:
    """Download or copy audio and convert it to 48 kHz WAV."""
    meta = _guard(lambda: stage_ingest(source, out, start=start, duration=duration, stems=stems))
    typer.echo(f"01_ingest  {meta['duration_sec']:.2f}s → {RunPaths(out).source_wav}")


@app.command()
def extract(run_dir: Path = typer.Argument(..., help="Run directory.")) -> None:
    """Transcribe the ingested audio and write flavour.json."""
    flavour = _guard(lambda: stage_extract(run_dir))
    typer.echo(
        f"02_extract  {flavour['key']} {flavour['mode']} @ {flavour['tempo_bpm']} BPM "
        f"({flavour['note_count']} notes, {flavour['transcription_method']})"
    )


@app.command()
def transform(
    run_dir: Path = typer.Argument(..., help="Run directory."),
    transform_name: str = typer.Option(None, "--transform"),
    genre: str = typer.Option(None, "--genre"),
    pivot: str = typer.Option(None, "--pivot"),
) -> None:
    """Invert the melody and write the arrangement."""
    document = _guard(
        lambda: stage_transform(
            run_dir, transform=transform_name, genre=genre, pivot=pivot
        )
    )
    typer.echo(
        f"03_transform  {document['duration_sec']:.1f}s · pivot {document['pivot']['note']}"
    )


@app.command()
def render(run_dir: Path = typer.Argument(..., help="Run directory.")) -> None:
    """Synthesize the arrangement to 24-bit FLAC."""
    info = _guard(lambda: stage_render(run_dir))
    typer.echo(f"04_render  peak {info['peak_db']} dBFS · {RunPaths(run_dir).beat_flac}")


@app.command()
def export(
    run_dir: Path = typer.Argument(..., help="Run directory."),
    aspect: str = typer.Option(None, "--aspect"),
) -> None:
    """Write preview.mp4 and flavour.md."""
    path = _guard(lambda: stage_export(run_dir, aspect=aspect))
    typer.echo(f"05_export  {path}")


@app.command("write-fixture")
def write_fixture(path: Path = typer.Argument(..., help="Where to write the synthetic WAV.")) -> None:
    """Write a short synthetic phrase in D Dorian. Nothing in it is from a record."""
    dest = write_dorian_phrase(path)
    typer.echo(f"Wrote {dest}")
