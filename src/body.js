// 몸 짓기: 갑옷과 천의 재질을 입히고 뼈대에 묶는다
import * as THREE from 'three';
import { renderer, hero, blends } from './screen.js';
import { V3 } from './base.js';
import { Cloth } from './cloth.js';
import { Cape, capeU } from './cape.js';
import { dress, eyes, partU } from './skin.js';
import { patchSkeleton } from './skeleton.js';

const p1 = V3();
/** H: 풀어 낸 캐릭터 자료, tx: 갑옷과 천의 그림 아홉 장 */
export function buildBody(H, tx) {
  // 인물 재질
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
  const clothOn = (o, k, data, weights) => {
      const b = new Cloth(renderer, o.geometry, data, weights),
        D = { BLENDED: 1, ...(k ? { CAPE: k.toFixed(2) } : {}) },
        on = (s) => Object.assign(s.uniforms, capeU, b.uniforms),
        m = mats.C.clone(),
        d = new THREE.MeshDepthMaterial({ map: mats.C.map, alphaTest: 0.5, side: THREE.DoubleSide });
      blends.push(b);
      m.defines = { ...m.defines, ...D, PARTS: 1 }; // clone은 defines를 옮기지 않는다
      d.defines = D;
      m.onBeforeCompile = on;
      dress(m, 'cloth', { hood: k === 1 });
      d.onBeforeCompile = on;
      o.material = m;
      o.customDepthMaterial = d;
    },
    sway = { 망토: 1, 자락: 0.4, 치마: 0 };
  for (const k in mats) mats[k].defines = { ...mats[k].defines, PARTS: 1 };
  mats['불씨'].onBeforeCompile = (s) => Object.assign(s.uniforms, partU);
  eyes(mats['눈']);
  dress(mats.A, 'metal', { mask: true });
  dress(mats.B, 'metal');
  mats.A.normalScale.set(0.62, 0.62);
  mats.B.normalScale.set(0.62, 0.62);
  dress(mats.C, 'cloth');
  // 뼈대와 몸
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
      o.name = name;
      if (name === '쇠A') {
        const { skinIndex: a, skinWeight: b, position: p } = geometry.attributes,
          h = H.bones.indexOf(bones.HandR),
          st = new Uint8Array(p.count);
        for (let i = 0; i < st.length; i++)
          for (let k = 0; k < 4; k++) if (a.array[i * 4 + k] === h && b.array[i * 4 + k] > 229) st[i] = 1;
        geometry.setAttribute('aSt', new THREE.BufferAttribute(st, 1));
      }
      if (mat === '불씨') emb = o;
      if (cloth) clothOn(o, sway[name], cloth, weights);
      if (name === '망토') cape = new Cape(hero, skeleton, geometry, cloth, weights);
      if (targets) shapes.push([cloth ? weights : o.morphTargetInfluences, from[name]]);
      if (name === '장갑') grip = { w: o.morphTargetInfluences };
      o.castShadow = mat !== '불씨' && mat !== '눈';
      if (o.castShadow) caster.push(o);
      o.receiveShadow = true;
      o.frustumCulled = false;
      o.bind(skeleton, new THREE.Matrix4());
      sk.push(o);
      body.add(o);
    }
  }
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
    ...{ bones, skeleton, sk, shapes, caster, grip, cape },
    ...{ eye: mats['눈'], ember: mats['불씨'], emberMesh: emb },
    // 오른손 뼈에서 본 지팡이의 끝, 궤적이 시작하는 자리, 바닥을 짚는 끝
    ...{ tipL, midL: tipL.clone().lerp(far, 0.26), endL: far },
    headInv: S0.boneInverses[S0.bones.indexOf(bones['Head'])],
  };
}
