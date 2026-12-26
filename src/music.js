// 배경 음악: 같은 박자로 도는 세 겹(바탕·힘·어둠)의 크기를 장면에 맞춰 섞고, 등장 장면에서는 전용 곡을 먼저 튼다.
// 곡은 tools/web/step5_music.py가 만든다. PAD, LOOP, HOME은 그쪽 값과 같아야 한다
import { MathUtils } from 'three';

const { damp, clamp, lerp } = MathUtils,
  PAD = 0.25, // 되풀이할 파일의 앞뒤에 덧붙인 길이
  LOOP = { base: 48, power: 48, dark: 24 },
  HOME = 11.2, // 등장 곡에서 배경 음악의 첫 박이 오는 때
  GAIN = { entrance: 0.8, base: 0.46, power: 0.56, dark: 0.36 };
/** 큰 소리가 날 때 음악을 낮추는 크기와, 분위기를 달구는 정도. 셋째 값이 있으면 그 소리가 시작할 때부터 그만큼(초) 낮춰 둔다 */
const HITS = {
  천둥: [0.55, 0],
  먼천둥: [0.75, 0],
  치켜들기: [0.5, 0.9],
  내려찍기: [0.5, 0.8],
  겨누기: [0.6, 0.6],
  손뻗기: [0.7, 0.45],
  베기1: [0.8, 0.4],
  베기2: [0.8, 0.4],
  피격: [0.65, 0.5],
  돌갈림: [0.8, 0.2],
  돌깨짐: [0.75, 0.5],
  무너짐: [0.5, 0.9],
  등장말: [0.55, 0, 2.9],
  주문1: [0.6, 0.6, 2],
  주문2: [0.6, 0.6, 2],
};
export const TRACKS = ['entrance', ...Object.keys(LOOP)];

export class Music {
  constructor(ctx, out) {
    const gain = (to, v) => {
      const g = ctx.createGain();
      g.gain.value = v;
      g.connect(to);
      return g;
    };
    this.ctx = ctx;
    this.buf = {};
    this.src = {};
    this.on = true;
    this.fade = gain(out, 1); // 음악 단추
    this.dip = gain(this.fade, 1); // 큰 소리 밑에서 잠깐 낮춘다
    this.veil = ctx.createBiquadFilter(); // 불이 꺼지면 바탕이 먹먹해진다
    this.veil.type = 'lowpass';
    this.veil.frequency.value = 9000;
    this.veil.Q.value = 0.4;
    this.veil.connect(this.dip);
    this.bus = { base: gain(this.veil, 0), power: gain(this.dip, 0), dark: gain(this.dip, 0) };
    this.lv = { base: 0, power: 0, dark: 0, veil: 0 };
    this.sent = { ...this.lv };
    this.heat = 0;
    this.zero = null; // 배경 음악의 첫 박이 오는 때(ctx 시각)
    this.cue = null; // 등장 곡
  }
  /** 등장 곡이 지금 울리고 있는 자리(초). 울리지 않으면 null */
  get clock() {
    return this.cue?.s && this.ctx.state === 'running' ? this.ctx.currentTime - this.cue.from : null;
  }
  /** 등장 장면을 시작할 때. 돌고 있던 음악은 물러난다 */
  open() {
    this.close(0.25);
    for (const n in this.src) this.end(n, 0.25);
    this.cue = {};
    this.zero = null;
    this.heat = 0;
    for (const n in this.lv) this.lv[n] = 0;
  }
  /** 등장 곡을 거두고 배경 음악으로 넘어간다. 곡이 끝까지 갔으면 울림이 저절로 이어지므로 두고 본다 */
  close(fade = 0.35) {
    if (!this.cue) return;
    const { s, g } = this.cue,
      now = this.ctx.currentTime,
      whole = this.zero !== null && now > this.zero - 1.2;
    this.cue = null;
    if (s && (!whole || fade < 0.3)) {
      g.gain.setTargetAtTime(0, now, fade);
      s.stop(now + fade * 8);
    }
    if (!whole) this.zero = null;
    else this.heat = 0.5; // 온 악기로 끝난 뒤라 합창이 서서히 물러난다
  }
  end(n, fade) {
    const { s, g } = this.src[n],
      now = this.ctx.currentTime;
    g.gain.setTargetAtTime(0, now, fade);
    s.stop(now + fade * 8);
    delete this.src[n];
  }
  start(n, to, v, when, offset, loop) {
    const s = this.ctx.createBufferSource(),
      g = this.ctx.createGain();
    s.buffer = this.buf[n];
    if (loop) Object.assign(s, { loop: true, loopStart: PAD, loopEnd: PAD + LOOP[n] });
    g.gain.value = v;
    s.connect(g).connect(to);
    s.start(when, offset);
    return { s, g };
  }
  /** 소리 하나가 delay초 뒤에 크게 울린다 */
  hit(name, delay, gain, lead = 0) {
    if (!HITS[name]) return;
    const [dip, heat, hold] = HITS[name],
      k = Math.min(gain, 1),
      t = this.ctx.currentTime + (hold ? Math.max(delay - lead, 0) : delay);
    this.dip.gain.setTargetAtTime(lerp(1, dip, k), Math.max(t - 0.05, 0), 0.03);
    this.dip.gain.setTargetAtTime(1, t + (hold ?? 0.45), 0.55);
    this.heat = Math.max(this.heat, heat * k);
  }
  /** at: 등장 장면의 시각(없으면 null), power·dark: 0~1, soft: 조용히 둘 화면인가 */
  step(dt, { at = null, power = 0, dark = 0, soft = false }) {
    if (this.ctx.state !== 'running') return;
    const now = this.ctx.currentTime;
    if (at !== null && !this.cue) this.open();
    if (this.cue && !this.cue.s && at !== null && this.buf.entrance) {
      if (at < HOME - 2) Object.assign(this.cue, this.start('entrance', this.fade, GAIN.entrance, now, at), { from: now - at });
      this.zero = now + HOME - at;
    }
    if (!this.cue) this.zero ??= now + 0.1;
    for (const n in LOOP)
      if (this.zero !== null && this.buf[n] && !this.src[n] && now > this.zero - 0.15) {
        const t = Math.max(now, this.zero);
        this.src[n] = this.start(n, this.bus[n], 1, t, PAD + ((t - this.zero) % LOOP[n]), true);
      }
    this.heat *= Math.exp(-0.2 * dt);
    const up = soft ? 0 : clamp(Math.max(power, this.heat), 0, 1),
      want = {
        base: this.src.base && now > this.zero ? (soft ? 0.75 : 1 - 0.2 * up - 0.35 * dark) : 0,
        power: up,
        dark: soft ? 0 : dark,
        veil: soft ? 0 : dark * (1 - 0.7 * up),
      };
    for (const n in want) {
      const v = (this.lv[n] = damp(this.lv[n], want[n], want[n] > this.lv[n] ? 1.5 : 0.5, dt));
      if (Math.abs(v - this.sent[n]) < 0.003) continue;
      this.sent[n] = v;
      if (n === 'veil') this.veil.frequency.setTargetAtTime(9000 * (420 / 9000) ** v, now, 0.05);
      else this.bus[n].gain.setTargetAtTime(v * GAIN[n], now, 0.05);
    }
  }
  toggle() {
    this.on = !this.on;
    this.fade.gain.setTargetAtTime(this.on ? 1 : 0, this.ctx.currentTime, 0.25);
    return this.on;
  }
}
