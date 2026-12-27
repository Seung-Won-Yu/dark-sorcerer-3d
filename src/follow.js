// 인물을 따라가는 카메라와, 끌고 벌려서 둘러보는 손짓
import { view, camera, hero } from './screen.js';
import { $, V3, TZ, WALK, clamp, damp, lerp, smoothstep, wrap, lessMotion } from './base.js';
import { solids, boxes, pushOut } from './ground.js';

const v1 = V3();
export const cam = {
    occ: 1,
    yaw: 0.42,
    pitch: -0.12,
    dist: 4.3,
    dy: 0.42,
    dp: -0.12,
    dd: 4.3,
    bob: 0,
    bobV: 0,
    at: V3(0, 1.2, 0),
    free: 0,
    shake: 0,
    loom: 0,
  },
  ptr = new Map();
let pinch = 0;
$('c').addEventListener('pointerdown', (e) => {
  ptr.set(e.pointerId, [e.clientX, e.clientY]);
  $('c').setPointerCapture(e.pointerId);
});
$('c').addEventListener('pointermove', (e) => {
  const q = ptr.get(e.pointerId);
  if (!q) return;
  if (ptr.size === 1) {
    cam.dy -= (e.clientX - q[0]) * 0.0055;
    cam.dp = clamp(cam.dp + (e.clientY - q[1]) * 0.004, -0.26, 1.1);
    cam.free = 1.6;
  }
  ptr.set(e.pointerId, [e.clientX, e.clientY]);
  if (ptr.size === 2) {
    const [a, b] = [...ptr.values()],
      d = Math.hypot(a[0] - b[0], a[1] - b[1]);
    if (pinch) cam.dd = clamp((cam.dd * pinch) / d, view.near, 7);
    pinch = d;
  }
});
for (const n of ['pointerup', 'pointercancel'])
  $('c').addEventListener(n, (e) => {
    ptr.delete(e.pointerId);
    pinch = 0;
  });
$('c').addEventListener(
  'wheel',
  (e) => {
    e.preventDefault();
    cam.dd = clamp(cam.dd * Math.exp(e.deltaY * 0.0012), view.near, 7);
  },
  { passive: false },
);

