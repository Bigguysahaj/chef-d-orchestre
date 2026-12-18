"use strict";
const by = id => document.getElementById(id);
const scale = [62,64,65,67,69,71,72,74];
const tones = ["C","C♯","D","D♯","E","F","F♯","G","G♯","A","A♯","B"];
const label = n => tones[n % 12] + (Math.floor(n / 12) - 1);
const base = demoData.pairs.map(p => scale.indexOf(p[0]));
const bass = scale.map((n,i) => demoData.pairs.find(pair => pair[0] === n)?.[1] ??
  [38,36,35,33,31,29,28,38][i]); // use the engine map, extending the two unplayed degrees
let steps = base.slice(), selected = 1;
const tempos = {melody:demoData.bpm,bass:172,mix:172};
let layer = "mix", page = "guide", path = "", player, ctx, origin, loopLength, frame;
const rate = 48000;
const icon = {
  melody:"M4 27L14 14L24 23L36 9 M4 13L14 26L24 17L36 31",
  drums:"M5 18V23M12 10V30M19 4V36M26 14V26M33 8V32",
  bass:"M4 10H12V17H21V25H31V32H36",
  mix:"M4 30H36M4 20H26M4 10H32"
};

function choose(title, desc, art, action) {
  const btn = document.createElement("button");
  btn.className = "choice";
  btn.innerHTML = '<svg viewBox="0 0 40 40" fill="none" aria-hidden="true"><path d="' +
    icon[art] + '" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/></svg>' +
    '<span><b>' + title + '</b><small>' + desc + '</small></span>';
  btn.onclick = action;
  by("options").append(btn);
}

function show(target) {
  stop();
  if (page === "drums") by("editor").contentWindow.stopLoop?.();
  page = target;
  for (const id of ["guide","studio","drums"]) by(id).hidden = target !== id;
  by("home").textContent = target === "guide" ? "Skip to studio" : "Start over";
  window.scrollTo(0,0);
  if (page === "guide") question("");
  else if (page === "studio") {
    draw();
    by("title").focus();
  } else {
    by("drumTitle").focus();
    fitEditor();
  }
}

function question(next) {
  path = next;
  by("options").replaceChildren();
  by("step").textContent = path ? "2 of 2" : "1 of 2";
  by("step").parentElement.classList.toggle("last", !!path);
  by("back").hidden = !path;
  if (!path) {
    by("prompt").textContent = "What would you like to make?";
    by("sub").textContent = "Start with four bars of melody or bring a drum loop of your own.";
    choose("Turn a melody into bass", "Invert a phrase and build a drum & bass beat.", "melody", () => question("music"));
    choose("Rebuild a groove", "Find the hits, fix the timing and save MIDI.", "drums", () => question("rhythm"));
  } else if (path === "music") {
    by("prompt").textContent = "What do you want to hear first?";
    by("sub").textContent = "Follow a D Dorian phrase through the arrangement. Switch parts anytime in the studio.";
    for (const [name,desc,id] of [["The full beat","Bass with two-step drums at 172 BPM.","mix"],
      ["The melody","Hear the original four bars at 100 BPM.","melody"],
      ["Just the bass","Trace the reflected notes at 172 BPM.","bass"]]) {
      choose(name, desc, id, () => {layer = id; show("studio"); play();});
    }
  } else {
    by("prompt").textContent = "Where’s your rhythm?";
    by("sub").textContent = "Work with a clean drum loop of one to four bars. Your sound stays on this device.";
    choose("Try Pocket Shuffle", "Open a generated two-bar groove.", "drums", () => {
      show("drums");
      by("editor").contentDocument.getElementById("demo").click();
    });
    choose("Open a drum WAV", "Mark attacks and assign the drums by ear.", "mix", () => {
      show("drums");
      by("editor").contentDocument.getElementById("open").click();
    });
  }
  by("prompt").focus({preventScroll:true});
  window.scrollTo(0,0);
}

function fitEditor() {
  const f = by("editor");
  if (page === "drums" && f.contentDocument.body) f.style.height = f.contentDocument.body.offsetHeight + 12 + "px";
}
by("editor").onload = () => {
  const f = by("editor");
  new ResizeObserver(fitEditor).observe(f.contentDocument.body);
  fitEditor();
};
by("home").onclick = () => show(page === "guide" ? "studio" : "guide");
by("back").onclick = () => question("");
by("toDrums").onclick = () => show("drums");
by("toMusic").onclick = () => show("studio");
by("engine").onclick = () => document.querySelector("dialog").showModal();

function plot(id, values, color) {
  const el = by(id);
  const points = values.map((n,i) => [i * 10 + 5, 83 - n * 9]);
  const svg = document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("viewBox","0 0 160 100");
  svg.setAttribute("preserveAspectRatio","none");
  svg.innerHTML = '<polyline points="' + points.map(p => p.join(",")).join(" ") +
    '" fill="none" stroke="' + color + '" stroke-width="2" vector-effect="non-scaling-stroke"/>';
  el.replaceChildren(svg);
  points.forEach(([x,y],i) => {
    const chip = document.createElement("span");
    chip.textContent = label(id === "upper" ? scale[steps[i]] : bass[steps[i]]);
    chip.className = i === selected ? "active" : "";
    chip.style.left = x / 1.6 + "%";
    chip.style.top = y + "%";
    el.append(chip);
  });
}

