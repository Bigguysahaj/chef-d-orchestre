# What did I hear?

Start with [Pocket Shuffle](../groove/README.md). Listen for the backbeat, switch from A to B and follow one snare through the editor. A **hit** is a stroke, a **note** describes a musical event and a **slice** is a piece of recorded audio. You can replace a snare note’s sound while keeping its timing. A slice keeps the sound and anything else recorded with it.

## Choose the right operation

| What you want | Term | What changes |
| --- | --- | --- |
| Play pieces of a recording on pads | Slicing | Cut the waveform at chosen boundaries, often near transients. |
| Get a rhythm you can edit | Drum transcription | Estimate events such as onset time and drum class. Some transcribers also estimate strength. |
| Recover a played tune | Note transcription | Estimate pitch and onset, often duration or offset too. A chord can produce several simultaneous notes. |
| Hear a drum track in isolation | Source separation | Estimate an audio **stem**, such as drums or bass. Other instruments leaking through are **bleed**. |
| Replace a recorded kick | Triggering | Use detected attacks to fire another sound. Blending keeps some original audio. |
| Learn why a beat works | Reconstruction | Rebuild the parts, compare by ear, correct differences and explain them. |

[Live’s conversion guide](https://www.ableton.com/en/manual/converting-audio-to-midi/) illustrates both slicing and drum conversion. For pitched material, [Basic Pitch](https://github.com/spotify/basic-pitch) is a useful reference.

## Read the waveform

- **Transient** means a short burst of change, often a stick impact. **Onset** is the instant you mark as the beginning. A detection algorithm may peak slightly later. **Backtracking** moves a marker toward the preceding energy minimum. See [librosa’s onset tutorial](https://librosa.org/doc/main/auto_tutorials/01-intro/05-onsets.html).
- **Offset** is an event’s end. A cymbal can ring through several later hits. **Overlap** describes those sounds sharing time. A MIDI note-off can be earlier than the audible end of a one-shot sample.
- **Envelope** describes how loudness evolves. **ADSR** names attack, decay, sustain and release. **RMS** summarizes signal level over a window. **Spectral flux** measures change across frequency bands and can reveal a quiet hat over a sustained kick.
- **Silence** is a useful negative control. A detector should produce zero hits. A **noise floor** is the background level, and a **threshold** is the boundary an attack must cross.
- **Co-onsets** are simultaneous attacks. A kick and hat at zero in the demo are two events sharing one onset. One marker only tells you when to listen. Add the other voice manually.

## Repair the event list

| Symptom | Language to use | Try this |
| --- | --- | --- |
| Two strokes collapsed into one | Under-segmentation, missed retrigger, note splitting | Split, then move the second hit to its attack. On pitched material, check for a repeated pitch with a fresh attack. |
| One ringing snare fires twice | False double, over-segmentation | Merge the extra event after listening. A detector’s minimum gap or **refractory period** trades fewer doubles for more missed strokes. |
| A little tap leads into a main stroke | Flam | Keep the grace stroke close and softer. The demo ends with snares at 3473 and 3514 ms. |
| A faint stroke sits between accents | Ghost note | Add a low-velocity hit. Listen before deleting quiet events. |
| A rapid stream becomes a smear | Roll or buzz roll | Slow the source in a DAW and count discernible attacks. Very close strokes may be impossible to resolve individually. |
| A clear snare becomes a kick | Class error or mapping error | First inspect the event’s assigned instrument. Then check which sample the MIDI note triggers. |

**MIDI mapping** connects a note number to a kit sound. Here 36 triggers kick, 38 snare and 42 closed hat. **Velocity** is a performance control. It can change sample layer or timbre as well as level. **Amplitude** measures the waveform. Compression, microphone distance and overlapping sounds make velocity hard to infer from amplitude.

## Locate the feel

1. Count four beats per bar. The first is the **downbeat**. A pickup before it is an **anacrusis**. The snare accent on two and four is a **backbeat**.
2. At 120 **BPM**, a quarter note lasts 500 ms. **Subdivisions** split each beat into eighths (250 ms) or sixteenths (125 ms). A **triplet** divides the same span into three equal parts. An accent in a weak position creates **syncopation**.
3. Inspect the hat at 268 ms. The pair divides the beat 268 to 232, or 53.6% to 46.4%. That alternating long-short pattern is **swing**. The snare at 511 ms sits 11 ms behind beat two. These small departures are **microtiming**. The recurring combination of timing, accents and articulation contributes to a **groove**.
4. **Quantization** moves events toward a grid. Save raw events before trying it. **Humanization** introduces deliberate variation. Neither operation can recover a particular performance after its original timing has been discarded.
5. If every other beat lines up, check **half-time** or **double-time** interpretations, such as counting 86 or 172 BPM. A fixed displacement suggests the first beat needs adjusting. Growing error suggests a tempo mismatch. Changing rates of error can indicate **tempo drift**. See [time-varying beat tracking](https://librosa.org/doc/latest/auto_tutorials/03-advanced/plot_dynamic_beat.html).

## Follow a melody into the engine

The [blueprint](blueprint.md) follows a second path. **Chroma** groups pitches by their twelve pitch classes across octaves. A **tonic** is the tonal home. A **mode** supplies the interval pattern above it. In D Dorian, D E F G A B C are scale degrees one through seven. A **motif** is a short recurring musical idea.

**Diatonic inversion** reflects scale steps around a **pivot**. From D, F is two scale steps up. Two down gives B below D. In the fixture the engine then moves this B into the bass register at B1. **Voice leading** describes how individual notes move from chord to chord. A **Reese** layers detuned bass oscillators. **Sidechain compression** can duck the bass when the kick hits. Listen for these choices in the layer-by-layer preview described in [references and ideas](references-and-ideas.md).

## Practice and field notes

Try a silent bar, one sustained tone, a quiet hit after a loud one, a 35 ms flam and two voices starting together. Predict the number of **onsets** and **events** separately before using Find onsets. Compare with the [fixture bench](../groove/tests/bench.cjs).

These producer discussions offer questions to test, not accuracy measurements. Read about [grid alignment and kit mappings](https://www.reddit.com/r/ableton/comments/1sycm3i/how_to_correct_convert_drums_into_midi/), [turning a drum part into a loop](https://www.reddit.com/r/ableton/comments/17t5p1t) and [timing and dynamics during replacement](https://www.reddit.com/r/ableton/comments/1b3oh82). For annotated drum research, explore [ADTOF](https://github.com/MZehren/ADTOF) and [MDB Drums](https://github.com/CarlSouthall/MDBDrums). Check dataset terms before using recordings.
