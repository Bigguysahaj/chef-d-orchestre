# Can a musician rebuild two bars by ear?

**The bet** is that someone can take two bars they can hear but cannot quite play, inspect a first pass, fix the few details that matter and replay the feel faster than with their usual tools. A useful outcome is being able to say why the groove works and reuse it with another kit.

Chef d’Orchestre asks what was played. AfterBeat asks how you played. The existing [flavour engine](blueprint.md) takes an additional creative step. It explains the source, transforms a melody into a bassline and renders a new arrangement. The editor explores how a musician might supply a corrected rhythm to that process in the future.

## What already exists

- [Ableton Live](https://www.ableton.com/en/manual/converting-audio-to-midi/) provides drum conversion and transient editing. Compare the effort to get an acceptable result, including corrections and kit mapping.
- [Moises](https://moises.ai/products/moises-app/) supports isolating parts and practicing sections. A musician could start here with their own drum stem.
- [Sonic Visualiser](https://www.sonicvisualiser.org/features.html) supports close inspection and annotations. Use it as a reference for checking labels.
- [Basic Pitch](https://github.com/spotify/basic-pitch) focuses on pitched notes. Our initial drum baseline measures changes in signal energy.

The [community reading list](GLOSSARY.md#practice-and-field-notes) suggests three failure modes worth watching. Timing drifts across a loop, the kit plays the wrong sounds, or replacement removes dynamics. These are anecdotes. The hypothesis to test is that a quick correction loop with audible A/B and preserved timing makes the workflow easier.

## Editor experiments

These labels track the editor separately from the engine’s existing Milestone 1.

### M0 · Find likely attacks

Match each predicted onset to at most one unused reference onset within ±30 ms in chronological order. Score unique attack times, so simultaneous instruments count once. Precision is the fraction of predictions matched. Recall is the fraction of reference times recovered. F1 is their harmonic mean. Timing MAE averages absolute errors over matched pairs only.

Target F1 ≥ 0.90 on each simple nonempty generated fixture, with silence producing zero markers. The 48 kHz bench produced the following results.

| Fixture | Matched / reference | Precision | Recall | F1 | MAE (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Silence | 0 / 0, no detections | — | — | — | — |
| Loud then weak snare | 2 / 2 | 1 | 1 | 1 | 0 |
| 35 ms flam | 2 / 2 | 1 | 1 | 1 | 1.00 |
| Ringing 110 Hz tone | 1 / 1 | 1 | 1 | 1 | 0 |
| Coincident kick and hat | 1 / 1 | 1 | 1 | 1 | 0 |
| Off-grid pattern | 3 / 3 | 1 | 1 | 1 | 0.035 |
| Pocket Shuffle, layered diagnostic | 17 / 25 | 1 | 0.68 | 0.81 | 0.078 |

The demo has 27 instrument events, including two simultaneous pairs. Its written score loads for immediate editing. Running detection from audio misses eight unique times, especially near other hits. The simple cases exercise code that was tuned against them. Real-loop accuracy remains unknown. Next add held-out, permissioned examples with different kits, rooms and bleed. Track close-pair recall separately before changing the minimum gap.

### M1 · Preserve edits through export

In a served browser, open a WAV, seek, compare original and rebuilt playback, set the grid, correct the events and restore JSON. Read MIDI with a separate parser. Require the same supported event count, note mapping and velocities, and ≤2 ms error per onset. The 27-event example at 97.5 BPM retained its 58 ms beat marker within tolerance and the largest onset error was 0.18 ms. The two-hit retrigger also passed. [Reproduce the tests](../groove/README.md#reproduce-the-checks).

A real listening check and DAW import are still needed. Test whether marker placement, note lengths and kit assignments survive the musician’s actual setup. A closed hi-hat map cannot express every articulation.

### M2 · Test whether correction saves time

Recruit five drummers or producers with three short loops each that they own. Include a straightforward pattern, quiet strokes and overlapping attacks. Have each participant use both their usual workflow and the editor, counterbalancing order to reduce learning effects. Start the timer at file open and stop at an accepted, replayable export. Let participants reject a take. Record failures separately and include them in the completion rate.

Ask what they heard, what they corrected and whether they would reuse the tool. Log time to first useful playback, total time, corrections per bar by type, missed ghost notes, false doubles, co-onsets, remapping effort and failed imports. Collect notes with consent and keep recordings private. Compare paired time savings for accepted loops and report counts alongside medians.

**Decision rule to test** — at least 30% median time saved and four of five participants willing to reuse it, with no fall in completion rate. This study has not run. If most time goes into assigning voices, test per-lane shortcuts and kit presets first. If timing dominates, try a zoomed view and local audition. If musicians prefer the current workflow, examine the rejected takes before widening scope.

## Later, if the bet holds

Offer a reversible choice between the reconstructed groove and the CLI’s generated two-step part. Keep the source time, edited time and any tempo-scaled arrangement separate. Explain one change at a time in the [layered preview](references-and-ideas.md). Test a drummer’s ability to recreate the beat from the explanation.

Defer full-song or full-mix drum transcription, stem separation in the editor, instrument classifiers, variable tempo maps, velocity inference and notation. No hosting, paid inference, publishing or recording collection is needed to run these experiments.
