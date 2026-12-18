"""Optional maintainer tool. Only the synthetic fixture and its note map are exported."""
import json
from pathlib import Path

from flavour.drums import TARGET_BPM, build_drum_notes
from flavour.fixture import BPM, musical_notes
from flavour.notes import Note
from flavour.transforms.invert_bass import invert_bass


def score():
    key = dict(mode="dorian", key="D", tonic_pc=2, tempo_bpm=BPM)
    melody = musical_notes()
    phrase = invert_bass(melody, key)["phrase_bass_notes"]
    pitches = [62, 64, 65, 67, 69, 71, 72, 74]
    beat = 60 / BPM
    scale = [Note(i * beat, beat, pitch) for i, pitch in enumerate(pitches)]
    mirrored = [n.midi for n in invert_bass(scale, key)["phrase_bass_notes"]]
    steps = [pitches.index(n.midi) for n in melody]
    assert [mirrored[i] for i in steps] == [n.midi for n in phrase]
    drums = [
        [round(n.start * TARGET_BPM / 60, 4), n.midi, n.velocity]
        for n in build_drum_notes(4)
    ]
    return dict(melodyBpm=BPM, beatBpm=TARGET_BPM, pitches=pitches,
                mirrored=mirrored, steps=steps, drums=drums)


if __name__ == "__main__":
    path = Path(__file__).parent / "src" / "demo.json"
    path.write_text(json.dumps(score(), separators=(",", ":")) + "\n", encoding="utf-8")
