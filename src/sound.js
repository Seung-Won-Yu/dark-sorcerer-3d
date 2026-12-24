/** 소리: 첫 조작 때부터 난다. 조각마다 '맞는 순간'까지의 앞소리 길이(pre)를 알고 있어 그만큼 미리 튼다 */
export class Sound {
  constructor(pre) {
    this.pre = pre;
    this.buf = {};
    this.on = true;
    this.live = new Set();
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return;
    this.ctx = new C();
    this.out = this.ctx.createGain();
    this.out.gain.value = 0.9;
    this.out.connect(this.ctx.destination);
  }
  async add(name, bytes) {
    if (this.ctx) this.buf[name] = await new Promise((ok, no) => this.ctx.decodeAudioData(bytes, ok, no)).catch(() => null);
  }
  wake() {
    if (!this.ctx) return;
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
  /** name이 delay초 뒤에 '맞도록' 튼다 */
  play(name, { delay = 0, gain = 1, rate = 1, keep = true } = {}) {
    const c = this.ctx,
      b = this.buf[name];
    if (!c || !b || c.state !== 'running') return null;
    const s = c.createBufferSource(),
      g = c.createGain(),
      w = delay - (this.pre[name] || 0) / rate;
    s.buffer = b;
    s.playbackRate.value = rate;
    g.gain.value = gain;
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
