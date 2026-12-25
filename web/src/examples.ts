import { rate } from './audio.ts'
import { clip } from './recording.ts'

// A generated voice-like tone with a wobble, soft edges and a deliberate rest.
// The editor only sees the resulting PCM, never the score.
export function hum() {
  const data = new Float32Array(4 * rate)
  for (const [ms, midi] of [[200,57],[820,60],[1440,62],[2450,64],[3070,60]]) {
    let phase = 0
    for (let i = 0; i < rate * .52; i++) {
      const t = i / rate
      const env = Math.min(1,t*24,(.52-t)*20)
      phase += 2*Math.PI * 440 * 2 ** ((midi-69)/12) * (1+.012*Math.sin(31*t)) / rate
      data[48*ms+i] = env*(.37*Math.sin(phase)+.18*Math.sin(2*phase)+.05*Math.sin(3*phase))
    }
  }
  return clip(data,'Five-note hum')
}
