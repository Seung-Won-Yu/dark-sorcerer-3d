// 인물의 지금: 상태(S)와 뼈·동작 자료, 계산한 자세를 몸에 옮기는 일.
// 뼈와 동작은 자료를 받은 뒤 embody()가 한 번 채운다. 그 전에 불러 쓰면 비어 있다
import * as THREE from 'three';
import { V3, clamp, damp, smoothstep } from './base.js';
import { hero } from './screen.js';
import { Motion } from './motion.js';
import { Seams, setLeak } from './seam.js';
import { sparks, breath } from './effects.js';

/** 인물의 상태. 이름이 …W로 끝나는 것은 그 동작이 몸을 차지한 정도(0~1)로, 켜지고 꺼질 때 서서히 바뀐다 */
export const S = {
  t: 0, // 흐른 시간(초)
  // 걸음
  v: 0, // 앞으로 가는 빠르기(m/초)
  bv: 0, // 뒷걸음의 빠르기
  acc: 0, // 빨라지는 정도. 몸이 앞뒤로 기운다
  head: 0, // 몸이 향한 쪽(라디안, 0이면 +z)
  turn: 0, // 도는 빠르기
  phase: 0, // 걸음 한 주기에서 지금(0~1)
  bp: 0, // 뒷걸음의 phase
  idle: 0, // 서 있는 동작의 시각
  step: 0, // 제자리에서 돌며 발을 옮기는 정도
  part: undefined, // 지금 섞는 동작의 이름. 바뀌면 새로 이어 붙인다
  y: [0, 0], // 발을 바닥에 맞춘 높이(legs.js)
  yv: [0, 0],
  tn: null, // 크게 돌아서는 중
  tnW: 0,
  // 공격·맞기·마법
  att: null, // 하고 있는 동작. acts.js의 begin이 만든다
  attW: 0,
  next: null, // 미리 눌러 둔 동작
  id: 0, // 지금까지 시작한 동작의 수
  stop: 0, // 부딪히는 순간 멎어 있는 시간
  fl: false, // 떠 있는가
  flW: 0,
  ft: 0, // 떠 있는 동작의 시각
  mg: 0, // 마법의 기운: 0이면 불빛이 주황, 1이면 온 방의 불이 녹색으로 바뀐다
  mgHold: 0,
  gone: 0, // 흩어진 정도(순간이동)
  words: false, // 지난번에 외운 주문
  scene: null, // 싸움에서 이기거나 진 장면(win·lose)
  // 왕좌
  sit: null, // { m: go 걸어감, turn 돌아섬, down 앉음, on 앉아 있음, up 일어섬 }
  sitW: 0,
  chin: false, // 왕좌에서 턱을 괴고 있는가
  chinW: 0,
  // 가만히 있을 때
  rest: 0, // 손을 놓은 지 지난 시간(초)
  bored: 12, // 이만큼(초) 가만히 서 있으면 망토를 젖힌다
  alive: 0, // 숨 쉬는 움직임의 세기
  look: 0, // 고개를 옆으로 돌린 각
  nod: 0, // 고개를 숙인 각
  lean: 0, // 도는 쪽으로 기운 각
  pitch: 0, // 앞뒤로 기운 각
};
export let motion, // 동작을 섞는 계산
  clips, // 동작마다 길이와 불씨 세기
  bones,
  cape,
  seams, // 갑옷 틈의 빛
  tipL, // 오른손에서 본 지팡이 끝
  startPhase = 0, // 걷기와 뒷걸음을 시작할 때
  startBack = 0;
/** 불씨와 눈의 재질 */
export const glow = {};
/** 걷기와 뛰기에서 두 발이 땅에 닿는 때(0~1) */
export const contact = {};
/** 지팡이 끝, 자루 가운데, 앞 장면의 끝 */
export const tip = V3(),
  mid = V3(),
  oldTip = V3();
let body,
  shapes = [];
const q1 = new THREE.Quaternion(),
  end = V3(),
  face = new THREE.Matrix4();
/** 정한 동작들을 섞어 뼈와 천에 바로 적는다(이음새 없이) */
export function pose(W) {
  put(motion.eval(W, motion.out));
}
/** 자잘한 천 주름은 화면이 뜬 뒤에 받는다. on이 되면 k가 1까지 차오르며 스며든다 */
export const folds = { on: false, k: 0 };
/** 계산한 자세를 뼈와 모양 세기에 옮긴다 */
export function put(p) {
  motion.write(p);
  for (const [w, from, have] of shapes) for (let i = 0; i < w.length; i++) w[i] = p.w[from + i] * (i < have ? 1 : folds.k);
}
/** 동작의 길이(초) */
export const dur = (n) => motion.dur(n);
const inHand = (o, b) => o.applyMatrix4(bones[b].matrixWorld);
/** 왼손바닥 */
export const hand = (o) => inHand(o.set(0, 0.17, 0.03), 'HandL');
export const tipAt = () => inHand(tip.copy(tipL), 'HandR');
/** 지팡이 아래 끝이 닿는 바닥 */
export const butt = () => inHand(end.copy(body.endL), 'HandR').setY(0);
/** 지팡이가 지나온 자리를 이어 적는다 */
export function trackStaff() {
  oldTip.copy(tip);
  tipAt();
  inHand(mid.copy(body.midL), 'HandR');
}
/** 얼굴에 붙은 자리를 세상 자리로 옮기는 행렬 */
export const mouth = () => face.multiplyMatrices(bones['Head'].matrixWorld, body.headInv);
/** 흩어진 몸은 그림자와 불씨 빛도 거둔다 */
export function appear(on) {
  for (const o of body.caster) o.castShadow = on;
  body.emberMesh.visible = on;
}
/** 서 있는 몸: 숨에 따라 가슴과 어깨가 오르고, 고개와 빈손이 조금씩 움직이며 가끔 주먹을 쥔다 */
const nod = (t, a) => Math.sin(t * 0.71 + a) * 0.5 + Math.sin(t * 1.27 + a * 2.3) * 0.3 + Math.sin(t * 2.13 + a * 4.1) * 0.2,
  AX = { x: V3(1, 0, 0), y: V3(0, 1, 0), z: V3(0, 0, 1) };
