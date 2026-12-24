// 창밖의 폭풍: 흐르는 구름, 번개 줄기, 창 모양으로 드는 빛, 뒤늦게 오는 천둥
import * as THREE from 'three';

const { damp, clamp } = THREE.MathUtils,
  rnd = (a, b) => a + Math.random() * (b - a),
  pickOf = (a) => a[Math.floor(Math.random() * a.length)];
const END = -32.08; // 왕좌 뒤 큰 창이 있는 z

/** uSky: [번쩍이는 밝기, 번개가 친 쪽의 방위각, 줄기 모양의 씨앗, 줄기의 밝기], uSkyL: 창으로 드는 빛이 오는 쪽, uSkyT: 구름이 흐른 시간 */
export const stormU = {
  uSky: { value: new THREE.Vector4(0, 0, 0, 0) },
  uSkyL: { value: new THREE.Vector3(0.6, 0.55, -0.6).normalize() },
  uSkyT: { value: 0 },
};
/** panes(p, d, s): p에서 d 쪽을 보면 창이 보이는가(0~1). s는 가장자리가 번지는 폭. 기둥에 가리는 것까지 본다 */
export const STORM = `uniform vec4 uSky; uniform vec3 uSkyL; const vec3 SKYC = vec3(.66, .80, 1.);
  float lancet(float x, float y, float h, float y0, float base, float c, float s){ float r = y < y0 ? x-h : length(vec2(x+c*h, y-y0))-h*(1.+c); return smoothstep(s, -s, r)*smoothstep(base-s, base+s, y); }
  float panes(vec3 p, vec3 d, float s){
    if(d.y < .02) return 0.;
    float sx = d.x < 0. ? -1. : 1., tx = (8.34*sx-p.x)/(abs(d.x) < 1e-3 ? 1e-3*sx : d.x), tz = d.z < -1e-3 ? (${END.toFixed(2)}-p.z)/d.z : 1e4, m;
    if(tx < tz){ vec3 h = p+d*tx; m = lancet(abs(mod(h.z, 5.)-2.5), h.y, .78, 6., 2.4, .9, s); }
    else { vec3 h = p+d*tz; m = max(lancet(abs(abs(h.x)-1.42), h.y, 1.16, 7.6, 2.2, .8, s), smoothstep(s, -s, length(vec2(h.x, h.y-10.55))-1.3)); }
    float w = abs(d.x)/max(length(d.xz), 1e-3);
    for(float i = -1.; i < 2.; i += 2.){ float t = (4.5*i-p.x)/(abs(d.x) < 1e-3 ? 1e-3*sx : d.x), z = p.z+d.z*t; if(t > .7 && t < min(tx, tz)) m *= smoothstep(.62-s*.5, .74+s*.5, abs(z-floor(z/5.+.5)*5.)*w); }
    return m;
  }`;
const SKY = `uniform vec4 uSky; uniform float uSkyT; varying vec3 vPw;
  float sh(float n){ return fract(sin(n*127.1)*43758.5453); }
  float sh2(vec2 p){ return fract(sin(dot(p, vec2(41.3, 289.1)))*43758.5453); }
  float sn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(sh2(i), sh2(i+vec2(1, 0)), f.x), mix(sh2(i+vec2(0, 1)), sh2(i+vec2(1, 1)), f.x), f.y); }
  float zig(float x, float s){ float i = floor(x); return mix(sh(i+s), sh(i+1.+s), x-i)-.5; }
  float path(float h, float s){ return zig(h*4.3, s)*.14+zig(h*13., s+7.)*.05+zig(h*37., s+19.)*.026+zig(h*97., s+31.)*.009; }
  float line(float d, float w){ return smoothstep(w*1.6, w*.4, d)+.0011/(d+.004)*exp(-d*26.); }
  /** 줄기 하나와 가지 넷. q: [번개가 친 쪽에서 벗어난 각, 높이] */
  float bolt(vec2 q, float s, float w){ float o = path(.3, s), k = line(abs(q.x-path(q.y, s)+o), w);
    for(float i = 0.; i < 4.; i++){ float hb = .16+.5*sh(s+i*3.1), u = hb-q.y; if(u < 0.) continue; float x = path(hb, s)-o+(sh(s+i*5.3+1.) < .5 ? -1. : 1.)*(.35+.6*sh(s+i*7.7))*u+(path(u*1.6, s+40.+i*13.)-path(0., s+40.+i*13.))*.7; k += line(abs(q.x-x), w*.55)*exp(-u*8.)*.6; }
    return k; }`;
