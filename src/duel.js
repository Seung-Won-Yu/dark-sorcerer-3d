// 석상과 싸우기: 누구를 깨울지, 무엇이 누구에게 닿았는지, 양쪽에 남은 힘과 이기고 지는 장면을 맡는다.
// 한 석상을 무너뜨리면 다음부터는 둘이 함께 덤빈다
import * as THREE from 'three';
import { Foe, Rubble, unpackFoe, BODY } from './foe.js';
import { statueU } from './statue.js';
import { t, either } from './lang.js';

const $ = (id) => document.getElementById(id),
  { clamp, damp } = THREE.MathUtils,
  V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z),
  wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
/** 주인의 공격이 석상에 닿는 거리(m)·각도와 깎는 힘. 맞는 순간이 두 번이면 차례로 */
const BLOWS = {
  베기: [
    [3.3, 1.15, 8],
    [3.3, 1.15, 8],
  ],
  내려찍기: [[3.6, 1.5, 15]],
  겨누기: [[16, 0.3, 12]],
  치켜들기: [[14, 4, 18]],
  마법진: [
    [4, 4, 6],
    [9, 4, 28],
  ],
};
/** 석상의 공격이 주인에게서 깎는 힘. 팔로 막아 내면 반도 안 닳는다 */
const WOUND = { 베기: 20, 내려찍기: 32, 겨누기: 16 },
  GUARD = 0.4,
  GENTLE = 0.4, // 석상 하나와 싸울 때는 덜 아프다
  MEND = 20, // 기운을 한 번 모으면 되찾는 힘
  RELIEF = 30; // 둘 중 하나를 무너뜨리면 되찾는 힘
const EMBER = [1, 0.26, 0.05],
  NAME = ['왼쪽 석상', '오른쪽 석상'];
const best = {
  get: () => {
    try {
      return +localStorage.getItem('best') || 0;
    } catch {
      return 0; // 저장을 막아 둔 브라우저에서는 기록 없이 싸운다
    }
  },
  set: (v) => {
    try {
      localStorage.setItem('best', v);
    } catch {
      // 위와 같다
    }
  },
};