function draw() {
  const d = steps[selected];
  by("note").textContent = label(scale[d]);
  by("pair").textContent = label(scale[d]) + " becomes " + label(bass[d]);
  by("which").textContent = "Bar " + (1 + Math.floor(selected / 4)) + " · Beat " + (1 + selected % 4);
  by("explain").textContent = d === 0 ? "D is the pivot. Its bass note sits two octaves lower." :
    d === 7 ? "The reflected D falls below E1, so it moves up an octave to D2." :
    "The melody rises " + d + (d === 1 ? " step" : " steps") + " from D4. The bass falls " + d + " from D2.";
  by("down").disabled = d <= 0;
  by("up").disabled = d >= 7;
  by("tempo").value = tempos[layer];
  document.querySelectorAll("[data-mode]").forEach(el => el.setAttribute("aria-pressed",el.dataset.mode === layer));
  plot("upper",steps,"#b85723");
  plot("lower",steps.map(n => n === 7 ? 7 : 7 - n),"#533941");
  steps.forEach((n,i) => {
    const btn = by("picks").children[i];
    btn.setAttribute("aria-pressed",i === selected);
    btn.setAttribute("aria-label","Beat " + (i+1) + ", " + label(scale[n]) + " becomes " + label(bass[n]));
  });
  by("export").textContent = "Save " + ({mix:"beat",bass:"bass",melody:"melody"})[layer] + " WAV";
}

for (let i = 0; i < steps.length; i++) {
  const b = document.createElement("button");
  b.onclick = () => {selected=i;draw();};
  by("picks").append(b);
}

// Browser synthesis is intentionally smaller than the CLI's stereo FLAC render.
function voice(samples, midi, offset, duration, isBass) {
  const hz = 440 * 2 ** ((midi - 69) / 12);
  const start = Math.round(offset * rate);
  for (let i = 0; i < duration * rate && start + i < samples.length; i++) {
    const t = i / rate, phase = 2 * Math.PI * hz * t;
    const env = Math.min(1,t * 180,(duration-t)*50) * Math.exp(-t * (isBass ? 2 : 4));
    const s = Math.sin(phase);
    const sound = isBass ? .31*s + .18*Math.sin(phase*2.007) + .09*Math.sin(phase*3) :
      .35*s + .11*Math.sin(phase*2) + .035*Math.sin(phase*3);
    samples[start+i] += sound * env;
  }
}

function render(pair = false) {
  const beat = 60 / tempos[layer];
  if (pair) {
    const samples = new Float32Array(rate * 1.2);
    voice(samples,scale[steps[selected]],0,.48,false);
    voice(samples,bass[steps[selected]],.54,.58,true);
    return samples;
  }
  const length = Math.round(rate * 16 * beat);
  const hits = demoData.kit.map(([b,n,v]) => Groove.hit(b*beat, n===36?"kick":n===38?"snare":"hat",v));
  const samples = layer === "mix" ? Groove.render(hits,length,rate) : new Float32Array(length);
  steps.forEach((d,i) => voice(samples, layer==="melody"?scale[d]:bass[d],i*beat,beat*.92,layer!=="melody"));
  return samples.map(x => Math.tanh(x));
}

function stop() {
  if (player) {player.onended=null;player.stop();player.disconnect();player=null;}
  cancelAnimationFrame(frame);
  by("needle").style.display="none";
  by("play").textContent="Play";
}

function beatPosition() {
  return player?.loop ? ((ctx.currentTime - origin) % loopLength) / loopLength : 0;
}

function play(pair = false, offset = 0) {
  stop();
  ctx ??= new AudioContext();
  ctx.resume().catch(() => by("hint").textContent="Allow audio in this browser to listen.");
  const samples = render(pair);
  const buffer = ctx.createBuffer(1,samples.length,rate);
  buffer.copyToChannel(samples,0);
  player = ctx.createBufferSource();
  player.buffer = buffer;
  player.loop = !pair;
  player.connect(ctx.destination);
  loopLength = buffer.duration;
  origin = ctx.currentTime - offset * loopLength;
  player.onended = stop;
  player.start(0,offset * loopLength);
  by("play").textContent="Stop";
  if (pair) return;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  function cursor() {
    const pos=beatPosition();
    by("needle").style.display="block";
    by("needle").style.left=100 * (reduced ? Math.floor(pos*16)/16 : pos) + "%";
    frame=requestAnimationFrame(cursor);
  }
  cursor();
}

function update(change) {
  const pos = beatPosition(), playing = player?.loop;
  change();
  draw();
  if (playing) play(false,pos);
  else stop();
}
by("play").onclick = () => player ? stop() : play();
by("pairPlay").onclick = () => play(true);
by("tempo").onchange = e => update(() => tempos[layer]=Math.max(60,Math.min(210,Math.round(+e.target.value || tempos[layer]))));
by("up").onclick = () => update(() => steps[selected]++);
by("down").onclick = () => update(() => steps[selected]--);
by("reset").onclick = () => update(() => {
  steps=base.slice(); selected=1;
  Object.assign(tempos,{melody:demoData.bpm,bass:172,mix:172});
});
for (const b of document.querySelectorAll("[data-mode]")) b.onclick = () => update(() => layer=b.dataset.mode);
by("export").onclick = () => {
  const samples = render();
  const a = document.createElement("a");
  a.href=URL.createObjectURL(new Blob([Groove.wav(samples,rate)],{type:"audio/wav"}));
  a.download="dorian-" + layer + "-" + tempos[layer] + ".wav";
  a.click();
  by("hint").textContent="Prepared " + a.download + " · " + (samples.length/rate).toFixed(2) + " s · 48 kHz";
  setTimeout(() => URL.revokeObjectURL(a.href),20000);
};
window.addEventListener("keydown",e => {
  if (page==="studio" && e.code==="Space" && !e.repeat && !e.target.matches("input,button") &&
    !document.querySelector("dialog[open]")) {e.preventDefault();by("play").click();}
});
question("");
