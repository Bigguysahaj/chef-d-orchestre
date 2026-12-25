# Turn a hum into editable notes

1. From the repository root run `npm ci && npm run build`, then `npm run preview`. Visit the printed localhost address. The built `dist/index.html` also works offline for files and examples.
2. Choose **Hum or import**. Try the generated **sample hum**, record one melody in a quiet room, or open a short audio file. Leave some silence between repeated notes. Analysis runs when you choose a clip.
3. Play **Source** for the audio, **Rebuild** for the editable tune and **First pass** for the initial estimate. Each plays from the beginning. To compare the same short region of all three, select a note and check **Play selected section only**. The region includes 200 ms on either side. Scroll horizontally to later notes. The grid always shows your corrections. Select a note to hear its pitch. Use the left and right arrows to navigate and Escape to stop playback.
4. Raise or lower by a semitone. Enter whole milliseconds for Start or End and press Enter. Notes must be at least 60 ms long and cannot overlap. Split divides the note in half. Merge next extends the first pitch through the following note. Add note inserts up to 350 ms into the next available gap, wrapping to the beginning. Delete and Undo handle mistakes.
5. Save WAV or MIDI to hear the tune elsewhere. Save **both source WAV and JSON** to keep editing. After reloading, open the saved WAV under **Hum or import**, then choose **Load JSON**. Nothing persists after a reload unless you save it.

## Recording and privacy

Microphone access needs browser support, a secure context such as HTTPS or localhost, and permission. A downloaded HTML file or an in-app viewer may block it. Use **Open audio** if needed. Recording ends after nine seconds or when you press Stop recording. Leaving the recorder or hiding the tab during recording discards it and releases the microphone. This app makes no audio uploads. It does not request access until you press Record hum.

Import a 0.35–20 second clip of up to 12 MB. PCM WAV is the safest format. Other codecs depend on the browser. Decoding runs locally at 48 kHz and combines channels to mono. Source WAV saves this mono version, not the original container. Keep your original file separately.

## Check the result

The generated four-second hum has A3, C4, D4, E4 and C4 at 200, 820, 1440, 2450 and 3070 ms. There is a rest before E4. Try changing the first note to A♯3, moving its start to 201 ms, splitting it and merging it again. Verify the original and first pass remain unchanged. Reopen the corrections and compare the exported WAV. Try silence, an invalid file and a different recording of the same duration. None should silently manufacture notes or apply another clip’s edits.

The detector estimates one stable pitch at a time. Glides, vibrato, octave errors, repeated notes without a break and short attacks need manual review. Silence becomes an empty grid. For a real microphone check, sing the five notes on a device you own, compare the pitches and rest by ear, and check that the browser recording light turns off.

## Rebuild a short track

Choose **Hum or import → Try 12s track**. [Amber Steps](../web/src/excerpt.ts) is an original, synthesized lead, kick and shaker at 80 BPM. The app runs the same audio detector on the mixture as it does on an import. You can also save its source WAV and reopen it with **Open audio**, or try your own permitted 10–20 second excerpt.

1. Play Source, then Rebuild. The grid targets the main tune. The backing drums remain audible only in the source.
2. Select note 6, the long A4 near 3.75 seconds. Check **Play selected section only** and compare the two attacks in the source with the one estimated note.
3. Press **Split**. The second half is selected. Set Start to 4500 ms and press Enter. Uncheck the section option to compare the full performance against First pass and Source. The corrected grid now has 16 notes.
4. Export MIDI and WAV. Save source WAV and JSON, then reopen both. Verify the second A4 begins at 4500 ms. WAV and MIDI always cover the whole tune, including rests.

| Bar | Written pitches, one per beat | Pass and correction |
| --- | --- | --- |
| 1 | D4 F4 A4 G4 | Four attacks |
| 2 | F4 A4 A4 C5 | Three attacks. Split the repeated A4 and adjust the new start. |
| 3 | B♭4 G4 E4 C4 | Four attacks. B♭4 appears as A♯4. |
| 4 | D4 F4 E4 D4 | Four attacks |

The regression fixture matches 15 of 16 reference attacks with the correct pitch within ±30 ms, zero extras and 14 ms mean absolute error over matches. One attack is missing because the 30 ms gap joins the two A4 notes. The browser test corrects it in two actions in bar 2, with no corrections in the other bars. It checks the 16 pitches, the new attack, and byte-identical WAV and MIDI exports after reopening. This measures only this example. Other mixes may yield bass pitches, extra events or missing notes. No source separation, chord transcription, full-song processing or remastering is performed.