export class Duel {
  constructor(app, buf) {
    this.app = app;
    app.rubble = new Rubble(app.scene);
    app.hurt = (foe, act) => this.hurt(foe, act);
    app.fell = (foe, soft) => this.fell(foe, soft);
    app.may = (foe) => this.may(foe);
    app.apart = (foe) => this.apart(foe);
    const kit = unpackFoe(buf);
    this.foes = [0, 1].map((i) => new Foe(app, kit, i));
    this.level = 1; // 1: 석상 하나, 2: 둘이 함께
    this.in = []; // 이번 싸움에 나온 석상
    this.foe = null; // 그 가운데 지금 마주한 석상
    this.hp = 100; // 주인에게 남은 힘
    this.scene = null; // 이기거나 진 뒤의 장면
    this.took = this.hits = this.safe = 0;
    this.blue = [0, 0];
    this.late = []; // 날아가는 불꽃처럼 조금 뒤에 닿는 것
    this.ui = {
      box: $('duel'),
      wake: $('wakefoe'),
      me: $('herohp'),
      them: [$('foehp0'), $('foehp1')],
      end: $('foeend'),
      fate: $('fate'),
      title: $('fatename'),
      line: $('fateline'),
      retry: $('retry'),
    };
    this.ui.wake.addEventListener('click', () => this.call());
    this.ui.retry.addEventListener('click', () => this.call());
    this.show();
  }
  /** 잠든 석상을 깨운다. 진 뒤에는 바로 다시 싸운다 */
  call() {
    if (!this.app.open()) return;
    const c = this.scene;
    if (c) {
      if (c.n === 'lose' && c.t > 1.4) c.again = true;
      return;
    }
    if (this.in.length) return;
    const h = this.app.hero.position,
      by = [...this.foes].sort((a, b) => a.root.position.distanceTo(h) - b.root.position.distanceTo(h)),
      rest = by.filter((f) => f.mode === 'sleep');
    this.in = [...rest, ...by.filter((f) => f.mode !== 'sleep')].slice(0, this.level); // 서 있는 석상부터
    this.in.forEach((f, i) => {
      f.out = false;
      f.due = 0.9 * i; // 둘이 나란히 뛰어내리지 않게
      f.mend(); // 무너져 있으면 먼저 받침으로 돌아가 선다
    });
    this.hp = 100;
    this.took = this.hits = this.safe = 0;
    this.fled = false;
    if (!this.told) this.say(t('기운을 모으면 힘을 되찾습니다'), 7);
    this.told = true;
    this.app.framed();
    this.show();
  }
  /** 화면을 바꿀 때: 모두 제자리로 */
  reset() {
    this.foes.forEach((f, i) => {
      if (f.mode === 'sleep') return;
      f.home();
      this.app.statues.carry(i, ID); // 눈빛도 받침 위로
    });
    this.app.rubble.clear();
    this.in = [];
    this.foe = null;
    this.hp = 100;
    this.late.length = 0;
    this.stage(null);
    this.say('');
    this.show();
  }
  say(text, s = 0) {
    this.ui.end.textContent = text;
    this.said = s;
  }
  /** 주인이 겨눌 상대. r보다 멀면 없다 */
  target(r = 1e3) {
    const f = this.foe;
    return f && f.up && f.root.position.distanceTo(this.app.hero.position) < r ? f : null;
  }
  /** 가까운 석상을 마주한다. 둘 사이에서 이리저리 바뀌지 않게 1.2 m는 더 가까워야 바꾼다 */
  face() {
    const h = this.app.hero.position,
      far = (f) => f.root.position.distanceTo(h) - (f === this.foe ? 1.2 : 0) + (f.mode === 'wake' ? 9 : 0);
    this.foe = this.in.filter((f) => f.up).sort((a, b) => far(a) - far(b))[0] ?? null;
  }
  /** 이 석상이 지금 덤벼도 되는가. 둘이 한꺼번에 때리지는 않는다 */
  may(foe) {
    return this.app.open() && !this.scene && !this.foes.some((f) => f !== foe && f.up && (f.mode === 'act' || f.quiet < 0.8));
  }
  /** 두 석상이 겹치면 서로 반씩 밀려난다 */
  spread() {
    const [a, b] = this.foes;
    if (![a, b].every((f) => f.fights)) return;
    const v = V3().subVectors(b.root.position, a.root.position).setY(0),
      over = 2 * BODY + 0.2 - v.length();
    if (over <= 0) return;
    v.normalize().multiplyScalar(over / 2);
    a.root.position.sub(v);
    b.root.position.add(v);
  }
  /** 두 석상이 주인을 양쪽에서 에워싸게 틀어 걷는 각 */
  apart(foe) {
    const o = this.foes[1 - foe.i];
    if (!o.up || o.mode === 'wake' || this.in.length < 2) return 0;
    const gap = wrap(this.bearing(foe) - this.bearing(o)),
      d = foe.root.position.distanceTo(this.app.hero.position);
    return Math.abs(gap) > 1.1 || d > 9 ? 0 : -(Math.sign(gap) || foe.side) * 0.75 * (1 - Math.abs(gap) / 1.1);
  }
  /** 주인에게서 본 상대의 방향 */
  bearing(f = this.foe) {
    const p = f.root.position,
      h = this.app.hero.position;
    return Math.atan2(p.x - h.x, p.z - h.z);
  }
  /** 사람 크기의 원이 석상과 겹치면 밀어낸다 */
  block(p, r) {
    for (const f of this.foes) {
      if (!f.up || f.mode === 'wake') continue;
      const dx = p.x - f.root.position.x,
        dz = p.z - f.root.position.z,
        d = Math.hypot(dx, dz),
        R = BODY + r;
      if (d < R && d > 1e-4) {
        p.x += (dx / d) * (R - d);
        p.z += (dz / d) * (R - d);
      }
    }
  }
  /** 큰 석상이 가까울수록 1: 카메라가 물러나며 위를 본다 */
  get loom() {
    const f = this.foe;
    return f && f.up && f.mode !== 'wake'
      ? 1 - THREE.MathUtils.smoothstep(f.root.position.distanceTo(this.app.hero.position), 4, 11)
      : 0;
  }
  blocked(x, z, r) {
    return this.foes.some((f) => f.up && Math.hypot(x - f.root.position.x, z - f.root.position.z) < BODY + r);
  }
  /** 주인의 동작 n이 i번째로 맞는 순간. 닿는 자리에 있으면 둘 다 맞는다 */
  swing(n, i) {
    const b = BLOWS[n]?.[i];
    if (!b) return;
    if (n === '겨누기') this.blow(this.target(), n, b);
    else this.in.forEach((f) => this.blow(f, n, b));
  }
  blow(f, n, b) {
    if (!f?.fights) return;
    const { hero, S, tip } = this.app,
      d = f.root.position.distanceTo(hero.position);
    if (d > b[0] || Math.abs(wrap(this.bearing(f) - S.head)) > b[1]) return;
    const go = () => {
      const dir = V3().subVectors(f.root.position, hero.position).setY(0).normalize(),
        at = f.chest.clone().addScaledVector(dir, -0.62);
      at.y = n === '베기' || n === '내려찍기' ? clamp(tip.y, 0.7, 2.4) : at.y;
      f.damage(b[2], at, dir, b[2] >= 15);
      const hue = this.app.witch() || n === '마법진' ? 2 : 0;
      this.app.sparks.burst(at, 40 + b[2] * 3, 1.4, 6, { hue, life: 0.8 }, dir.clone().negate(), 0.95);
      this.app.shake(0.25 + b[2] * 0.02, at);
      if (n === '치켜들기') this.app.zap(f.chest);
      this.app.stop(b[2] >= 15 ? 0.075 : 0.04);
      this.show();
    };
    if (n === '겨누기') this.late.push([d / 15, go]);
    else go();
  }
  /** 석상의 공격이 주인에게 닿는다 */
  hurt(foe, act) {
    if (this.scene || this.took < this.safe) return; // 맞고 나서 몸을 추스를 틈을 준다
    const rel = wrap(this.bearing(foe) - this.app.S.head);
    let as =
      act.n === '내려찍기' && Math.abs(rel) < 1.2
        ? '피격무릎'
        : Math.abs(rel) < 0.75
          ? ['피격', '피격머리', '피격막기'][Math.floor(Math.random() * 3)]
          : rel > 0
            ? '피격옆'
            : '피격머리';
    const n = WOUND[act.n] * (this.level === 1 ? GENTLE : 1) * (as === '피격막기' ? GUARD : 1),
      last = this.hp - n <= 0,
      lead = act.far ? 0.4 : 0.22;
    if (last) as = '피격무릎';
    if (!this.app.struck(as, { from: foe.tip, at: foe.root.position, far: act.far, lead, last })) return;
    this.hits++;
    this.safe = this.took + (as === '피격무릎' ? 3.4 : 2.2);
    this.late.push([
      lead,
      () => {
        if (this.scene || !this.in.length) return; // 닿기 전에 싸움이 끝났다
        const won = !this.in.some((f) => f.fights); // 남은 석상을 먼저 끝냈으면 쓰러지지 않고 버틴다
        this.hp = Math.max(won ? 1 : 0, this.hp - n);
        this.flash('hit');
        if (last && !won) this.lose(foe);
        this.show();
      },
    ]);
  }
  /** 싸우다 기운을 모으면 힘을 되찾는다 */
  heal(n = MEND) {
    if (!this.in.length || this.scene) return;
    this.hp = Math.min(100, this.hp + n);
    this.flash('heal');
    this.show();
  }
  /** 힘 막대를 한 번 번쩍인다 */
  flash(how) {
    const c = this.ui.box.classList;
    c.remove('hit', 'heal');
    void this.ui.box.offsetWidth; // 이어서 또 맞아도 처음부터 다시 번쩍이게
    c.add(how);
  }
  fell(foe, soft) {
    if (this.scene || !this.in.includes(foe)) return;
    foe.out = true;
    this.fled ||= soft;
    const s = Math.round(this.took),
      who = NAME[foe.i];
    if (this.in.some((f) => !f.out)) {
      this.say(either(`${who}이 무너졌습니다`, `${t(who)} has fallen`), 3);
      this.heal(RELIEF);
    } else {
      const both = this.in.length > 1;
      this.in = [];
      this.hp = 100;
      if (soft) this.say(either(`${who}이 뒤쫓기를 멈추고 무너졌습니다`, `${t(who)} gave up the chase and crumbled`), 7);
      else if (this.fled)
        this.say(
          either(
            `${who}을 무너뜨렸습니다. 다른 하나는 뒤쫓기를 멈추고 먼저 무너졌습니다`,
            `${t(who)} destroyed. The other one gave up the chase first`,
          ),
          7,
        );
      else if (both) this.win(s);
      else {
        this.level = 2;
        this.say(
          either(
            `${who}을 무너뜨렸습니다. ${s}초, 맞은 횟수 ${this.hits}번. 다음에는 둘이 함께 깨어납니다`,
            `${t(who)} destroyed in ${s} s. Hits taken: ${this.hits}. Next time both will wake`,
          ),
          9,
        );
      }
    }
    this.show();
  }
  // ───────── 이기고 지는 장면
  /** 장면을 시작하거나(n) 걷는다(null). 장면 동안에는 조작을 받지 않는다 */
  stage(n, more) {
    this.scene = n ? { n, t: 0, ...more } : null;
    this.app.S.scene = n;
    if (n) document.body.dataset.fate = n;
    else delete document.body.dataset.fate;
    this.ui.fate.classList.remove('on');
  }
  tell(title, line) {
    this.ui.title.textContent = title;
    this.ui.line.textContent = line;
    this.ui.fate.classList.add('on');
  }
  win(s) {
    const old = best.get();
    if (!old || s < old) best.set(s);
    this.stage('win', { s, old, look: this.clear() });
  }
  /** 이긴 주인을 앞에서 비출 자리: 돌무더기에 가리지 않는 쪽 가운데 가장 앞쪽 */
  clear() {
    const { hero, S } = this.app,
      piles = this.foes.filter((f) => f.mode === 'ruin').map((f) => f.root.position.clone().sub(hero.position)),
      score = (a) => {
        const x = Math.sin(S.head + a),
          z = Math.cos(S.head + a),
          gap = piles.map((p) => {
            const k = clamp(p.x * x + p.z * z, 0, 5); // 주인과 카메라를 잇는 줄에서 가장 가까운 곳
            return Math.hypot(p.x - x * k, p.z - z * k);
          });
        return 1.6 * Math.min(2.4, ...gap) - Math.abs(a);
      };
    return [0.5, -0.5, 0.9, -0.9, 1.3, -1.3, 1.7, -1.7, 2.2, -2.2].sort((a, b) => score(b) - score(a))[0];
  }
  lose(foe) {
    this.stage('lose', { foe });
    this.app.sound('먼천둥', { gain: 0.9, rate: 0.6 });
  }
  /** 장면이 흐르는 빠르기: 마지막 순간은 느리게 */
  get pace() {
    const c = this.scene;
    return c ? 0.3 + 0.7 * THREE.MathUtils.smoothstep(c.t, 0.25, 0.8) : 1;
  }
  win_(c, past) {
    if (past(0.7)) this.app.triumph(); // 지팡이를 치켜들고 번개를 부른다
    if (past(1.9)) {
      const old = c.old && c.s >= c.old && c.old; // 더 빨랐던 지난 기록
      this.tell(
        t('두 석상을 모두 무너뜨렸습니다'),
        either(`${c.s}초, 맞은 횟수 ${this.hits}번`, `${c.s} s, hits taken: ${this.hits}`) +
          '. ' +
          (old ? either(`가장 빠른 기록은 ${old}초입니다`, `Best time: ${old} s`) : t('가장 빠른 기록입니다')),
      );
    }
    if (c.t > 7) this.stage(null);
  }
  lose_(c, past) {
    if (past(0.8)) this.app.fires(false); // 성의 불이 모두 꺼지고 석상의 눈만 남는다
    if (past(1.4)) {
      const who = NAME[c.foe.i];
      this.tell(
        t('주인이 쓰러졌습니다'),
        either(
          `${who}에게 무릎을 꿇었습니다. ${Math.round(this.took)}초를 버텼습니다`,
          `Brought to a knee by the ${t(who).toLowerCase()} after ${Math.round(this.took)} s`,
        ),
      );
    }
    if (c.back === undefined) {
      if (c.t < (c.again ? 1.5 : 6.5)) return;
      c.back = c.t;
      this.ui.fate.classList.remove('on');
      this.foes.forEach((f) => f.fights && f.fall(true));
      this.in = [];
    } else if (past(c.back + 1.4)) {
      this.foes.forEach((f) => (f.fights && f.fall(true), f.mend()));
      this.hp = 100;
      this.app.fires(true);
      this.app.S.scene = null; // 이제 일어선다
    } else if (c.t > c.back + 2.6) {
      this.foes.forEach((f) => f.mend());
      this.stage(null);
      if (c.again) this.call();
    }
  }
  show() {
    const { box, wake, me, them } = this.ui,
      on = this.in.length > 0,
      bar = (e, v) => {
        e.style.setProperty('--hp', v / 100);
        e.setAttribute('aria-valuenow', Math.round(v));
      };
    box.classList.toggle('on', on);
    box.classList.toggle('weak', on && this.hp <= 30);
    bar(me, this.hp);
    this.foes.forEach((f, i) => {
      them[i].parentElement.hidden = on && !this.in.includes(f);
      if (this.in.includes(f)) bar(them[i], f.out ? 0 : f.mode === 'ruin' || f.mode === 'mend' ? 100 : f.hp);
    });
    wake.firstChild.data = t(this.level > 1 ? '두 석상 함께 깨우기' : '석상 깨우기') + ' ';
  }
  step(dt) {
    if (this.foe && !this.scene) this.took += dt;
    this.in.forEach((f) => f.mode === 'sleep' && !f.out && (f.due -= dt) <= 0 && f.wake());
    this.late = this.late.filter((l) => (l[0] -= dt) > 0 || l[1]());
    this.foes.forEach((f, i) => {
      const was = f.mode;
      f.step(dt);
      if (f.mode === 'ruin' && was !== 'ruin') this.app.statues.v[i] = 0;
      const awake = f.mode !== 'sleep';
      this.blue[i] = damp(this.blue[i], f.up && !(f.mode === 'wake' && f.t < 0.5) ? 1 : 0, 3, dt);
      statueU.uFoe.value.setComponent(i, this.blue[i] < 0.004 ? 0 : this.blue[i]);
      if (awake || was !== 'sleep') this.app.statues.carry(i, awake ? f.face : ID);
      const e = statueU.uEyes.value.getComponent(i),
        k = this.blue[i],
        c = f.u.uTint.value;
      f.u.uFace.value.set(...(awake ? VV.copy(f.eye).applyMatrix4(f.face) : f.eye), e);
      c.setRGB(EMBER[0] + (0.16 - EMBER[0]) * k, EMBER[1] + (0.5 - EMBER[1]) * k, EMBER[2] + (1 - EMBER[2]) * k);
      if (was !== f.mode) this.show();
    });
    this.spread();
    this.face();
    this.app.rubble.step(dt);
    const c = this.scene;
    if (c) {
      const was = c.t;
      c.t += dt;
      this[c.n + '_'](c, (at) => was < at && c.t >= at);
    }
    if (this.said > 0 && (this.said -= dt) <= 0) this.ui.end.textContent = '';
  }
  /** i번째 석상이 스스로 뜨는 눈의 밝기. 싸우지 않으면 없음 */
  eyes(i) {
    const f = this.foes[i];
    if (f.mode === 'sleep') return null;
    if (f.mode === 'ruin' || f.mode === 'mend') return -9; // 번개가 쳐도 뜨지 않는다
    if (f.mode === 'buckle') return Math.random() < 0.5 ? 0.3 : 1.2;
    return f.mode === 'act' && !f.a.done[0] ? 1.7 : 1.1;
  }
}
const ID = new THREE.Matrix4(),
  VV = V3();
