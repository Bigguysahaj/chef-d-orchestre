# From a written phrase to a corrected arrangement

This is the product sequence. The [drum experiments](ROADMAP.md) measure onset quality and correction effort separately. The [engine blueprint](blueprint.md) covers the laptop pipeline. See the [high-level design](HLD.md) for the browser data flow.

## 1 · Existing demo baseline

The laptop engine analyzes and transforms a phrase. The original guided listening room uses a synthetic D Dorian example, and the drum editor supports correction by ear.

**Acceptance test.** Run the engine tests, build the original studio and play the four bars offline. Rebuild the drum demo, export its events, then load them against the same WAV. Check event count and played timing. Keep private recordings out of the repository.

## 2 · React GUI

Start with Play. Raise the selected F4 to G4 and hear the bass move from B1 to A1. Replay the edit and compare it with the original at the same speed. Save the part or open the drum editor for a separate loop.

**Acceptance test.** Build with `npm ci && npm run build` on a machine without Python on PATH. In desktop and phone layouts, complete the edit and compare without setup. Verify a non-silent 48 kHz WAV, that only the selected beat changed and that the original exports identically. Open the standalone file offline, import a drum WAV, correct a hit and download JSON and MIDI. Check keyboard operation and reduced motion.

## 3 · One short voice note

Start with a short, single-voice recording made by the musician. The [local melody editor](MELODY.md) estimates pitches in the browser and stores raw estimates and corrections separately with millisecond start and end times. The synthetic hum is the repeatable baseline. A real-device singing check remains a listening task.

**Acceptance test.** Sing a known five-note phrase, leave a rest and extract it locally. Compare the first pass with a hand annotation. Correct a wrong pitch, split or merge a note and adjust an onset. Replay against the recording and reopen the saved corrections with timing intact. Silence must produce an empty state. Reject mismatched files with an explanation. Complete the exercise offline.

**Out of scope.** Uploaded extraction, an always-on service and automatic processing of multiple simultaneous voices.

## 4 · A short track excerpt

Use 10–20 seconds from a track the musician owns or has permission to process. The target is one prominent lead. [Amber Steps](MELODY.md#rebuild-a-short-track) exercises the shared correction grid on a 12-second mix. Compare source, unedited pass and revised notes independently or within the selected region. Timing edits prevent overlapping notes. Use the separate drum editor for rhythm work.

**Acceptance test.** Hand-label one permitted excerpt. Record missing and extra events and corrections per bar. Compare source and reconstruction, correct the chosen part, save and reopen it, then check the exported notes against the corrected grid. Have the musician confirm the result is usable. Record unresolved passages explicitly.

**Out of scope.** Arbitrary song links, automatic full-mix transcription, and a claim that every instrument can be isolated.

## 5 · Arrangement and remastering, later exploration

Build an arrangement from accepted sections. Keep original takes, corrected parts and mix decisions independently revisable. Assess remastering on owned mixes with level-matched listening tests.

**Acceptance test.** Arrange two corrected sections, revise one part, reopen the project and render the same timeline without missing events or clipping. Compare section boundaries and loudness against the reference. Demonstrate that earlier edits remain recoverable.

**Limit.** Estimated stems can contain bleed and artifacts. Recovering the original studio stems from a compressed mix is outside the promise of this product.

Hosting, public uploads, paid processing and user accounts are outside this milestone. Sections labeled planned or later describe future work.
