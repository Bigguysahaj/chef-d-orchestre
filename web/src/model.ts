import score from './demo.json' with { type: 'json' }

export const layers = ['Melody', 'Bass', 'Full beat'] as const
export type Layer = typeof layers[number]
export type Phrase = readonly number[]
export const original: Phrase = Object.freeze(score.steps)
export const pitches = score.pitches
export const drums = score.drums
export const defaultTempos: Record<Layer, number> = {
  Melody: score.melodyBpm, Bass: score.beatBpm, 'Full beat': score.beatBpm,
}

export function moveNote(notes: Phrase, index: number, amount: 1 | -1): Phrase {
  const next = notes[index] + amount
  if (!Number.isInteger(next) || next < 0 || next >= pitches.length) return notes
  return notes.map((value, i) => i === index ? next : value)
}

export function pair(step: number) {
  return { melody: pitches[step], bass: score.mirrored[step] }
}

export function nameOf(midi: number) {
  return 'C C♯ D D♯ E F F♯ G G♯ A A♯ B'.split(' ')[midi % 12] + (Math.floor(midi / 12) - 1)
}