/** 창 유리: 구운 그림 위에 흐르는 구름과 번개를 얹는다. 하늘은 아주 멀어서, 걸으면 창틀 뒤로 번개가 어긋나 보인다 */
export function skyGlass(map, side = THREE.FrontSide) {
  const m = new THREE.MeshBasicMaterial({ map, side });
  m.customProgramCacheKey = () => 'sky';
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, stormU);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPw;').replace(
      '#include <project_vertex>',
      `#include <project_vertex>
      { vec4 w = vec4(transformed, 1.);
      #ifdef USE_INSTANCING
      w = instanceMatrix*w;
      #endif
      vPw = (modelMatrix*w).xyz; }`,
    );
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + SKY).replace(
      '#include <map_fragment>',
      `{ vec3 t = texture2D(map, vMapUv).rgb, d = normalize(vPw-cameraPosition); float h = d.y/max(length(d.xz), .05), a = atan(d.x, d.z)-uSky.y, x = atan(sin(a), cos(a)), lit = max(t.g, t.b);
        vec2 c = d.xz/(max(h, 0.)+.30)*1.5+uSkyT*vec2(.021, .013); float n = sn(c)*.5+sn(c*2.3+7.)*.3+sn(c*5.1-uSkyT*.03)*.2, w = max(fwidth(x), .0011), lead = smoothstep(.012, .07, lit);
        vec3 g = diffuseColor.rgb*t*(.62+.76*n);
        if(uSky.x > .003){ float near = exp(-x*x*5.-(h-.42)*(h-.42)*3.); g += (t*2.6+lead*vec3(.05, .07, .10))*vec3(.74, .84, 1.)*uSky.x*(1.3+(1.6+15.*n*n*n)*near); }
        if(uSky.w > .003 && abs(x) < 1.) g += vec3(.78, .86, 1.)*bolt(vec2(x, h), uSky.z, w)*uSky.w*mix(.12, 1., lead)*11.;
        diffuseColor.rgb = g; }`,
    );
  };
  return m;
}

