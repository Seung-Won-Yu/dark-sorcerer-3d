// 성 안의 불과 하늘, 방에 깃든 마법: 불을 끄고 켜기, 번개와 천둥, 초록 불빛과 마법진, 매 프레임의 빛 세기
import { $, V3, TZ, BAY, clamp, damp, lerp, smoothstep, rnd } from './base.js';
import * as screen from './screen.js';
import { view, scene, hero, film } from './screen.js';
import { rig, key, moon, fireRim, low, braziers, ember, throneLight, torch, warm, flare, WITCHFIRE } from './light.js';
import { zone, free, nearSeat } from './ground.js';
import { cam } from './follow.js';
import { placeBays } from './hall.js';
import { flameU } from './flame.js';
import { skinU } from './skin.js';
import { magicU, tint } from './magic.js';
import { AT } from './statue.js';
import { gust, windU } from './life.js';
import { sound } from './audio.js';
import { storm, statues, sparks, circle, shards, ravens, dust } from './effects.js';
import { S, glow, seams, hand, appear } from './hero.js';
import { duel } from './duel.js';
import { t } from './lang.js';

const v1 = V3(),
  v2 = V3(),
  v3 = V3();
/** 성의 불: on이면 꺼져 있다. z는 손을 쥔 자리, r은 거기서부터 불이 꺼진 거리, k는 어두워진 정도 */
export const hush = { on: false, z: 0, r: -9, k: 0 };
const DUSK = { win: 1.2, body: 0.75, eye: 2.4, key: 0.5, moon: 1.35, fire: 0.08 },
  REACH = 52;
