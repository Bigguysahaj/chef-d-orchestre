const test = require("node:test");
const assert = require("node:assert/strict");
const G = require("../engine.js");

const rate = 48000;
const synth = hits => G.render(hits, rate, rate);
const single = (t, v = 100) => G.hit(t, "snare", v);
const held = Float32Array.from({length:rate}, (_, i) => i < 4800 ? 0 :
  .5 * Math.cos(2 * Math.PI * 110 * i / rate) * Math.exp(-2 * (i / rate - .1)));
const fixtures = [
  ["silence", new Float32Array(rate), []],
  ["weak hit", synth([single(.1),single(.56,9)]), [.1,.56]],
  ["35 ms flam", synth([single(.201),single(.236)]), [.201,.236]],
  ["ringing 110 Hz tone", held, [.1]],
  ["kick and hat together", synth([G.hit(.25,"kick"),G.hit(.25,"hat")]), [.25]],
  ["off-grid", synth([G.hit(.013,"kick"),single(.412),G.hit(.743,"hat")]), [.013,.412,.743]]
];

function score(times, truth) {
  // Chronological, one-to-one matching within 30 ms. Count unique onsets.
  let j = 0;
  const errors = [];
  for (const t of times) {
    while (j < truth.length && truth[j] < t - .03) j++;
    if (j < truth.length && truth[j] <= t + .03) errors.push(Math.abs(t - truth[j++]));
  }
  const n = errors.length;
  const p = n / times.length;
  const r = n / truth.length;
  return {p,r,f1:2*n/(times.length+truth.length),mae:1000*errors.reduce((a,b) => a+b,0)/n};
}

for (const [name, audio, truth] of fixtures) test(name, () => {
  const times = G.detect(audio, rate).map(e => e.time);
  if (!truth.length) return assert.deepEqual(times, []);
  const {p,r,f1,mae} = score(times, truth);
  console.log(name, {p,r,f1,mae});
  assert.ok(f1 >= .90 && mae <= 2);
});

test("demo diagnostic, including masked attacks", () => {
  const audio = G.render(G.demo(), 4 * rate, rate, true);
  const truth = [...new Set(G.demo().map(e => e.time))];
  const times = G.detect(audio, rate).map(e => e.time);
  console.log({detected:times.length, unique:truth.length, ...score(times,truth)});
  assert.ok(times.length && times.every(t => t >= 0 && t < 4));
});

test("anti-phase stereo and sample-rate scaling", () => {
  const channel = new Float32Array(44100);
  channel[4410] = .7;
  const peaks = G.envelope({length:44100,numberOfChannels:2,
    getChannelData: i => i ? channel.map(x => -x) : channel});
  assert.deepEqual(G.detect(peaks,44100),[G.hit(.1)]);
});

test("JSON and MIDI validation", () => {
  const data = {format:"groove/1",duration:4,events:G.demo(),bpm:120,firstBeat:.04};
  assert.deepEqual(G.project(JSON.parse(JSON.stringify(data)),4),data);
  assert.throws(() => G.project(data,5));
  for (const e of [G.hit(-1), G.hit(4), G.hit(.1,"unknown"), G.hit(.1,"hat",0)]) {
    assert.throws(() => G.project({...data,events:[e]},4));
  }
  assert.throws(() => G.midi({...data, events:[G.hit(.1)]}), /pending/);
  assert.throws(() => G.midi({...data, events:[single(.1),single(.1)]}), /tick/);
});
