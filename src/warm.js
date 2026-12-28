// 그래픽 준비: 처음 쓰는 재질은 만드는 데만 몇 초가 걸린다. 자료를 받는 동안 미리 만들고 한 번씩 그려 보아 그 기다림을 숨긴다.
// 아직 오지 않은 형태는 같은 방식으로 적힌 삼각형 하나(대역)로 대신한다
import * as THREE from 'three';
import { breathe } from './base.js';

const nap = () => (document.hidden ? breathe() : new Promise((r) => setTimeout(r, 4)));
/** f가 그리는 것을 그리지 않고, 거기 쓰이는 프로그램만 한꺼번에 만들기 시작한다. (lib/의 three.js r188 내부 순서에 맞췄다) */
function dry(renderer, f, skip) {
  const { render } = renderer;
  renderer.render = (s, c) => s !== skip && renderer.compile(s, c);
  try {
    f();
  } finally {
    renderer.render = render;
    renderer.setRenderTarget(null);
  }
}
/** 그림자용 프로그램. 그림자는 빛의 수만 알고 안개와 반사 배경은 모르는 채로 그린다 */
function dryShadows(renderer, scene, camera) {
  const { renderBufferDirect } = renderer,
    bare = new THREE.Scene(),
    lights = [];
  bare.traverseVisible = (f) => scene.traverseVisible(f);
  renderer.renderBufferDirect = (c, _, geometry, material, object) => {
    const one = Object.create(object, { material: { value: material }, geometry: { value: geometry } });
    renderer.compile({ traverse: (f) => f(one), traverseVisible() {} }, c, bare);
  };
  scene.traverseVisible((o) => o.isLight && o.castShadow && lights.push(o));
  try {
    renderer.shadowMap.needsUpdate = true;
    renderer.shadowMap.render(lights, scene, camera);
  } finally {
    renderer.renderBufferDirect = renderBufferDirect;
    renderer.setRenderTarget(null);
  }
}
/** 만들기 시작한 것이 끝날 때까지 기다린다. 쓰일 자리도 미리 물어 두어 그리는 도중에 멎지 않게 한다 */
async function prepared(programs) {
  while (!programs.every((p) => p.isReady())) await nap();
  for (const p of programs) {
    p.getUniforms();
    p.getAttributes();
  }
}
/** 그래픽카드가 지금까지 시킨 것을 다 그릴 때까지 화면을 막지 않고 기다린다 */
export async function settled(renderer) {
  const gl = renderer.getContext(),
    done = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
  if (!done) return;
  gl.flush();
  while (gl.getSyncParameter(done, gl.SYNC_STATUS) !== gl.SIGNALED && !gl.isContextLost()) await nap();
  gl.deleteSync(done);
}
/** 대역으로 쓸 삼각형 하나. list: 값마다 [배열 종류, 점마다의 개수, 0~1로 읽는지] */
export function triangle(list) {
  const g = new THREE.BufferGeometry();
  for (const [k, [Type, size, norm]] of Object.entries(list))
    g.setAttribute(k, new THREE.BufferAttribute(new Type(size * 3), size, norm));
  return g.setIndex([0, 1, 2]);
}
/** 장면에 있는 것을 숨긴 것까지 하나씩 그려 본다. sky는 반사 배경, step은 끝난 만큼(0~1)을 받는다.
 * 나머지는 층(layers)으로 가린다. visible을 끄면 그 안에 달린 빛까지 꺼져 재질을 모두 다시 만들게 된다 */
export async function rehearse(renderer, scene, camera, draw, sky, step) {
  const all = [];
  scene.traverse((o) => (o.isMesh || o.isPoints || o.isLine) && all.push(o));
  /** only만(없으면 모두) 보이게 하고 run을 부른 뒤 되돌린다 */
  const once = (run, only) => {
    const was = all.map((o) => [o, o.visible, o.frustumCulled, o.layers.mask]);
    for (const o of all) {
      o.visible = true;
      o.frustumCulled = false;
      if (only && o !== only) o.layers.mask = 0;
    }
    run();
    for (const [o, visible, frustumCulled, mask] of was) {
      Object.assign(o, { visible, frustumCulled });
      o.layers.mask = mask;
    }
  };
  // 화면 전체에 거는 효과는 무엇을 그리든 쓰이므로 가장 먼저, 그림자를 드리우는 것은 맨 나중에
  const made = renderer.info.programs;
  dry(renderer, draw, scene);
  const first = [...made];
  once(() => {
    dry(renderer, draw);
    dryShadows(renderer, scene, camera);
  });
  await prepared(first);
  all.sort((a, b) => a.castShadow - b.castShadow);
  for (let i = 0; i < all.length; i++) {
    const o = all[i];
    await prepared(o.castShadow ? made : [...renderer.properties.get(o.material).programs.values()]);
    once(draw, o);
    await settled(renderer);
    step((i + 1) / (all.length + 1));
  }
  sky.try();
  await settled(renderer);
}
/** 반사 배경. 진짜 그림이 오기 전에 같은 크기의 빈 그림으로 자리를 만들어 두고 fill로 채운다 */
export function reflections(renderer, width, height) {
  const pm = new THREE.PMREMGenerator(renderer),
    blank = new THREE.DataTexture(new Uint16Array(width * height * 4), width, height, THREE.RGBAFormat, THREE.HalfFloatType);
  blank.mapping = THREE.EquirectangularReflectionMapping;
  blank.minFilter = blank.magFilter = THREE.LinearFilter;
  blank.needsUpdate = true;
  let target;
  dry(renderer, () => (target = pm.fromEquirectangular(blank)));
  return {
    texture: target.texture,
    /** 한 번 만들어 본다 */
    try() {
      pm.fromEquirectangular(blank, target);
      blank.dispose();
    },
    fill(env) {
      pm.fromEquirectangular(env, target);
      pm.dispose();
      env.dispose();
    },
  };
}
/** 첫 화면(index.html)이 실제로 보일 때까지. 그 전에 준비를 시작하면 그래픽카드가 바빠져 첫 화면이 0.4초쯤 늦게 뜬다 */
export const painted = () =>
  new Promise((ok) => {
    if (document.hidden) return ok(); // 가려진 창은 그리지 않는다
    setTimeout(ok, 400);
    try {
      new PerformanceObserver((_, me) => {
        me.disconnect();
        ok();
      }).observe({ type: 'paint', buffered: true });
    } catch {
      ok();
    }
  });
