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
    return Math.round(69 + 12 * Math.log2(hz / period / 440))
  }
  return 0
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
  const notes: Note[] = []
  for (let i = 0; i < smoothed.length;) {
    const midi = smoothed[i]
    let j = i + 1
    while (j < smoothed.length && smoothed[j] === midi) j++
    if (midi && j-i >= 9) {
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
