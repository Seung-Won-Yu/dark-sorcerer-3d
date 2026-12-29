// 자세가 정해진 뒤 매 프레임 하는 일: 고개·망토·발, 효과, 불빛, 카메라. 조작·전시·동작 보기가 함께 쓴다
import * as THREE from 'three';
import { V3, clamp, damp, lerp, smoothstep, wrap, lessMotion } from './base.js';
import { view, camera, hero } from './screen.js';
import { moon, ember, blast, torch, flash } from './light.js';
import { cam, ptr, aimCamera } from './follow.js';
import { panes } from './hall.js';
import { floorU } from './floor.js';
import { skinU } from './skin.js';
import { legs } from './legs.js';
import { dust, mist, bolts, zaps, zapAt, coldBolts, sparks, breath, trail } from './effects.js';
import { S, bones, clips, cape, seams, glow, tip, mid, oldTip, hand, mouth, trackStaff, alive } from './hero.js';
import { HITS, hitAt, rise, seatClip } from './acts.js';
import { duel } from './duel.js';
import { strike, during } from './strike.js';
import { hush, stage, sorcery, weather, lights } from './room.js';

const v1 = V3(),
  v2 = V3(),
  q1 = new THREE.Quaternion(),
  UP = V3(0, 1, 0),
  SIDE = V3(1, 0, 0);
/** 마우스가 가리키는 곳. 가만히 서 있으면 고개가 한 박자 늦게 그쪽을 내려다본다 */
export const mouse = { x: 0, y: 0, at: -1e9 },
  eyeTo = V3();
addEventListener('pointermove', (e) => {
  if (e.pointerType !== 'mouse' || ptr.size) return;
  mouse.x = (e.clientX / innerWidth) * 2 - 1;
  mouse.y = 1 - (e.clientY / innerHeight) * 2;
  mouse.at = performance.now();
});
/** 머리에서 마우스 쪽 방향을 eyeTo에 적는다. 앞에서 볼 때는 카메라 언저리를, 뒤에서 볼 때는 그 너머를 본다 */
function watching() {
  if (view.name === 'motion' || performance.now() - mouse.at > 6000) return false;
  const e = camera.matrixWorld.elements,
    front = Math.cos(Math.atan2(camera.position.x - hero.position.x, camera.position.z - hero.position.z) - S.head) > -0.17;
  eyeTo.copy(camera.position).sub(hero.position);
  if (!front) eyeTo.set(-e[8], 0, -e[10]).multiplyScalar(3).setY(1.6);
  const r = 0.42 * Math.hypot(eyeTo.x, eyeTo.z);
  eyeTo.x += e[0] * mouse.x * r * 1.5;
  eyeTo.z += e[2] * mouse.x * r * 1.5;
  eyeTo.y += mouse.y * r * 0.7 - 1.7;
  return true;
}
/**
 * 자세가 정해진 뒤의 일: 고개·망토·발·불빛·효과·카메라. cdt는 카메라에만 쓰는 실제 시간.
 * want 가려는가, busy 동작 중인가, bk 뒷걸음, still 왕좌에 몸을 맡겼는가, Q S.sit, diff 더 돌아야 할 각, air 떠 있는가,
 * wm 걷는 정도, us 뛰는 정도, bw 뒷걸음의 정도, aw 동작의 정도(g는 1-aw), tw 돌아서는 정도, sw_ 앉은 정도, ix·iy 누른 방향
 */
