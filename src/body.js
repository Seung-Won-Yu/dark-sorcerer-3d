// 몸 짓기: 갑옷과 천의 재질을 입히고 뼈대에 묶는다
import * as THREE from 'three';
import { renderer, hero, blends } from './screen.js';
import { V3 } from './base.js';
import { Cloth } from './cloth.js';
import { Cape, capeU } from './cape.js';
import { dress, eyes, partU } from './skin.js';
import { patchSkeleton } from './skeleton.js';
import { triangle } from './warm.js';

const p1 = V3();
const SWAY = { 망토: 1, 자락: 0.4, 치마: 0 }; // 움직임에 따라 흔들리는 정도
/** 인물 재질. tx: 갑옷과 천의 그림 아홉 장 */
export function wardrobe(tx) {
  const mats = {};
  ['A', 'B', 'C'].forEach((k, i) => {
    const [map, orm, normalMap] = tx.slice(i * 3, i * 3 + 3);
    mats[k] = new THREE.MeshStandardMaterial({
      map,
      aoMap: orm,
      roughnessMap: orm,
      metalnessMap: k === 'C' ? null : orm,
      metalness: k === 'C' ? 0 : 1,
      roughness: 1,
      normalMap,
      aoMapIntensity: 0.8,
    });
  });
  Object.assign(mats.C, { alphaTest: 0.5, side: THREE.DoubleSide, shadowSide: THREE.DoubleSide });
  mats['눈'] = new THREE.MeshStandardMaterial({
    color: 0,
    emissive: new THREE.Color(1, 0.085, 0.004),
    emissiveIntensity: 1.5,
  });
  mats['불씨'] = new THREE.MeshStandardMaterial({
    color: 0x120804,
    emissive: new THREE.Color(1, 0.26, 0.05),
    emissiveIntensity: 7,
  });
  for (const k in mats) mats[k].defines = { ...mats[k].defines, PARTS: 1 };
  mats['불씨'].onBeforeCompile = (s) => Object.assign(s.uniforms, partU);
  eyes(mats['눈']);
  dress(mats.A, 'metal', { mask: true });
  dress(mats.B, 'metal');
  mats.A.normalScale.set(0.62, 0.62);
  mats.B.normalScale.set(0.62, 0.62);
  dress(mats.C, 'cloth');
  // 흔들리는 천은 그림자 재질도 같은 계산을 읽어야 한다
  const wear = {};
  for (const [name, k] of Object.entries(SWAY)) {
    const uniforms = { uDP: { value: null }, uDN: { value: null } },
      D = { BLENDED: 1, ...(k ? { CAPE: k.toFixed(2) } : {}) },
      on = (s) => Object.assign(s.uniforms, capeU, uniforms),
      material = mats.C.clone(),
      shadow = new THREE.MeshDepthMaterial({ map: mats.C.map, alphaTest: 0.5, side: THREE.DoubleSide });
    material.defines = { ...material.defines, ...D, PARTS: 1 }; // clone은 defines를 옮기지 않는다
    shadow.defines = D;
    material.onBeforeCompile = on;
    dress(material, 'cloth', { hood: k === 1 });
    shadow.onBeforeCompile = on;
    wear[name] = { uniforms, material, shadow };
  }
  return { mats, wear };
}
const shade = (o, name, mat) => {
  o.name = name;
  o.castShadow = mat !== '불씨' && mat !== '눈';
  o.receiveShadow = true;
  o.frustumCulled = false;
};
/** 자료를 받는 동안 재질을 미리 준비할 대역. 점을 적는 방식과 모양의 수가 pack.js가 푸는 것과 같아야 준비한 것을 그대로 쓴다 */
export function bodyDoubles({ mats, wear }) {
  const group = new THREE.Group(),
    skeleton = new THREE.Skeleton([new THREE.Bone()]);
  for (const [name, mat, targets, own] of [
    ['쇠A', 'A', 0, 'aSt'],
    ['쇠A', '눈', 0, 'aSt'],
    ['쇠A', '불씨', 0, 'aSt'],
    ['쇠B', 'B'],
    ['부츠', 'B', 4],
    ['장갑', 'B', 2],
    ['천C', 'C'],
    ...Object.keys(wear).map((n) => [n, n, 0, 'aWeld']),
  ]) {
    const g = triangle({
      ...{ position: [Float32Array, 3], tangent: [Int8Array, 4, true], uv: [Uint16Array, 2, true] },
      ...{ skinIndex: [Uint8Array, 4], skinWeight: [Uint8Array, 4, true], aPart: [Uint8Array, 1] },
      ...(own && { [own]: [own === 'aSt' ? Uint8Array : Float32Array, 1] }),
    });
    g.setAttribute('normal', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(new Int8Array(12), 4), 3, 0, true));
    if (targets) {
      g.morphTargetsRelative = true;
      for (const k of ['position', 'normal'])
        g.morphAttributes[k] = Array.from({ length: targets }, () => new THREE.Float32BufferAttribute(9, 3));
    }
    const o = new THREE.SkinnedMesh(g, wear[name]?.material ?? mats[mat]);
    if (wear[name]) o.customDepthMaterial = wear[name].shadow;
    shade(o, name, mat);
    o.bind(skeleton, new THREE.Matrix4());
    group.add(o);
  }
  return group;
}
/** H: 풀어 낸 캐릭터 자료 */
export function buildBody(H, { mats, wear }) {
  const cloths = {};
  const body = new THREE.Group();
  body.add(H.bones[0]);
  body.updateMatrixWorld(true);
  const skeleton = new THREE.Skeleton(H.bones),
    sk = [],
    from = {};
  const bones = Object.fromEntries(H.bones.map((b) => [b.name, b]));
  let at = 0;
  for (const n of H.order) {
    from[n] = at;
    at += H.meshes.find((m) => m.name === n).targets;
  }
  from['자락'] = from['치마']; // 치마와 자락은 같은 세기로 움직인다
  const shapes = [],
    caster = [];
  let emb, grip, cape;
  for (const { name, parts, cloth, targets } of H.meshes) {
    const weights = targets && (cloth ? new Float32Array(targets) : null);
    for (const { mat, geometry } of parts) {
      const o = new THREE.SkinnedMesh(geometry, mats[mat]);
      shade(o, name, mat);
      if (name === '쇠A') {
        const { skinIndex: a, skinWeight: b, position: p } = geometry.attributes,
          h = H.bones.indexOf(bones.HandR),
          st = new Uint8Array(p.count);
        for (let i = 0; i < st.length; i++)
          for (let k = 0; k < 4; k++) if (a.array[i * 4 + k] === h && b.array[i * 4 + k] > 229) st[i] = 1;
        geometry.setAttribute('aSt', new THREE.BufferAttribute(st, 1));
      }
      if (mat === '불씨') emb = o;
      if (cloth) {
        const { material, shadow, uniforms } = wear[name];
        Object.assign(o, { material, customDepthMaterial: shadow });
        blends.push((cloths[name] = new Cloth(renderer, geometry, cloth, weights, uniforms)));
      }
      if (name === '망토') cape = new Cape(hero, skeleton, geometry, cloth, weights);
      if (targets) shapes.push([cloth ? weights : o.morphTargetInfluences, from[name], cloth?.have ?? targets]);
      if (name === '장갑') grip = { w: o.morphTargetInfluences };
      if (o.castShadow) caster.push(o);
      o.bind(skeleton, new THREE.Matrix4());
      sk.push(o);
      body.add(o);
    }
  }
  body.visible = false; // 다 갖춰지면 main.js가 보인다
  hero.add(body);
  hero.updateMatrixWorld(true);
  patchSkeleton(skeleton, sk[0]);
  // 지팡이 끝: 불씨가 있는 자리를 오른손 뼈 기준으로 적어 둔다
  const S0 = emb.skeleton,
    hi = S0.bones.indexOf(bones['HandR']),
    P = emb.geometry.attributes.position,
    box = new THREE.Box3(),
    ix = emb.geometry.index;
  for (let i = 0; i < ix.count; i++) box.expandByPoint(p1.fromBufferAttribute(P, ix.getX(i)));
  const tipL = box.getCenter(V3()).applyMatrix4(S0.boneInverses[hi]);
  const inA = sk.find((o) => o.geometry.attributes.position === P && o !== emb && o.material === mats.A),
    far = V3();
  let fd = 0;
  const sIdx = inA.geometry.attributes.skinIndex,
    sW = inA.geometry.attributes.skinWeight;
  for (let i = 0; i < P.count; i += 3)
    if (sIdx.getX(i) === hi && sW.getX(i) > 0.95) {
      p1.fromBufferAttribute(P, i).applyMatrix4(S0.boneInverses[hi]);
      const d = p1.distanceTo(tipL);
      if (d > fd) {
        fd = d;
        far.copy(p1);
      }
    }
  return {
    ...{ body, bones, skeleton, sk, shapes, caster, grip, cape },
    /** 나중에 온 천 모양 하나를 옷과 망토 매듭에 채운다 */
    fill(name, k) {
      cloths[name].fill(k);
      if (name === '망토') cape.learn(k);
    },
    ...{ eye: mats['눈'], ember: mats['불씨'], emberMesh: emb },
    // 오른손 뼈에서 본 지팡이의 끝, 궤적이 시작하는 자리, 바닥을 짚는 끝
    ...{ tipL, midL: tipL.clone().lerp(far, 0.26), endL: far },
    headInv: S0.boneInverses[S0.bones.indexOf(bones['Head'])],
  };
}