export function fires(lit) {
  hush.on = !lit;
  if (!lit && view.name === 'play') storm.next = Math.min(storm.next, storm.t + 3.4); // 다 꺼진 어둠 속에 번개가 한 번 친다
}
/** 번개와 천둥. 가까우면 줄기가 보이고 천둥이 바로 따라오고, 멀면 구름만 밝아지고 한참 뒤에 낮게 울린다 */
export function thunder(near = Math.random() < (hush.on ? 0.65 : 0.45)) {
  const wait = hush.on ? rnd(8, 15) : rnd(14, 26),
    late = near ? rnd(0.35, 1.2) : rnd(1.8, 3.4);
  if (near)
    storm.flash(
      [
        [0, 1],
        [rnd(0.12, 0.2), 0.8],
      ],
      { bolt: 1, fade: 5, wait },
    );
  else
    storm.flash(
      [
        [0, 0.3],
        [rnd(0.3, 0.5), 0.22],
      ],
      { fade: 2.4, wait },
    );
  sound.play(near ? '천둥' : '먼천둥', { delay: late, gain: near ? 1.05 - 0.3 * late : 0.8, rate: rnd(0.92, 1.06) });
  storm.after(0.25, () => statues.flare(near ? 1 : 0.3));
  if (!near) return;
  ravens.shock(hero.position, 9);
  storm.after(late, () => {
    cam.shake = Math.max(cam.shake, 0.42 - 0.2 * late);
    gust(hero.position, 0.35);
  });
}
/** 폭풍은 조작 화면에서 저절로 이어진다. 전시 화면은 show.js가 때를 정하고, 동작·모델링 보기에서는 치지 않는다 */
export function weather(dt) {
  const on = view.name === 'play' || (view.name === 'show' && !storm.hold);
  if (on && storm.t > storm.next && !S.att) thunder();
  storm.step(dt);
  statues.step(dt, S.t, (i) => {
    const d = Math.hypot(AT[i].x - hero.position.x, AT[i].z - hero.position.z),
      dark = hush.r > 0 && Math.abs(AT[i].z - hush.z) < hush.r ? 1 : 0,
      own = duel?.eyes(i) ?? null; // 싸우는 석상은 스스로 눈을 뜬다
    if (own !== null) return own;
    return stage.guard * Math.max(0.75 * (1 - smoothstep(d, 7, 12)), 0.8 * S.sitW, dark, S.mg);
  });
}
/** 불은 가까운 화로부터 하나씩 꺼지고, 다시 켤 때는 먼 데서부터 살아나 다가온다 */
function snuff(dt) {
  const was = hush.r;
  hush.r = hush.on ? Math.min(REACH, hush.r + 17 * dt) : Math.max(-9, hush.r - 30 * dt);
  hush.k = damp(hush.k, hush.on ? 1 : 0, 2.6, dt);
  if (hush.r === was) {
    if (hush.k < 0.002) hush.k = 0;
    hush.z = hero.position.z;
    return;
  }
  const a = Math.min(was, hush.r),
    b = Math.max(was, hush.r),
    k0 = Math.round(-hush.z / BAY);
  for (let k = k0 - 5; k <= k0 + 5; k++)
    for (const [x, o] of [
      [-3.35, 2.5],
      [3.35, 7.5],
    ]) {
      const z = -k * BAY - o,
        d = Math.abs(z - hush.z);
      if (d < a || d >= b || z < TZ) continue;
      sparks.burst(v3.set(x, 1.4, z), hush.on ? 14 : 26, 0.5, hush.on ? 1.6 : 3.2, { g: -0.6, life: 1.1 });
      if (d < 26) sound.play('천', { gain: 0.5 * (1 - d / 32), rate: hush.on ? 1.5 : 1.15 });
    }
}
/** 떠오르는 순간 */
export function lift() {
  sparks.ring(hero.position, 90, 2.6, 2.2, { hue: 2, g: 1.5 });
  dust.step1(hero.position, hero.position.y, 3);
  flare(hero.position.clone().setY(hero.position.y + 0.4), WITCHFIRE, 8, 2);
  gust(hero.position, 0.5);
  ravens.shock(hero.position, 9);
  sound.play('천', { delay: 0.1, gain: 1, rate: 0.85 });
  sound.play('손뻗기', { delay: 0.7, gain: 0.55, rate: 1.25 });
}
/** 방에 깃든 마법: 불빛 색, 바닥 마법진, 떠오른 돌, 흩어지는 몸 */
export const ring = { k: '', at: V3(), y: 0, r: 1.2 };
/** 남은 마법 기운을 한 번에 거둔다: 화면을 바꿀 때 */
export function dispel() {
  Object.assign(S, { mg: 0, mgHold: 0, gone: 0, fl: false });
  circle.power = 0;
  Object.assign(hush, { on: false, r: -9, k: 0 });
  storm.clear();
  seams?.clear();
  duel?.reset();
  sorcery(0);
}
export function sorcery(dt) {
  const A = S.att,
    cast = A && A.n === '마법진' && !A.out && A.t >= 1.2;
  if (cast) S.mgHold = 1.6;
  else S.mgHold = Math.max(0, S.mgHold - dt);
  const to = S.fl ? 0.9 : S.mgHold > 0 ? 1 : 0;
  S.mg = damp(S.mg, to, to > S.mg ? 3 : 1.7, dt);
  if (S.mg < 0.002) S.mg = 0;
  magicU.uMg.value = S.mg;
  for (const [c, base] of warm) tint(c, base);
  tint(glow.ember.emissive, [1, 0.26, 0.05]);
  tint(glow.eye.emissive, [1, 0.085, 0.004]);
  tint(skinU.uEyeC.value, [1, 0.1, 0.008]);
  const k = cast ? 'cast' : S.fl ? 'fly' : '',
    floor = Math.max(zone(ring.at.x, ring.at.z), 0);
  if (k && k !== ring.k) {
    if (circle.power < 0.05 || k === 'cast') {
      circle.grow = 0;
      ring.at.copy(hero.position);
      ring.r = k === 'cast' ? 2.35 : 1.0;
      ring.y = Math.max(zone(ring.at.x, ring.at.z), 0);
    }
  }
  ring.k = k;
  if (k === 'fly') ring.at.lerp(v1.copy(hero.position), 1 - Math.exp(-7 * dt));
  ring.y = damp(ring.y, floor, 12, dt);
  ring.r = damp(ring.r, k === 'cast' ? 2.6 : 1.25, 3, dt);
  circle.grow = k ? Math.min(1, circle.grow + dt / (k === 'cast' ? 1.25 : 0.9)) : circle.grow;
  circle.power = damp(circle.power, k === 'cast' ? 1.25 : k ? 0.62 : 0, k ? 6 : 2.4, dt);
  if (circle.power < 0.004) circle.power = 0;
  circle.set(ring.at, ring.r, ring.y);
  circle.step(dt, S.t);
  shards.step(
    dt,
    S.t,
    cast ? smoothstep(A.t, 1.35, 2.7) : S.fl ? 0.8 * S.flW : 0,
    k === 'cast' ? ring.at : hero.position,
    ring.y,
  );
  // 순간이동: 발끝부터 흩어졌다가 새 자리에서 다시 모인다
  const t = A && A.n === '순간이동' && !A.out ? A.t : -1;
  S.gone = t >= 0 ? smoothstep(t, 0.24, 0.72) * (1 - smoothstep(t, 0.9, 1.42)) : Math.max(0, S.gone - dt / 0.25);
  skinU.uGone.value = S.gone;
  const seen = S.gone < 0.55;
  if (seen !== S.seen) {
    S.seen = seen;
    appear(seen);
  }
  if (S.gone > 0.02 && S.gone < 0.98) {
    const back = t > 0.85,
      p = hero.position;
    for (let n = dt * 900 * Math.sin(S.gone * Math.PI) + Math.random(); n >= 1; n--) {
      const a = rnd(0, 6.283),
        y = clamp(S.gone * 2.05 + rnd(-0.25, 0.25), 0.03, 2.1),
        r = rnd(0.08, 0.36) * (y > 1.6 ? 0.6 : 1),
        c = Math.cos(a),
        s = Math.sin(a);
      if (back)
        sparks.add(
          p.x + c * (r + 0.55),
          p.y + y + 0.25,
          p.z + s * (r + 0.55),
          -c * 1.9 - s,
          -0.7,
          -s * 1.9 + c,
          rnd(0.18, 0.34),
          { hue: 2, g: 0 },
        );
      else
        sparks.add(
          p.x + c * r,
          p.y + y,
          p.z + s * r,
          c * rnd(0.2, 1.1) - s * 0.9,
          rnd(0.6, 2.4),
          s * rnd(0.2, 1.1) + c * 0.9,
          rnd(0.3, 0.8),
          { hue: 2, g: -0.8 },
        );
    }
  }
  if (S.fl && Math.random() < dt * 26) {
    const a = rnd(0, 6.283),
      r = rnd(0.3, 1.2);
    sparks.add(ring.at.x + Math.cos(a) * r, ring.y + 0.03, ring.at.z + Math.sin(a) * r, 0, rnd(0.5, 1.5), 0, rnd(0.5, 1.3), {
      hue: 2,
      g: -0.3,
    });
  }
  if (cast && A.t > 1.5 && A.t < 3.25) {
    hand(v2);
    const u = (A.t - 1.5) / 1.75;
    for (let n = dt * (40 + 200 * u) + Math.random(); n >= 1; n--) {
      const a = rnd(0, 6.283),
        r = ring.r * rnd(0.5, 1);
      sparks.add(ring.at.x + Math.cos(a) * r, ring.y + 0.05, ring.at.z + Math.sin(a) * r, 0, 2, 0, rnd(0.6, 1.1), {
        hue: 2,
        g: 0,
        pull: 1,
      });
    }
    flare(v3.copy(ring.at).setY(ring.y + 0.55), WITCHFIRE, 1.4 + 2.4 * u, 6);
  }
  if (S.mg > 0.5 !== S.witch) document.body.classList.toggle('witch', (S.witch = S.mg > 0.5));
  windU.uTime.value = S.t;
  windU.uGust.value.w += dt;
  ravens.step(dt, S.t, hero.position, S.head, S.v, (q) => q.z > TZ - 1.5 && free(q.x, q.z));
}
/** 무대 불: 방(front까지 켜짐), 창밖 달빛, 인물, 눈빛, 석상 눈(guard)의 밝기. 전시 화면만 바꾸고, 나가면 천천히 1로 돌아온다 */
export const stage = { front: -1e3, room: 1, win: 1, body: 1, eye: 1, turn: 0, key: 1, moon: 1, fire: 1, guard: 1 };
export function setStage() {
  magicU.uDawn.value.set(stage.front, stage.room, hush.z, hush.r);
  scene.environmentIntensity = 1.3 * stage.body + 0.3 * storm.p;
  scene.fog.color.setRGB(...screen.FOG).multiplyScalar(stage.win + 0.55 * storm.p);
  if (view.name !== 'model') scene.background.copy(scene.fog.color);
}
export function lights(dt) {
  snuff(dt);
  if (view.name !== 'show')
    for (const k of ['room', 'win', 'body', 'eye', 'key', 'moon', 'fire', 'turn', 'guard']) {
      const to = k === 'turn' ? 0 : hush.on ? (DUSK[k] ?? 1) : 1;
      stage[k] = Math.abs(stage[k] - to) < 0.004 ? to : damp(stage[k], to, 3.2, dt);
    }
  setStage();
  const lit = (z) =>
    stage.room * smoothstep(z, stage.front - 3, stage.front + 3) * smoothstep(Math.abs(z - hush.z), hush.r - 3, hush.r + 3);
  rig.position.copy(hero.position);
  rig.rotation.y = cam.yaw + stage.turn;
  {
    const f = smoothstep(Math.cos(cam.yaw - S.head), -0.55, 0.55);
    key.intensity = lerp(1.7, 1.9, f);
    low.intensity = lerp(0.6, 0.34, f);
    fireRim.intensity = lerp(3.4, 2.4, f);
    moon.position.x = lerp(3.9, 3.0, f);
    moon.intensity *= lerp(1.45, 1, f);
    key.intensity *= stage.key;
    moon.intensity *= stage.moon;
    fireRim.intensity *= stage.fire;
    for (const l of [key, low, fireRim, moon, ember, torch]) l.intensity *= stage.body;
    glow.ember.emissiveIntensity *= stage.body * (1 + 0.6 * hush.k);
    for (const l of [ember, torch]) l.intensity *= 1 + 1.6 * hush.k; // 어두울수록 지팡이 불씨가 둘레를 밝힌다
    moon.intensity += 11 * storm.p; // 번개는 무대 불빛이 꺼져 있어도 인물의 윤곽을 드러낸다
  }
  const z0 = hero.position.z,
    near = (x, off) => {
      const k = Math.round((off - z0) / BAY);
      return [
        [x, off - k * BAY],
        [x, off - (k + (off - k * BAY > z0 ? 1 : -1)) * BAY],
      ];
    };
  [...near(-3.35, -2.5), ...near(3.35, -7.5)].forEach(([x, z], i) => {
    braziers[i].position.set(x, 1.62, z);
    braziers[i].intensity =
      (z < TZ - 10 ? 0 : 10.5 * lit(z)) * (0.92 + 0.08 * Math.sin(S.t * 9 + z) + 0.06 * Math.sin(S.t * 23 + z * 2));
  });
  flameU.uT.value = S.t;
  film.uniforms.uT.value = S.t;
  throneLight.intensity = 9 * lit(TZ - 5.3) * (0.92 + 0.08 * Math.sin(S.t * 8.3) + 0.06 * Math.sin(S.t * 21));
  placeBays(z0);
  for (const n of ['seat', 'chin']) $(n).classList.toggle('off', !nearSeat(hero.position));
  $('seat').firstChild.data = S.sit && S.sit.m === 'on' ? t('일어서기') + ' ' : t('왕좌 앉기') + ' ';
  $('fire').firstChild.data = t(hush.on ? '불 켜기' : '불 끄기') + ' ';
}