export function finish(dt, { want, busy, bk, still, Q, diff, wm, bw, us, g, aw, tw, sw_, air, ix, iy }, cdt = dt) {
  // 도는 쪽으로 기울고, 고개가 먼저 간다
  S.lean = damp(S.lean, clamp(-S.turn * S.v * (air ? 0.026 : 0.017), -0.2, 0.2), air ? 3.5 : 6, dt);
  S.pitch = damp(S.pitch, clamp(S.acc * (air ? 0.03 : 0.011), -0.09, 0.09), air ? 4 : 7, dt);
  S.rest = want || busy || bk || tw > 0 || S.v > 0.05 || (still && Q?.m !== 'on') ? 0 : S.rest + dt;
  {
    const g_ = wrap(Math.atan2(camera.position.x - hero.position.x, camera.position.z - hero.position.z) - S.head),
      lim = Q ? 0.42 : 0.58,
      c = S.rest % 10,
      gaze =
        S.rest < 0.8
          ? 0
          : Math.abs(g_) < 1.75
            ? clamp(g_, -lim, lim)
            : Math.sign(g_) * lim * smoothstep(c, 3.5, 4.5) * (1 - smoothstep(c, 6.6, 7.6));
    const watch = !busy && S.rest > 0.8 && watching();
    S.look = damp(
      S.look,
      busy
        ? 0
        : watch
          ? clamp(wrap(Math.atan2(eyeTo.x, eyeTo.z) - S.head), -lim, lim)
          : S.rest
            ? gaze
            : clamp(diff * 0.55, -0.42, 0.42),
      S.rest ? 2.1 : 6,
      dt,
    );
    S.nod = damp(S.nod, watch ? clamp(-eyeTo.y / Math.hypot(eyeTo.x, eyeTo.z), -0.1, 0.24) : 0, 1.8, dt);
  }
  S.chinW = damp(S.chinW, sw_ > 0.5 && S.chin ? 1 : 0, 3.2, dt);
  hero.rotation.set(0, S.head, 0);
  hero.rotateX(S.pitch);
  hero.rotateZ(S.lean);
  const loose = 1 - 0.92 * S.chinW; // 턱을 괸 동안에는 고개가 주먹에서 떨어지지 않게
  alive(dt, (1 - wm) * (1 - bw) * g * (1 - tw) * (1 - S.flW) * (1 - S.chinW));
  for (const [b, k] of [
    ['Neck', 0.4],
    ['Head', 0.6],
  ])
    bones[b].quaternion
      .multiply(q1.setFromAxisAngle(UP, S.look * k * loose))
      .multiply(q1.setFromAxisAngle(SIDE, S.nod * k * loose));
  const wide = (1 - wm) * (1 - bw) * (1 - tw) * (1 - sw_) * (1 - S.flW);
  hero.position.y -= 0.013 * wide;
  hero.updateMatrixWorld(true);
  legs(S, hero, bones, dt, (1 - sw_) * (1 - S.flW), 0.055 * wide);
  cape.step(dt, { calm: lessMotion.matches ? 0 : 1, magic: S.mg, fade: 1 - sw_ });
  trackStaff();
  const sp = tip.distanceTo(oldTip) / Math.max(dt, 1e-4);
  // 효과
  const src = S.att
      ? [S.att.n, S.att.t, aw]
      : S.tn && tw > 0
        ? ['돌아서기', S.tn.t, tw * 0.6]
        : sw_ > 0 && S.last
          ? [seatClip(S.last), S.lastT, sw_]
          : null,
    E = src && clips[src[0]]['불씨'],
    eb = E ? lerp(1.05, E[Math.min(Math.round(src[1] * 30), E.length - 1)] || 1, src[2]) : 1.05 + 0.07 * Math.sin(S.t * 3.1);
  glow.ember.emissiveIntensity = 7 * eb;
  ember.position.copy(tip);
  ember.intensity = 0.17 * eb * eb * (1 - S.gone);
  torch.position.copy(tip);
  torch.target.position.copy(hero.position);
  torch.target.position.y += 1.15 - 0.35 * sw_;
  torch.intensity = 1.05 * eb * eb * (1 - S.gone) * (1 + 0.5 * S.mg) * (0.94 + 0.06 * Math.sin(S.t * 13) * Math.sin(S.t * 7.3));
  {
    const k = 1 + 0.1 * Math.sin(S.t * 5.1) * Math.sin(S.t * 3.3) + 0.7 * aw;
    glow.eye.emissiveIntensity = lerp(1.5, 2.6, smoothstep(cam.dist0, 1.6, 3.6)) * k * stage.eye;
    skinU.uEye.value = k * stage.eye;
    const m = mouth();
    v1.set(0, 1.752, 0.325).applyMatrix4(m);
    v2.set(0, 1.6, 0.62).applyMatrix4(m).sub(v1).normalize();
    breath.mesh.visible = stage.body > 0.15; // 어둠 속에서 입김만 뜨지 않게
    breath.step(dt, v1, v2, S.v > 2 ? 1.5 : aw > 0.3 ? 2 : 3.9, S.v < 2.2);
  }
  if (S.att) {
    during(S.att, dt);
    for (const [i, h] of S.att.hits.entries())
      if (!h.done && S.att.t >= h.h && !S.att.out) {
        h.done = true;
        strike(S.att, i);
      }
  }
  floorU.uHitT.value += dt;
  floorU.uHero.value.copy(hero.position);
  duel?.foes.forEach((f, i) => {
    const o = floorU.uFoe.value[i],
      { x, y, z } = f.root.position,
      on = f.mode !== 'sleep' && f.mode !== 'mend' && f.mode !== 'wake';
    if (on) o.set(x, o.y, z);
    o.y = damp(o.y, !on ? 0 : f.up ? 1 - 0.7 * Math.min(y, 1) : 0.45, on ? 5 : 4, dt);
  });
  if (S.gone > 0.5) floorU.uHero.value.set(0, -9, 1e3);
  sorcery(dt);
  seams.step(dt, S, { dark: hush.k, still: view.still });
  flash.p *= Math.exp(-flash.d * dt);
  blast.intensity = flash.p < 0.02 ? 0 : flash.p;
  blast.position.addScaledVector(flash.v, dt);
  flash.v.multiplyScalar(Math.exp(-2 * dt));
  duel?.step(dt);
  if (S.sit?.m === 'on' && duel?.target(9)) rise(); // 석상이 다가오면 왕좌에서 일어선다
  weather(dt);
  panes.forEach(([m, k]) => m.color.setScalar(k * stage.win));
  moon.intensity = 6.4;
  dust.step(dt);
  mist.step(dt, S.t, hero.position);
  bolts.step(dt, tip, camera.position);
  zaps.step(dt, zapAt, camera.position);
  coldBolts.step(dt, coldBolts.t > 0 ? hitAt(S.att && HITS[S.att.n] ? S.att.n : '피격', V3()) : null, camera.position);
  hand(v2);
  sparks.step(dt, S.t, hero.position, v2, (2 * Math.tan((camera.fov * Math.PI) / 360)) / innerHeight);
  trail.step(mid, tip, S.att?.n === '베기' ? smoothstep(sp, 3, 8) : 0, S.t);
  (view.aim || aimCamera)(cdt, { want, busy, bk, Q, us, sw_, ix, iy }, S, duel);
  lights(cdt);
}
