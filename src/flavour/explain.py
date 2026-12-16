"""Stage 05's plain-English lesson, written from the JSON artifacts."""

from __future__ import annotations


def render_markdown(flavour: dict, transform: dict) -> str:
    key = flavour["key"]
    mode = flavour["mode"]
    tempo = float(flavour["tempo_bpm"])
    target = float(transform["target_tempo_bpm"])
    pivot = transform["pivot"]
    note_range = flavour["note_range"]
    lines: list[str] = []
    lines.append(f"# {key} {mode}")
    lines.append("")
    lines.append(
        f"This phrase moves at **{tempo:.1f} BPM** in **{key} {mode}** "
        f"(confidence {float(flavour['key_confidence']):.2f}), "
        f"in {flavour['time_signature']}."
    )
    lines.append("")
    lines.append(
        f"The melody spans **{note_range['low']}–{note_range['high']}**. "
        f"Swing sits at {float(flavour['swing_ratio']):.2f}, where 0.50 is straight. "
        f"Transcription used `{flavour.get('transcription_method', 'pyin')}` "
        f"on the {', '.join(flavour.get('stems_used') or ['mix'])} stem."
    )
    lines.append("")
    lines.append(_intervals_sentence(flavour))
    lines.append(_chords_sentence(flavour))
    lines.append(_sections_sentence(flavour))
    lines.append("")
    lines.append("## The inversion")
    lines.append("")
    lines.append(
        f"The pivot is the {pivot['policy']} note, **{pivot['note']}** "
        f"(degree {pivot['degree_name']}). Each melody note is reflected around that "
        f"pivot inside {key} {mode}: an interval of N scale steps up becomes N scale "
        f"steps down. The reflection follows the scale, so the bass stays in the key."
    )
    lines.append("")
    lines.append(_worked_example(transform["mappings"], pivot))
    lines.append("")
    lines.append(
        "The reflected line is then dropped two octaves and folded into E1–E3. "
        f"Rhythm is kept in beats and quantized to sixteenths, then the clock "
        f"changes from {tempo:.1f} BPM to {target:.0f} BPM. A quarter note is still "
        f"a quarter note; it just goes by faster."
    )
    lines.append("")
    lines.append(transform.get("out_of_key_policy", ""))
    lines.append("")
    lines.append("## The drums")
    lines.append("")
    lines.append(_drums_paragraph(transform.get("drums") or {}, target))
    lines.append("")
    loops = transform.get("loops", 1)
    lines.append(
        f"The phrase is {transform.get('phrase_bars', '?')} bars. "
        f"It loops {loops} times, about {float(transform.get('duration_sec', 0)):.1f} seconds, "
        f"so the render lands in the 30–60 second range."
    )
    lines.append("")
    lines.append("## Note by note")
    lines.append("")
    lines.append("| # | Melody | Degree | Inverted degree | Bass |")
    lines.append("| --- | --- | --- | --- | --- |")
    mappings = transform["mappings"]
    shown = mappings[:48]
    for item in shown:
        snap = " (snapped)" if item.get("snapped") else ""
        lines.append(
            f"| {item['index'] + 1} | {item['original_note']}{snap} | "
            f"{item['original_degree_name']} | {item['inverted_degree_name']} | "
            f"{item['bass_note']} |"
        )
    if len(mappings) > len(shown):
        lines.append("")
        lines.append(f"The table shows the first {len(shown)} of {len(mappings)} notes.")
    lines.append("")
    lines.append("## What to listen for")
    lines.append("")
    lines.append(
        f"The bass rhythm matches the melody. The pitches are the melody turned upside "
        f"down inside {key} {mode}, an octave or two lower. The kick is a two-step "
        f"pattern rather than a kick on every beat, the snare lands on 2 and 4, and "
        f"the hats keep the sixteenths moving. The kick ducks the bass for a moment "
        f"each time it hits."
    )
    lines.append("")
    return "\n".join(lines)


def _intervals_sentence(flavour: dict) -> str:
    intervals = flavour.get("top_intervals") or []
    if not intervals:
        return "There isn't a clear favourite interval."
    names = ", ".join(f"{item['name']} ×{item['count']}" for item in intervals[:3])
    degrees = flavour.get("scale_degrees_used") or []
    degree_text = ", ".join(str(d) for d in degrees) if degrees else "—"
    motifs = flavour.get("motif_lengths") or []
    phrases = flavour.get("phrase_lengths") or []
    return (
        f"The most common melodic intervals are {names}. "
        f"Scale degrees used (0 is the tonic): {degree_text}. "
        f"Phrase lengths in beats: {_fmt_list(phrases)}. "
        f"Motif lengths in beats: {_fmt_list(motifs)}."
    )


def _chords_sentence(flavour: dict) -> str:
    guesses = flavour.get("chord_guesses") or []
    if not guesses:
        return ""
    bits = [f"bar {item['bar']} {item['chord']}" for item in guesses[:8]]
    return "Chord guesses from the melody notes: " + "; ".join(bits) + "."


def _sections_sentence(flavour: dict) -> str:
    sections = flavour.get("sections") or []
    if not sections:
        return ""
    bits = []
    for section in sections[:6]:
        bits.append(
            f"{section['name']} energy {float(section['energy']):.3f}, "
            f"onsets/sec {float(section['onset_density']):.2f}"
        )
    return "Sections: " + "; ".join(bits) + "."


def _worked_example(mappings: list[dict], pivot: dict) -> str:
    if not mappings:
        return "The melody was empty, so there is nothing to invert."
    first = mappings[0]
    sentence = (
        f"{first['original_note']} is degree {first['original_degree_name']}. "
        f"Reflected around {pivot['note']} it is degree {first['inverted_degree_name']} "
        f"({first['inverted_note']}), and in the bass that is **{first['bass_note']}**."
    )
    if len(mappings) == 1:
        return sentence
    second = mappings[1]
    sentence += (
        f" The next note, {second['original_note']} "
        f"(degree {second['original_degree_name']}), reflects to degree "
        f"{second['inverted_degree_name']} and is played as **{second['bass_note']}**."
    )
    return sentence


def _drums_paragraph(drums: dict, target: float) -> str:
    if not drums:
        return f"Drums are a {target:.0f} BPM pattern."
    even = _steps(drums.get("kick_steps_even_bars"))
    odd = _steps(drums.get("kick_steps_odd_bars"))
    snares = _steps(drums.get("snare_steps"))
    return (
        f"A {drums.get('style', 'two-step')} pattern at {target:.0f} BPM. "
        f"Kicks fall on sixteenths {even} in even bars and {odd} in odd bars "
        f"(counting from 0). Snares are on {snares}. "
        f"Ghost snares are quieter hits around them, and closed hats run on every "
        f"sixteenth, with an open hat on the & of 4 in odd bars. "
        f"Velocities vary a little from hit to hit. Timing stays on the sixteenth grid."
    )


def _steps(values) -> str:
    if not values:
        return "—"
    return ", ".join(str(v) for v in values)


def _fmt_list(values) -> str:
    if not values:
        return "—"
    return ", ".join(f"{float(v):.2f}" for v in values)
