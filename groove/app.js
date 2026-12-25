"use strict";

const $ = id => document.getElementById(id);
const voices = ["pending", ...Object.keys(Groove.notes)];
const context = new AudioContext();
let original, peaks, state, selected, demoWav;
let undo = [];
let source, startTime, position = 0, mode = "a";
let drag;
let pointerFocus = false;
const timeline = $("timeline");
const percent = time => (time / state.duration * 100) + "%";
const ms = time => Number((time * 1000).toFixed(3));
const clamp = t => Math.max(0, Math.min(t, state.duration - 1 / original.sampleRate));
const timeAt = e => clamp((e.clientX - timeline.getBoundingClientRect().left) / timeline.clientWidth * state.duration);

function status(message, error = false) {
  $("status").textContent = message;
  $("status").classList.toggle("error", error);
}

function makeBuffer(data, rate) {
  const buffer = context.createBuffer(1, data.length, rate);
  buffer.copyToChannel(data, 0);
  return buffer;
}

function now() {
  return source ? (context.currentTime - startTime) % state.duration : position;
}

function stop() {
  if (!source) return;
  position = now();
  source.stop();
  source.disconnect();
  source = null;
  $("play").textContent = "▶︎  Play";
}

function play() {
  context.resume().catch(() => status("Enable audio in your browser.", true));
  stop();
  const buffer = mode === "a" ? original :
    makeBuffer(Groove.render(state.events, original.length, original.sampleRate), original.sampleRate);
  source = context.createBufferSource();
  source.buffer = buffer;
  source.loop = true;
  source.connect(context.destination);
  startTime = context.currentTime - position;
  source.start(0, position);
  $("play").textContent = "Ⅱ  Pause";
}

function switchMode(next) {
  mode = next;
  for (const id of ["a","b"]) $(id).setAttribute("aria-pressed", id === next);
  if (source) play();
}

function clock() {
  const t = now();
  $("clock").value = t.toFixed(3) + " s";
  $("cursor").style.left = percent(t);
  requestAnimationFrame(clock);
}

function draw() {
  const canvas = $("wave");
  const w = canvas.clientWidth;
  const scale = devicePixelRatio;
  canvas.width = w * scale;
  canvas.height = 145 * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  ctx.font = "12px monospace";
  const lanes = $("lanes");
  lanes.querySelectorAll(".grid").forEach(el => el.remove());
  const step = 15 / state.bpm;
  for (let i = Math.ceil(-state.firstBeat / step); ; i++) {
    const time = state.firstBeat + i * step;
    if (time >= state.duration - .000001) break;
    const x = time / state.duration * w;
    const grid = document.createElement("i");
    grid.className = "grid" + (i % 16 === 0 ? " bar" : i % 4 === 0 ? " beat" : "");
    grid.style.left = percent(time);
    lanes.append(grid);
    if (i % 4 || i < 0) continue;
    ctx.fillStyle = i % 16 ? "#38514a" : "#84998d";
    ctx.fillRect(x, 29, 1, 116);
    if (i % 16 && w * step * 4 / state.duration < 32) continue;
    ctx.fillStyle = i % 16 ? "#acc3b7" : "#fffbed";
    ctx.fillText(Math.floor(i / 16 + 1) + "." + (i / 4 % 4 + 1), x + 4, 20);
  }
  ctx.fillStyle = "#bde3cf";
  const stride = peaks.length / w;
  for (let x = 0; x < w; x++) {
    let level = 0;
    for (let j = Math.floor(x * stride); j < Math.floor((x + 1) * stride); j++) {
      level = Math.max(level, peaks[j] || 0);
    }
    const height = Math.max(.5, Math.min(1, level) * 55);
    ctx.fillRect(x, 85 - height, 1, height * 2);
  }
}

function neighbor() {
  return selected && state.events.find(e => e.voice === selected.voice &&
    e !== selected && e.time >= selected.time && e.time - selected.time <= .120001);
}

function inspector() {
  const n = state.events.indexOf(selected);
  $("index").value = (n + 1) + "/" + state.events.length;
  $("time").value = selected ? ms(selected.time) : "";
  $("vel").value = selected?.velocity ?? "";
  $("voice").value = selected?.voice ?? "";
  for (const key of ["time","vel","voice","prev","next","remove"]) $(key).disabled = !selected;
  $("split").disabled = !selected || selected.time + .035 >= state.duration;
  $("merge").disabled = !neighbor();
  $("undo").disabled = !undo.length;
  const pending = state.events.filter(e => e.voice === "pending").length;
  $("count").textContent = state.events.length + " hits · " + pending + " pending";
  for (const button of document.querySelectorAll(".hit")) {
    button.setAttribute("aria-pressed", button.eventData === selected);
  }
}

