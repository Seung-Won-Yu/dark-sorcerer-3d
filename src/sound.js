import { Music } from './music.js';

/** 넘치는 소리만 둥글게 눌러 지지직거리지 않게 한다. 0.8 아래는 그대로 지나간다 */
function soften(ctx) {
  const half = ctx.createGain(),
    bend = ctx.createWaveShaper(),
    n = 4097;
  half.gain.value = 0.5; // 두 배까지 넘친 소리를 받는다
  bend.curve = Float32Array.from({ length: n }, (_, i) => {
    const x = (4 * i) / (n - 1) - 2,
      a = Math.abs(x);
    return a < 0.8 ? x : Math.sign(x) * (0.8 + 0.19 * Math.tanh((a - 0.8) / 0.19));
  });
  half.connect(bend).connect(ctx.destination);
  return half;
}
/** 소리: 첫 조작 때부터 난다. 조각마다 '맞는 순간'까지의 앞소리 길이(pre)를 알고 있어 그만큼 미리 튼다 */
export class Sound {
  constructor(pre = {}) {
    this.pre = pre;
    this.buf = {};
    this.on = true;
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return;
    this.ctx = window.early?.ctx || new C(); // 첫 화면에서 미리 눌렀으면 그때 만든 것
    window.hasSound = true; // 이제부터 첫 화면(index.html)은 따로 만들지 않는다
    this.out = this.ctx.createGain();
    this.out.gain.value = 0.9;
    this.out.connect(soften(this.ctx));
    this.music = new Music(this.ctx, this.out);
  }
  async add(name, bytes, to = this.buf) {
    if (this.ctx) to[name] = await new Promise((ok, no) => this.ctx.decodeAudioData(bytes, ok, no)).catch(() => null);
    if (this.woke && !this.bg) this.wake(); // 이미 눌렀으면 성의 소리를 바로 깐다
  }
  wake() {
    if (!this.ctx) return;
    this.woke = true;
    if (this.ctx.state !== 'running') this.ctx.resume();
    if (!this.bg && this.buf['바탕']) {
      const s = (this.bg = this.ctx.createBufferSource()),
        g = this.ctx.createGain();
      s.buffer = this.buf['바탕'];
      s.loop = true;
      g.gain.setValueAtTime(0, this.ctx.currentTime);
      g.gain.linearRampToValueAtTime(1, this.ctx.currentTime + 2.5);
      s.connect(g).connect(this.out);
      s.start();
    }
  }
  /** 다른 탭으로 가 있는 동안은 멈춘다 */
  sleep(away) {
    if (away) this.ctx?.suspend();
    else if (this.woke) this.ctx?.resume();
  }
  /** name이 delay초 뒤에 '맞도록' 튼다 */
  play(name, { delay = 0, gain = 1, rate = 1 } = {}) {
    const c = this.ctx,
      b = this.buf[name];
    if (!c || !b || c.state !== 'running') return null;
    const s = c.createBufferSource(),
      g = c.createGain(),
      w = delay - (this.pre[name] || 0) / rate;
    s.buffer = b;
    s.playbackRate.value = rate;
    g.gain.value = gain;
    this.music.hit(name, Math.max(delay, 0), gain, (this.pre[name] || 0) / rate);
    s.connect(g).connect(this.out);
    s.start(c.currentTime + Math.max(w, 0), Math.max(-w, 0) * rate);
    const h = {
      stop: () => {
        g.gain.setTargetAtTime(0, c.currentTime, 0.06);
        try {
          s.stop(c.currentTime + 0.4);
        } catch {}
      },
    };
    return h;
  }
  toggle() {
    this.on = !this.on;
    this.out?.gain.setTargetAtTime(this.on ? 0.9 : 0, this.ctx.currentTime, 0.05);
    return this.on;
  }
}
