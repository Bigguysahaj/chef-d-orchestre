# Turn a hum into editable notes

1. From the repository root run `npm ci && npm run build`, then `npm run preview`. Visit the printed localhost address. The built `dist/index.html` also works offline for files and examples.
2. Choose **Hum or import**. Try the generated **sample hum**, record one melody in a quiet room, or open a short audio file. Leave some silence between repeated notes. Analysis runs when you choose a clip.
3. Play **Source** for the audio, **Rebuild** for the editable tune and **First pass** for the initial estimate. Each plays from the beginning. Scroll horizontally to later notes. The grid always shows your corrections. Select a note to hear its pitch. Use the left and right arrows to navigate and Escape to stop playback.
4. Raise or lower by a semitone. Enter whole milliseconds for Start or End and press Enter. Notes must be at least 60 ms long and cannot overlap. Split divides the note in half. Merge next extends the first pitch through the following note. Add note inserts up to 350 ms into the next available gap, wrapping to the beginning. Delete and Undo handle mistakes.
5. Save WAV or MIDI to hear the tune elsewhere. Save **both source WAV and JSON** to keep editing. After reloading, open the saved WAV under **Hum or import**, then choose **Load JSON**. Nothing persists after a reload unless you save it.

## Recording and privacy

Microphone access needs browser support, a secure context such as HTTPS or localhost, and permission. A downloaded HTML file or an in-app viewer may block it. Use **Open audio** if needed. Recording ends after nine seconds or when you press Stop recording. Leaving the recorder or hiding the tab during recording discards it and releases the microphone. This app makes no audio uploads. It does not request access until you press Record hum.

Import a 0.35–10 second clip of up to 12 MB. PCM WAV is the safest format. Other codecs depend on the browser. Decoding runs locally at 48 kHz and combines channels to mono. Source WAV saves this mono version, not the original container. Keep your original file separately.

## Check the result

The generated four-second hum has A3, C4, D4, E4 and C4 at 200, 820, 1440, 2450 and 3070 ms. There is a rest before E4. Try changing the first note to A♯3, moving its start to 201 ms, splitting it and merging it again. Verify the original and first pass remain unchanged. Reopen the corrections and compare the exported WAV. Try silence, an invalid file and a different recording of the same duration. None should silently manufacture notes or apply another clip’s edits.

The detector estimates one stable pitch at a time. Glides, vibrato, octave errors, repeated notes without a break and short attacks need manual review. Silence becomes an empty grid. For a real microphone check, sing the five notes on a device you own, compare the pitches and rest by ear, and check that the browser recording light turns off.
