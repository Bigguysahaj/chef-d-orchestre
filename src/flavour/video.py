"""Stage 05 video: one layer at a time, then the rebuild, then an A/B.

Frames are drawn with Pillow. A matplotlib piano roll is also saved as a
still. ffmpeg muxes the frames with the soundtrack.
"""

from __future__ import annotations

import shutil
import subprocess
import threading
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

from flavour.notes import Note
from flavour.synth import SR

FPS = 10
ASPECTS = {
    "square": (1080, 1080),
    "portrait": (1080, 1350),
}

CAPTIONS = (
    ("original", "Original melody"),
    ("midi", "Transcribed MIDI"),
    ("bass", "Inverted bass"),
    ("drums", "Drums"),
    ("full", "Full rebuild"),
    ("a", "A/B · original"),
    ("b", "A/B · rebuild"),
)


def check_aspect(aspect: str) -> None:
    if aspect not in ASPECTS:
        raise ValueError("aspect must be 'square' or 'portrait'.")


def render_video(
    *,
    source_wav: Path,
    melody: list[Note],
    beat_flac: Path,
    stem_dir: Path,
    transform: dict,
    flavour: dict,
    out_mp4: Path,
    piano_png: Path,
    aspect: str = "square",
) -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg is required to mux preview.mp4.")
    check_aspect(aspect)
    width, height = ASPECTS[aspect]
    source_bpm = float(transform["source_tempo_bpm"])
    target_bpm = float(transform["target_tempo_bpm"])
    phrase_beats = float(transform["phrase_beats"])
    phrase_sec = phrase_beats * 60.0 / target_bpm
    content_beats = float(transform.get("content_beats") or phrase_beats)
    lead = melody[0].start if melody else 0.0  # source time before beat 0
    source_phrase = lead + content_beats * 60.0 / max(source_bpm, 1.0)

    source = _load(source_wav)
    beat = _load(beat_flac)
    kick = _load(stem_dir / "kick.flac")
    snare = _load(stem_dir / "snare.flac")
    hats = _load(stem_dir / "hats.flac")
    bass = _load(stem_dir / "bass.flac")
    drums = _mix([kick, snare, hats])

    pieces = [
        ("original", _take(source, source_phrase + 0.05)),
        ("midi", _plucks(melody, source_phrase + 0.05)),
        ("bass", _take(bass, phrase_sec)),
        ("drums", _take(drums, phrase_sec)),
        ("full", _take(beat, phrase_sec * 2)),
        ("a", _take(source, source_phrase + 0.05)),
        ("b", _take(beat, phrase_sec)),
    ]
    soundtrack, sections, nframes = _timeline(pieces)

    write_piano_roll(piano_png, transform["mappings"], flavour["key"], flavour["mode"])
    _encode(
        out_mp4,
        soundtrack,
        nframes,
        width,
        height,
        sections,
        transform,
        flavour,
        source_bpm,
        target_bpm,
        phrase_beats,
        lead,
    )


def _timeline(pieces: list[tuple[str, np.ndarray]]) -> tuple[np.ndarray, list[dict], int]:
    """Keep the complete audio and round only the number of picture frames."""
    sections = []
    buffers = []
    cursor = 0
    for kind, audio in pieces:
        end = cursor + len(audio)
        sections.append({"kind": kind, "start": cursor / SR, "end": end / SR})
        buffers.append(_edge_fade(_peak_norm(audio)))
        cursor = end
    return np.vstack(buffers), sections, max(1, round(cursor * FPS / SR))


def write_piano_roll(path: Path, mappings: list[dict], key: str, mode: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 1, figsize=(11, 5.6), sharex=True)
    fig.patch.set_facecolor("#0e1116")
    panels = (
        (axes[0], "Original melody", "#ffb703", "original_midi"),
        (axes[1], "Inverted bass", "#2ee6a6", "bass_midi"),
    )
    for ax, title, color, field in panels:
        ax.set_facecolor("#171b24")
        for item in mappings:
            ax.broken_barh(
                [(item["start_beat"], max(0.08, item["duration_beats"] * 0.92))],
                (item[field] - 0.35, 0.7),
                facecolors=color,
            )
        ax.set_ylabel(title, color="#f4f1ea")
        ax.tick_params(colors="#9aa3b2")
        for spine in ax.spines.values():
            spine.set_color("#2a3142")
    axes[1].set_xlabel("beats", color="#f4f1ea")
    fig.suptitle(f"{key} {mode} — melody and inverted bass", color="#f4f1ea")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)


