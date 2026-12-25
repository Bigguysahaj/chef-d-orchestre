# Blueprint

Milestone 1 of flavour-engine. Five stages, each with its own folder, each runnable on its own. CPU only. Heavy models stay optional. The clips and ideas behind this design, and the ones saved for later, are in [references-and-ideas.md](references-and-ideas.md).

```mermaid
flowchart TD
  A["file or URL"] --> B["01_ingest"]
  B --> C["02_extract"]
  C --> D["03_transform"]
  D --> E["04_render"]
  E --> F["05_export"]
```

The command the stages add up to:

```bash
flavour run <url-or-file> --transform invert-bass --genre dnb --out runs/01/
```

## 01 ingest

- A URL goes through `yt-dlp` (YouTube, SoundCloud, X, or any other site yt-dlp supports). A local path is used as-is. When `node` is on `PATH`, it is passed as `--js-runtimes node`, which YouTube's extractor asks for. A datacenter IP can still be stopped by YouTube's bot check; this tool does not log in or store cookies.
- `ffmpeg` writes 48 kHz stereo PCM WAV. That WAV is the last uncompressed audio file before float processing. Nothing is mp3'd along the way.
- `--start` and `--duration` slice a phrase. The intended slice is 15–30 seconds. Shorter and longer inputs still run; a short phrase is looped later so the beat lands between 30 and 60 seconds.
- `--stems` runs `demucs -n htdemucs` and picks the non-drum stem with the most pitched energy between 150 Hz and 2 kHz. The chosen stem is what transcription hears. `stems_used` records that choice (`mix` when separation is off).
- Demucs is optional (`pip install 'flavour-engine[stems]'`). The flag fails with an install hint when the binary is missing.

Artifacts: `01_ingest/source.wav`, `01_ingest/source.json`, and `lead.wav` when stems are on.

## 02 extract

`flavour.json` is the description a person can read, and the input the transform trusts.

| Field | Meaning |
| --- | --- |
| `tempo_bpm` | Tempo whose sixteenth grid best fits the note onsets, searched from 70 to 160. A run of quarter notes has to land on quarters, not on some other grid that happens to contain them. |
| `key`, `mode`, `key_confidence` | Tonic plus one of major, dorian, phrygian, lydian, mixolydian, minor, locrian. Correlation against a mode profile, plus a cadence prior: the pitch class the phrase starts on and ends on. That prior is what separates relative modes that share a pitch-class set. Confidence is a squash of the gap between the best and second-best score. |
| `time_signature` | `3/4` when the phrase length in beats is a multiple of 3 and not of 4, otherwise `4/4`. A monophonic line rarely carries a reliable accent pattern, so this is a hint. |
| `swing_ratio` | Where off-beat eighths sit inside the beat. Straight is 0.5. Measured on the raw onsets, before quantization, with beats counted from the first note. |
| `note_range` | Lowest and highest melody notes, as MIDI and as names. |
| `pitch_class_histogram` | 12 duration-weighted bins, summing to 1. |
| `top_intervals` | Most common absolute melodic intervals, with names (`M2`, `m3`, …). |
| `motif_lengths` | Beats spanned by an interval pattern of 3–6 steps that occurs twice. If nothing repeats, the opening four-note cell. |
| `phrase_lengths` | Beats between rests longer than one beat. |
| `scale_degrees_used` | Integers 0–6 present in the line. 0 is the tonic of the detected mode. |
| `chord_guesses` | One triad guess per bar from the melody notes, with a bonus for diatonic roots. |
| `sections` | Windows of four bars (or the whole phrase when it is shorter). Each has `energy` (RMS) and `onset_density` (onsets per second). |
| `stems_used` | `["mix"]`, or the demucs stem name that was transcribed. |

Transcription:

1. Spotify `basic-pitch` when the package imports. Overlaps are reduced to a top line (the higher note wins).
2. Otherwise `librosa.pyin` from C3 to C6. Onsets cut the pitch track into notes; a run-length pass is the fallback when onsets under-split.
3. Isolated octave spikes are pulled back toward their neighbours.
4. Notes quantize to 1/16, on a grid that starts at the first note. `melody.mid` keeps any silence before it, so the preview stays lined up with the source; the transform starts from the first note. Anything shorter than a 32nd is dropped as a ghost note.

Artifacts: `02_extract/melody.mid`, `02_extract/flavour.json`.

`basic-pitch` is optional (`pip install 'flavour-engine[transcribe]'`). The pyin path is a full monophonic transcriber, not a stub.

## 03 transform

Transforms register by name in `flavour.transforms`. `invert-bass` is the one Milestone 1 ships. A later plugin (retrograde, augmentation, …) is a function plus `@register("name")`.

### Diatonic inversion

This is a reflection of **scale degrees**, not a chromatic mirror.

Number diatonic steps from the tonic pitch class, octaves included. D4 in D dorian is some index `P`. A note `N` steps away inverts to:

```text
inverted = 2P − N
```

An ascending second becomes a descending second. The pitch class that comes out is always in the mode.

