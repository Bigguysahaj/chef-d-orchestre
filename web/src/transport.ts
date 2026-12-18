import { rate } from './audio.ts'

// One source at a time. A late resume or ended event must never restart an old take.
export class Transport {
  private context?: AudioContext
  private source?: AudioBufferSourceNode
  private request = 0
  private generation = 0

  stop() {
    this.generation++
    cancelAnimationFrame(this.request)
    if (this.source) {
      this.source.onended = null
      this.source.stop()
      this.source.disconnect()
      this.source = undefined
    }
  }

  async play(samples: Float32Array<ArrayBuffer>, beats: number, loop: boolean,
             onBeat: (beat: number) => void, onEnd: () => void) {
    this.stop()
    const id = this.generation
    const ctx = this.context ??= new AudioContext()
    if (ctx.state !== 'running') await ctx.resume()
    if (id !== this.generation) return
    const buffer = ctx.createBuffer(1, samples.length, rate)
    buffer.copyToChannel(samples, 0)
    const src = this.source = ctx.createBufferSource()
    src.buffer = buffer
    src.loop = loop
    src.connect(ctx.destination)
    const start = ctx.currentTime
    src.onended = () => {
      if (this.generation !== id) return
      src.disconnect()
      this.source = undefined
      cancelAnimationFrame(this.request)
      onEnd()
    }
    src.start()
    let last = -1
    const update = () => {
      const fraction = (ctx.currentTime - start) / buffer.duration
      const beat = Math.floor((loop ? fraction % 1 : Math.min(fraction, .999999)) * beats)
      if (last !== beat) onBeat(beat)
      last = beat
      this.request = requestAnimationFrame(update)
    }
    if (beats) update()
  }

  dispose() {
    this.stop()
    void this.context?.close()
    this.context = undefined
  }
}