export class Storm {
  constructor({ camera, hero, light, soft }) {
    Object.assign(this, { camera, hero, light, soft }); // light(): 창으로 드는 빛이 오는 쪽, soft(): 움직임 줄이기를 켰는가
    this.t = 0;
    this.p = this.bolt = this.to = 0; // 지금 밝기, 줄기의 밝기, (움직임 줄이기에서) 밝아질 목표
    this.q = []; // [때, 밝기] 앞으로 번쩍일 것
    this.rolls = []; // [때, 할 일] 천둥처럼 뒤따르는 것
    this.peaks = []; // 최근 1초 안에 번쩍인 때
    this.fade = 7;
    this.next = 5;
    this.v = new THREE.Vector3();
  }
  /** 화면에 보이는 창 하나를 골라 그 너머의 방위각을 돌려준다. 보이는 창이 없으면 빛이 드는 쪽 */
  aim() {
    const c = this.camera.position,
      seen = [],
      see = (x, y, z) => {
        const v = this.v.set(x, y, z).project(this.camera);
        if (v.z < 1 && Math.abs(v.x) < 0.9 && Math.abs(v.y) < 1.1) seen.push([Math.atan2(x - c.x, z - c.z), hidden(x, z)]);
      },
      // 위에서 내려다본 직선이 인물이나 기둥(x ±4.5, 5 m마다)을 스치면 그 창은 가려져 있다
      hidden = (x, z) => {
        const dx = x - c.x,
          dz = z - c.z,
          L = Math.hypot(dx, dz),
          near = (px, pz, r) => {
            const k = ((px - c.x) * dx + (pz - c.z) * dz) / L;
            return k > 0 && k < L - 0.5 && Math.abs((px - c.x) * dz - (pz - c.z) * dx) / L < r;
          };
        if (near(this.hero.position.x, this.hero.position.z, 0.45)) return true;
        for (const px of [-4.5, 4.5]) {
          const k = (px - c.x) / (dx || 1e-6);
          if (k > 0 && k < 1 && near(px, Math.round((c.z + dz * k) / 5) * 5, 0.95)) return true;
        }
        return false;
      };
    for (const x of [-1.42, 1.42]) see(x, 6, END);
    for (let z = Math.round(c.z / 5) * 5 - 27.5; z < c.z + 25; z += 5) if (z > END) for (const x of [-8.6, 8.6]) see(x, 5, z);
    const l = this.light(this.v);
    if (!seen.length) return Math.atan2(l.x, l.z);
    const free = seen.filter((s) => !s[1]);
    return pickOf(free.length ? free : seen)[0] + rnd(-0.02, 0.02);
  }
  /** 번개 한 번. pulses: [지금부터 몇 초 뒤, 밝기]들, bolt: 줄기가 보이는가 */
  flash(pulses, { bolt = 0, fade = 7, wait = 9 } = {}) {
    if (this.soft()) {
      pulses = [[pulses[0][0], Math.min(pulses[0][1], 0.3)]];
      bolt = 0;
      fade = 1.6;
    }
    stormU.uSky.value.y = this.aim();
    stormU.uSky.value.z = Math.floor(rnd(1, 900));
    stormU.uSkyL.value.copy(this.light(this.v));
    this.fade = fade;
    for (const [at, p] of pulses) this.q.push([this.t + at, p, p * bolt]);
    this.next = Math.max(this.next, this.t + wait);
  }
  after(sec, fn) {
    this.rolls.push([this.t + sec, fn]);
  }
  clear() {
    this.q.length = this.rolls.length = 0;
    this.p = this.bolt = this.to = 0;
    this.next = this.t + 5;
    stormU.uSky.value.x = stormU.uSky.value.w = 0;
  }
  step(dt) {
    this.t += dt;
    stormU.uSkyT.value = this.t;
    this.p *= Math.exp(-this.fade * dt);
    this.bolt *= Math.exp(-13 * dt);
    this.q = this.q.filter(([at, p, b]) => {
      if (at > this.t) return true;
      this.peaks = this.peaks.filter((s) => s > this.t - 1.05);
      if (this.peaks.length > 2) return false; // 동작과 겹쳐도 1초에 세 번 넘게 번쩍이지 않는다
      this.peaks.push(this.t);
      this.to = p;
      this.p = this.soft() ? this.p : Math.max(this.p, p);
      this.bolt = Math.max(this.bolt, b);
      return false;
    });
    if (this.soft() && this.to) {
      this.p = damp(this.p, this.to, 6, dt); // 움직임 줄이기: 번쩍이지 않고 구름 속이 부옇게 밝아졌다 가라앉는다
      this.to = damp(this.to, 0, 1.4, dt);
      if (this.to < 0.004) this.to = 0;
    }
    if (this.p < 0.002) this.p = 0;
    if (this.bolt < 0.002) this.bolt = 0;
    stormU.uSky.value.x = clamp(this.p, 0, 1.2);
    stormU.uSky.value.w = this.bolt;
    this.rolls = this.rolls.filter(([at, fn]) => at > this.t || (fn(), false));
  }
}
