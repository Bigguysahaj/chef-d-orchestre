import { test } from 'node:test'
import assert from 'node:assert/strict'
import { moveNote, nameOf, original, pair, layers } from '../src/model.ts'
import { render, preview, wav, rate } from '../src/audio.ts'

test('D Dorian mirror, octave fold and immutable note edits', () => {
  assert.equal(original.length, 16)
  assert.deepEqual(pair(original[1]), { melody: 65, bass: 35 })
  const edit = moveNote(original, 1, 1)
  assert.equal(nameOf(pair(edit[1]).melody), 'G4')
  assert.equal(nameOf(pair(edit[1]).bass), 'A1')
  assert.equal(nameOf(pair(7).bass), 'D2')
  assert.equal(moveNote(original, 0, -1), original)
  assert.deepEqual(moveNote([7], 0, 1), [7])
  assert.deepEqual(moveNote(edit, 1, -1), original)
})

test('each layer changes only inside beat two and produces repeatable PCM', () => {
  const beat = rate / 2
  const parts = layers.map(layer => {
    const a = render(original, layer, 120)
    const b = render(moveNote(original, 1, 1), layer, 120)
    assert.equal(a.length, beat * 16)
    assert.ok(a.every(sample => Math.abs(sample) <= 1))
    assert.deepEqual(a, render(original, layer, 120))
    assert.ok(a.every((x, i) => (i >= beat && i < 2 * beat) || x === b[i]))
    assert.ok(a.some((x, i) => x !== b[i]))
    return a
  })
  assert.ok(parts[2].some((v,i) => v !== parts[1][i]))
})

test('paired preview includes two attacks and WAV is 16-bit mono at 48 kHz', () => {
  const samples = preview(2)
  assert.ok(samples.slice(0, rate * .43).some(Boolean))
  assert.ok(samples.slice(rate * .45).some(Boolean))
  const data = Buffer.from(wav(samples))
  assert.equal(data.toString('ascii', 0, 4), 'RIFF')
  assert.equal(data.readUInt32LE(4), data.length - 8)
  assert.equal(data.readUInt16LE(22), 1)
  assert.equal(data.readUInt32LE(24), 48000)
  assert.equal(data.readUInt16LE(34), 16)
  assert.equal(data.readUInt32LE(40), samples.length * 2)
  assert.equal(data.readInt16LE(44 + 600), Math.round(samples[300] * 32767))
})
