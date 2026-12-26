// 화면: 그리는 도구와 화각, 느린 기기에서 해상도를 낮추는 일
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { Mirror } from './mirror.js';
import { $, lerp } from './base.js';

export const FOG = [0.0135, 0.0205, 0.0275];
/** 지금 화면. tick이 있으면 조작 대신 그 화면이 매 프레임을 맡는다(views.js) */
export const view = { name: 'play', still: false, tick: null, near: 1.4, key: null, fov: 38 };
export const renderer = new THREE.WebGLRenderer({ canvas: $('c'), antialias: false, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 1;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
export const scene = new THREE.Scene();
scene.background = new THREE.Color(...FOG);
scene.fog = new THREE.FogExp2(new THREE.Color(...FOG), 0.045);
export const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 90),
  hero = new THREE.Group(); // 인물이 서 있는 자리와 방향
scene.add(hero);
export const composer = new EffectComposer(
  renderer,
  new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }),
);
export const mirror = new Mirror(renderer, scene);
export const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.13, 0.3, 1.7);
{
  const f = bloom.setSize.bind(bloom);
  bloom.setSize = (w, h) => f(Math.round(w / 2), Math.round(h / 2));
}
export const film = new ShaderPass({
  uniforms: { tDiffuse: { value: null }, uT: { value: 0 }, uHit: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
  fragmentShader: `uniform sampler2D tDiffuse; uniform float uT, uHit; varying vec2 vUv; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)))*43758.5453); }
  void main(){ vec2 d = vUv-.5; vec3 c = texture2D(tDiffuse, vUv).rgb; c = mix(c, c*c*(3.-2.*c), .38); c *= 1.-dot(d, d)*.95; c += (h(gl_FragCoord.xy+fract(uT)*97.)-.5)*.022; gl_FragColor = vec4(c, 1.); }`,
});
composer.addPass(new RenderPass(scene, camera));
composer.addPass(bloom);
composer.addPass(new OutputPass());
composer.addPass(film);
let ratio = Math.min(devicePixelRatio, 1.5);
/** 그림판의 크기. k는 화면 한 칸에 그릴 점의 수 */
export function sizeTo(w, h, k = 1) {
  renderer.setPixelRatio(k);
  renderer.setSize(w, h, false);
  composer.setPixelRatio(k);
  composer.setSize(w, h);
  mirror.resize(w * k, h * k);
}
export function resize(snap = true) {
  const w = innerWidth,
    h = innerHeight;
  sizeTo(w, h, ratio);
  camera.aspect = w / h;
  if (snap) lensTo(0);
  else lens();
}
addEventListener('resize', () => resize());
/** 화각과 인물이 놓일 자리. 값을 안 주면 지금 값을 다시 적는다 */
const L_ = { fov: 38, x: 0, y: 0 };
export function lens(fov = L_.fov, x = L_.x, y = L_.y) {
  Object.assign(L_, { fov, x, y });
  camera.fov = fov;
  camera.setViewOffset(innerWidth, innerHeight, x, y, innerWidth, innerHeight);
  camera.updateProjectionMatrix();
}
/** 화면마다 정해 둔 화각으로 dt초만큼 다가간다. 0이면 바로 맞춘다 */
export function lensTo(dt) {
  const w = innerWidth,
    h = innerHeight,
    fov = w < h ? view.fov * 1.26 : view.fov,
    [x, y] = view.shift?.(w, h) ?? (w > h * 1.1 ? [w * 0.045, 0] : [0, h * 0.05]), // 단추와 목록이 가리지 않는 자리로 인물을 옮긴다
    far = Math.abs(L_.fov - fov) + Math.abs(L_.x - x) + Math.abs(L_.y - y);
  if (dt && !far) return;
  const k = dt && far > 0.05 ? 1 - Math.exp(-3.5 * dt) : 1;
  lens(lerp(L_.fov, fov, k), lerp(L_.x, x, k), lerp(L_.y, y, k));
}

/** 자세를 섞어 만드는 천. 그리기 직전에 한 번씩 계산한다 */
export const blends = [],
  blendCloth = () => {
    const a = renderer.shadowMap.autoUpdate;
    renderer.shadowMap.autoUpdate = false;
    for (const b of blends) b.run();
    renderer.shadowMap.autoUpdate = a;
  };
export function draw(dt) {
  blendCloth();
  mirror.render(camera, dt ?? 1, view.name !== 'model');
  composer.render(dt);
}
export const perf = { n: 0, t: 0, fps: 0 };
// 느린 화면이 이어지면 해상도를 낮추고, 여유가 이어지면 되돌린다. 한두 번 끊긴 것은 가운데 값으로 걸러 낸다
const MAXR = ratio,
  Q_ = { ms: [], slow: 0, good: 0, wait: 4 };
export function quality(raw) {
  if (document.hidden || raw > 1000) {
    Q_.ms.length = 0;
    return;
  }
  Q_.ms.push(raw);
  if (Q_.ms.length < 75) return;
  const m = Q_.ms.sort((a, b) => a - b)[37];
  Q_.ms = [];
  perf.fps = 1000 / m;
  if (m > 19.2) {
    Q_.good = 0;
    if (++Q_.slow < 2 || (!mirror.on && ratio <= 0.76)) return;
    if (Q_.up) Q_.wait = Math.min(Q_.wait * 3, 60);
    Q_.up = false;
    Q_.slow = 0;
    if (mirror.on) return void (mirror.on = false); // 가장 먼저 바닥 반사를 끈다
    ratio = Math.max(0.75, ratio * 0.84);
    resize(false);
  } else {
    Q_.slow = 0;
    const full = ratio >= MAXR - 0.01;
    if (++Q_.good < Q_.wait || (full && mirror.on)) return;
    Q_.good = 0;
    Q_.up = true;
    if (full) return void (mirror.on = true);
    ratio = Math.min(MAXR, ratio / 0.84);
    resize(false);
  }
}
/** 화면 한 칸에 그리는 점의 수 */
export const pixels = () => ratio;
export function setPixels(r) {
  ratio = r;
  resize();
}
