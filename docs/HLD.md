# Chef d’Orchestre · High-level design

The studio lets someone hear a musical idea, change a note and compare the result without installing an audio engine. Open the built HTML file in a recent browser with Web Audio and downloads enabled. The first press on Play supplies the audio gesture. There is no account or setup screen.

## Run the frontend

Use Node 22.13 or later and npm at the repository root. Node 24 is the reference environment.

```sh
npm ci && npm run build
npm run preview
```

Open the printed local URL or open `dist/index.html` directly. For development, use `npm run dev`. The lockfile pins dependencies. TypeScript checks the app and tests. Vite uses the React and Tailwind plugins, bundles the local Quattrocento font and notices, then inlines scripts and styles into one HTML document. The frontend build and runtime have no Python, FFmpeg or model dependency.

The original [guided listening room](../studio/README.md) still has its own Python builder. Hosting instructions in [PR #5](https://github.com/Bigguysahaj/chef-d-orchestre/pull/5) describe that older build. The React output is the root `dist/` directory. Any future hosting work should reconcile those paths before publishing. This change includes no hosting configuration.

## Runtime and data flow

```mermaid
flowchart LR
  D["demo.json · synthetic score"] --> M["model.ts · original and edited notes"]
  M --> R["main.tsx and Score.tsx · selection, part, speed"]
  R -->|raise or lower| M
  R -->|take and tempo| A["audio.ts · 48 kHz mono samples"]
  A --> T["transport.ts · Web Audio"]
  T -->|beat index| R
  A --> W["WAV download"]
  R -->|switch workspace| G["Drums.tsx · embedded groove editor"]
  F["Local WAV and optional groove JSON"] --> G
  G --> O["A/B playback, JSON and MIDI"]
```

1. [The score](../web/src/demo.json) contains 16 scale indices, eight melody pitches, their reflected bass pitches, part tempos and four bars of drum triples in beats, MIDI pitch and velocity. [The model](../web/src/model.ts) keeps an immutable reference phrase. An edit creates a new sequence, preserving every other beat. The mirror table handles the low register boundary.
2. [React](../web/src/main.tsx) owns selection, edits, loop and speed for each part. [The score view](../web/src/Score.tsx) shows both notes for each beat. Phones show eight columns at a time and follow playback. Raise previews the new high note followed by its bass. Replay edit and Hear original use the same part and speed, starting at beat one.
3. [The synthesizer](../web/src/audio.ts) renders the chosen melody, bass, or bass with synthetic drums. A seeded noise source makes comparisons repeatable. [Transport](../web/src/transport.ts) starts a single buffer, follows the audio clock for highlighting and cancels stale requests. Save WAV renders the selected take through the same code and encodes 16-bit PCM. During original playback it saves the original. Otherwise it saves the edited phrase.
4. [The drum adapter](../web/src/Drums.tsx) mounts the existing [groove editor](../groove/README.md) on first use. Its frame embeds trusted repository files only. It isolates DOM and CSS, and shares the page origin. Switching stops playback while keeping both workspaces in memory. The editor does not replace the melody’s backing drums.
5. A local drum WAV is decoded in the tab. Attacks start as candidates. People correct timing and assign voices. JSON contains editable events without audio. To restore, reopen the same WAV, then the JSON. MIDI retains raw timing to the nearest tick and requires assigned voices. Only the synthetic drum demo has a source WAV download.

No audio, filenames or edits are sent to a server. Reloading clears in-memory work. Keep downloads locally. Microphone capture is opt-in. There is no cloud storage, telemetry or embedded Python engine.

## Local melody editor

[MelodyLab.tsx](../web/src/MelodyLab.tsx) is the variable-duration grid in the same React studio. It shares the note names, synth, WAV encoder, styling and transport with the fixed four-bar demo. It keeps chromatic notes and rests at source times instead of squeezing them into the demo’s 16 positions.

- [Recorder.tsx](../web/src/Recorder.tsx) requests a microphone on a user gesture. MediaRecorder produces a temporary Blob. Files take the same local decode path. [examples.ts](../web/src/examples.ts) synthesizes test audio. [excerpt.ts](../web/src/excerpt.ts) adds an original 12-second lead with percussion. Only PCM reaches the detector. The import limit is 20 seconds. The 9-second recorder is for short ideas.
- [recording.ts](../web/src/recording.ts) decodes mono 48 kHz samples. A non-security checksum of the 16-bit samples and their count guards against loading the wrong clip. The app reads its own WAV layout directly to preserve integer samples exactly. Platform decoders can round peaks differently, so reopen the exported source WAV for consistent results.
- [transcribe.ts](../web/src/transcribe.ts) averages down to 8 kHz, attenuates DC, rejects weak frames, then estimates periodicity from normalized autocorrelation over 50 ms windows every 10 ms. It favors the earliest strong peak around 80–1000 Hz, median-filters, averages nearby pitches over about one vibrato cycle, then subtracts the take's average distance from standard tuning. A note continues until the pitch moves 0.7 semitones away, so an off-key or wobbling voice does not split it. Runs of at least 90 ms become notes, rounded to semitones. It bridges short gaps of up to 60 ms at the same pitch. No model or online service is involved.
- [Timeline.tsx](../web/src/Timeline.tsx) shows the waveform and current notes. The controller preserves the original samples and first pass. Corrections create new arrays with up to 50 undo steps. Synth playback and WAV use the same notes. Selected-section playback takes the same time slice from the source, first pass or rebuild, keeping exports full length. Format 0 MIDI uses 500 ticks per quarter at a fixed 120 BPM to preserve elapsed milliseconds. This is a time base, not a tempo estimate.
- The versioned `chef-melody/1` JSON stores a source identifier, units, first pass and corrected notes. Each event has integer `start` and `end` in milliseconds and MIDI pitch `midi`. Restore validates the source, note order, ranges and durations and imports only corrections. It retains the newly computed first pass. [Try the workflow](MELODY.md).

## Optional fixture maintenance

Only maintainers changing the synthetic fixture need the [Python installation](../README.md#install).

```sh
python web/export_demo.py
git diff -- web/src/demo.json
```

[The exporter](../web/export_demo.py) reads the written D Dorian fixture, checks the pitch table against the engine inversion and writes drum events generated by the engine. It accepts no user recordings. Review the score change before committing. The browser uses simpler timbres than the laptop render.

## Engine boundary

Today [the Python engine](../README.md#pipeline) operates on the laptop and writes analysis, MIDI, rendered stems and previews to disk. There is no browser reader for those outputs. The browser melody JSON is independent of both the laptop pipeline and the drum JSON. A future bridge would need an explicit mapping. An API would require its own consent, access and retention design. Neither bridge nor API ships here.

## Verification

```sh
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

The studio at [desktop](images/studio-desktop.png) and [phone](images/studio-phone.png) size. On a phone, Play and Hear original stay in a bar at the bottom. With a note focused, up and down change its pitch.

An existing Chromium binary can be selected with `CHROMIUM`. Playwright starts Vite preview on loopback port 4179, checks desktop and touch layouts, compares actual WAV bytes and exercises the offline HTML with network access disabled. The tests save screenshots under `test-results/`. The Node suite covers pitch mapping, immutability, synthesis, WAV structure and the original drum bench. The nested `groove/package.json` keeps its CommonJS tests working under the root ES module package.

Run `python -m pytest` separately in the engine environment. See the [legacy studio](../studio/README.md) and [drum editor](../groove/README.md) for their independent browser checks.
