// 싸움을 방에 잇는다: 석상과 싸움(foe.js, duel.js)이 주인·성·효과·소리에 닿는 길을 여기서만 모아 건넨다
import { clamp } from './base.js';
import { view, scene, hero } from './screen.js';
import { flare, COLD } from './light.js';
import { floorU } from './floor.js';
import { collide, around } from './ground.js';
import { cam } from './follow.js';
import { gust } from './life.js';
import { patchSkeleton } from './skeleton.js';
import { sound } from './audio.js';
import { storm, statues, dust, sparks, ravens, zaps, zapAt } from './effects.js';
import { S, clips, tip, tipL, contact, dur } from './hero.js';
import { attack, struck } from './acts.js';
import { fires } from './room.js';
import { raise } from './duel.js';

/** 석상 둘을 받침 위에 세운다. H: 인물 자료, body: 세운 몸, stone: 석상 조각, rubble: 튀는 돌 */
export function setupDuel(H, body, stone, rubble) {
  const app = {
    ...{ S, hero, scene, rubble, statues, storm, dust, sparks, ravens, tip, tipL, clips, dur, gust, patchSkeleton, struck },
    bones: H.bones,
    nw: H.nw,
    inverses: body.skeleton.boneInverses,
    butt: body.endL.clone(),
    sound: (n, o) => sound.play(n, o),
    contact: () => contact['걷기'],
    witch: () => S.mg > 0.5,
    open: () => view.ready && view.name === 'play',
    stop: (t) => (S.stop = Math.max(S.stop, t)),
    shake: (k, at) => (cam.shake = Math.max(cam.shake, k * clamp(1.25 - at.distanceTo(hero.position) / 14, 0, 1))),
    collide,
    around,
    floorHit(at) {
      floorU.uHit.value.copy(at);
      floorU.uHitT.value = 0;
    },
    cold(at) {
      flare(at, COLD, 14, 3);
      sparks.burst(at, 60, 1, 5, { hue: 1, g: 2, life: 0.6 });
    },
    zap(at) {
      zapAt.copy(at);
      zaps.fire(1.9, 0.6, S.mg > 0.5 ? 2 : 0, true);
    },
    fires,
    /** 이긴 순간: 성의 불이 초록으로 바뀌고 번개를 부른다 */
    triumph() {
      S.fl = false;
      if (S.att) S.att.out = true; // 하던 동작이 있으면 거두고
      attack('치켜들기', null, true);
      S.mgHold = 4.5;
    },
    framed() {
      cam.dd = Math.max(cam.dd, 5.2);
      cam.free = 0;
    },
  };
  return raise(app, stone);
}
