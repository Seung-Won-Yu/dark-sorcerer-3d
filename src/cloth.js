// 천: 여러 모양을 섞은 점의 자리와 빛 방향을 한 프레임에 한 번만 계산해 그림에 적어 두고, 화면과 그림자가 같이 읽는다
import * as THREE from 'three';
import { triangle } from './warm.js';

const WIDTH = 256,
  MOST = 150; // 섞는 모양의 최대 수. 천마다 모양과 겹의 수가 달라도 같은 프로그램을 쓰게 한다
const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
const vertexShader = 'void main(){ gl_Position = vec4(position.xy, 0., 1.); }';

function table(Type, data, width, height, layers, format, type, internalFormat) {
  const t = layers ? new Type(data, width, height, layers) : new Type(data, width, height, format, type);
  Object.assign(t, { format, type, internalFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  t.unpackAlignment = 1;
  t.needsUpdate = true;
  return t;
}
/** 점 둘레의 삼각형들. 층마다 삼각형 하나의 나머지 두 점을 적는다 */
function around(index, n, h) {
  const used = new Uint8Array(n);
  for (const v of index) used[v]++;
  const layers = used.reduce((a, b) => Math.max(a, b), 0),
    d = new Uint16Array(WIDTH * h * layers * 2);
  used.fill(0);
  const put = (v, a, b) => {
    const o = (used[v]++ * WIDTH * h + v) * 2;
    d[o] = a;
    d[o + 1] = b;
  };
  for (let i = 0; i < index.length; i += 3) {
    const a = index[i],
      b = index[i + 1],
      c = index[i + 2];
    put(a, b, c);
    put(b, c, a);
    put(c, a, b);
  }
  return [d, layers];
}
function smoothNormals(p, index, n) {
  const N = new Float32Array(n * 4);
  for (let i = 0; i < index.length; i += 3) {
    const [a, b, c] = [index[i] * 4, index[i + 1] * 4, index[i + 2] * 4],
      ux = p[b] - p[a],
      uy = p[b + 1] - p[a + 1],
      uz = p[b + 2] - p[a + 2],
      vx = p[c] - p[a],
      vy = p[c + 1] - p[a + 1],
      vz = p[c + 2] - p[a + 2],
      x = uy * vz - uz * vy,
      y = uz * vx - ux * vz,
      z = ux * vy - uy * vx;
    for (const o of [a, b, c]) {
      N[o] += x;
      N[o + 1] += y;
      N[o + 2] += z;
    }
  }
  for (let i = 0; i < N.length; i += 4) {
    const l = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1;
    N[i] /= l;
    N[i + 1] /= l;
    N[i + 2] /= l;
  }
  return N;
}

export class Cloth {
  /** data는 pack.js가 푼 천 정보, weights는 모양마다의 세기(동작이 매 프레임 바꾼다). 계산한 그림은 재질이 읽는 uniforms에 넣는다 */
  constructor(renderer, geometry, data, weights, uniforms) {
    const { weld, index, count: n, modes, scale, have } = data,
      h = Math.ceil(n / WIDTH),
      size = WIDTH * h;
    this.data = data;
    this.shapes = table(
      THREE.DataArrayTexture,
      new Int16Array(size * modes * 4),
      ...[WIDTH, h, modes, THREE.RGBAIntegerFormat, THREE.ShortType, 'RGBA16I'],
    );
    for (let k = 0; k < have; k++) this.fill(k);
    const base = new Float32Array(size * 4),
      p = geometry.attributes.position;
    for (let i = 0; i < weld.length; i++) {
      const o = weld[i] * 4;
      base[o] = p.getX(i);
      base[o + 1] = p.getY(i);
      base[o + 2] = p.getZ(i);
    }
    const [ring, layers] = around(index, n, h),
      float = (d) => table(THREE.DataTexture, d, WIDTH, h, 0, THREE.RGBAFormat, THREE.FloatType, 'RGBA32F'),
      n0 = new Float32Array(size * 4);
    n0.set(smoothNormals(base, index, n).subarray(0, n * 4));
    const type = renderer.extensions.has('EXT_color_buffer_float') ? THREE.FloatType : THREE.HalfFloatType,
      target = () =>
        new THREE.WebGLRenderTarget(WIDTH, h, {
          type,
          minFilter: THREE.NearestFilter,
          magFilter: THREE.NearestFilter,
          depthBuffer: false,
        });
    this.renderer = renderer;
    this.weights = weights;
    this.scale = scale;
    this.w = new Float32Array(MOST);
    this.at = target();
    this.normal = target();
    const pass = (uniforms, fragmentShader) => {
      const q = new THREE.Mesh(
        new THREE.PlaneGeometry(2, 2),
        new THREE.ShaderMaterial({
          glslVersion: THREE.GLSL3,
          depthTest: false,
          depthWrite: false,
          uniforms,
          vertexShader,
          fragmentShader,
        }),
      );
      q.frustumCulled = false;
      return q;
    };
    this.blend = pass(
      {
        shapes: { value: this.shapes },
        w: { value: this.w },
      },
      `precision highp float; precision highp int; precision highp isampler2DArray;
      uniform isampler2DArray shapes; uniform float w[${MOST}]; layout(location = 0) out vec4 o;
      void main(){ ivec2 u = ivec2(gl_FragCoord.xy); vec3 p = vec3(0.); int n = textureSize(shapes, 0).z;
        for(int i = 0; i < n; i++) if(w[i] != 0.) p += vec3(texelFetch(shapes, ivec3(u, i), 0).xyz)*w[i];
        o = vec4(p, 1.); }`,
    );
    this.bend = pass(
      {
        moved: { value: this.at.texture },
        base: { value: float(base) },
        rest: { value: float(n0) },
        ring: {
          value: table(THREE.DataArrayTexture, ring, WIDTH, h, layers, THREE.RGIntegerFormat, THREE.UnsignedShortType, 'RG16UI'),
        },
      },
      `precision highp float; precision highp int; precision highp usampler2DArray;
      uniform highp sampler2D moved, base, rest; uniform usampler2DArray ring; layout(location = 0) out vec4 o;
      vec3 P(int i){ ivec2 q = ivec2(i % ${WIDTH}, i/${WIDTH}); return texelFetch(base, q, 0).xyz+texelFetch(moved, q, 0).xyz; }
      void main(){ ivec2 u = ivec2(gl_FragCoord.xy); vec3 p = P(u.y*${WIDTH}+u.x), n = vec3(0.); int most = textureSize(ring, 0).z;
        for(int k = 0; k < most; k++){ uvec2 e = texelFetch(ring, ivec3(u, k), 0).xy; if(e.x == e.y) break; n += cross(P(int(e.x))-p, P(int(e.y))-p); }
        float l = length(n); o = vec4(l > 0. ? n/l-texelFetch(rest, u, 0).xyz : vec3(0.), 1.); }`,
    );
    geometry.setAttribute('aWeld', new THREE.BufferAttribute(new Float32Array(weld), 1));
    uniforms.uDP.value = this.at.texture;
    uniforms.uDN.value = this.normal.texture;
  }
  /** k번째 모양을 그래픽카드에 올린다. 아직 오지 않은 모양은 0으로 있다 */
  fill(k) {
    const t = this.shapes,
      { width, height, data } = t.image,
      { count: n, m } = this.data;
    for (let c = 0; c < 3; c++)
      for (let i = 0, f = (k * 3 + c) * n, o = width * height * k * 4 + c; i < n; i++, o += 4) data[o] = m[f + i];
    t.addLayerUpdate(k);
    t.needsUpdate = true;
  }
  run() {
    for (let i = 0; i < this.weights.length; i++) {
      const v = this.weights[i];
      this.w[i] = Math.abs(v) > 1e-5 ? v * this.scale[i] : 0;
    }
    const r = this.renderer;
    r.setRenderTarget(this.at);
    r.render(this.blend, camera);
    r.setRenderTarget(this.normal);
    r.render(this.bend, camera);
    r.setRenderTarget(null);
  }
}
/** 자료를 받는 동안 위의 계산을 미리 준비할 대역 */
export const clothDouble = (renderer) =>
  new Cloth(
    renderer,
    triangle({ position: [Float32Array, 3] }),
    { weld: [0, 1, 2], index: [0, 1, 2], count: 3, modes: 1, scale: [1], have: 0 },
    [0],
    { uDP: {}, uDN: {} },
  );
/** 재질 셰이더가 위에서 적어 둔 그림을 읽게 한다 */
export function patchChunks(C) {
  const at = `ivec2(int(aWeld) % ${WIDTH}, int(aWeld)/${WIDTH})`;
  C.begin_vertex += `\n#ifdef BLENDED\ntransformed += texelFetch(uDP, ${at}, 0).xyz;\n#endif`;
  C.beginnormal_vertex += `\n#ifdef BLENDED\nobjectNormal += texelFetch(uDN, ${at}, 0).xyz;\n#endif`;
  C.skinning_pars_vertex += '\n#ifdef BLENDED\nattribute float aWeld; uniform highp sampler2D uDP, uDN;\n#endif';
}
