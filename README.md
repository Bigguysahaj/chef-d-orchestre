# flavour-engine

Feed flavour a phrase. It names the musical flavour, shows the transformation that turns the melody into a bassline, and renders a drum & bass beat as 24-bit audio.

The idea comes from an AI rewrite of Cowboy Bebop's "Rush" as drum & bass: the saxophone line was transcribed and turned upside down into a new bassline. **That recording is copyrighted. This repository does not contain it, and it must not.** Tests synthesize a short phrase in D Dorian. `runs/` is gitignored. Nothing here publishes to X, YouTube, SoundCloud, or anywhere else. Exports stay on disk.

## Play and edit in React

Use Node 22.13+ at the repository root. The browser app needs no Python.

```sh
npm ci && npm run build
npm run preview
```

Open the local URL or open `dist/index.html` directly. Press **Play**, choose **+ Raise** on the selected note, then **Replay edit** and **Hear original**. Switch to Bass or Full beat and save a WAV. Open **Drum editor** to correct a separate loop and export JSON or MIDI. Edits stay in the tab until you reload.

Use `npm run dev` during development. Run `npm test` for the note, audio and drum suites. See the [high-level design and browser checks](docs/HLD.md) and the [milestone roadmap](docs/MILESTONES.md). Choose **Hum or import** to [convert a short melody to editable notes](docs/MELODY.md) in the browser. Record on HTTPS or localhost, or try the synthetic hum offline. Use **Try 12s track** to [rebuild a short lead](docs/MELODY.md#rebuild-a-short-track). Compare the source with your edits and save WAV, MIDI or JSON. Use only audio you have permission to process.

## Try the original guided listening room

After installing the engine, run `python studio/build.py` and open `runs/Phrase-studio.html`. Follow the four-bar melody into the bassline, change a note, audition each layer or save a WAV. The same document includes the drum editor. See the [studio guide](studio/README.md) for controls and browser checks.

## Reconstruct a short drum loop

Open [groove/index.html](groove/index.html) in a **local checkout**, or run `python -m http.server 8714 --bind 127.0.0.1 --directory groove` and visit [localhost](http://127.0.0.1:8714/). The browser editor works independently of the five-stage CLI. Start with the generated two-bar example, edit its hits and switch A/B as it plays. Imported WAVs get timing candidates. You choose the drums by ear. JSON and MIDI keep the played timing.

[Editor guide and tests](groove/README.md) · [Reconstruction glossary](docs/GLOSSARY.md) · [Product experiments](docs/ROADMAP.md)

## Pipeline

```mermaid
flowchart LR
  src["file or URL"] --> ingest["01 ingest"]
  ingest --> extract["02 extract"]
  extract --> transform["03 transform"]
  transform --> render["04 render"]
  render --> export["05 export"]
```

| Stage | What it does | What it writes |
| --- | --- | --- |
| `01_ingest` | `yt-dlp` for a URL (YouTube, SoundCloud, X), or a local file. `ffmpeg` to 48 kHz stereo WAV. `--start` / `--duration` slice a phrase. `--stems` runs demucs `htdemucs` and keeps the most melodic stem. | `source.wav`, `source.json`, optional `lead.wav` |
| `02_extract` | Tempo, swing, key/mode, chroma-backed pitch-class histogram, chords, sections. Melody via Spotify basic-pitch when installed, otherwise `librosa.pyin`. Quantize to 1/16 and drop ghost notes. | `melody.mid`, `flavour.json` |
| `03_transform` | Diatonic inversion in the detected key, dropped into E1–E3, plus a 172 BPM two-step drum pattern. Transforms are a small registry. | `arrangement.mid`, `transform_notes.json` |
| `04_render` | Numpy drums (kick, snare, hats), sine sub + detuned Reese, moving low-pass, saturation, kick sidechain, reverb, −1 dB limiter. | `beat.flac`, `stems/{kick,snare,hats,bass}.flac` |
| `05_export` | Square (or portrait) preview: each layer enters with a one-line caption, then the full beat, then an A/B. A piano roll shows the melody against the inverted bass. | `preview.mp4`, `flavour.md`, `piano_roll.png` |

The design notes and the inversion math live in [docs/blueprint.md](docs/blueprint.md). Reference clips, the product picture, and musical notes for later milestones live in [docs/references-and-ideas.md](docs/references-and-ideas.md).

## Install

Python 3.11 or newer, and `ffmpeg` on `PATH`. The default install runs on CPU. YouTube extraction is more reliable when `node` is also on `PATH`; flavour passes it to yt-dlp as a JavaScript runtime. YouTube can still refuse a datacenter IP until you give yt-dlp cookies yourself. This program does not log in, and it does not upload anywhere.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Optional, and heavy:

```bash
pip install -e ".[transcribe]"   # Spotify basic-pitch
pip install -e ".[stems]"        # demucs htdemucs for --stems
```

Without basic-pitch, transcription uses `librosa.pyin`. Without demucs, `--stems` stops with an install hint.

## Example

```bash
flavour write-fixture /tmp/dorian.wav
flavour run /tmp/dorian.wav --transform invert-bass --genre dnb --out runs/test
```

A real phrase, with a 20 second slice and the tonic as the inversion pivot:

```bash
flavour run "https://www.youtube.com/watch?v=VIDEO" \
  --start 30 --duration 20 \
  --transform invert-bass --genre dnb --pivot tonic \
  --out runs/01
```

`--duration` outside 15–30 seconds still runs; that window is the length the slicer is aimed at. A shorter phrase is looped until the beat is 30–60 seconds.

Re-run one stage after changing a flag:

```bash
flavour extract runs/test
flavour transform runs/test --pivot tonic
flavour render runs/test
flavour export runs/test --aspect portrait
```

`portrait` is 1080×1350. The default preview is 1080×1080.

## `flavour.json`

`02_extract/flavour.json` carries `tempo_bpm`, `key`, `mode`, `key_confidence`, `time_signature`, `swing_ratio`, `note_range`, `pitch_class_histogram`, `top_intervals`, `motif_lengths`, `phrase_lengths`, `scale_degrees_used`, `chord_guesses` (one per bar), `sections` (energy and onset density), and `stems_used`.

`03_transform/transform_notes.json` lists every pitch mapping: original degree, inverted degree, the sounding notes, and whether a chromatic tone was snapped before the reflection. `05_export/flavour.md` is that map in plain language.

## Inversion, in one paragraph

The pivot is the melody's first note, or the tonic with `--pivot tonic`. Each note's scale degree is reflected around that pivot, so a step up becomes a step down and the result stays in the detected mode. Chromatic tones snap to the scale tone a semitone below, and that snap is logged. The line then drops two octaves into E1–E3, keeps its rhythm, and quantizes to sixteenths on a 172 BPM grid. Drums are a two-step pattern: kicks on beat 1 and an off-beat, snares on 2 and 4, ghost snares, hats, velocity humanization.

## Copyright

Do not commit source audio, stems, MIDI transcribed from a commercial recording, or rendered beats. `runs/` and common audio extensions are gitignored. The synthetic fixture used by tests and `flavour write-fixture` is generated in code (a D Dorian phrase of sines and a few harmonics). This tool does not upload anywhere.
