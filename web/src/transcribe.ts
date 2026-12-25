import { rate } from './audio.ts'

export type Note = { start: number; end: number; midi: number } // milliseconds, end exclusive
const hz = 8000
const stride = rate / hz
const hop = 80
const windowSize = 400

// Normalized square difference. Use the earliest strong periodic peak to avoid
// choosing multiples of the fundamental period. Aperiodic frames are rests.
function pitch(x: Float32Array, offset: number, floor: number, peaks: Float32Array) {
  let energy = 0
  for (let i = 0; i < windowSize; i++) energy += x[offset+i] ** 2
  if (energy < floor * floor * windowSize) return 0
  let best = 0
  for (let lag = 7; lag <= 102; lag++) {
    let product = 0, power = 0
    for (let i = 0; i < windowSize - lag; i++) {
      const a = x[offset+i], b = x[offset+i+lag]
      product += a*b
      power += a*a + b*b
    }
    peaks[lag] = 2 * product / (power || 1)
    if (lag > 8 && peaks[lag-1] > peaks[lag-2] && peaks[lag-1] >= peaks[lag])
      best = Math.max(best, peaks[lag-1])
  }
  if (best < .72) return 0
  for (let i = 8; i <= 101; i++) {
    const a = peaks[i-1], b = peaks[i], c = peaks[i+1]
    if (b <= a || b < c || b < best * .9) continue
    const period = i + .5 * (a-c) / (a - 2*b + c)
    return 69 + 12 * Math.log2(hz / period / 440)
  }
  return 0
}

// How far the whole take sits from standard tuning, in semitones. Average the
// fractions on a circle, because +.5 and -.5 are the same place. Ignore the
// result when the frames do not agree on one offset.
function tuning(frames: number[]) {
  let x = 0, y = 0, count = 0
  for (const midi of frames) if (midi) {
    x += Math.cos(2*Math.PI*midi)
    y += Math.sin(2*Math.PI*midi)
    count++
  }
  return Math.hypot(x,y) > .3*count ? Math.atan2(y,x) / (2*Math.PI) : 0
}

export function transcribe(pcm: Float32Array): Note[] {
  const x = new Float32Array(Math.floor(pcm.length / stride) + windowSize)
  let previous = 0, filtered = 0, energy = 0
  for (let i = 0; i < x.length - windowSize; i++) {
    let mean = 0
    for (let k = 0; k < stride; k++) mean += pcm[stride*i+k] / stride
    filtered = .96 * filtered + mean - previous
    previous = mean
    x[windowSize/2+i] = filtered
    energy += filtered ** 2
  }
  const floor = Math.max(.002, Math.sqrt(energy/x.length) * .1)
  const peaks = new Float32Array(103)
  const frames: number[] = []
  for (let i = 0; i + windowSize < x.length; i += hop)
    frames.push(pitch(x, i, floor, peaks))

  // A short median rejects isolated octave jumps. Preserve longer silences.
  const smoothed = frames.map((_, i) => {
    const local = frames.slice(Math.max(0, i-2), i+3).sort((a,b) => a-b)
    return local[Math.floor(local.length/2)]
  })
  // Average over about one cycle of vibrato without crossing a rest. Skip frames
  // more than 1.5 semitones away so larger steps between notes stay sharp.
  const steady = smoothed.map((midi, i) => {
    if (!midi) return 0
    let sum = midi, count = 1
    for (const step of [-1,1])
      for (let k = 1; k <= 9 && smoothed[i+k*step]; k++)
        if (Math.abs(smoothed[i+k*step] - midi) < 1.5) { sum += smoothed[i+k*step]; count++ }
    return sum/count
  })
  const offset = tuning(steady)
  const notes: Note[] = []
  for (let i = 0; i < steady.length;) {
    if (!steady[i]) { i++; continue }
    // Stay on a note until the pitch clearly leaves it, so a wobble around the
    // halfway point between two semitones does not start new notes.
    const near = Math.round(steady[i] - offset)
    let j = i + 1
    while (j < steady.length && steady[j] && Math.abs(steady[j] - offset - near) < .7) j++
    if (j-i >= 9) {
      const held = steady.slice(i,j).sort((a,b) => a-b)
      const midi = Math.round(held[held.length >> 1] - offset)
      const start = Math.max(0, i*10-5)
      const end = Math.min(Math.round(pcm.length/48), j*10-5)
      const last = notes.at(-1)
      if (last?.midi === midi && start-last.end <= 60) last.end = end
      else notes.push({ start, end, midi })
    }
    i = j
  }
  return notes
}
