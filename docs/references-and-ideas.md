# References and ideas

Sahaj's source clips, the product picture they imply, and the musical notes to carry into later milestones. Milestone 1 already does the diatonic inversion, the lossless FLAC, and a first version of the layer-by-layer preview. Everything marked future is not built yet.

### 1. Core Inspiration & Reference Links

#### Cowboy Bebop "Rush" → DnB melodic inversion

[https://x.com/_mnat_/status/2131577159823294553](https://x.com/_mnat_/status/2131577159823294553) by `@_mnat_`.

An AI rewrite of Cowboy Bebop's "Rush" as drum & bass: transcribe the sax melody and invert it into a bassline over DnB. That clip is the reason this project exists. "Rush" is copyrighted. It is never a fixture, and a run made from it stays private.

The product vision, in order:

1. Feed it a track.
2. Learn its flavour, and teach that flavour back to the user.
3. Transform it into a new beat.
4. Render a lossless 24-bit `.flac`.
5. Future export for SoundCloud, X, and YouTube, always behind explicit user approval. Copyrighted test clips stay private.

#### Eminem "Stan" / Dido "Thank You" stem-by-stem teardown

[https://x.com/geo_diplo/status/2133039954964173058/video/1](https://x.com/geo_diplo/status/2133039954964173058/video/1). Originally `@byrdo_metalhead` post `2132060508228300802`.

A 69-second breakdown. It moves in this order: the target track at 80 BPM, then the source sample, then isolated layers one by one, each with a one-line explanation of the change (EQ filter cuts, rain/thunder texture, a doubled kick at the bar start, a sustained bass), then the full rebuild, then a mid-bar A/B against the original.

That sequence is the gold-standard template for `preview.mp4` and `flavour.md`: one layer at a time, one sentence per change, then the rebuild, then the A/B.

### 2. Musical & Audio-Tech Learnings for the Roadmap

#### Oscilloscope / XY phase-shifted visuals

[https://youtube.com/shorts/WBT6tx2YZBo](https://youtube.com/shorts/WBT6tx2YZBo) — fib0's *Bad Apple* on a 1960s oscilloscope.

Left is X and right is Y in stereo. Pitch is the redraw rate. A 64-band all-pass phase shift lets real music draw shapes. Future visual export mode for `preview.mp4`, beside the piano roll.

#### Harmony as geometry — Torus & Tonnetz voice leading

[https://youtube.com/shorts/XETJ6-rfLI4](https://youtube.com/shorts/XETJ6-rfLI4) — Áureo Puerta Carreño's torus pattern, plus Tonnetz minimal-motion voice leading. The example path is C → Am → F → Dm, moving one note at a time.

Future harmonic transforms: neo-Riemannian P/L/R moves and minimal voice-leading reharmonization. Future visuals: the chord path drawn as geometry, not only as chord symbols.

#### ADSR envelope shaping

[https://www.instagram.com/reel/De9tTyQulaV/](https://www.instagram.com/reel/De9tTyQulaV/) — So Wylie.

Attack, Decay, Sustain, Release as a flavour dimension, not only a synth knob. Future `flavour.json` field: an articulation and envelope profile. Future synth and bass patch controls that follow that profile.

#### Guitar-first "learn it yourself" coaching

Two references:

- [https://youtube.com/shorts/TK9VaZlZGUs](https://youtube.com/shorts/TK9VaZlZGUs) — Lizzie Skevington's structured practice.
- [https://www.instagram.com/reel/DfRtoL9Shfn/](https://www.instagram.com/reel/DfRtoL9Shfn/) — `@gojangnanradio` guitar 101.

Tailored to an early electric guitarist practicing 12-bar blues in A: A minor pentatonic and the blues scale, 3-note shell chords (A7, D7, E7), 7th arpeggios, and chromatic patterns.

Future `flavour.md` upgrade: from the extracted key, scale, and main motif, write playable guitar tabs with verified fret positions and tempo targets, so every run is also a practice exercise.