def _encode(
    out_mp4,
    soundtrack,
    nframes,
    width,
    height,
    sections,
    transform,
    flavour,
    source_bpm,
    target_bpm,
    phrase_beats,
    lead,
) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    wav_path = out_mp4.with_suffix(".wav")
    sf.write(wav_path, soundtrack, SR, subtype="PCM_16")
    cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-i",
        str(wav_path),
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-crf",
        "22",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None and proc.stderr is not None
    errors: list[bytes] = []

    def _drain() -> None:
        errors.append(proc.stderr.read())

    thread = threading.Thread(target=_drain)
    thread.start()
    captions = dict(CAPTIONS)
    footer = (
        f"{flavour['key']} {flavour['mode']}   ·   melody reflected into bass at "
        f"{target_bpm:.0f} BPM"
    )
    try:
        for frame_i in range(nframes):
            t = frame_i / FPS
            section = _section_at(sections, t)
            local = t - section["start"]
            kind = section["kind"]
            bpm = target_bpm
            if kind in {"original", "midi", "a"}:
                bpm = source_bpm
                local -= lead
            beat = (local / (60.0 / bpm)) % phrase_beats if phrase_beats else 0.0
            image = _draw_frame(
                width,
                height,
                captions[kind],
                footer,
                beat,
                phrase_beats,
                transform["mappings"],
                kind,
                _section_index(kind),
            )
            proc.stdin.write(image.tobytes())
    finally:
        proc.stdin.close()
        proc.wait()
        thread.join()
        wav_path.unlink(missing_ok=True)
    if proc.returncode != 0:
        detail = b"".join(errors).decode("utf-8", errors="replace")[-2000:]
        raise RuntimeError(f"ffmpeg failed to write {out_mp4}.\n{detail}")


def _draw_frame(width, height, caption, footer, beat, phrase_beats, mappings, kind, index):
    image = Image.new("RGB", (width, height), "#0e1116")
    draw = ImageDraw.Draw(image)
    title_font = _font(64, bold=True)
    foot_font = _font(26, bold=False)
    label_font = _font(18, bold=False)
    draw.text((56, 48), caption, fill="#f4f1ea", font=title_font)
    draw.text((56, 132), footer, fill="#9aa3b2", font=foot_font)
    _dots(draw, index, 56, 188)
    gap = 24
    top = 230
    usable = height - top - 40
    panel_h = (usable - gap) // 2
    _panel(
        draw,
        mappings,
        "original_midi",
        "#ffb703",
        "melody",
        beat,
        phrase_beats,
        48,
        top,
        width - 96,
        panel_h,
        label_font,
        kind in {"original", "midi", "a", "full", "b"},
    )
    _panel(
        draw,
        mappings,
        "bass_midi",
        "#2ee6a6",
        "inverted bass",
        beat,
        phrase_beats,
        48,
        top + panel_h + gap,
        width - 96,
        panel_h,
        label_font,
        kind in {"bass", "full", "b"},
    )
    return image


def _panel(draw, mappings, field, color, label, beat, phrase_beats, x, y, w, h, font, active):
    draw.rounded_rectangle((x, y, x + w, y + h), radius=16, fill="#171b24")
    draw.text((x + 16, y + 10), label, fill=color if active else "#5c6573", font=font)
    if not mappings:
        return
    pitches = [int(item[field]) for item in mappings]
    low = min(pitches) - 1
    high = max(pitches) + 1
    if high <= low:
        high = low + 12
    roll_top = y + 40
    roll_h = h - 56
    roll_left = x + 16
    roll_w = w - 32
    window = 8.0
    playhead = beat

    def x_of(b: float) -> float:
        return roll_left + (b - (playhead - 2.0)) / window * roll_w

    def y_of(midi: int) -> float:
        frac = (midi - low) / (high - low)
        return roll_top + roll_h - frac * (roll_h - 10) - 8

    first = int(np.floor(playhead - 2.0)) - 1
    last = int(np.ceil(playhead - 2.0 + window)) + 1
    for grid_beat in range(first, last + 1):
        gx = x_of(grid_beat)
        if roll_left <= gx <= roll_left + roll_w:
            shade = "#3a4358" if grid_beat % 4 == 0 else "#242b3a"
            draw.line((gx, roll_top, gx, roll_top + roll_h), fill=shade, width=2 if grid_beat % 4 == 0 else 1)
    note_h = 10
    copies = (0.0,)
    if phrase_beats:
        copies = (-phrase_beats, 0.0, phrase_beats)
    for item in mappings:
        for shift in copies:
            start = item["start_beat"] + shift
            dur = item["duration_beats"]
            x0 = x_of(start)
            x1 = x_of(start + dur * 0.92)
            if x1 < roll_left or x0 > roll_left + roll_w:
                continue
            x0 = max(roll_left, x0)
            x1 = min(roll_left + roll_w, max(x0 + 3, x1))
            yy = y_of(int(item[field]))
            fill = color if active else "#3d4658"
            draw.rounded_rectangle((x0, yy, x1, yy + note_h), radius=3, fill=fill)
    px = x_of(playhead)
    draw.line((px, roll_top, px, roll_top + roll_h), fill="#f4f1ea", width=2)


