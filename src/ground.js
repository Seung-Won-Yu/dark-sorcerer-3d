// 성의 바닥 높이와 벽·기둥: 어디를 디딜 수 있고 무엇에 막히는가
import { TZ, BAY, HALF, V3, clamp, smoothstep } from './base.js';
import { duel } from './duel.js';

const dip = (z) => 0.045 * smoothstep(TZ - z, 3.2, 4.3) * (1 - smoothstep(TZ - z, 5.35, 6.15)); // 첫 단에 닿기 직전에 살짝 낮춘다
/** 계단의 높이. zone은 발이 디디는 단, slope는 몸이 오르는 비탈 */
export const zone = (x, z) => {
    const y = TZ - z;
    return Math.abs(x) < 3.15 && y > 4.38 ? (y > 5.54 ? 0.64 : y > 5.16 ? 0.48 : y > 4.78 ? 0.32 : 0.16) : 0;
  },
  slope = (z) => clamp((TZ - z - 4.2) / 1.5, 0, 1) * 0.64 - dip(z);
/** 왕좌에 앉는 자리 */
export const SEAT = V3(0, 0, TZ - 6.25),
  nearSeat = (p) => p.distanceTo(SEAT) < 24;
/** 둘레의 기둥과 화로를 차례로 f(x, z, 반지름)에 넘긴다 */
export const solids = (z, f) => {
  const k = Math.round(z / 5) * 5;
  for (const o of [-5, 0, 5]) for (const x of [-4.5, 4.5]) f(x, k + o, 0.72);
  for (const [x, off] of [
    [-3.35, -2.5],
    [3.35, -7.5],
  ])
    f(x, off - Math.round((off - z) / BAY) * BAY, 0.5);
};
/** 왕좌 칸의 돌: [왼쪽, 오른쪽, 앞, 뒤]. 앞뒤는 TZ에서 -z로 잰다 */
export const boxes = [
  [-5.7, -2.75, 6.2, 9.3],
  [2.75, 5.7, 6.2, 9.3],
  [-3.2, -1.0, 4.3, 12],
  [1.0, 3.2, 4.3, 12],
  [-1.1, 1.1, 6.72, 12],
];
export function wallThrone(P) {
  const R = 0.4;
  pushOut(P, R, boxes);
  P.z = Math.max(P.z, TZ - 10.7);
}
export function pushOut(P, R, list) {
  for (const [x0, x1, a, b] of list) {
    const y = TZ - P.z;
    if (P.x > x0 - R && P.x < x1 + R && y > a - R && y < b + R) {
      const c = [P.x - x0 + R, x1 + R - P.x, y - a + R, b + R - y],
        k = c.indexOf(Math.min(...c));
      if (k === 0) P.x = x0 - R;
      else if (k === 1) P.x = x1 + R;
      else if (k === 2) P.z = TZ - a + R;
      else P.z = TZ - b - R;
    }
  }
}
/** 반지름 r인 것이 벽과 기둥에 파고들지 않게 민다 */
export function collide(p, r) {
  solids(p.z, (x, z, q) => {
    const dx = p.x - x,
      dz = p.z - z,
      d = Math.hypot(dx, dz),
      R = q + r;
    if (d < R && d > 1e-4) {
      p.x = x + (dx / d) * R;
      p.z = z + (dz / d) * R;
    }
  });
  pushOut(p, r, boxes);
  p.x = clamp(p.x, -HALF + 0.3, HALF - 0.3);
  p.z = clamp(p.z, TZ - 5, 398);
}
/** 앞을 막은 기둥을 비껴가려면 방향을 얼마나 틀어야 하는가 */
export function around(p, ux, uz, r, d) {
  let turn = 0;
  for (const z of [p.z, p.z + uz * 3])
    solids(z, (x, sz, q) => {
      const fx = x - p.x,
        fz = sz - p.z,
        along = fx * ux + fz * uz,
        side = fx * uz - fz * ux, // 양수면 왼쪽(+각도)에 있다
        R = q + r + 0.15;
      if (along < 0.1 || along > Math.min(3.6, d) || Math.abs(side) > R) return;
      const k = -(side >= 0 ? 1 : -1) * (1 - 0.6 * (Math.abs(side) / R)) * 1.15 * smoothstep(3.6 - along, 0, 1.6);
      if (Math.abs(k) > Math.abs(turn)) turn = k;
    });
  return turn;
}
/** 이 자리에 설 수 있는가. 서 있는 석상도 막는다 */
export function free(x, z) {
  let ok = Math.abs(x) <= HALF && z > TZ - 5.9 && z < 398 && !duel?.blocked(x, z, 0.45);
  solids(z, (a, b, r) => (ok &&= Math.hypot(x - a, z - b) > r + 0.45));
  for (const [x0, x1, a, b] of boxes) ok &&= !(x > x0 - 0.45 && x < x1 + 0.45 && TZ - z > a - 0.45 && TZ - z < b + 0.45);
  return ok;
}