export function alive(dt, w) {
  S.alive = damp(S.alive, w, 3, dt);
  const k = S.alive;
  if (k < 0.01) return;
  const b = 0.5 - 0.5 * Math.cos((1 - breath.wait / 3.9) * 6.283),
    t = S.t,
    r = (n, a, v) => bones[n].quaternion.multiply(q1.setFromAxisAngle(AX[a], v * k));
  r('Chest', 'x', -0.011 * b);
  r('ShoulderL', 'x', 0.022 * b);
  r('UpperArmL', 'x', 0.02 * nod(t, 1) - 0.012 * b);
  r('UpperArmL', 'z', 0.016 * nod(t, 5));
  r('ForearmL', 'x', 0.035 * nod(t * 0.8, 3));
  r('Neck', 'x', 0.01 * b + 0.01 * nod(t, 2));
  r('Head', 'z', 0.014 * nod(t * 0.7, 7));
  r('Head', 'x', 0.012 * nod(t * 0.9, 9));
  const c = (t + 3) % 8.5,
    f = smoothstep(c, 5.2, 6.0) * (1 - smoothstep(c, 6.8, 7.8));
  const { grip } = body;
  if (grip) grip.w[1] = clamp(grip.w[1] + (1.05 * f + (0.22 * nod(t, 4) - 0.55) * (1 - f)) * k, 0, 3.1); // [0]은 지팡이를 쥔 손이라 두고, 빈손만
}

/** 받은 자료(H)와 세운 몸(made)으로 뼈와 동작을 채우고, 걸음을 시작할 때를 재어 둔다 */
export function embody(H, made) {
  body = made;
  clips = H.clips;
  motion = new Motion(H);
  {
    const lower = new Set(['Hips', 'ThighL', 'ShinL', 'FootL', 'ThighR', 'ShinR', 'FootR']),
      size = (n) => H.meshes.find((m) => m.name === n).targets;
    motion.upper = H.bones.map((b, i) => (lower.has(b.name) ? -1 : i)).filter((i) => i >= 0);
    motion.upperShapes = [];
    motion.left = ['ShoulderL', 'UpperArmL', 'ForearmL', 'HandL'].map((n) => H.bones.findIndex((b) => b.name === n));
    motion.leftShapes = [];
    let at = 0;
    for (const n of H.order) {
      if (n === '망토' || n === '장갑') for (let i = 0; i < size(n); i++) motion.upperShapes.push(at + i);
      if (n === '장갑') motion.leftShapes.push(at + 1); // [0]은 지팡이를 쥔 손
      at += size(n);
    }
  }
  ({ bones, shapes, cape, tipL } = body);
  glow.eye = body.eye;
  glow.ember = body.ember;
  seams = new Seams(sparks, bones);
  setLeak(H.parts);
  {
    // 앉으면 가슴이 기울어 같은 팔 동작도 아래로 처진다. 주먹을 쥐는 순간의 팔이 서 있을 때와 같은 쪽을 보게 할 회전
    const chest = (n, t) => {
      motion.write(motion.eval({ [n]: [1, t] }, motion.out));
      hero.updateMatrixWorld(true);
      return new THREE.Quaternion().setFromRotationMatrix(bones.Chest.matrixWorld);
    };
    const sit = chest('앉아있기', 0),
      stand = chest('불끄기', 1.5),
      c = bones.ShoulderL.quaternion.clone();
    motion.leftTurn = [motion.left[1], c.clone().invert().multiply(sit.invert()).multiply(stand).multiply(c)];
  }
  for (const n in clips) if (!clips[n].loop) clips[n].span = motion.span(n);
  const feet = () => {
    hero.updateMatrixWorld(true);
    return ['FootL', 'FootR'].map((b) => bones[b].getWorldPosition(V3()));
  };
  pose({ 서있기: [1, 0] });
  const f0 = feet();
  /** 서 있는 발과 가장 가까운 때(0~1). 여기서 걷기 시작하면 발이 튀지 않는다 */
  const nearest = (n, N) => {
    let best = 1e9,
      at = 0;
    for (let i = 0; i < N; i++) {
      pose({ [n]: [1, i / 30] });
      const f = feet(),
        d = f[0].distanceTo(f0[0]) + f[1].distanceTo(f0[1]);
      if (d < best) {
        best = d;
        at = i / N;
      }
    }
    return at;
  };
  startPhase = nearest('걷기', 40);
  startBack = nearest('뒷걸음', 42);
  for (const [n, N] of [
    ['걷기', 40],
    ['뛰기', 22],
  ]) {
    const h = [[], []];
    for (let i = 0; i < N; i++) {
      pose({ [n]: [1, i / 30] });
      feet().forEach((f, k) => h[k].push(f.y));
    }
    contact[n] = h.map((a) => {
      const lo = Math.min(...a) + 0.02;
      for (let i = 0; i < N; i++) if (a[i] <= lo && a[(i + N - 1) % N] > lo && a[(i + 2) % N] <= lo + 0.01) return i / N;
      return a.indexOf(Math.min(...a)) / N;
    });
  }
}