def _dots(draw, index: int, x: int, y: int) -> None:
    for i in range(len(CAPTIONS)):
        cx = x + i * 28
        fill = "#ffb703" if i <= index else "#2a3142"
        draw.ellipse((cx, y, cx + 14, y + 14), fill=fill)


def _section_index(kind: str) -> int:
    for i, (name, _caption) in enumerate(CAPTIONS):
        if name == kind:
            return i
    return 0


def _section_at(sections: list[dict], t: float) -> dict:
    for section in sections:
        if section["start"] <= t < section["end"]:
            return section
    return sections[-1]


def _load(path: Path) -> np.ndarray:
    audio, sr = sf.read(path, always_2d=True)
    audio = audio.astype(np.float64)
    if sr != SR:
        raise RuntimeError(f"{path} is {sr} Hz; expected {SR}.")
    if audio.shape[1] == 1:
        audio = np.column_stack([audio[:, 0], audio[:, 0]])
    return audio


def _take(audio: np.ndarray, seconds: float) -> np.ndarray:
    n = max(1, int(round(seconds * SR)))
    if len(audio) >= n:
        return audio[:n].copy()
    pad = np.zeros((n - len(audio), audio.shape[1]))
    return np.vstack([audio, pad])


def _mix(tracks: list[np.ndarray]) -> np.ndarray:
    n = max(len(track) for track in tracks)
    out = np.zeros((n, 2), dtype=np.float64)
    for track in tracks:
        out[: len(track)] += track
    return out


def _peak_norm(audio: np.ndarray, db: float = -1.0) -> np.ndarray:
    peak = float(np.max(np.abs(audio))) if audio.size else 0.0
    if peak < 1e-8:
        return audio
    return audio * (10 ** (db / 20.0) / peak)


def _edge_fade(audio: np.ndarray, ms: float = 12.0) -> np.ndarray:
    n = min(len(audio), max(1, int(ms / 1000.0 * SR)))
    out = audio.copy()
    ramp = np.linspace(0.0, 1.0, n)
    out[:n] *= ramp[:, None]
    out[-n:] *= ramp[::-1][:, None]
    return out


def _plucks(notes: list[Note], seconds: float) -> np.ndarray:
    n = max(1, int(round(seconds * SR)))
    buf = np.zeros(n, dtype=np.float64)
    for note in notes:
        length = max(1, int(note.duration * SR))
        start = int(round(note.start * SR))
        if start >= n:
            continue
        freq = 440.0 * 2.0 ** ((note.midi - 69) / 12.0)
        t = np.arange(length) / SR
        tone = (
            np.sin(2 * np.pi * freq * t)
            + 0.35 * np.sin(2 * np.pi * 2 * freq * t)
            + 0.12 * np.sin(2 * np.pi * 3 * freq * t)
        )
        tone *= np.exp(-t * 3.2)
        attack = min(len(tone), int(0.005 * SR))
        if attack:
            tone[:attack] *= np.linspace(0.0, 1.0, attack)
        end = min(n, start + len(tone))
        buf[start:end] += tone[: end - start] * 0.35
    return np.column_stack([buf, buf])


def _font(size: int, bold: bool) -> ImageFont.ImageFont:
    names = (
        ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    names.append("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")
    for name in names:
        if Path(name).exists():
            return ImageFont.truetype(name, size=size)
    return ImageFont.load_default()
