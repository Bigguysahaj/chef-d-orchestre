import { test } from 'node:test'
import assert from 'node:assert/strict'
import { hum } from '../src/examples.ts'
import { transcribe } from '../src/transcribe.ts'
import { clip, midiFile, project, readNotes, synth } from '../src/recording.ts'
import { rate } from '../src/audio.ts'

test('wobbling hum retains five pitches, timing and a rest', () => {
  const source = hum()
  const pass = transcribe(source.samples)
  assert.deepEqual(pass.map(n=>n.midi), [57,60,62,64,60])
  const starts = [200,820,1440,2450,3070]
  pass.forEach((n,i) => assert.ok(Math.abs(n.start-starts[i]) <= 30))
  assert.ok(pass[3].start-pass[2].end > 400)
})

test('silence, isolated impulse and broadband noise produce no notes', () => {
  const x = new Float32Array(rate)
  assert.deepEqual(transcribe(x), [])
  x[10000] = 1
  assert.deepEqual(transcribe(x), [])
  let seed = 93
  for (let i = 0; i < x.length; i++) {
    seed = (Math.imul(seed,1664525)+1013904223) >>> 0
    x[i] = seed/2147483648-1
  }
  assert.deepEqual(transcribe(x), [])
})

test('projects validate matching audio, pitch, timing and overlaps', () => {
  const source = hum()
  const first = transcribe(source.samples)
  const notes = first.map((n,i)=>i ? n : {...n,start:177,midi:59})
  const json = project(source,first,notes)
  assert.deepEqual(readNotes(json,hum()),notes)
  assert.throws(()=>readNotes(json,clip(new Float32Array(source.samples.length),'other')), /different/)
  for (const bad of [{midi:97},{start:1.5},{end:1000},{start:-1},{end:200}])
    assert.throws(()=>readNotes(project(source,first,[{...notes[0],...bad},...notes.slice(1)]),source))
  assert.ok(!synth(notes,source.samples.length).slice(0,177*48).some(Boolean))
  assert.ok(synth(notes,source.samples.length).slice(177*48,200*48).some(Boolean))
})

test('MIDI retains millisecond positions, pitch and trailing rest', () => {
  const notes = [{start:5,end:350,midi:51},{start:350,end:17987,midi:80}]
  const bytes = midiFile(notes,20000)
  let i = 29, time = 0
  const events = []
  while (i < bytes.length) {
    let delta = 0
    do { delta = 128*delta+(bytes[i]&127) } while(bytes[i++]&128)
    time += delta
    events.push([time,bytes[i],bytes[i+1]])
    i += 3
  }
  assert.deepEqual(events, [[5,144,51],[350,128,51],[350,144,80],[17987,128,80],[20000,255,47]])
})

// A sung tone: off-key by a fixed amount, with a 5.5 Hz wobble, both in cents.
function sung(pitches: number[], cents: number, wobble: number) {
  const pcm = new Float32Array(rate*(pitches.length*.7+.5))
  pitches.forEach((midi,k) => {
    let phase = 0
    const offset = Math.round((.2+k*.7)*rate)
    for (let i = 0; i < rate*.52; i++) {
      const t = i/rate
      const pitch = midi + cents/100 + wobble/100*Math.sin(2*Math.PI*5.5*t)
      phase += 2*Math.PI*440*2**((pitch-69)/12)/rate
      pcm[offset+i] = Math.min(1,t*24,(.52-t)*20)*(.37*Math.sin(phase)+.18*Math.sin(2*phase)+.05*Math.sin(3*phase))
    }
  })
  return pcm
}
const tune = [57,60,62,64,60]

for (const wobble of [20,40])
  test(`hum 40 cents off-key with ${wobble} cents of wobble keeps five notes`, () => {
    for (const cents of [-40,40])
      assert.deepEqual(transcribe(sung(tune,cents,wobble)).map(n=>n.midi), tune)
  })

test('hum halfway between semitones keeps five notes and their steps', () => {
  const pass = transcribe(sung(tune,50,20)).map(n=>n.midi)
  assert.deepEqual(pass.map(midi=>midi-pass[0]), tune.map(midi=>midi-tune[0]))
  assert.ok(Math.abs(pass[0]-tune[0]) <= 1)
})

test('one-semitone steps sung off-key stay separate', () => {
  const steps = [60,61,60,59,60]
  for (const cents of [0,25,40]) for (const wobble of [0,20,40])
    assert.deepEqual(transcribe(sung(steps,cents,wobble)).map(n=>n.midi), steps)
})
