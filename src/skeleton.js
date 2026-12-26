// 관절: Blender의 '부피 유지'와 같은 이중 사원수로 바꿔 끼운다
import * as THREE from 'three';
import { patchChunks } from './cloth.js';
import { V3 } from './base.js';

const C = THREE.ShaderChunk;
C.skinning_pars_vertex = `
#ifdef USE_SKINNING
#ifdef PARTS
attribute float aPart; uniform vec3 uOff[16]; uniform float uEx; uniform int uHide;
#endif
uniform mat4 bindMatrix; uniform mat4 bindMatrixInverse; uniform highp sampler2D boneTexture; vec4 dqR, dqD;
void boneDQ(const in float i, out vec4 r, out vec4 d){ int s = textureSize(boneTexture, 0).x, j = int(i)*4; ivec2 q = ivec2(j % s, j/s); r = texelFetch(boneTexture, q, 0); d = texelFetch(boneTexture, q+ivec2(1, 0), 0); }
vec3 dqRot(vec3 v){ return v+2.*cross(dqR.xyz, cross(dqR.xyz, v)+dqR.w*v); }
#endif
#ifdef CAPE
uniform vec4 uSway; uniform vec2 uWind;
vec3 sway(vec3 p){ float h = smoothstep(1.55, .12, p.y)*CAPE, h2 = h*h, a = uSway.x*h; mat2 m = mat2(cos(a), -sin(a), sin(a), cos(a)); p.xz = m*p.xz; p.z -= uSway.y*h2; p.x += uSway.z*h2;
  float w = uWind.y*h2; p.z += w*(sin(p.x*7.+uWind.x*3.1)*.5+sin(p.y*5.-uWind.x*4.3+p.x*3.)*.5); p.x += w*.4*sin(p.y*6.+uWind.x*2.3); p.y = max(p.y, .012); return p; }
#endif`;
C.skinbase_vertex = `
#ifdef USE_SKINNING
{ vec4 r0, d0, r, d; boneDQ(skinIndex.x, r0, d0); dqR = r0*skinWeight.x; dqD = d0*skinWeight.x; float s;
  boneDQ(skinIndex.y, r, d); s = dot(r0, r) < 0. ? -skinWeight.y : skinWeight.y; dqR += r*s; dqD += d*s;
  boneDQ(skinIndex.z, r, d); s = dot(r0, r) < 0. ? -skinWeight.z : skinWeight.z; dqR += r*s; dqD += d*s;
  boneDQ(skinIndex.w, r, d); s = dot(r0, r) < 0. ? -skinWeight.w : skinWeight.w; dqR += r*s; dqD += d*s; float l = 1./length(dqR); dqR *= l; dqD *= l; }
#endif`;
C.skinnormal_vertex = `
#ifdef USE_SKINNING
objectNormal = dqRot(objectNormal);
#ifdef USE_TANGENT
objectTangent = dqRot(objectTangent);
#endif
#endif`;
C.skinning_vertex = `
#ifdef USE_SKINNING
#ifdef PARTS
if(uEx > 0.){ vec3 o = uOff[int(aPart)]; o.x *= sign(position.x); transformed += o*uEx; }
#endif
transformed = dqRot(transformed)+2.*(dqR.w*dqD.xyz-dqD.w*dqR.xyz+cross(dqR.xyz, dqD.xyz));
#ifdef CAPE
transformed = sway(transformed);
#endif
#ifdef PARTS
if(((uHide >> int(aPart)) & 1) == 1) transformed = vec3(0., -60., 0.);
#endif
#endif`;
patchChunks(C);
export function patchSkeleton(sk, root) {
  const inv = new THREE.Matrix4(),
    m = new THREE.Matrix4(),
    t = V3(),
    q = new THREE.Quaternion(),
    s = V3();
  sk.update = function () {
    inv.copy(root.matrixWorld).invert();
    for (let i = 0; i < this.bones.length; i++) {
      m.multiplyMatrices(inv, this.bones[i].matrixWorld).multiply(this.boneInverses[i]).decompose(t, q, s);
      const a = this.boneMatrices,
        o = i * 16;
      a[o] = q.x;
      a[o + 1] = q.y;
      a[o + 2] = q.z;
      a[o + 3] = q.w;
      a[o + 4] = 0.5 * (t.x * q.w + t.y * q.z - t.z * q.y);
      a[o + 5] = 0.5 * (-t.x * q.z + t.y * q.w + t.z * q.x);
      a[o + 6] = 0.5 * (t.x * q.y - t.y * q.x + t.z * q.w);
      a[o + 7] = 0.5 * (-t.x * q.x - t.y * q.y - t.z * q.z);
    }
    if (this.boneTexture) this.boneTexture.needsUpdate = true;
  };
}
