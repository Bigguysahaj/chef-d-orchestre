import { test } from 'node:test'
import assert from 'node:assert/strict'
import { excerpt } from '../src/excerpt.ts'
import { clip, decode } from '../src/recording.ts'
import { transcribe } from '../src/transcribe.ts'
import { rate, wav } from '../src/audio.ts'

test('four bars of lead with percussion, including one missed reattack', () => {
  const source = excerpt()
  const score = [62,65,69,67, 65,69,69,72, 70,67,64,60, 62,65,64,62]
  const pass = transcribe(source.samples)
  assert.equal(source.duration,12000)
  assert.equal(pass.length,15)
  assert.ok(pass[5].start < 3750 && pass[5].end > 4500)
  let error = 0
  pass.forEach((note,i) => {
    const beat = i < 6 ? i : i+1
    assert.equal(note.midi,score[beat])
    const diff = Math.abs(note.start-750*beat)
    assert.ok(diff <= 30)
    error += diff
  })
  console.log('Amber Steps, unique matches within 30 ms', pass.length, 'of', score.length, 'MAE', error/pass.length, 'ms')
})

test('duration limits reject oversized and tiny clips', () => {
  assert.throws(()=>clip(new Float32Array(20*rate+1),'long'))
  assert.throws(()=>clip(new Float32Array(.2*rate),'tiny'))
  assert.equal(clip(new Float32Array(20*rate),'limit').duration,20000)
})

test('positive peaks and matching clip ID survive source WAV reimport exactly', async () => {
  const source = excerpt()
  const copy = await decode(new Blob([wav(source.samples,32768)]),'copy.wav')
  assert.equal(copy.id,source.id)
  // Integer PCM has one zero value, so signed floating point zeros are equivalent.
  assert.ok(source.samples.every((value,i) => copy.samples[i] === value))
})
