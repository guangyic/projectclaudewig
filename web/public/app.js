"use strict";
const $ = (id) => document.getElementById(id);
const TONICS = ["C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B"];
const KEYARG = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];
const FORM_NAMES = { sonata: "Sonata form", adagio: "Song form, A B A", minuet: "Minuet or scherzo with trio" };
const piano = new Piano();
const VARIANTS = 2;   // the free server shares CPUs between concurrent requests, so more versions only queue
let presets = {}, tonic = 0, piece = null, playFrom = 0;

const val = (name) => document.querySelector(`input[name=${name}]:checked`).value;
const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}`;

function buildTonics() {
  TONICS.forEach((t, i) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = t; b.setAttribute("role", "radio");
    b.setAttribute("aria-checked", i === tonic ? "true" : "false");
    b.onclick = () => { tonic = i; [...$("tonic").children].forEach((c, j) => c.setAttribute("aria-checked", j === i ? "true" : "false")); update(); };
    $("tonic").appendChild(b);
  });
}

function keyLabel() { return `${TONICS[tonic]} ${val("mode")}`; }

function update() {
  const p = presets[val("period")];
  if (!p) return;
  for (const m of [1, 2, 3]) $(`mv${m}`).textContent = `${p[m].tempo} · about ${fmt(p[m].seconds)}`;
  const m = p[val("movement")];
  $("summary").textContent = `${m.tempo} in ${keyLabel()} · ${FORM_NAMES[m.form]} in ${m.meter} · about ${fmt(m.seconds)}`;
}

async function api(body, tries = 3) {
  for (let k = 0; k < tries; k++) {
    try {
      const r = await fetch("/api/compose", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const j = await r.json();
      if (r.ok) return j;
      if (r.status === 400) throw new Error(j.error);
    } catch (e) {
      if (k === tries - 1) throw e;
    }
    await new Promise(res => setTimeout(res, 1500 * (k + 1)));
  }
  throw new Error("The composer did not answer.");
}

function busy(on) { $("compose").disabled = on; $("surprise").disabled = on; }

// A movement written ahead of time, at full quality, for every period, movement and key.
const pick = (xs) => xs[Math.floor(Math.random() * xs.length)];

// Simple view: fast or slow; the period, key and mode are left to chance.
function surprise() {
  const period = pick(["early", "middle", "late"]);
  const lively = [1, 3].filter(m => !presets[period] || presets[period][m].bpm >= 120);   // the late first movement is a Moderato
  const movement = val("pace") === "slow" ? 2 : pick(lively);
  return openPiece(period, movement, Math.floor(Math.random() * 12), pick(["major", "minor"]), true);
}

function selectTab(which) {
  for (const name of ["simple", "detailed"]) {
    const on = name === which;
    $(`tab-${name}`).setAttribute("aria-selected", on ? "true" : "false");
    $(`tab-${name}`).tabIndex = on ? 0 : -1;
    $(`panel-${name}`).hidden = !on;
  }
}

async function openPiece(period = val("period"), movement = Number(val("movement")), key = tonic, mode = val("mode"), random = false) {
  piano.stop();
  busy(true);
  try {
    const r = await fetch(`library/${period}-${movement}-${key}-${mode}.json`);
    if (!r.ok) throw new Error("missing");
    piece = await r.json();
    $("work").hidden = false; $("progress").hidden = false; $("phrase-log").innerHTML = "";
    $("bar-fill").style.width = "100%";
    const tempo = (presets[period] && presets[period][movement]) ? presets[period][movement].tempo + " · " : "";
    $("work-sub").textContent = `${random ? "Chosen for you: " : ""}${period[0].toUpperCase() + period.slice(1)} period · ` +
      `movement ${movement} · ${tempo}${TONICS[key]} ${mode}`;
    $("progress-text").textContent = "Composed ahead of time by Claudewig, with eight drafts of each phrase.";
    show(piece);
    $("work").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (e) {
    $("work").hidden = false; $("progress").hidden = false;
    $("progress-text").textContent = "That movement isn't available yet. Please try another key.";
  } finally {
    busy(false);
  }
}

async function compose() {
  piano.stop();
  const period = val("period"), movement = Number(val("movement"));
  const key = val("mode") === "minor" ? KEYARG[tonic].toLowerCase() : KEYARG[tonic];
  busy(true);
  $("work").hidden = false; $("controls").hidden = true; $("roll-wrap").hidden = true; $("analysis").hidden = true;
  $("progress").hidden = false; $("phrase-log").innerHTML = ""; $("audio-status").textContent = "";
  $("bar-fill").style.width = "2%";
  $("work-sub").textContent = `${period[0].toUpperCase() + period.slice(1)} period · movement ${movement}`;
  $("work-title").textContent = "Planning the form…";
  $("work").scrollIntoView({ behavior: "smooth", block: "start" });
  const t0 = Date.now();
  try {
    let r = await api({ period, movement, key });
    $("work-title").textContent = r.title;
    const plan = r.plan;
    let state = r.state;
    while (true) {
      const next = plan.slice(r.done || 0).find(p => !p.copy);
      const k = next ? plan.indexOf(next) + 1 : plan.length;
      $("progress-text").textContent = next
        ? `Writing phrase ${k} of ${plan.length}${next.section ? ": " + next.section.toLowerCase() : ""}. ${VARIANTS} versions at once, keeping the best…`
        : "Performing it…";
      // several machines each write a version of the phrase; keep the one the critic scores highest
      const tries = await Promise.allSettled([...Array(next ? VARIANTS : 1).keys()].map(v => api({ period, movement, state, variant: v })));
      const ok = tries.filter(t => t.status === "fulfilled").map(t => t.value);
      if (!ok.length) throw tries[0].reason;
      r = ok.find(c => c.finished) || ok.reduce((a, b) => ((b.score ?? -99) > (a.score ?? -99) ? b : a));
      for (const w of r.written || []) {
        const li = document.createElement("li");
        li.innerHTML = `<b>${w.name}</b> ${w.critic.restates ? "restates " + w.critic.restates + " " : ""}${escapeHtml(w.harmony)}`;
        $("phrase-log").appendChild(li);
        li.scrollIntoView({ block: "nearest" });
      }
      $("bar-fill").style.width = `${Math.max(2, 100 * r.done / r.total)}%`;
      if (r.finished) { piece = r.result; break; }
      state = r.state;
    }
    $("progress-text").textContent = `Composed in ${fmt((Date.now() - t0) / 1000)}.`;
    show(piece);
  } catch (e) {
    $("work-title").textContent = "Something went wrong";
    $("progress-text").textContent = `${e.message} Please try again.`;
  } finally {
    busy(false);
  }
}

function escapeHtml(s) { return String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }

function show(p) {
  $("work-title").textContent = p.title;
  $("controls").hidden = false; $("roll-wrap").hidden = false; $("analysis").hidden = false;
  const blob = new Blob([Uint8Array.from(atob(p.midi), c => c.charCodeAt(0))], { type: "audio/midi" });
  $("midi").href = URL.createObjectURL(blob);
  $("midi").download = `claudewig-${p.title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.mid`;
  $("play").textContent = "Play"; playFrom = 0;
  $("audio-status").textContent = `${fmt(p.seconds)} · performance in the manner of recorded interpretation no. ${p.interpretation}`;
  $("analysis-body").innerHTML = p.phrases.map(q => `<tr><td>${q.section ? `<b>${escapeHtml(q.section)}</b><br>` : ""}${q.name} · ${q.bars} bars${q.cadence && q.cadence !== "none" ? " · " + q.cadence : ""}</td>` +
    `<td class="h">${escapeHtml(q.harmony)}</td><td>${q.critic.restates ? "restates " + q.critic.restates : "score " + q.critic.score +
      (Object.keys(q.critic).filter(k => !["score", "cadence", "logprob"].includes(k)).length ? "<br><small>" +
        Object.keys(q.critic).filter(k => !["score", "cadence", "logprob"].includes(k)).map(escapeHtml).join(", ") + "</small>" : "")}</td></tr>`).join("");
  drawRoll(p, -1);
}

// ---------------------------------------------------------------- piano roll
function drawRoll(p, nowSec) {
  const s = p.score, c = $("roll"), dpr = window.devicePixelRatio || 1;
  const perBar = Math.max(56, 110 * s.bar / 96), W = 40 + s.bars * perBar, H = 380;
  if (c.width !== Math.round(W * dpr)) { c.width = W * dpr; c.height = H * dpr; c.style.width = W + "px"; c.style.height = H + "px"; }
  const g = c.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, W, H);
  const lo = 24, hi = 102, top = 34, bot = H - 44, x = (t) => 40 + t / s.bar * perBar, y = (pt) => bot - (pt - lo) / (hi - lo) * (bot - top);
  g.font = "11px -apple-system, Segoe UI, sans-serif";
  for (let b = 0; b <= s.bars; b++) {
    g.strokeStyle = "#eee6d8"; g.beginPath(); g.moveTo(x(b * s.bar), top - 6); g.lineTo(x(b * s.bar), bot + 4); g.stroke();
    if (b % 4 === 0 && b < s.bars) { g.fillStyle = "#9a8f82"; g.fillText(b + 1, x(b * s.bar) + 2, H - 8); }
  }
  for (const oct of [36, 48, 60, 72, 84, 96]) { g.fillStyle = "#b5aa9b"; g.fillText("C" + (oct / 12 - 1), 6, y(oct) + 4); }
  for (const [t, name] of s.sections) {
    g.strokeStyle = "#c8b8a6"; g.setLineDash([3, 3]); g.beginPath(); g.moveTo(x(t), 4); g.lineTo(x(t), bot + 4); g.stroke(); g.setLineDash([]);
    g.fillStyle = "#1f1b16"; g.font = "600 12px -apple-system, Segoe UI, sans-serif"; g.fillText(name, x(t) + 4, 16);
    g.font = "11px -apple-system, Segoe UI, sans-serif";
  }
  for (const [on, dur, pt, hand] of s.notes) {
    g.fillStyle = hand === 0 ? "#8a2c1c" : "#2f4d6b";
    g.fillRect(x(on), y(pt) - 2, Math.max(2, dur / s.bar * perBar - 1), 4);
  }
  g.fillStyle = "#6b6258";
  let lastX = -99;
  for (const [on, name] of s.chords) { const cx = x(on); if (cx - lastX > 26) { g.fillText(name, cx + 1, bot + 20); lastX = cx; } }
  if (nowSec >= 0) {
    const tick = timeToTick(s, nowSec), px = x(tick);
    g.strokeStyle = "#8a2c1c"; g.lineWidth = 2; g.beginPath(); g.moveTo(px, 4); g.lineTo(px, bot + 4); g.stroke(); g.lineWidth = 1;
    const wrap = $("roll-wrap");
    if (px < wrap.scrollLeft + 40 || px > wrap.scrollLeft + wrap.clientWidth - 80) wrap.scrollLeft = px - 80;
  }
}

function beatTicks(s) {
  const [num, den] = s.meter.split("/").map(Number);
  return Math.round((num % 3 === 0 && num > 3 ? 1.5 : 4 / den) * s.tpq);
}

function timeToTick(s, t) {
  const bt = s.beat_times, k = beatTicks(s);
  if (t <= bt[0]) return 0;
  for (let i = 1; i < bt.length; i++) if (bt[i] >= t) return (i - 1 + (t - bt[i - 1]) / (bt[i] - bt[i - 1])) * k;
  return (bt.length - 1) * k;
}

async function togglePlay() {
  if (!piece) return;
  if (piano.playing) { piano.stop(); $("play").textContent = "Play"; return; }
  $("play").disabled = true;
  try {
    await piano.load((f) => { $("audio-status").textContent = `Loading the piano… ${Math.round(f * 100)}%`; });
  } catch (e) {
    $("audio-status").textContent = "The piano samples could not be loaded. The MIDI file still works.";
    $("play").disabled = false;
    return;
  }
  $("play").disabled = false;
  $("play").textContent = "Stop";
  $("audio-status").textContent = `${fmt(piece.seconds)} · performance in the manner of recorded interpretation no. ${piece.interpretation}`;
  piano.play(piece.notes, piece.pedal, playFrom, (t) => {
    if (t < 0) { $("play").textContent = "Play"; drawRoll(piece, -1); return; }
    drawRoll(piece, t);
  });
}

async function showcase() {
  try {
    const list = await (await fetch("showcase.json")).json();
    if (!list.length) { document.querySelector(".listen").hidden = true; return; }
    $("showcase").innerHTML = list.map(p => `<div class="piece"><h3>${escapeHtml(p.title)}</h3><p>${escapeHtml(p.note)}</p>` +
      `<audio controls preload="none" src="${p.audio}"></audio></div>`).join("");
  } catch (e) { /* the section stays empty */ }
}

(async function init() {
  buildTonics();
  presets = await (await fetch("presets.json")).json();
  document.querySelectorAll("input[type=radio]").forEach(r => r.addEventListener("change", update));
  $("compose").onclick = () => openPiece();
  $("surprise").onclick = surprise;
  $("tab-simple").onclick = () => selectTab("simple");
  $("tab-detailed").onclick = () => selectTab("detailed");
  document.querySelector(".tabs").addEventListener("keydown", (e) => {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    const next = $("tab-simple").getAttribute("aria-selected") === "true" ? "detailed" : "simple";
    selectTab(next); $(`tab-${next}`).focus();
  });
  $("play").onclick = togglePlay;
  update();
  showcase();
})();
