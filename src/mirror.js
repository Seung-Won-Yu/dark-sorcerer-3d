// 바닥에 비치는 인물과 불빛: 움직이는 것만 바닥 아래로 뒤집은 카메라로 작게 한 번 더 그려, 돌바닥이 읽어 간다
import * as THREE from 'three';

const LAYER = 1,
  WIDE = 640; // 번지게 읽으므로 크게 그릴 까닭이 없다

export const mirrorU = {
  uMirror: { value: null },
  uMirrorAt: { value: new THREE.Matrix4() },
  uMirrorK: { value: 0 },
};
/** 돌바닥의 한 점이 받는 반사. far: 비치는 것까지의 거리. 멀리 있는 것(인물의 위쪽)일수록 세로로 길게 번진다 */
export const MIRROR = `uniform sampler2D uMirror; uniform mat4 uMirrorAt; uniform float uMirrorK;
  vec4 mirrored(vec3 p, vec2 lean, float rough, float far){
    vec4 q = uMirrorAt*vec4(p, 1.); vec2 at = q.xy/q.w+lean*(.012+.02*far);
    float spread = (.006+.034*far)*(.4+rough), jit = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233)))*43758.5453)-.5, lod = clamp(log2(spread*180.), 0., 4.), w = 0.; vec4 c = vec4(0.);
    for(int i = -3; i <= 3; i++){ float x = (float(i)+jit)/3., g = exp(-x*x*1.6); c += textureLod(uMirror, at+vec2(jit*spread*.12, x*spread), lod)*g; w += g; }
    return c/w; }`;

export class Mirror {
  constructor(renderer, scene) {
    Object.assign(this, { renderer, scene, on: true });
    this.target = new THREE.WebGLRenderTarget(4, 4, {
      type: THREE.HalfFloatType,
      samples: 4, // 본 화면(screen.js)과 같아야 재질을 한 벌만 준비한다
      generateMipmaps: true,
      minFilter: THREE.LinearMipmapLinearFilter,
    });
    mirrorU.uMirror.value = this.target.texture;
    this.camera = new THREE.PerspectiveCamera();
    this.camera.matrixAutoUpdate = false;
    this.camera.layers.set(LAYER);
    this.bias = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);
  }
  /** 바닥에 비칠 것들. 빛도 함께 넣어야 같은 재질로 그려진다 */
  add(...list) {
    for (const o of list) o.traverse((x) => x.layers.enable(LAYER));
    this.scene.traverse((x) => x.isLight && x.layers.enable(LAYER));
  }
  resize(w, h) {
    const k = Math.min(1, WIDE / Math.max(w, h));
    this.target.setSize(Math.max(4, Math.round(w * k)), Math.max(4, Math.round(h * k)));
  }
  /** 바닥(높이 0)을 사이에 두고 뒤집은 자리에서 그린다 */
  render(camera, dt, wanted) {
    const k = mirrorU.uMirrorK,
      { renderer, scene, camera: c, target } = this;
    k.value = THREE.MathUtils.damp(k.value, this.on && wanted ? 1 : 0, 4, dt);
    if (k.value < 0.004) return void (k.value = 0);
    camera.updateMatrixWorld();
    const m = camera.matrixWorld.elements;
    c.matrix.set(-m[0], m[4], m[8], m[12], m[1], -m[5], -m[9], -m[13], -m[2], m[6], m[10], m[14], 0, 0, 0, 1);
    c.updateMatrixWorld(true);
    c.projectionMatrix.copy(camera.projectionMatrix);
    c.projectionMatrix.elements[8] *= -1; // 좌우가 뒤집히므로 옆으로 민 만큼도 뒤집는다
    c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    mirrorU.uMirrorAt.value.multiplyMatrices(this.bias, c.projectionMatrix).multiply(c.matrixWorldInverse);
    const back = scene.background,
      alpha = renderer.getClearAlpha(),
      { autoUpdate } = renderer.shadowMap;
    scene.background = null;
    renderer.setClearAlpha(0);
    renderer.shadowMap.autoUpdate = false; // 그림자는 본 화면을 그릴 때 한 번만
    renderer.setRenderTarget(target);
    renderer.render(scene, c);
    renderer.setRenderTarget(null);
    renderer.shadowMap.autoUpdate = autoUpdate;
    renderer.setClearAlpha(alpha);
    scene.background = back;
  }
}
