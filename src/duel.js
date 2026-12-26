// 석상과 싸우기: 누구를 깨울지, 무엇이 누구에게 닿았는지, 화면 위쪽의 단추와 남은 힘을 맡는다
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
const EMBER = [1, 0.26, 0.05],
  NAME = ['왼쪽 석상', '오른쪽 석상'];

export class Duel {
  constructor(app, buf) {
    this.app = app;
    app.rubble = new Rubble(app.scene);
    app.hurt = (foe, act) => this.hurt(foe, act);
    app.fell = (foe, soft) => this.fell(foe, soft);
    const kit = unpackFoe(buf);
    this.foes = [0, 1].map((i) => new Foe(app, kit, i));
    this.foe = null; // 지금 싸우는 석상
    this.blue = [0, 0];
    this.late = []; // 날아가는 불꽃처럼 조금 뒤에 닿는 것
    this.ui = { box: $('duel'), wake: $('wakefoe'), bar: $('foehp'), name: $('foename'), end: $('foeend') };
    this.ui.wake.addEventListener('click', () => this.call());
    this.show();
  }
  /** 잠든 석상을 깨운다. 둘 다 무너져 있으면 다시 세운다 */
  call() {
    if (this.foe || !this.app.open()) return;
    const h = this.app.hero.position,
      by = this.foes
        .filter((f) => f.mode === 'sleep')
        .sort((a, b) => a.root.position.distanceTo(h) - b.root.position.distanceTo(h));
    if (by.length) {
      this.foe = by[0];
      this.foe.wake();
      this.took = 0;
      this.hits = this.safe = 0;
      this.app.framed();
    } else this.foes.forEach((f) => f.mend());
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
    this.foe = null;
    this.late.length = 0;
    this.ui.end.textContent = '';
    this.show();
  }
  /** 주인이 겨눌 상대. r보다 멀면 없다 */
  target(r = 1e3) {
    const f = this.foe;
    return f && f.up && f.root.position.distanceTo(this.app.hero.position) < r ? f : null;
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
  /** 주인의 동작 n이 i번째로 맞는 순간 */
  swing(n, i) {
    const f = this.target(),
      b = BLOWS[n]?.[i];
    if (!f || !b || !f.fights) return false;
    const { hero, S, tip } = this.app,
      d = f.root.position.distanceTo(hero.position);
    if (d > b[0] || Math.abs(wrap(this.bearing() - S.head)) > b[1]) return false;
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
    return true;
  }
  /** 석상의 공격이 주인에게 닿는다 */
  hurt(foe, act) {
    const rel = wrap(this.bearing(foe) - this.app.S.head),
      as =
        act.n === '내려찍기' && Math.abs(rel) < 1.2
          ? '피격무릎'
          : Math.abs(rel) < 0.75
            ? ['피격', '피격머리', '피격막기'][Math.floor(Math.random() * 3)]
            : rel > 0
              ? '피격옆'
              : '피격머리';
    if (this.took < (this.safe || 0)) return; // 맞고 나서 몸을 추스를 틈을 준다
    if (this.app.struck(as, { from: foe.tip, at: foe.root.position, far: act.far, lead: act.far ? 0.4 : 0.22 })) {
      this.hits++;
      this.safe = this.took + (as === '피격무릎' ? 3.4 : 2.2);
    }
  }
  fell(foe, soft) {
    if (this.foe !== foe) return;
    this.foe = null;
    const { end } = this.ui;
    end.textContent = soft
      ? either(`${NAME[foe.i]}이 뒤쫓기를 멈추고 무너졌습니다`, `${t(NAME[foe.i])} gave up the chase and crumbled`)
      : either(
          `${NAME[foe.i]}을 무너뜨렸습니다. ${Math.round(this.took)}초, 맞은 횟수 ${this.hits}번`,
          `${t(NAME[foe.i])} destroyed in ${Math.round(this.took)} s. Hits taken: ${this.hits}`,
        );
    this.said = 7;
    this.show();
  }
  show() {
    const { box, wake, bar, name } = this.ui,
      f = this.foe,
      left = this.foes.filter((x) => x.mode === 'sleep').length;
    box.classList.toggle('on', !!f);
    if (f) {
      name.textContent = t(NAME[f.i]);
      bar.style.setProperty('--hp', f.hp / 100);
      bar.setAttribute('aria-valuenow', Math.round(f.hp));
    }
    wake.firstChild.data = t(left ? '석상 깨우기' : '석상 다시 세우기') + ' ';
  }
  step(dt) {
    if (this.foe) this.took += dt;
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
    this.app.rubble.step(dt);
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