let pressedHit = false;
function refresh() {
  state.events.sort((a,b) => a.time - b.time);
  $("bpm").value = state.bpm;
  $("first").value = ms(state.firstBeat);
  $("lanes").replaceChildren();
  for (const voice of voices) {
    const lane = document.createElement("div");
    lane.className = "lane " + voice;
    lane.dataset.voice = voice;
    lane.onpointerdown = e => pressedHit = e.target !== lane;
    lane.onclick = e => {
      // A saved time can move the hit away, so its click may land on the lane.
      if (e.target === lane && !pressedHit) edit(() => add(Groove.hit(timeAt(e), voice)));
    };
    for (const event of state.events.filter(e => e.voice === voice)) {
      const el = document.createElement("button");
      el.className = "hit";
      el.title = voice + " · " + ms(event.time) + " ms";
      el.setAttribute("aria-label", el.title);
      el.style.left = percent(event.time);
      el.eventData = event;
      el.onclick = () => { selected = event; inspector(); };
      el.onpointerdown = e => {
        if (e.button !== 0) return;
        // Save a typed value to its own hit first. This may rebuild the hits.
        document.activeElement.blur();
        selected = event;
        inspector();
        const hit = document.querySelector('.hit[aria-pressed="true"]');
        hit.setPointerCapture(e.pointerId);
        drag = {el:hit, x:e.clientX, y:e.clientY, event};
      };
      lane.append(el);
    }
    $("lanes").append(lane);
  }
  inspector();
  draw();
  if (source && mode === "b") play();
}

function dragTime(e) {
  return clamp(drag.event.time + (e.clientX - drag.x) * state.duration / timeline.clientWidth);
}
window.onpointermove = e => {
  if (!drag) return;
  drag.el.style.left = percent(dragTime(e));
  $("time").value = ms(dragTime(e));
};
window.onpointercancel = () => { drag = null; refresh(); };
window.onpointerup = e => {
  if (!drag) return;
  const {x, y, event, el} = drag;
  const t = dragTime(e);
  drag = null;
  el.style.left = percent(event.time);
  if (Math.hypot(x - e.clientX, y - e.clientY) < 3) return inspector();
  const lane = document.elementFromPoint(e.clientX, e.clientY)?.closest(".lane");
  edit(() => {
    event.time = t;
    if (lane) event.voice = lane.dataset.voice;
  });
};

function add(event) {
  if (state.events.length >= 2048) throw Error("This editor supports up to 2048 hits.");
  state.events.push(event);
  selected = event;
}

function edit(change, message = "Timing is unsnapped. Save JSON to keep your edits.") {
  const before = structuredClone({state, selected});
  try {
    change();
    undo.push(before);
    if (undo.length > 60) undo.shift();
    status(message);
  } catch (err) {
    ({state, selected} = before);
    status(err.message, true);
  }
  refresh();
}

function load(buffer, name, score) {
  stop();
  position = 0;
  original = buffer;
  peaks = Groove.envelope(buffer);
  const events = score || Groove.detect(peaks, buffer.sampleRate);
  state = {format:"groove/1", duration:buffer.duration, bpm:120, firstBeat:0, events};
  selected = events[0];
  undo = [];
  $("name").textContent = name;
  $("info").textContent = (score ? "Generated demo · 2 bars" : "Local WAV · manual grid") +
    "   /   " + buffer.duration.toFixed(3) + " s   /   " + buffer.sampleRate / 1000 + " kHz playback";
  $("demo").textContent = score ? "Reset demo" : "Load demo";
  switchMode("a");
  refresh();
  status(score ? "Demo voices come from its written score. Try Find onsets to start from the audio." :
    "Set BPM and beat 1 manually. Assign pending clicks with K, S or H. Velocity starts at 90.");
}

function demo() {
  const events = Groove.demo();
  const samples = Groove.render(events, 192000, 48000, true);
  demoWav = Groove.wav(samples, 48000);
  load(makeBuffer(samples, 48000), "Pocket Shuffle", events);
}

function download(name, data, type) {
  const a = document.createElement("a");
  a.download = name;
  a.href = URL.createObjectURL(new Blob([data], {type}));
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 15000);
}