**Pivot.** Default is the first note (`--pivot first`). `--pivot tonic` uses the tonic at or below that first note, degree 0. The pivot degree maps to itself, so its pitch class is unchanged (it only changes octave when it drops into the bass).

**Out-of-key notes.** A seven-note scale leaves five chromatic pitch classes, and each of those sits one semitone from two scale tones. There is no unique nearest neighbour. Flavour treats the chromatic tone as a raised lower neighbour: snap down one semitone, record `chromatic_offset: 1` and `snapped: true`, and invert the snapped degree. The bassline only uses scale tones. The original pitch stays in `transform_notes.json`.

**Bass range.** After the reflection, transpose down 24 semitones. If the median of the line is still outside E1–E3 (MIDI 28–52), shift the whole line by octaves until the median is inside. Any note that is still outside folds by octaves on its own; `folded: true` marks those. Pitch class is unchanged by the fold.

**Rhythm.** Convert times to beats at the source tempo, quantize starts and ends to a sixteenth, and place them on the 172 BPM grid. A quarter note stays a quarter note. The mapping stores both `start_beat` / `duration_beats` and the seconds on the new grid.

**Drums.** Genre `dnb` only, for now. 172 BPM, 4/4, sixteen steps a bar.

- Even bars: kicks on steps 0 and 6 (beat 1, the & of 2).
- Odd bars: kicks on steps 0 and 10 (beat 1, the & of 3).
- Snares on steps 4 and 12 (beats 2 and 4).
- Ghost snares on 3, 7, 14 (even) and 7, 11, 15 (odd), low velocity.
- Closed hats on every sixteenth. Odd bars replace step 14 with an open hat.
- Velocities move a few points around those targets (seed 172). Timing stays on the grid.

The phrase is padded to a whole number of bars and looped until the arrangement is between 30 and 60 seconds. `transform_notes.json` records the loop count, the policy text, the pivot, and one mapping per melody note (the loops repeat that map).

Artifacts: `03_transform/arrangement.mid` (synth bass program 38, drum channel), `03_transform/transform_notes.json`.

## 04 render

No General MIDI drum kit and no soundfont.

- **Kick:** sine swept from about 195 Hz down to about 40 Hz, short noise click.
- **Snare:** noise burst plus a 196 Hz body.
- **Hats:** high-passed noise plus a few metallic partials. Open hat decays longer.
- **Bass:** sine sub at the note, plus two band-limited saws detuned ±12 cents (the Reese). A low-pass opens and closes over two bars (about 300 Hz to 2.1 kHz), then a gentle `tanh` saturation. The kick envelope ducks the bass (depth about 0.7, release about 130 ms).

The drum bus sends a little snare and hat into a short reverb (`pedalboard.Reverb`). The master is high-passed around 28 Hz and limited at −1 dBTP (`pedalboard.Limiter`). A final sample-peak scale holds the file at or under −1 dBFS so the FLAC itself does not clip.

`soundfile` writes 24-bit / 48 kHz FLAC straight from float memory. There is no mp3, aac, or other lossy intermediate on this path. The preview video's audio track is AAC because that is what the mp4 carries; the master remains the FLAC.

Stems in `04_render/stems/`: `kick.flac`, `snare.flac`, `hats.flac`, `bass.flac`. Each is peak-limited for audition. They will not sum back to the master sample-for-sample, because the master has the reverb send and the limiter.

The rendered file is a few hundred milliseconds longer than the musical duration so the reverb can finish. The musical length (30–60 s) is `duration_sec` in `transform_notes.json`.

## 05 export

`preview.mp4` is 1080×1080, or 1080×1350 with `--aspect portrait`. Ten frames a second, drawn with Pillow and muxed with ffmpeg.

The soundtrack introduces one layer at a time, each with a single caption:

1. Original melody
2. Transcribed MIDI
3. Inverted bass
4. Drums
5. Full rebuild (two loops)
6. A/B · original
7. A/B · rebuild

A scrolling piano roll runs the whole time. The top lane is the original melody, the bottom lane is the inverted bass, both in beats so the reflection lines up even though one playback is at the source tempo and the other is at 172. `piano_roll.png` is the same picture as a matplotlib still.

`flavour.md` is generated from `flavour.json` and `transform_notes.json`: the key, a worked example of the first interval, the drum pattern, and a note-by-note table. The layer order follows the stem-breakdown template in [references-and-ideas.md](references-and-ideas.md).

## What is intentionally small

- One genre (`dnb`) and one transform (`invert-bass`). The registries are the extension points.
- Meter is a length hint, not a transcription of accents.
- Chord guesses hear only the melody, so they are guesses.
- Demucs and basic-pitch are real code paths behind optional dependencies. The default CPU path does not download either model.
- No uploader, no social API, no scheduled post.

## Copyright

Cowboy Bebop's "Rush" is the story of where the idea came from. It is not a fixture. Tests generate a D Dorian phrase in `flavour.fixture` (sines plus a few harmonics, 100 BPM, four bars). `runs/` is gitignored, and so are wav, flac, mp3, mp4, and mid files anywhere in the tree. Do not commit a download or a render.
