// 바닥: 구운 빛 + 인물 그림자 + 비치는 모습 + 내려찍을 때 갈라진 틈의 불빛
import * as THREE from 'three';
import { magicU, WITCH } from './magic.js';
import { stormU, STORM } from './storm.js';
import { mirrorU, MIRROR } from './mirror.js';
import { V3 } from './base.js';

const C = THREE.ShaderChunk;
export const floorU = {
  uHero: { value: V3() },
  uFoe: { value: [V3(0, 0, 1e3), V3(0, 0, 1e3)] },
  uHit: { value: V3() },
  uHitT: { value: 99 },
};
export function floorMaterial(T) {
  const m = new THREE.MeshStandardMaterial({
    map: T.color,
    roughnessMap: T.rough,
    normalMap: T.normal,
    lightMap: T.light,
    lightMapIntensity: Math.PI * 1.0,
    metalness: 0,
    envMapIntensity: 0.55,
  });
  m.normalScale.set(0.9, 0.9);
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, floorU, magicU, stormU, mirrorU);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWp;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWp = (modelMatrix*vec4(transformed, 1.)).xyz;');
    const L = C.lights_fragment_begin,
      k = L.indexOf('#if ( NUM_DIR_LIGHTS > 0 )'),
      a = L.slice(0, k),
      b = L.slice(k).replace(
        /RE_Direct\(\s*directLight[^;]*;/,
        'heroShade = min(heroShade, dot(directLight.color, vec3(1.))/max(dot(directionalLight.color, vec3(1.)), 1e-4));',
      );
    s.fragmentShader = s.fragmentShader
      .replace(
        '#include <common>',
        `#include <common>
      varying vec3 vWp; uniform vec3 uHero, uFoe[2], uHit; uniform float uHitT; float heroShade = 1.; ${WITCH} ${STORM} ${MIRROR}`,
      )
      .replace(
        '#include <roughnessmap_fragment>',
        '#include <roughnessmap_fragment>\nroughnessFactor = max(roughnessFactor, .40);',
      )
      .replace('#include <lights_fragment_begin>', a + b)
      .replace(
        '#include <lights_fragment_end>',
        `#include <lights_fragment_end>
      { float d = distance(vWp.xz, uHero.xz), f0 = distance(vWp.xz, uFoe[0].xz), f1 = distance(vWp.xz, uFoe[1].xz), k = mix(.30, 1., heroShade)*(1.-.5*exp(-d*d*5.))*(1.-uFoe[0].y*.78*exp(-f0*f0*1.25))*(1.-uFoe[1].y*.78*exp(-f1*f1*1.25)); reflectedLight.indirectDiffuse = witch(reflectedLight.indirectDiffuse)*k*dawn(vWp.z); reflectedLight.directDiffuse *= k; reflectedLight.directSpecular *= mix(.5, 1., heroShade); reflectedLight.indirectSpecular *= mix(.4, 1., heroShade); }
      if(uSky.x > .003){ vec3 N = normalize(mix(vec3(0., 1., 0.), inverseTransformDirection(normal, viewMatrix), .55)), R = reflect(normalize(vWp-cameraPosition), N); float s = mix(.15, 1., heroShade);
        reflectedLight.directDiffuse += BRDF_Lambert(diffuseColor.rgb)*SKYC*uSky.x*(95.*uSkyL.y*panes(vWp, uSkyL, .09)*s+1.);
        reflectedLight.directSpecular += SKYC*uSky.x*(.02+.4*pow(1.-max(R.y, 0.), 5.))*1.7*(1.-.8*roughnessFactor)*panes(vWp, R, .7)*s; }
      if(uMirrorK > 0.){ vec3 V = normalize(cameraPosition-vWp), N = inverseTransformDirection(normal, viewMatrix); float near = min(distance(vWp.xz, uHero.xz), min(distance(vWp.xz, uFoe[0].xz), distance(vWp.xz, uFoe[1].xz))); // 발밑은 또렷하고 멀어질수록 번진다
        vec4 m = mirrored(vWp, N.xz, roughnessFactor, clamp(near-.25, 0., 3.)); float a = min(m.a, 1.)*uMirrorK, gloss = 1.-.85*roughnessFactor;
        reflectedLight.indirectSpecular *= 1.-.8*a; reflectedLight.directSpecular *= 1.-.5*a; reflectedLight.directSpecular += m.rgb*uMirrorK*gloss*(.08+1.05*pow(1.-max(V.y, 0.), 5.)); }`,
      )
      .replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
      if(uHitT < 3.5){ vec2 q = vWp.xz-uHit.xz; float r = length(q), an = atan(q.y, q.x), jag = sin(an*7.+sin(an*3.)*2.)*.5+sin(an*13.+r*5.)*.3+sin(an*23.-r*9.)*.2, ray = smoothstep(.16/(1.+r*1.4), 0., abs(fract(an*1.432+jag*.09+sin(r*5.)*.03)-.5)*max(r, .15)), grow = smoothstep(uHitT*9., uHitT*9.-.7, r), fade = exp(-uHitT*1.5)*smoothstep(2.6, .2, r); float wave = exp(-pow((r-uHitT*7.)*2.4, 2.))*exp(-uHitT*4.);
        float dark = 1.-smoothstep(.0, .25, dot(diffuseColor.rgb, vec3(12.))); totalEmissiveRadiance += witch(vec3(1., .30, .05))*(ray*grow*fade*4.6+wave*(.3+dark)*.9+exp(-r*r*16.)*fade*2.6); }`,
      );
  };
  return m;
}
export const planeUV = (x0, x1, z0, z1, fu, fv) => {
  const g = new THREE.BufferGeometry(),
    P = [
      [x0, z1],
      [x1, z1],
      [x1, z0],
      [x0, z0],
    ];
  g.setAttribute(
    'position',
    new THREE.Float32BufferAttribute(
      P.flatMap(([x, z]) => [x, 0, z]),
      3,
    ),
  );
  g.setAttribute(
    'normal',
    new THREE.Float32BufferAttribute(
      P.flatMap(() => [0, 1, 0]),
      3,
    ),
  );
  g.setAttribute(
    'uv',
    new THREE.Float32BufferAttribute(
      P.flatMap((p) => fu(...p)),
      2,
    ),
  );
  g.setAttribute(
    'uv1',
    new THREE.Float32BufferAttribute(
      P.flatMap((p) => fv(...p)),
      2,
    ),
  );
  g.setIndex([0, 1, 2, 0, 2, 3]);
  return g;
};