$("help").onclick = () => document.querySelector("dialog").showModal();
$("sample").onclick = () => download("pocket-shuffle.wav", demoWav, "audio/wav");
$("demo").onclick = demo;
$("open").onclick = () => $("audio").click();
$("restore").onclick = () => $("json").click();
$("audio").onchange = async e => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    if (file.size > 32 * 1024 * 1024) throw Error();
    const data = await file.arrayBuffer();
    const header = new TextDecoder().decode(data.slice(0, 12));
    if (!header.startsWith("RIFF") || !header.endsWith("WAVE")) throw Error();
    const buffer = await new OfflineAudioContext(1, 1, 48000).decodeAudioData(data);
    if (buffer.duration > 32 || buffer.duration < .05) throw Error();
    load(buffer, file.name);
  } catch {
    status("Open a decodable WAV between 50 ms and 32 s, up to 32 MiB. Try a clean 1–4 bar loop.", true);
  }
};
$("json").onchange = async e => {
  const file = e.target.files[0];
  e.target.value = "";
  if (!file) return;
  try {
    if (file.size > 1024 * 1024) throw Error();
    const data = Groove.project(JSON.parse(await file.text()), state.duration);
    edit(() => { state = data; selected = state.events[0]; }, "Loaded events. Check that the current audio matches.");
  } catch { status("Use a valid groove/1 JSON for a clip of the same length.", true); }
};
$("save").onclick = () => download("groove.json", JSON.stringify(state, null, 2), "application/json");
$("midi").onclick = () => {
  try { download("groove.mid", Groove.midi(state), "audio/midi"); }
  catch (err) { status(err.message, true); }
};
$("play").onclick = () => source ? stop() : play();
$("a").onclick = () => switchMode("a");
$("b").onclick = () => switchMode("b");
$("wave").onclick = e => {
  const playing = !!source;
  stop();
  position = timeAt(e);
  if (playing) play();
};
$("detect").onclick = () => edit(() => {
  state.events = Groove.detect(peaks, original.sampleRate);
  selected = state.events[0];
}, "Candidates play as clicks. Press K, S or H to assign kick, snare or hat.");
$("undo").onclick = () => {
  ({state, selected} = undo.pop());
  refresh();
  status("Undid the last edit.");
};
$("split").onclick = () => edit(() => add({...selected, time:selected.time + .035}));
$("merge").onclick = () => edit(() => state.events.splice(state.events.indexOf(neighbor()), 1));
$("remove").onclick = () => edit(() => {
  const index = state.events.indexOf(selected);
  state.events.splice(index, 1);
  selected = state.events[index] || state.events.at(-1);
});
$("voice").onchange = e => edit(() => selected.voice = e.target.value);
$("time").onchange = e => edit(() => selected.time = clamp(e.target.valueAsNumber / 1000 || 0));
$("first").onchange = e => edit(() => state.firstBeat = clamp(e.target.valueAsNumber / 1000 || 0));
$("bpm").onchange = e => edit(() => state.bpm = Math.min(300, Math.max(30, e.target.valueAsNumber || 120)));
$("vel").onchange = e => edit(() => selected.velocity = Math.max(1, Math.min(127, Math.round(e.target.valueAsNumber || 90))));
for (const [key, delta] of [["prev",-1],["next",1]]) {
  $(key).onclick = () => {
    const list = state.events;
    selected = list[(list.indexOf(selected) + delta + list.length) % list.length];
    inspector();
    document.querySelector('.hit[aria-pressed="true"]').scrollIntoView({block:"nearest",inline:"nearest"});
  };
}
window.onpointerdown = () => { pointerFocus = true; };
window.onkeydown = e => {
  if (e.key === "Tab") pointerFocus = false;
  if (e.ctrlKey || e.metaKey || e.altKey || e.repeat ||
      e.target.matches("input,select") || document.querySelector("dialog[open]")) return;
  const voice = {k:"kick", s:"snare", h:"hat"}[e.key.toLowerCase()];
  if (voice && selected) {
    edit(() => {
      selected.voice = voice;
      const pending = state.events.filter(hit => hit.voice === "pending");
      selected = pending.find(hit => hit.time >= selected.time) || pending[0] || selected;
    }, "K for kick, S for snare, H for hi-hat. Each key advances to the next pending hit.");
  }
  if (e.code === "Space" && (pointerFocus || !e.target.matches("button"))) {
    e.preventDefault();
    // Buttons activate on keyup, so move focus off a clicked one first.
    if (e.target.matches("button")) e.target.blur();
    $("play").click();
  }
};
demo();
new ResizeObserver(draw).observe(timeline);
clock();
