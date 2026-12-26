// 불꽃: 위로 찢어지며 올라가는 불. 늘 카메라를 본다
import * as THREE from 'three';
import { magicU, WITCH } from './magic.js';

export const flameU = { uT: { value: 0 }, ...magicU };
export const flameMat = new THREE.ShaderMaterial({
  uniforms: flameU,
  transparent: true,
  depthWrite: false,
  blending: THREE.AdditiveBlending,
  vertexShader: `uniform float uMg; uniform vec4 uDawn; varying vec2 vUv; varying float vS; varying float vF; void main(){ vUv = uv; vec4 c = modelMatrix*instanceMatrix*vec4(0., 0., 0., 1.); float on = smoothstep(uDawn.x-1.5, uDawn.x+1.5, c.z)*smoothstep(uDawn.w-1.5, uDawn.w+1.5, abs(c.z-uDawn.z)); vS = c.z*1.7+c.x; vec3 r = normalize(cross(vec3(0., 1., 0.), cameraPosition-c.xyz)); vec4 w = vec4(c.xyz+r*position.x*(.95+.25*uMg)+vec3(0., position.y*(1.15+.75*uMg)*on*(1.+.9*on*(1.-on)), 0.), 1.); vF = on*uDawn.y*exp(-pow(distance(w.xyz, cameraPosition)*.045, 2.)); gl_Position = projectionMatrix*viewMatrix*w; }`,
  fragmentShader: `${WITCH} uniform float uT; varying vec2 vUv; varying float vS, vF; float h(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1)))*43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1, 0)), f.x), mix(h(i+vec2(0, 1)), h(i+vec2(1, 1)), f.x), f.y); } float fb(vec2 p){ return n(p)*.55+n(p*2.1+3.)*.28+n(p*4.3+7.)*.17; }
  void main(){ vec2 p = vec2((vUv.x-.5)*2., vUv.y); float t = uT*1.6+vS; p.x += (fb(vec2(p.x*1.5+vS, p.y*2.4-t*1.7))-.5)*.85*p.y; float w = mix(.72, .05, pow(p.y, .75)), b = 1.-smoothstep(w*.25, w, abs(p.x)), e = fb(vec2(p.x*3.4+vS*2., p.y*2.6-t*2.6)), k = b*smoothstep(p.y*1.0-.04, p.y*1.0+.30, e+.16*b)*smoothstep(0., .1, p.y); float e2 = fb(vec2(p.x*7.+vS, p.y*5.2-t*4.2)); vec3 c = mix(vec3(.95, .075, .006), vec3(1., .33, .05), smoothstep(.30, 1., k*(.55+.9*e2))); gl_FragColor = vec4(witch(c)*k*k*(.45+1.5*e2)*(2.1+.9*uMg)*vF, 1.); }`,
});