/** how: 이번 장면에서 인물이 무엇을 하는가, S: 인물의 상태, duel: 석상과의 싸움 */
export function aimCamera(dt, { want, busy, bk, Q, us, sw_, ix, iy }, S, duel) {
  // 카메라: 걷는 동안 천천히 등 뒤로 돌아온다
  cam.bobV += (-190 * cam.bob - 17 * cam.bobV) * dt;
  cam.bob += cam.bobV * dt;
  cam.free = Math.max(0, cam.free - dt);
  if (want && !busy && !cam.free && !ptr.size && Q?.m !== 'turn' && !duel?.target(20))
    cam.dy += Math.sin(wrap(S.head + Math.PI - cam.dy)) * 1.05 * dt * clamp(S.v / WALK.v, 0, 1);
  if (want && !busy && !cam.free && !ptr.size && iy < -0.6 && Math.abs(ix) < 0.3 && !duel?.target(20)) {
    const e = wrap(Math.round(cam.dy / Math.PI) * Math.PI - cam.dy);
    if (Math.abs(e) < 0.75) cam.dy += e * 1.1 * dt * clamp(S.v / WALK.v, 0, 1.6);
  }
  const end = !cam.free && !ptr.size && duel?.scene,
    foe = !cam.free && !ptr.size && (end?.foe ?? duel?.target(20)); // 진 장면에서는 마지막에 때린 석상만 비춘다
  if (end?.n === 'win') {
    // 이긴 장면: 앞으로 돌아 나와 낮게 올려다본다
    cam.dy += wrap(S.head + end.look + 0.04 * end.t - cam.dy) * (1 - Math.exp(-1.6 * dt));
    cam.dp = damp(cam.dp, -0.08, 1.6, dt);
    cam.dd = damp(cam.dd, 4.4, 1.6, dt);
  } else if (foe) {
    // 싸우는 동안에는 주인의 등 뒤에서 석상이 함께 보이게 돈다
    const d = foe.root.position.distanceTo(hero.position),
      side = lerp(0.1, 0.183, smoothstep(camera.aspect, 0.5, 1.3)), // 석상이 화면 가운데에서 비켜서는 각. 좁은 화면일수록 작게
      to = wrap(duel.bearing(foe) + Math.PI + clamp((side * (cam.dist + d)) / Math.max(d, 1), 0.12, 0.5) - cam.dy);
    cam.dy += clamp(to * 2.2, -1.9, 1.9) * dt * smoothstep(Math.abs(to), 0.04, 0.35);
  }
  if (bk && !cam.free && !ptr.size && Math.cos(S.head + Math.PI - cam.dy) > 0)
    cam.dy += Math.sin(wrap(S.head + Math.PI - cam.dy)) * 0.9 * dt;
  cam.dp = want && !cam.free && !ptr.size ? damp(cam.dp, -0.1, 0.8, dt) : cam.dp;
  const dy = wrap(cam.dy - cam.yaw);
  cam.yaw += dy * (1 - Math.exp(-14 * dt));
  cam.pitch = damp(cam.pitch, cam.dp, 12, dt);
  cam.loom = damp(cam.loom, duel?.loom ?? 0, 1.8, dt);
  cam.dist = damp(cam.dist, cam.dd * (1 + 0.2 * us + 0.1 * cam.loom), 5, dt);
  cam.shake = Math.max(0, cam.shake - dt * 2.4);
  v1.copy(hero.position);
  v1.y += lerp(lerp(1.66, 1.34, sw_), lerp(1.13, 1.25, sw_), smoothstep(cam.dist, 1.45, 4.1)) + cam.bob + 0.5 * cam.loom;
  v1.z -= 0.3 * sw_;
  cam.at.lerp(v1, 1 - Math.exp(-9 * dt));
  const cp = Math.cos(cam.pitch),
    sh = lessMotion.matches ? 0 : cam.shake * cam.shake * 0.05;
  let far = 1;
  {
    const ex = Math.sin(cam.yaw) * cp * cam.dist,
      ez = Math.cos(cam.yaw) * cp * cam.dist,
      a = ex * ex + ez * ez;
    const wall = 7.7,
      zb = Math.abs(cam.at.x + ex) < 5.7 && TZ - cam.at.z < 6.1 ? TZ - 6.15 : TZ - 10.8;
    if (cam.at.z + ez < zb && ez < 0) far = Math.min(far, Math.max((zb - cam.at.z) / ez, 0.1));
    if (Math.abs(cam.at.x + ex) > wall) far = Math.min(far, (wall - Math.sign(ex) * cam.at.x) / Math.abs(ex));
    const l = Math.sqrt(a) + 1e-6,
      ux = ex / l,
      uz = ez / l,
      hide = (x, z, r) => {
        const fx = x - cam.at.x,
          fz = z - cam.at.z,
          R = Math.min(r + 0.22, Math.hypot(fx, fz) - 0.03),
          tc = fx * ux + fz * uz;
        if (tc <= 0) return;
        const dp = Math.abs(fx * uz - fz * ux),
          m = 0.5 * smoothstep(tc, 0.3, 2.2) + 1e-3;
        if (dp < R + m)
          far = Math.min(
            far,
            lerp(clamp((tc - Math.sqrt(Math.max(R * R - dp * dp, 0))) / l, 0.08, 1), 1, smoothstep(dp, R, R + m)),
          );
      }; // 가려지기 조금 전부터 미리 다가가 갑자기 튀지 않는다
    for (const z of [cam.at.z, cam.at.z + ez])
      solids(z, (x, sz, r) => {
        if (r >= 0.6) hide(x, sz, r);
        else if (Math.hypot(x - cam.at.x - ex, sz - cam.at.z - ez) < 1.8) hide(x, sz, r + 0.25); // 화로는 카메라 코앞에 올 때만
      });
    for (const x of [-4.22, 4.22]) hide(x, TZ - 7.75, 1.75);
  }
  cam.occ = far < cam.occ ? damp(cam.occ, far, 22, dt) : damp(cam.occ, far, 2.5, dt);
  cam.dist0 = cam.dist * Math.max(cam.occ, 0.3);
  camera.position.set(
    cam.at.x + Math.sin(cam.yaw) * cp * cam.dist0,
    Math.max(cam.at.y + Math.sin(cam.pitch) * cam.dist0, 0.22),
    cam.at.z + Math.cos(cam.yaw) * cp * cam.dist0,
  );
  {
    const c = camera.position;
    solids(c.z, (x, z, r) => {
      if (r < 0.6 && c.y > 1.9) return;
      const dx = c.x - x,
        dz = c.z - z,
        d = Math.hypot(dx, dz),
        R = r + 0.08;
      if (d < R && d > 1e-3) {
        c.x = x + (dx / d) * R;
        c.z = z + (dz / d) * R;
      }
    });
    c.y = Math.max(c.y, Math.abs(c.x) < 3.4 ? clamp((TZ - c.z - 3.9) / 1.4, 0, 1) * 0.64 + 0.26 : 0);
    if (c.y < 6.5) pushOut(c, 0.06, boxes.slice(0, 2));
    c.x = clamp(c.x, -8.2, 8.2);
    c.z = Math.max(c.z, TZ - 11.1);
  }
  camera.position.x += Math.sin(S.t * 71) * sh;
  camera.position.y += Math.sin(S.t * 93 + 1) * sh;
  camera.lookAt(cam.at);
}
