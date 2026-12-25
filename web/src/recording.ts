import { rate, tone } from './audio.ts'
import type { Note } from './transcribe.ts'

export const minimum = 60
export type Clip = { samples: Float32Array<ArrayBuffer>; id: string; duration: number; name: string }

// Match the decoded, mono source when reopening an event file. This checksum
// catches accidental mismatches, it is not an authentication mechanism.
export function clip(samples: Float32Array<ArrayBuffer>, name: string): Clip {
  if (samples.length < rate * .35 || samples.length > rate * 20)
    throw Error('Use a recording between 0.35 and 20 seconds.')
  let checksum = 2166136261
  for (let i = 0; i < samples.length; i++) {
    const n = Math.round(Math.min(1, Math.max(-1, samples[i])) * 32768)
    const value = Math.min(n, 32767)
    samples[i] = value / 32768
    checksum = Math.imul(checksum ^ value, 16777619)
  }
  return { samples, name, duration: Math.round(samples.length/48), id: samples.length + '-' + (checksum >>> 0).toString(16) }
}

export async function decode(file: Blob, name: string) {
  if (!file.size || file.size > 12 * 1024 * 1024) throw Error('Choose a non-empty audio file up to 12 MB.')
  const bytes = await file.arrayBuffer()
  // Reopen our exact 48 kHz mono PCM format without a platform decoder.
  // Some browsers divide positive samples by 32767, changing the clip ID.
  const view = new DataView(bytes)
  const u16 = (i:number) => view.getUint16(i,true)
  const u32 = (i:number) => view.getUint32(i,true)
  const tag = (i:number, s:string) => new TextDecoder().decode(new Uint8Array(bytes,i,s.length)) === s
  if (bytes.byteLength >= 44 && bytes.byteLength % 2 === 0 && tag(0,'RIFF') && tag(8,'WAVEfmt ') &&
      u32(4) === bytes.byteLength-8 && u32(16) === 16 && u16(20) === 1 && u16(22) === 1 &&
      u32(24) === rate && u16(32) === 2 && u16(34) === 16 && tag(36,'data') &&
      u32(40) === bytes.byteLength-44) {
    const samples = new Float32Array(u32(40)/2)
    for (let i=0; i<samples.length; i++) samples[i] = view.getInt16(44+i*2,true)/32768
    return clip(samples, name)
  }
  const context = new OfflineAudioContext(1, 1, rate)
  let buffer: AudioBuffer
  try {
    buffer = await context.decodeAudioData(bytes)
  } catch {
    throw Error('Cannot decode this audio. Try a short PCM WAV or the example.')
  }
  const mono = new Float32Array(buffer.length)
  for (let c = 0; c < buffer.numberOfChannels; c++) {
    const data = buffer.getChannelData(c)
    for (let i = 0; i < mono.length; i++) mono[i] += data[i] / buffer.numberOfChannels
  }
  return clip(mono, name)
}

export function synth(notes: Note[], length: number) {
  const data = new Float32Array(length)
  for (const n of notes) tone(data, n.midi, n.start / 1000, (n.end-n.start)/1000, false)
  return data
}

export function readNotes(json: string, source: Clip): Note[] {
  const error = Error('Invalid notes. Open a Chef melody JSON saved with this recording.')
  let data
  try { data = JSON.parse(json) } catch { throw error }
  if (data?.format !== 'chef-melody/1') throw error
  if (source.id !== data.source) throw Error('These notes belong to a different recording. Open the matching audio first.')
  if (!Array.isArray(data.notes) || data.notes.length > 350) throw error
  let previous = 0
  return data.notes.map((event: Note) => {
    const { start, end, midi } = event ?? {}
    if (![start,end,midi].every(Number.isInteger) || start < previous || end > source.duration ||
      end-start < minimum || midi < 24 || midi > 96) throw error
    previous = end
    return {start,end,midi}
  })
}

export function project(source: Clip, first: Note[], notes: Note[]) {
  return JSON.stringify({ format: 'chef-melody/1', source: source.id, units: 'ms', first, notes }, null, 2)
}

// 500 ticks/quarter at 120 BPM maps each millisecond to one tick.
export function midiFile(notes: Note[], duration: number) {
  const track = [0,255,81,3,7,161,32]
  let cursor = 0
  function delta(time: number) {
    let d = time-cursor
    cursor = time
    const bytes = [d & 127]
    while ((d >>= 7)) bytes.unshift((d & 127) | 128)
    track.push(...bytes)
  }
  for (const n of notes) {
    delta(n.start)
    track.push(144,n.midi,90)
    delta(n.end)
    track.push(128,n.midi,0)
  }
  delta(duration)
  track.push(255,47,0)
  return new Uint8Array([77,84,104,100,0,0,0,6,0,0,0,1,1,244,
    77,84,114,107,0,0,track.length>>8,track.length&255,...track])
}
