// 빛: 인물을 비추는 빛은 카메라를 따라 돌아 어느 쪽에서 봐도 윤곽이 산다
import * as THREE from 'three';
import { tint } from './magic.js';
import { scene } from './screen.js';
import { TZ, V3 } from './base.js';
import { isSmall } from './assets.js';

const SHADOW = isSmall ? 1024 : 2048; // 휴대폰은 화면이 작아 반 크기로도 경계가 같아 보인다
export const rig = new THREE.Group();
scene.add(rig);
function dir(color, power, pos, map) {
  const l = new THREE.DirectionalLight(new THREE.Color(...color), power);
  l.position.set(...pos);
  rig.add(l, l.target);
  l.target.position.set(0, 1, 0);
  if (map) {
    l.castShadow = true;
    l.shadow.mapSize.set(map, map);
    Object.assign(l.shadow.camera, { left: -1.9, right: 1.9, top: 1.9, bottom: -1.9, near: 0.5, far: 12 });
    l.shadow.bias = -0.0006;
    l.shadow.normalBias = 0.012;
    l.shadow.radius = 2.2;
  }
  return l;
}
export const key = dir([0.98, 0.96, 0.94], 2.05, [-3.6, 3.6, 2.2], SHADOW),
  moon = dir([0.55, 0.74, 1], 6.4, [3.0, 3.6, -2.6], SHADOW),
  fireRim = dir([1, 0.45, 0.16], 2.2, [-3.4, 1.5, -2.2]),
  low = dir([0.55, 0.7, 1], 0.34, [1.6, 0.5, 3]);
export const braziers = [0, 1, 2, 3].map(() => {
  const l = new THREE.PointLight(new THREE.Color(1, 0.4, 0.11), 0, 9.5, 2);
  scene.add(l);
  return l;
});
export const ember = new THREE.PointLight(new THREE.Color(1, 0.3, 0.07), 0.7, 6, 2),
  blast = new THREE.PointLight(new THREE.Color(1, 0.33, 0.08), 0, 9, 1.6);
export const throneLight = new THREE.PointLight(new THREE.Color(1, 0.42, 0.14), 9, 9, 1.8);
throneLight.position.set(0, 2.5, TZ - 5.3);
scene.add(ember, blast, throneLight);
// 지팡이 불: 그림자를 지워 주는 빛이 아니라 그림자를 만드는 빛
export const torch = new THREE.SpotLight(new THREE.Color(1, 0.4, 0.13), 1.05, 5, 1.12, 0.55, 2);
torch.castShadow = true;
torch.shadow.mapSize.set(SHADOW / 2, SHADOW / 2);
torch.shadow.camera.near = 0.2;
torch.shadow.camera.far = 5;
torch.shadow.bias = -0.0016;
torch.shadow.normalBias = 0.01;
torch.shadow.radius = 2.5;
scene.add(torch, torch.target);
export const flash = { p: 0, d: 5, v: V3() };
/** 한 번 번쩍이는 빛 */
export function flare(at, color, power, decay, vel) {
  blast.position.copy(at);
  tint(blast.color, color);
  flash.p = power;
  flash.d = decay;
  flash.v.copy(vel || V3());
}
export const FIRE = [1, 0.36, 0.09],
  COLD = [0.35, 0.66, 1],
  WITCHFIRE = [0.16, 0.92, 0.3];
/** 불빛마다 원래 색을 적어 두고, 마법의 기운만큼 녹색으로 돌린다 */
export const warm = [
  ...braziers.map((l) => [l.color, [1, 0.4, 0.11]]),
  [ember.color, [1, 0.3, 0.07]],
  [torch.color, [1, 0.4, 0.13]],
  [throneLight.color, [1, 0.42, 0.14]],
  [fireRim.color, [1, 0.45, 0.16]],
];
