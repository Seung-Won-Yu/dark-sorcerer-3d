// 조작 화면의 한 장면: 누른 방향으로 걷고 돌고 앉으며, 때에 맞는 동작을 섞는다. 나머지는 finish.js로 넘긴다
import { V3, WALK, RUN, BACK, FLY, TZ, HALF, clamp, damp, lerp, smoothstep, wrap, rnd, lessMotion } from './base.js';
import { view, hero, lensTo } from './screen.js';
import { zone, slope, solids, wallThrone, SEAT } from './ground.js';
import { cam } from './follow.js';
import { sound } from './audio.js';
import { dust } from './effects.js';
import { S, motion, clips, bones, cape, contact, startPhase, startBack, dur, put } from './hero.js';
import { HITS, KNEEL, attack, rise, idle, seatClip } from './acts.js';
import { duel } from './duel.js';
import { input } from './keys.js';
import { finish } from './finish.js';

const v1 = V3(),
  v2 = V3();
/** 발이 닿는 순간의 무게 */
export function thud(i, power) {
  const p = bones[i ? 'FootR' : 'FootL'].getWorldPosition(v2);
  dust.step1(p, Math.max(zone(p.x, p.z), 0), power);
  cam.bobV -= 0.055 * power;
  cape?.jolt(0.05 * power);
}

