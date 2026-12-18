# Chef d’Orchestre · Groove editor

Open `index.html` locally or serve this folder from the repository root.

```sh
python -m http.server 8714 --bind 127.0.0.1 --directory groove
```

Visit http://127.0.0.1:8714/ with a current Web Audio browser. No build, application server, account, upload or network analysis is required. Everything runs in the tab. Save before refreshing or loading another clip.

## A two-minute session

1. Press Play. Toggle Original and Rebuild during playback. The same written rhythm drives two synth kits. The open source of the demo is the `demo()` function in [engine.js](engine.js). It uses no recordings. Download the WAV under **How to use**.
2. Select the snare at 511 ms. At 120 BPM that is 11 ms after beat two. Move it to 500 ms and compare B again. Undo restores the original timing.
3. Open the demo WAV or your own clean drum loop. Use 1–4 bars of 4/4 with a steady tempo. Set BPM and beat 1 manually. The grid changes while the audio keeps its speed and start. Click the waveform to seek.
4. Review the pending clicks. Select a marker, then choose a voice or press K, S or H to assign it and advance to the next pending marker. Add missing hits by clicking a lane. A kick and hat can have the same time. Drag or type exact milliseconds. Velocity starts at 90 for new hits.
5. Split adds a second stroke 35 ms later. Move it to taste. To undo a false double, select the earlier hit and choose Merge next. This removes the next same-voice hit within 120 ms. Find onsets restarts detection. Undo can restore edits from this clip.
6. Save JSON for another session or export MIDI once every hit has a voice. To restore, reopen the same audio and choose Load JSON. A duration check cannot identify different clips of equal length.

## Data contract and boundaries

- Decodable RIFF WAV, 50 ms to 32 s, at most 32 MiB. The editor decodes to 48 kHz, takes the largest absolute sample across channels for display and detection, and plays back the decoded original in A.
- The detector checks 3 ms RMS frames against a 12 ms local peak and a level floor. A 22 ms refractory period suppresses double triggers. Soft strokes behind loud sounds and tight rolls can vanish. Ringing and bleed can add candidates. Coincident sounds share one marker. There is no automatic instrument, tempo, velocity or confidence estimate.
- JSON `groove/1` contains `duration`, `firstBeat` and event `time` in seconds from clip start, `bpm` from 30 to 300, and up to 2048 events with a `voice` of pending, kick, snare or hat and integer `velocity` from 1 to 127. No audio or source path is serialized.
- MIDI format 0 uses 960 ticks per quarter, percussion channel 10, kick 36, snare 38 and closed hat 42. These agree with [the engine’s drum map](../src/flavour/drums.py). Beat 1 is a marker. Lead-in is retained, so place the marker on a DAW downbeat manually. Some players ignore markers. A 45 ms note shortens at a same-voice retrigger or loop end. Identical pitch and tick pairs require correction. Events are rounded only to MIDI tick resolution.
- This is a standalone reconstruction experiment. The existing CLI still uses its own fixed drum pattern and quantized melodic transform. No editor data enters that pipeline automatically.

## Reproduce the checks

Run from the repository root. The detector bench uses Node 20+. The optional browser test needs Python, Playwright, Chromium and mido. The latter reads exported MIDI independently.

```sh
node --test groove/tests/bench.cjs
python -m pip install playwright mido
python -m playwright install chromium
# Keep the local server above running in a separate terminal.
python groove/tests/browser.py
```

Set `CHROMIUM` to a working Chromium executable if already installed. Set `GROOVE_URL` to change the test address. Tests generate all audio in memory or temporary directories.

The [fixture bench](tests/bench.cjs) includes weak, ringing, coincident, flam, off-grid, silent and anti-phase examples. The [browser test](tests/browser.py) checks playback state and rendered samples, seeks, edits, JSON recovery, invalid data, silent WAV input, mobile width and parsed MIDI. It cannot judge sound quality. See [measured results and next experiments](../docs/ROADMAP.md).
