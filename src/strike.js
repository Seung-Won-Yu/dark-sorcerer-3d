// 맞는 순간과 동작이 이어지는 동안의 불티·빛·흔들림. 순간이동으로 자리를 옮기는 일도 여기서 한다
import { V3, rnd } from './base.js';
import { hero } from './screen.js';
import { flare, FIRE, COLD, WITCHFIRE } from './light.js';
import { floorU } from './floor.js';
import { zone, free } from './ground.js';
import { cam } from './follow.js';
import { gust } from './life.js';
import { sparks, bolts, coldBolts, dust, ravens, storm, statues } from './effects.js';
import { S, bones, tip, mid, oldTip, hand, butt } from './hero.js';
import { HITS, hitAt, hitDir } from './acts.js';
import { duel } from './duel.js';
import { hush, fires } from './room.js';

const v1 = V3(),
  v2 = V3();
/** 맞는 순간의 불티·빛·흔들림 */
export function strike(A, i) {
  const y = hero.position.y,
    dirS = tip.clone().sub(mid).normalize();
  duel?.swing(A.n, i);
  if (A.n === '내려찍기') {
    const b = butt().setY(y);
    floorU.uHit.value.copy(b);
    floorU.uHitT.value = y > 0.02 ? 99 : 0;
    sparks.ring(b, 150, 4.6, 3.6);
    flare(b.clone().setY(y + 0.35), FIRE, 13, 4.2);
    cam.shake = 1;
    gust(b, 0.9);
    ravens.shock(b, 15);
  } else if (A.n === '베기') {
    cam.shake = Math.max(cam.shake, 0.3 - i * 0.08);
    sparks.burst(tip, 46, 1.5, 5, { life: 0.7 }, v2.copy(tip).sub(oldTip).normalize(), 0.5);
  } else if (A.n === '치켜들기') {
    sparks.burst(tip, 230, 1.2, 6.2, { g: 3.2, life: 1.1 });
    bolts.fire(2.3, 0.75, S.mg > 0.5 ? 2 : 0);
    flare(tip, FIRE, 20, 2.6);
    gust(hero.position, 0.7);
    ravens.shock(hero.position, 22);
    storm.flash(
      [
        [0.1, 1],
        [0.34, 0.6],
        [1.25, 0.7],
      ],
      { bolt: 1 },
    );
    storm.after(0.3, () => statues.flare(1));
    cam.shake = 0.7;
  } else if (A.n === '겨누기') {
    flare(tip, FIRE, 15, 2.2, dirS.clone().multiplyScalar(9));
    cam.shake = 0.45;
  } else if (A.n === '마법진') {
    if (i === 0) {
      const b = butt().setY(y);
      sparks.ring(b, 120, 3.4, 3.0, { hue: 2 });
      flare(b.clone().setY(y + 0.5), WITCHFIRE, 11, 1.6);
      dust.step1(b, y, 4);
      gust(b, 0.7);
      ravens.shock(b, 15);
      cam.shake = 0.8;
    } else {
      hand(v2);
      sparks.ring(hero.position, 260, 6.5, 6, { hue: 2, g: 5 });
      sparks.burst(v2, 160, 1.5, 7, { hue: 2, g: 3, life: 1.1 });
      bolts.fire(2.6, 0.7, 2);
      flare(v2, WITCHFIRE, 26, 2.4);
      storm.flash(
        [
          [0.05, 0.8],
          [0.3, 0.5],
        ],
        { bolt: 0.8 },
      );
      gust(hero.position, 1.5);
      ravens.shock(hero.position, 22);
      cam.shake = 1;
    }
  } else if (A.n === '순간이동') {
    blink();
  } else if (A.n === '망토젖히기') {
    gust(hero.position, 0.9);
    dust.step1(hero.position, y, 3);
    ravens.shock(hero.position, 7);
  } else if (A.n === '불끄기') {
    hand(v2);
    fires(hush.on);
    sparks.burst(v2, 70, 0.6, 3.4, { g: 3, life: 0.7 });
    flare(v2, FIRE, hush.on ? 7 : 16, 5);
    gust(hero.position, 0.8);
    ravens.shock(hero.position, 18);
  } else if (A.n === '손뻗기') {
    hand(v2);
    sparks.burst(v2, 90, 0.8, 4.2, { g: 4, life: 0.8 });
    flare(v2, FIRE, 9, 4.5);
    cam.shake = 0.3;
    duel?.heal();
  } else if (HITS[A.n]) {
    const p = HITS[A.n].p,
      d = hitDir(A.n, V3());
    hitAt(A.n, v2);
    if (A.melee) {
      duel.app.rubble.burst(v2, 9, 1.6, d, 0.045);
      sparks.burst(v2, 60, 1.4, 6, { g: 6, life: 0.5 }, d, 0.9);
      S.stop = 0.06;
    } else if (A.n === '피격막기') {
      sparks.burst(v2, 150, 2.6, 8.5, { hue: 1, g: 5, life: 0.55 }, d, 0.55);
    } else {
      sparks.burst(v2, 130 * p, 1.4, 6 * Math.sqrt(p), { hue: 1, g: 4, life: 0.75 }, d, 0.95);
      coldBolts.fire(0.95 * Math.sqrt(p), 0.65 * p, 1);
    }
    flare(v2.addScaledVector(d, 0.35), A.melee ? FIRE : COLD, (A.melee ? 7 : 16) * p, 3.4);
    cam.shake = Math.min(0.8 * p, 1.1);
  }
}
/** 몸이 다 흩어진 사이에 보는 쪽(또는 누르고 있는 쪽)으로 자리를 옮긴다 */
const BLINK = 5.4;
function blink() {
  if (S.aim !== null) S.head = S.aim;
  const from = hero.position.clone(),
    sx = Math.sin(S.head),
    cz = Math.cos(S.head);
  let d = BLINK;
  while (d > 0.4 && !free(from.x + sx * d, from.z + cz * d)) d -= 0.15;
  hero.position.x += sx * d;
  hero.position.z += cz * d;
  for (let i = 0; i < 170; i++) {
    const k = Math.random();
    sparks.add(
      from.x + sx * d * k + rnd(-0.2, 0.2),
      from.y + rnd(0.1, 1.9),
      from.z + cz * d * k + rnd(-0.2, 0.2),
      sx * rnd(3, 11),
      rnd(-0.3, 0.8),
      cz * rnd(3, 11),
      rnd(0.15, 0.5),
      { hue: 2, g: 0.6 },
    );
  }
  flare(hero.position.clone().setY(hero.position.y + 1.1), WITCHFIRE, 15, 4);
  gust(hero.position, 0.6);
}
/** 동작이 이어지는 동안 계속 나오는 것 */
export function during(A, dt) {
  const t = A.t,
    f = v1.set(Math.sin(S.head), 0, Math.cos(S.head));
  if (A.out) return;
  if (A.n === '손뻗기' && t > 0.7 && t < 2.3) {
    hand(v2);
    const k = (t - 0.7) / 1.6;
    for (let n = dt * (60 + 170 * k) + Math.random(); n >= 1; n--) {
      const a = rnd(0, 6.28),
        b = rnd(-1, 1),
        c = Math.sqrt(1 - b * b),
        R = rnd(0.45, 1.1);
      sparks.add(v2.x + Math.cos(a) * c * R, v2.y + b * R, v2.z + Math.sin(a) * c * R, 0, 0, 0, rnd(0.5, 0.9), { pull: 1, g: 0 });
    }
    flare(v2, FIRE, 1 + 4.5 * k * k, 9);
  }
  if (A.n === '겨누기' && t > 1.02 && t < 1.42) {
    const d = V3().copy(tip).sub(mid).normalize();
    for (let n = dt * 620 + Math.random(); n >= 1; n--) {
      const q = 0.16;
      sparks.add(tip.x, tip.y, tip.z, 0, 0, 0, 0.01, { g: 2.4 });
      const o = sparks.next * 3,
        sp = rnd(6, 17);
      sparks.v[o] = (d.x + rnd(-q, q)) * sp;
      sparks.v[o + 1] = (d.y + rnd(-q, q)) * sp;
      sparks.v[o + 2] = (d.z + rnd(-q, q)) * sp;
      sparks.life[sparks.next] = sparks.max[sparks.next] = rnd(0.35, 1.0);
    }
  }
  if (HITS[A.n] && t < 0.4 && !A.melee) {
    hitAt(A.n, v2);
    const d = hitDir(A.n, V3()),
      p = HITS[A.n].p,
      k = 1 - t / 0.4,
      far = A.from ? Math.hypot(A.from.x - v2.x, A.from.z - v2.z) : 8,
      x = v2.x + d.x * far * k,
      z = v2.z + d.z * far * k,
      y = v2.y + (A.from ? A.from.y - v2.y : 0.5) * k,
      q = 0.07 * p;
    for (let i = 0; i < 5 + 3 * p; i++)
      sparks.add(
        x + rnd(-q, q),
        y + rnd(-q, q),
        z + rnd(-q, q),
        -d.x * rnd(5, 19),
        rnd(-0.8, 0.4),
        -d.z * rnd(5, 19),
        rnd(0.05, 0.22),
        { hue: 1, g: 1 },
      );
    flare(V3(x, y, z), COLD, 5 * p, 9);
  }
  if (A.n === '피격막기' && t > 1.45 && t < 1.85) {
    hand(v2);
    for (let n = dt * 420 + Math.random(); n >= 1; n--)
      sparks.add(
        v2.x + rnd(-0.05, 0.05),
        v2.y + rnd(-0.05, 0.05),
        v2.z + rnd(-0.05, 0.05),
        Math.cos(S.head) * rnd(1, 4) + f.x * rnd(0, 2),
        rnd(-0.5, 1.2),
        -Math.sin(S.head) * rnd(1, 4) + f.z * rnd(0, 2),
        rnd(0.2, 0.6),
        { hue: 1, g: 4 },
      );
  } // 막은 팔을 털며 남은 냉기를 뿌린다
  if (A.n === '피격무릎' && t >= 1.13 && t - dt < 1.13) {
    const q = bones['ShinR'].getWorldPosition(V3());
    q.y = hero.position.y;
    dust.step1(q, Math.max(zone(q.x, q.z), 0), 3);
    cam.bobV -= 0.16;
    cam.shake = Math.max(cam.shake, 0.45);
  }
}