export function tick(dt) {
  if (view.tick) return view.tick(dt);
  view.pre?.(dt);
  if (view.name === 'play') lensTo(dt);
  S.t += dt;
  const K = input.keys,
    J = input.joy;
  let ix = (K.has('r') ? 1 : 0) - (K.has('l') ? 1 : 0),
    iy = (K.has('d') ? 1 : 0) - (K.has('u') ? 1 : 0);
  if (J) {
    ix = J.x;
    iy = J.y;
  }
  const mag = Math.min(Math.hypot(ix, iy), 1),
    manual = mag > 0.15 || K.has('back');
  let want = mag > 0.15,
    run = K.has('run') || J?.run,
    aim = null,
    limit = 9,
    Q = S.sit,
    A = S.att;
  if (Q && manual) {
    if (Q.m === 'go' || Q.m === 'turn') Q = S.sit = null;
    else if (Q.m === 'on' && Q.t > 0.5) rise();
  }
  if (want) {
    const cs = Math.cos(cam.yaw),
      sn = Math.sin(cam.yaw);
    aim = Math.atan2(cs * ix + sn * iy, -sn * ix + cs * iy);
  }
  S.aim = aim;
  if (Q) {
    Q.t += dt;
    want = false;
  }
  if (Q?.m === 'go') {
    const y = TZ - hero.position.z,
      off = Math.abs(hero.position.x) > 0.25 && y > 2.6;
    if (y > 4 && Math.abs(hero.position.x) > 1.2) v2.set(Math.sign(hero.position.x) * (y > 5.8 ? 6.3 : 5.9), 0, TZ - 2.9);
    else v2.set(0, 0, off || y < 2.6 ? TZ - 3.2 : SEAT.z);
    const dx = v2.x - hero.position.x,
      dz = v2.z - hero.position.z,
      d = Math.hypot(dx, dz),
      last = v2.z === SEAT.z;
    aim = Math.atan2(dx, dz);
    want = true;
    run = !last && d > 3.2;
    limit = last ? Math.max(0.16, d * 1.7) : run ? 9 : WALK.v;
    if (last && d < 0.05) {
      Q.m = 'turn';
      Q.t = 0;
    }
    if (Q.t > 22) Q = S.sit = null;
  }
  if (Q?.m === 'turn') {
    aim = 0;
    want = true;
    limit = 0;
    hero.position.x = damp(hero.position.x, SEAT.x, 6, dt);
    hero.position.z = damp(hero.position.z, SEAT.z, 6, dt);
    if (Math.abs(wrap(S.head)) < 0.03 && Math.abs(S.turn) < 0.3 && !(S.tn && !S.tn.out)) {
      Q.m = 'down';
      Q.t = 0;
      S.head = 0;
      S.turn = 0;
      if (!cam.free) {
        cam.dy = cam.yaw - wrap(cam.yaw - 0.42);
        cam.dp = -0.09;
        cam.dd = 4.5;
      }
      sound.play('앉음', { delay: 1.75 });
      sound.play('천', { delay: 0.5, gain: 0.8 });
    }
  }
  const still = Q && (Q.m === 'down' || Q.m === 'on' || Q.m === 'up');
  if (still) {
    want = false;
    aim = null;
  }
  if (A && manual && A.t > A.free) A.out = true;
  const busy = A && !A.out,
    bk = K.has('back') && !Q && !busy && !S.fl && !S.scene;
  if (bk || S.scene) want = false;
  // 멈춰 선 채 크게 돌아설 때는 돌아서기 동작을 쓴다. 지팡이 든 쪽이 정해져 있어 늘 오른쪽으로 돈다
  if (S.tn && !S.tn.out && (busy || still || S.fl)) {
    S.tn.out = true;
    S.turn = S.tn.w;
  }
  if (!S.tn && !S.fl && want && aim !== null && !busy && S.v < 0.35 && S.bv < 0.1 && Math.abs(S.turn) < 1.5) {
    const a = (S.head - aim + 4 * Math.PI) % (2 * Math.PI);
    if (a > 2.3 && a < 3.75) {
      S.tn = { t: 0.17, from: S.head, a, out: false, w: 0 };
      sound.play('천', { delay: 0.42, gain: 0.7 });
    }
  }
  const tn = S.tn,
    turning = tn && !tn.out,
    going = want;
  if (tn) tn.t += dt * 1.6;
  if (turning) {
    const Y = clips['돌아서기'].yaw,
      i = Math.min(tn.t * 30, Y.length - 1.01),
      k = Math.floor(i),
      h = wrap(tn.from - tn.a * (1 - lerp(Y[k], Y[k + 1], i - k) / 180));
    tn.w = wrap(h - S.head) / Math.max(dt, 1e-4);
    S.head = h;
    if ((going && tn.t > (Q ? 1.95 : 1.42)) || tn.t > 3.1) {
      tn.out = true;
      S.turn = tn.w;
    }
    want = false;
  }
  if (tn) {
    S.tnW = tn.out ? S.tnW - dt / 0.28 : Math.min(1, S.tnW + dt / 0.13);
    if (S.tnW <= 0) {
      S.tnW = 0;
      S.tn = null;
    }
  }
  // 방향: 카메라가 보는 쪽이 앞. 몸은 정해진 빠르기 안에서만 돈다
  const diff = want && aim !== null ? wrap(aim - S.head) : 0,
    air = S.fl,
    maxT = busy ? (air ? 1.8 : 0.8) : air ? 2.7 : S.v > 2 ? 3.4 : 4.2,
    wt = want ? clamp(diff * 7, -maxT, maxT) : bk ? -clamp(ix, -1, 1) * 1.1 : 0;
  S.turn = still || (turning && !tn.out) ? 0 : damp(S.turn, wt, 14, dt);
  S.head = wrap(S.head + S.turn * dt);
  {
    // 싸우는 동안에는 공격을 시작하면 석상 쪽으로 돌아선다
    const foe = busy && !still && A.hits.length && A.t < A.hits[0].h && !HITS[A.n] && A.n !== '순간이동' && duel?.target(12);
    if (foe) S.head = wrap(S.head + clamp(wrap(duel.bearing() - S.head) * 9, -5, 5) * dt);
  }
  const face = clamp(1.15 - Math.abs(diff) * 0.62, 0.12, 1),
    goal =
      want && (!busy || air) && S.bv < 0.1
        ? Math.min(limit, air ? (run ? FLY.fast : FLY.v) : run ? RUN.v : WALK.v * (J && !Q ? clamp(mag * 1.15, 0.5, 1) : 1)) *
          face *
          (busy ? 0.45 : 1)
        : 0,
    rate = air ? (goal > S.v ? 3.2 : 2.4) : goal > S.v ? (S.v < WALK.v ? 3.6 : 3.4) : busy ? 9 : S.v > WALK.v ? 6.5 : 3.4,
    v0 = S.v,
    b0 = S.bv,
    bg = bk && S.v < 0.12 && !turning ? BACK.v : 0;
  S.bv = bg > S.bv ? Math.min(bg, S.bv + 2.2 * dt) : Math.max(bg, S.bv - 3.2 * dt);
  S.v = goal > S.v ? Math.min(goal, S.v + rate * dt) : Math.max(goal, S.v - rate * dt);
  S.acc = damp(S.acc, (S.v - v0 - S.bv + b0) / dt, 9, dt);
  const mv = S.v - S.bv;
  v1.set(Math.sin(S.head), 0, Math.cos(S.head));
  hero.position.addScaledVector(v1, mv * dt);
  const px = hero.position.x - v1.x * mv * dt,
    pz = hero.position.z - v1.z * mv * dt;
  solids(hero.position.z, (x, z, r) => {
    const dx = hero.position.x - x,
      dz = hero.position.z - z,
      d = Math.hypot(dx, dz),
      R = r + 0.42;
    if (d < R && d > 1e-4) {
      hero.position.x = x + (dx / d) * R;
      hero.position.z = z + (dz / d) * R;
    }
  });
  if (!Q || Q.m === 'go') wallThrone(hero.position);
  if (!still) duel?.block(hero.position, 0.4);
  hero.position.x = clamp(hero.position.x, -HALF, HALF);
  hero.position.y = slope(hero.position.z) * smoothstep(3.6 - Math.abs(hero.position.x), 0, 0.4);
  {
    const real = Math.hypot(hero.position.x - px, hero.position.z - pz) / Math.max(dt, 1e-4);
    if (real < S.v * 0.98) S.v = lerp(S.v, real, 0.12);
    if (real < S.bv * 0.98) S.bv = lerp(S.bv, real, 0.12);
  }
  hero.position.z = Math.min(hero.position.z, 400);
  // 걷기와 뛰기: 같은 발이 닿는 때를 맞춰 섞는다
  S.flW = damp(S.flW, S.fl ? 1 : 0, S.fl ? 4 : 9, dt);
  S.ft += dt;
  if (S.v > 0.02 && v0 <= 0.02) S.phase = startPhase;
  const u = clamp((S.v - WALK.v) / (RUN.v - WALK.v), 0, 1),
    us = u * u * (3 - 2 * u),
    wm = Math.max(
      clamp(S.v / WALK.v, 0, 1),
      (S.step = damp(
        S.step,
        S.v < 0.5 && !busy && !bk && !turning && !air && S.bv < 0.1 ? clamp(Math.abs(S.turn) / 3, 0, 1) * 0.5 : 0,
        9,
        dt,
      )),
    ),
    L = lerp(WALK.L, RUN.L, us);
  const ph0 = S.phase;
  S.phase = (S.phase + (Math.max(S.v, wm > 0 ? 0.55 * WALK.v : 0) / L) * dt) % 1;
  S.idle = (S.idle + dt) % dur('서있기');
  if (S.bv > 0 && b0 <= 0) S.bp = startBack;
  const bq = clamp(S.bv / BACK.v, 0, 1),
    bw = bq * bq * (3 - 2 * bq),
    bp0 = S.bp;
  if (S.bv > 0) S.bp = (S.bp + (Math.max(S.bv, 0.5 * BACK.v) / BACK.L) * dt) % 1;
  if (A) {
    A.t += dt * A.rate;
    if (S.scene === 'lose' && A.n === '피격무릎') A.t = Math.min(A.t, KNEEL); // 진 동안에는 일어서지 못한다
    if (A.t >= A.end) A.out = true;
    S.attW = A.out ? S.attW - dt / 0.34 : Math.min(1, S.attW + dt / A.ease);
    if (S.attW <= 0) {
      S.attW = 0;
      S.att = null;
    }
  }
  const aw = S.attW * S.attW * (3 - 2 * S.attW),
    g = 1 - aw,
    tw = S.tnW * S.tnW * (3 - 2 * S.tnW),
    gl = smoothstep(S.v, 0.25, FLY.v),
    beat = Math.max(S.v, wm > 0 ? 0.55 * WALK.v : 0) / L;
  if (S.next && S.t - S.next.t > 0.5) S.next = null;
  if (S.next && S.att && (S.att.out || S.att.t >= (S.next.n === '피격' && HITS[S.att.n] ? HITS[S.att.n].again : S.att.free))) {
    const q = S.next;
    S.next = null;
    attack(q.n, q.as);
  }
  if (Q?.m === 'down' && Q.t >= dur('앉기')) {
    Q.m = 'on';
    Q.t = 0;
    S.chin = !!Q.chin;
  }
  if (Q?.m === 'up' && Q.t >= dur('일어서기') - 0.25) S.sit = Q = null;
  if (still && Q) {
    S.sitW = Math.min(1, S.sitW + dt / 0.28);
    S.last = Q.m;
    S.lastT = Q.t;
  } else {
    S.sitW = Math.max(0, S.sitW - dt / 0.3);
    S.lastT += dt;
  }
  const sw_ = S.sitW * S.sitW * (3 - 2 * S.sitW);
  // 걷기·뛰기·서기는 빠르기에 따라 섞는다. 나머지 동작은 통째로 바꾸고, 바뀌는 순간의 차이는 motion이 이어 붙인다. [비중, 시각, 빠르기]
  let spec = {
      W: air
        ? { 부양: [1 - gl, S.ft, 1], 활공: [gl, S.ft, 1] }
        : {
            뒷걸음: [bw, S.bp * dur('뒷걸음'), (Math.max(S.bv, 0.5 * BACK.v) / BACK.L) * dur('뒷걸음')],
            서있기: [(1 - wm) * (1 - bw), S.idle, 1],
            걷기: [wm * (1 - us) * (1 - bw), S.phase * dur('걷기'), beat * dur('걷기')],
            뛰기: [wm * us * (1 - bw), S.phase * dur('뛰기'), beat * dur('뛰기')],
          },
    },
    part = air ? 'air' : 'ground',
    blend = air ? 0.95 : S.part === 'air' ? 0.6 : 0.52;
  if (still && Q) {
    const n = seatClip(Q.m),
      from = S.part;
    spec = { W: { [n]: [1, Q.m === 'on' ? Q.t % dur(n) : Q.t, 1] } };
    part = n;
    blend = n === '턱괴기' || from === '턱괴기' ? (Q.m === 'up' ? 0.95 : 1.35) : from.startsWith('불끄기') ? 1.1 : 0.48;
    if (S.att && !S.att.out) {
      spec = {
        ...spec,
        over: { [S.att.n]: [1, S.att.t, S.att.rate] },
        bones: motion.left,
        shapes: motion.leftShapes,
        turn: motion.leftTurn,
      };
      part = S.att.n + S.att.id;
      blend = S.att.blend;
    }
  } else if (S.att && !S.att.out) {
    const w = { [S.att.n]: [1, S.att.t, S.att.rate] };
    spec = air ? { ...spec, over: w, bones: motion.upper, shapes: motion.upperShapes } : { W: w };
    part = S.att.n + S.att.id;
    blend = S.att.blend;
  } else if (S.tn && !S.tn.out) {
    spec = { W: { 돌아서기: [1, S.tn.t, 1.6] } };
    part = '돌아서기';
    blend = 0.3;
  }
  S.part = part;
  put(motion.step(spec, part, dt, blend));
  if (bw > 0.4 && g > 0.6 && !air) {
    const over = (c) => (bp0 <= S.bp ? c > bp0 && c <= S.bp : c > bp0 || c <= S.bp);
    [0.05, 0.55].forEach((c, i) => {
      if (over(c)) thud(i, 0.7);
      if (over(c))
        sound.play('발' + (1 + i + 2 * (Math.random() < 0.5)), { gain: 0.26 + 0.1 * Math.random(), rate: rnd(0.88, 0.98) });
    });
  }
  if (tn && !tn.out)
    for (const [c, i] of [
      [1.05, 1],
      [1.62, 2],
    ])
      if (tn.t >= c && tn.t - dt * 1.6 < c) sound.play('발' + i, { gain: 0.34 });
  if (wm > 0.25 && bw < 0.3 && tw < 0.5 && g > 0.6 && sw_ < 0.3 && !air) {
    const C_ = contact[us > 0.5 ? '뛰기' : '걷기'],
      hit = (c) => (ph0 <= S.phase ? c > ph0 && c <= S.phase : c > ph0 || c <= S.phase);
    C_.forEach((c, i) => {
      if (hit(c)) thud(i, 1 + 1.2 * us);
      if (hit(c))
        sound.play('발' + (1 + i + 2 * (Math.random() < 0.5)), {
          gain: (0.38 + 0.55 * us) * (0.85 + 0.3 * Math.random()) * clamp(wm, 0.4, 1),
          rate: rnd(0.94, 1.06),
        });
    });
  }
  finish(dt, { want, busy, bk, still, Q, diff, wm, bw, us, g, aw, tw, sw_, air, ix, iy });
  if (view.name === 'play' && !lessMotion.matches) idle();
}
