import { rate } from './audio.ts'
import { clip } from './recording.ts'

// Original four-bar phrase at 80 BPM. A bright lead over a quiet kick and
// shaker, with a very short gap between two A4 attacks in the second bar.
export function excerpt() {
  const pcm = new Float32Array(12*rate)
  const lead = [62,65,69,67, 65,69,69,72, 70,67,64,60, 62,65,64,62]
  let seed = 97
  for (let beat = 0; beat < lead.length; beat++) {
    const offset = beat * .75 * rate
    const frequency = 440 * 2 ** ((lead[beat]-69)/12)
    const duration = beat === 5 ? .72 : beat%4 === 3 ? .47 : .6
    for (let i = 0; i < rate*.75; i++) {
      const t = i/rate
      const phase = 2*Math.PI*frequency*t
      const env = Math.max(0,Math.min(1,t*110,(duration-t)*45)) * Math.exp(-1.65*t)
      const note = env*(.45*Math.sin(phase)+.16*Math.sin(phase*2)+.07*Math.sin(phase*3))
      const kick = beat%2 ? 0 : .21*Math.sin(2*Math.PI*(54*t+.7*(1-Math.exp(-78*t))))*Math.exp(-20*t)
      seed = (Math.imul(seed,1664525)+1013904223) >>> 0
      const shaker = .085*(seed/2147483648-1)*Math.exp(-54*(t%.375))
      pcm[offset+i] = note + kick + shaker
    }
  }
  return clip(pcm,'Amber Steps')
}
