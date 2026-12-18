# Listening room

Run from the repository root after following the [engine install instructions](../README.md#install).

```sh
python studio/build.py
```

Open `runs/Phrase-studio.html` in a browser with Web Audio. It contains all scripts, CSS, the [OFL-licensed Quattrocento font](OFL.txt) and the generated demo score. The optional first argument selects a different output file. The build does not need a recording or a model download.

## Listen and edit

1. Choose **Turn a melody into bass**, then a part. **Skip to studio** opens the controls directly.
2. Switch between melody, bass and full beat. The melody starts at 100 BPM. The bass and drum arrangement start at 172 BPM. To compare them at the same speed, type the same tempo for both.
3. Select a column. Try changing F4 to G4. The bass moves from B1 to A1 as the melody climbs. Hear pair plays both notes in sequence. Plus and minus move one D Dorian scale step. This exercise fixes the pivot at D. A high D5 reflects below the playable range, so its bass moves up an octave.
4. Save the currently selected layer as a four-bar 48 kHz mono WAV. Melody changes live only in memory. Reset restores the written notes and default tempos.
5. Choose **Groove editor** to open the [standalone drum tool](../groove/README.md) without losing the melody. Select the demo or open a clean local drum WAV. Save JSON and MIDI before switching files. Drums edited there do not replace the phrase studio’s backing pattern.

## Which part runs where?

The build reads the [synthetic fixture](../src/flavour/fixture.py), [inversion](../src/flavour/transforms/invert_bass.py) and [drum generator](../src/flavour/drums.py). It embeds 16 melody and bass pairs and four bars of drum events. Browser synthesis uses simpler timbres and treats open and closed hats alike. The original Python pipeline handles audio-to-melody analysis, optional stems, long-form 24-bit FLAC rendering and video. It remains independent of the web interface.

The reference baseline is Git commit `b45005d`. The five-stage engine was added in `865d715`. The next local commit `82770ad` added the drum workbench and its guides. The listening room adds the two-question path, editable melodic phrase and browser WAV rendering.

## Check the standalone experience

```sh
python -m pytest
node --test groove/tests/bench.cjs
python -m pip install playwright mido
python -m playwright install chromium
python studio/build.py
python studio/check_browser.py
```

The browser checks use a generated sample and temporary downloads. They cover keyboard controls, reduced motion, mobile and desktop widths, back and skip, layer selection, timing and pitch edits, WAV data and duration, event preservation between workspaces, MIDI parsing and local import. The optional CHROMIUM variable points to an existing executable. Screenshots used for layout checks stay under the ignored runs directory.
