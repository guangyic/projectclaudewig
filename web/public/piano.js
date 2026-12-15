// A small sampled piano for the browser: Salamander Grand (4 velocity layers, every third semitone),
// dampers and sustain pedal, and a synthetic hall. Plays the performance the server returns.
"use strict";

class Piano {
  constructor() {
    this.ctx = null;
    this.buffers = {};
    this.meta = null;
    this.voices = [];
    this.timer = null;
  }

  async load(onProgress) {
    if (this.meta && this.ready) return;
    this.ctx = this.ctx || new (window.AudioContext || window.webkitAudioContext)();
    this.meta = this.meta || await (await fetch("piano/piano.json")).json();
    const jobs = [];
    for (const [midi, name] of Object.entries(this.meta.notes)) {
      for (const L of this.meta.layers) jobs.push([Number(midi), L, `piano/${name}v${L}.m4a`]);
    }
    let done = 0;
    await Promise.all(jobs.map(async ([midi, L, url]) => {
      const key = `${midi}:${L}`;
      if (!this.buffers[key]) {
        const data = await (await fetch(url)).arrayBuffer();
        this.buffers[key] = await this.ctx.decodeAudioData(data);
      }
      onProgress && onProgress(++done / jobs.length);
    }));
    this.out = this.ctx.createGain();
    this.out.gain.value = 0.75;
    const dry = this.ctx.createGain(), wet = this.ctx.createGain(), rev = this.ctx.createConvolver();
    dry.gain.value = 0.8; wet.gain.value = 0.32;
    rev.buffer = this.hall(2.4);
    const comp = this.ctx.createDynamicsCompressor();
    comp.threshold.value = -14; comp.ratio.value = 3; comp.attack.value = 0.01; comp.release.value = 0.25;
    this.out.connect(dry).connect(comp);
    this.out.connect(rev).connect(wet).connect(comp);
    comp.connect(this.ctx.destination);
    this.ready = true;
  }

  hall(seconds) {
    const sr = this.ctx.sampleRate, n = Math.floor(sr * seconds), b = this.ctx.createBuffer(2, n, sr);
    for (let c = 0; c < 2; c++) {
      const d = b.getChannelData(c);
      for (let i = 0; i < n; i++) {
        const t = i / sr, early = t < 0.08 ? 0.6 : 1;
        d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 2.2) * Math.exp(-t * 1.6) * early;
      }
    }
    return b;
  }

  sampleFor(pitch, vel) {
    const keys = Object.keys(this.meta.notes).map(Number);
    let src = keys[0];
    for (const k of keys) if (Math.abs(k - pitch) < Math.abs(src - pitch) || (Math.abs(k - pitch) === Math.abs(src - pitch) && k < src)) src = k;
    let li = 0;
    this.meta.layer_floor.forEach((f, i) => { if (vel >= f) li = i; });
    const tune = (this.meta.tune[src] || 0) / 100;
    return { buf: this.buffers[`${src}:${this.meta.layers[li]}`], rate: Math.pow(2, (pitch - src + tune) / 12), layer: li };
  }

  // notes: [start, end, pitch, velocity] in seconds; pedal: [time, value]
  play(notes, pedal, from = 0, onTick) {
    this.stop();
    const ctx = this.ctx, t0 = ctx.currentTime + 0.15 - from;
    const downAt = (t) => { let v = 0; for (const [pt, pv] of pedal) { if (pt > t) break; v = pv; } return v >= 64; };
    const upAfter = (t) => { for (const [pt, pv] of pedal) if (pt > t && pv < 64) return pt; return Infinity; };
    const sorted = notes.filter(n => n[1] > from).sort((a, b) => a[0] - b[0]);
    let i = 0;
    const schedule = () => {
      const horizon = ctx.currentTime + 1.5;
      while (i < sorted.length && t0 + sorted[i][0] < horizon) {
        const [a, b, p, v] = sorted[i++];
        if (a < from) continue;
        const s = this.sampleFor(p, v);
        if (!s.buf) continue;
        const src = ctx.createBufferSource(), g = ctx.createGain();
        src.buffer = s.buf; src.playbackRate.value = s.rate;
        // loudness follows velocity within and between layers
        const target = Math.pow(v / 127, 1.6) * 1.9, layerLevel = [0.32, 0.55, 0.8, 1.0][s.layer];
        const level = Math.min(2.2, target / layerLevel);
        let end = b;
        if (p < 89) {                                     // the top strings have no dampers
          if (downAt(b)) end = Math.max(b, upAfter(b));
        } else end = a + s.buf.duration / s.rate;
        const rel = p < 48 ? 0.35 : 0.22;
        g.gain.setValueAtTime(level, t0 + a);
        g.gain.setValueAtTime(level, t0 + Math.max(a + 0.02, end));
        g.gain.exponentialRampToValueAtTime(0.0008, t0 + Math.max(a + 0.02, end) + rel);
        src.connect(g).connect(this.out);
        src.start(t0 + a);
        src.stop(t0 + Math.max(a + 0.02, end) + rel + 0.05);
        this.voices.push(src);
      }
      if (this.voices.length > 400) this.voices = this.voices.slice(-300);
      const now = ctx.currentTime - t0;
      onTick && onTick(now);
      if (i < sorted.length || now < sorted[sorted.length - 1][1] + 2) this.timer = setTimeout(schedule, 200);
      else { this.timer = null; onTick && onTick(-1); }
    };
    if (ctx.state === "suspended") ctx.resume();
    schedule();
  }

  stop() {
    clearTimeout(this.timer);
    this.timer = null;
    for (const v of this.voices) { try { v.stop(); } catch (e) { /* already stopped */ } }
    this.voices = [];
  }

  get playing() { return this.timer !== null; }
}
window.Piano = Piano;
