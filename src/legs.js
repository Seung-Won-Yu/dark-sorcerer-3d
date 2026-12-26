// 발: 계단에서는 높이에 맞춰 무릎을 굽힌다
import * as THREE from 'three';
import { V3, clamp, damp } from './base.js';
import { zone } from './ground.js';

const qa = new THREE.Quaternion(),
  qb = new THREE.Quaternion(),
  qc = new THREE.Quaternion(),
  qd = new THREE.Quaternion(),
  pa = V3(),
  pb = V3(),
  pc = V3(),
  pt = V3(),
  e1 = V3(),
  e2 = V3(),
  e3 = V3(),
  ac = (x) => Math.acos(clamp(x, -1, 1));
export function legs(S, hero, bones, dt, w, sp) {
  // sp: 멈춰 서 있을 때 두 발을 바깥으로 벌리는 거리
  const lx = Math.cos(S.head),
    lz = -Math.sin(S.head);
  ['L', 'R'].forEach((k, i) => {
    const a = bones['Thigh' + k],
      b = bones['Shin' + k],
      c = bones['Foot' + k];
    c.getWorldPosition(pc);
    const fx = Math.sin(S.head) * 0.1,
      fz = Math.cos(S.head) * 0.1,
      want = (Math.max(zone(pc.x + fx * 2.6, pc.z + fz * 2.6), zone(pc.x - fx * 0.6, pc.z - fz * 0.6)) - hero.position.y) * w;
    S.yv[i] = damp(S.yv[i], clamp((want - S.y[i]) * 20, -1.1, 1.9), 28, dt);
    S.y[i] += S.yv[i] * dt;
    const dy = S.y[i];
    if (Math.abs(dy) < 0.002 && sp < 0.002) return;
    a.getWorldPosition(pa);
    b.getWorldPosition(pb);
    pt.copy(pc);
    pt.y += dy;
    pt.x += lx * (i ? -sp : sp);
    pt.z += lz * (i ? -sp : sp);
    const ab = pa.distanceTo(pb),
      cb = pc.distanceTo(pb),
      top = ab + cb - 0.002,
      d0 = Math.min(pa.distanceTo(pc), top),
      d1 = pa.distanceTo(pt),
      lim = Math.max(top - 0.03, d0),
      at = d1 <= lim ? Math.max(d1, 0.05) : lim + (top - lim) * (1 - Math.exp((lim - d1) / Math.max(top - lim, 1e-4)));
    e1.copy(pc).sub(pa).normalize();
    e2.copy(pb).sub(pa).normalize();
    e3.copy(pt).sub(pa).normalize();
    const k0 = ac(e1.dot(e2)),
      h = ac(e1.dot(e3)),
      k1 = ac((ab * ab + at * at - cb * cb) / (2 * ab * at));
    const ax = V3().crossVectors(e1, e2);
    if (ax.lengthSq() < 1e-6) return;
    ax.normalize();
    const ay = V3().crossVectors(e1, e3);
    ay.lengthSq() > 1e-9 && ay.normalize();
    const m0 = ac(V3().copy(pa).sub(pb).normalize().dot(V3().copy(pc).sub(pb).normalize())),
      m1 = ac((ab * ab + cb * cb - at * at) / (2 * ab * cb));
    c.getWorldQuaternion(qd);
    a.getWorldQuaternion(qa).invert();
    b.getWorldQuaternion(qb).invert();
    a.quaternion.multiply(qc.setFromAxisAngle(ax.clone().applyQuaternion(qa), k1 - k0));
    if (ay.lengthSq() > 0.5)
      a.quaternion.multiply(qc.setFromAxisAngle(ay.applyQuaternion(qa).applyQuaternion(qc.clone().invert()), h));
    b.quaternion.multiply(qc.setFromAxisAngle(ax.applyQuaternion(qb), m1 - m0));
    a.updateMatrixWorld(true);
    b.getWorldQuaternion(qb).invert();
    c.quaternion.copy(qb.multiply(qd));
    c.updateMatrixWorld(true);
  });
}
