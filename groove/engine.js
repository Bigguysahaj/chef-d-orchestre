// Shared by the static editor and the Node fixture bench. All times are seconds.
const Groove = (() => {
  const notes = {kick: 36, snare: 38, hat: 42};
  const hit = (time, voice = "pending", velocity = 90) => ({time, voice, velocity});

  // Max across channels keeps an out-of-phase stereo transient visible.
  function envelope(buffer) {
    const peaks = new Float32Array(buffer.length);
    for (let c = 0; c < buffer.numberOfChannels; c++) {
      const channel = buffer.getChannelData(c);
      for (let i = 0; i < peaks.length; i++) peaks[i] = Math.max(peaks[i], Math.abs(channel[i]));
    }
    return peaks;
  }

  function detect(samples, rate) {
    const hop = Math.round(rate * .003);
    const levels = [];
    let max = 0;
    for (let i = 0; i < samples.length; i += hop) {
      let sum = 0;
      for (let j = i; j < Math.min(i + hop, samples.length); j++) sum += samples[j] ** 2;
      levels.push(Math.sqrt(sum / hop));
      max = Math.max(max, levels.at(-1));
    }
    const hits = [];
    let last = -Infinity;
    for (let i = 0; i < levels.length; i++) {
      // Compare with the loudest of the previous 12 ms to suppress ringing tails.
      const local = Math.max(0, ...levels.slice(Math.max(0, i - 4), i));
      const time = i * hop / rate;
      if (time - last < .022 || levels[i] < Math.max(.0005, max * .035)) continue;
      // A softer retrigger can build over two frames on top of a fading tail.
      const sustainedRise = levels[i] > local * 1.18 && levels[i + 1] > local * 1.55;
      if (levels[i] < local * 1.85 && !sustainedRise) continue;
      let start = i * hop;
      while (start < samples.length - 1 && Math.abs(samples[start]) < levels[i] * .18) start++;
      hits.push(hit(start / rate));
      last = time;
    }
    return hits;
  }

  function demo() {
    // A hand-written rhythm with intentionally late backbeats and swung offbeats.
    const events = [];
    for (let bar = 0; bar < 2; bar++) {
      const t = 2 * bar;
      for (let i = 0; i < 8; i++) events.push(hit(t + i / 4 + (i % 2 ? .018 : 0), "hat", i % 2 ? 54 : 82));
      for (const offset of [0, bar ? .884 : .762, 1.127]) events.push(hit(t + offset, "kick", 106));
      for (const offset of [.511, 1.514]) events.push(hit(t + offset, "snare", 97));
      if (bar) events.push(hit(t + 1.473, "snare", 40));
    }
    return events.sort((a, b) => a.time - b.time);
  }

  function render(events, length, rate, original = false) {
    const out = new Float32Array(length);
    let seed = 172;
    for (const {time, voice, velocity} of events) {
      const start = Math.round(time * rate);
      const decay = {kick:.067, snare:.048, hat:.022, pending:.009}[voice];
      let previous = 0;
      for (let i = 0; i < 7 * decay * rate && start + i < length; i++) {
        const t = i / rate;
        const tone = hz => Math.sin(2 * Math.PI * hz * t);
        seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
        const noise = seed / 2147483648 - 1;
        let sound;
        if (voice === "kick") sound = Math.sin(2 * Math.PI * ((original ? 57 : 49) * t + 2 * (1 - Math.exp(-95 * t))));
        if (voice === "snare") sound = .73 * noise + .42 * tone(original ? 212 : 177);
        if (voice === "hat") sound = .42 * (noise - previous);
        if (voice === "pending") sound = .6 * tone(1160);
        previous = noise;
        out[start + i] += sound * Math.exp(-t / decay) * velocity / 160;
      }
    }
    return out.map(x => Math.max(-1, Math.min(1, x)));
  }

  function wav(samples, rate) {
    const bytes = new Uint8Array(44 + samples.length * 2);
    const view = new DataView(bytes.buffer);
    const label = (i, str) => bytes.set(new TextEncoder().encode(str), i);
    const u32 = (i, x) => view.setUint32(i, x, true);
    const u16 = (i, x) => view.setUint16(i, x, true);
    label(0, "RIFF"); u32(4, bytes.length - 8); label(8, "WAVEfmt ");
    u32(16, 16); u16(20, 1); u16(22, 1); u32(24, rate); u32(28, rate * 2);
    u16(32, 2); u16(34, 16); label(36, "data"); u32(40, bytes.length - 44);
    samples.forEach((x, i) => view.setInt16(44 + i * 2, Math.round(32767 * x), true));
    return bytes;
  }

  function project(data, duration) {
    const {format, bpm, firstBeat, events} = data;
    const within = (n, min, max) => Number.isFinite(n) && n >= min && n <= max;
    const validTime = t => within(t, 0, duration) && t < duration;
    if (format !== "groove/1" || !within(data.duration, duration - .001, duration + .001) ||
        !within(bpm, 30, 300) || !validTime(firstBeat) || !Array.isArray(events) ||
        events.length > 2048 || events.some(e => !validTime(e.time) ||
        !(Object.hasOwn(notes, e.voice) || e.voice === "pending") || typeof e.voice !== "string" ||
        !Number.isInteger(e.velocity) || !within(e.velocity, 1, 127))) {
      throw Error("Use a groove/1 JSON exported for this clip. Check the tempo, hit times and voices.");
    }
    return {format, bpm, firstBeat, duration, events: events.map(e => hit(e.time, e.voice, e.velocity))};
  }

  function variableLength(n) {
    const bytes = [n & 127];
    while ((n >>>= 7)) bytes.unshift((n & 127) | 128);
    return bytes;
  }

  function midi({bpm, events, duration, firstBeat}) {
    const ppq = 960;
    const tempo = Math.round(6e7 / bpm);
    const tick = t => Math.round(t * 1e6 * ppq / tempo);
    const track = [0, 255, 81, 3, tempo >> 16, tempo >> 8 & 255, tempo & 255];
    const messages = [[tick(firstBeat), 0, 255, 6, 6, ...new TextEncoder().encode("Beat 1")]];
    const next = new Map();
    // Keep short same-voice retriggers distinct even on readers that pair by pitch.
    for (const {time, voice, velocity} of [...events].sort((a,b) => b.time - a.time)) {
      const note = notes[voice];
      if (!note) throw Error("Assign each pending hit before saving MIDI.");
      const on = tick(time);
      const off = Math.min(on + tick(.045), next.get(note) ?? Infinity, Math.max(on + 1, tick(duration)));
      if (off <= on) throw Error("Two hits share a voice and MIDI tick. Move or merge one first.");
      next.set(note, on);
      messages.push([on, 2, 153, note, velocity], [off, 1, 137, note, 0]);
    }
    let cursor = 0;
    for (const [time, , ...bytes] of messages.sort((a,b) => a[0] - b[0] || a[1] - b[1])) {
      track.push(...variableLength(time - cursor), ...bytes);
      cursor = time;
    }
    track.push(...variableLength(Math.max(0, tick(duration) - cursor)), 255, 47, 0);
    const len = track.length;
    return Uint8Array.from([77,84,104,100, 0,0,0,6, 0,0,0,1, ppq >> 8,ppq & 255,
      77,84,114,107, len >>> 24,len >>> 16 & 255,len >>> 8 & 255,len & 255, ...track]);
  }

  return {notes, hit, envelope, detect, demo, render, wav, project, midi};
})();
if (typeof module !== "undefined") module.exports = Groove;
