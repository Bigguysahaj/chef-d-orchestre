import { drums, pair, type Layer, type Phrase } from './model.ts'

export const rate = 48000
const tau = Math.PI * 2

export function tone(pcm: Float32Array, note: number, start: number, duration: number, bass: boolean) {
  const freq = 440 * 2 ** ((note - 69) / 12)
  const offset = Math.round(start * rate)
  for (let i = 0; i < duration * rate && i + offset < pcm.length; i++) {
    const time = i / rate
    const phase = tau * freq * time
    const gain = Math.min(1, time * 180, (duration - time) * 60) * Math.exp(-time * (bass ? 2 : 4))
    const second = Math.sin(phase * (bass ? 2.007 : 2))
    pcm[i + offset] += gain * (0.34 * Math.sin(phase) +
      (bass ? 0.2 : 0.11) * second + (bass ? 0.1 : 0.04) * Math.sin(phase * 3))
  }
}

// The checked-in pattern contains MIDI pitches and velocities, never recorded audio.
function rhythm(pcm: Float32Array, secondsPerBeat: number) {
  let seed = 172
  for (const [beat, pitch, velocity] of drums) {
    const offset = Math.round(beat * secondsPerBeat * rate)
    const decay = pitch === 36 ? .064 : pitch === 38 ? .048 : pitch === 46 ? .065 : .018
    let previous = 0
    for (let i = 0; i < decay * 7 * rate && offset + i < pcm.length; i++) {
      const t = i / rate
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0
      const noise = seed / 2147483648 - 1
      const sample = pitch === 36 ? Math.sin(tau * (52 * t + 2 * (1 - Math.exp(-100 * t))))
        : pitch === 38 ? .7 * noise + .42 * Math.sin(tau * 177 * t)
        : .36 * (noise - previous)
      pcm[offset + i] += sample * Math.exp(-t / decay) * velocity / 175
      previous = noise
    }
  }
}

export function render(notes: Phrase, layer: Layer, bpm: number) {
  const beat = 60 / bpm
  const pcm = new Float32Array(Math.round(notes.length * beat * rate))
  if (layer === 'Full beat') rhythm(pcm, beat)
  notes.forEach((step, i) => {
    const note = pair(step)
    tone(pcm, layer === 'Melody' ? note.melody : note.bass, i * beat, beat * .92, layer !== 'Melody')
  })
  for (let i = 0; i < pcm.length; i++) pcm[i] = Math.tanh(pcm[i])
  return pcm
}

export function preview(step: number) {
  const pcm = new Float32Array(rate)
  const note = pair(step)
  tone(pcm, note.melody, 0, .43, false)
  tone(pcm, note.bass, .45, .53, true)
  return pcm
}

export function wav(pcm: Float32Array, scale = 32767) {
  const buffer = new ArrayBuffer(44 + pcm.length * 2)
  const data = new DataView(buffer)
  const text = (offset: number, s: string) => new Uint8Array(buffer).set(new TextEncoder().encode(s), offset)
  const u32 = (i: number, x: number) => data.setUint32(i, x, true)
  const u16 = (i: number, x: number) => data.setUint16(i, x, true)
  text(0, 'RIFF'); u32(4, buffer.byteLength - 8); text(8, 'WAVEfmt ')
  u32(16, 16); u16(20, 1); u16(22, 1); u32(24, rate); u32(28, rate * 2)
  u16(32, 2); u16(34, 16); text(36, 'data'); u32(40, pcm.length * 2)
  pcm.forEach((x, i) => data.setInt16(44 + i * 2, Math.min(32767, Math.round(scale * x)), true))
  return buffer
}
