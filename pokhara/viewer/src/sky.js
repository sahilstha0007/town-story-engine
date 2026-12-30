// Sky dome gradient + sun glow + clouds/Milky Way + stars + 3D Himalaya (himalaya.glb, vertex-coloured, per-TOD tint/haze).
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export const TODS = {
  morning: {
    label: 'Morning',
    skyTop: '#4d7fc4', skyHorizon: '#f3c99a', sunDir: [0.72, 0.34, 0.42],
    sunColor: '#ffcf9c', sunIntensity: 2.6,
    hemiSky: '#b7c8e4', hemiGround: '#5a4e42', hemiIntensity: 0.72,
    fog: '#f3c99a', fogNear: 20, fogFar: 2300, exposure: 1.02,
    waterDeep: '#16323f', waterShallow: '#3f6d77', skyWater: '#e7c8a6',
    lampGlow: 0.15,
    cloud: { color: '#ffd9b8', shadow: '#9a86a6', cover: 0.44, opacity: 0.85 },
    mist: { color: '#ffe6cf', opacity: 0.55 },
    milkyWay: 0,
    mount: {
      ambient: '#9aa6d2', ambientK: 0.66, sun: '#ffd0ae', sunK: 0.85, lightDir: [-0.80, 0.30, 0.25],
      haze: '#e9c9a8', snow: 0.34, rock: 0.38, forest: 0.24,
      near: { snow: 1000, rock: 600, forest: 500 }, far: { snow: 9000, rock: 6000, forest: 5000 },
    },
  },
  day: {
    label: 'Day',
    skyTop: '#2f6fc4', skyHorizon: '#b8d4ea', sunDir: [0.22, 0.86, 0.42],
    sunColor: '#fff3dd', sunIntensity: 3.0,
    hemiSky: '#bcd7f2', hemiGround: '#6a5f4e', hemiIntensity: 0.9,
    fog: '#b8d4ea', fogNear: 20, fogFar: 2400, exposure: 1.0,
    waterDeep: '#0d3345', waterShallow: '#2a6a74', skyWater: '#b8d4ea',
    lampGlow: 0.0,
    cloud: { color: '#ffffff', shadow: '#9fb6cf', cover: 0.40, opacity: 0.88 },
    mist: { color: '#dbe8f2', opacity: 0.28 },
    milkyWay: 0,
    mount: {
      ambient: '#b4ccec', ambientK: 0.86, sun: '#fffaf2', sunK: 0.92, lightDir: [-0.45, 0.65, 0.45],
      haze: '#c2d8ea', snow: 0.30, rock: 0.34, forest: 0.18,
      near: { snow: 1000, rock: 600, forest: 500 }, far: { snow: 9000, rock: 6000, forest: 5000 },
    },
  },
  dusk: {
    label: 'Dusk',
    skyTop: '#2a2c63', skyHorizon: '#ff8e58', sunDir: [-0.82, 0.24, 0.32],
    sunColor: '#ff9a5e', sunIntensity: 2.3,
    hemiSky: '#8a7aa8', hemiGround: '#4a3a34', hemiIntensity: 0.55,
    fog: '#ff8e58', fogNear: 15, fogFar: 2200, exposure: 1.05,
    waterDeep: '#142a3c', waterShallow: '#7a5a5a', skyWater: '#ff9a66',
    lampGlow: 0.7,
    cloud: { color: '#ffb27e', shadow: '#5f4670', cover: 0.46, opacity: 0.88 },
    mist: { color: '#e8a37c', opacity: 0.35 },
    milkyWay: 0,
    mount: {
      ambient: '#8e7cb8', ambientK: 0.66, sun: '#ffa468', sunK: 1.45, lightDir: [-0.85, 0.22, 0.30],
      haze: '#e08a66', snow: 0.34, rock: 0.38, forest: 0.24,
      near: { snow: 1000, rock: 600, forest: 500 }, far: { snow: 9000, rock: 6000, forest: 5000 },
    },
  },
  night: {
    label: 'Night',
    skyTop: '#050b1c', skyHorizon: '#14233f', sunDir: [0.35, 0.72, 0.45],
    sunColor: '#9fb8e8', sunIntensity: 0.55,
    hemiSky: '#2a3c60', hemiGround: '#14161e', hemiIntensity: 0.5,
    fog: '#14233f', fogNear: 10, fogFar: 1600, exposure: 1.15,
    waterDeep: '#050f1c', waterShallow: '#13283e', skyWater: '#1c2c4a',
    lampGlow: 1.0,
    cloud: { color: '#2a3c5e', shadow: '#0a1324', cover: 0.28, opacity: 0.45 },
    mist: { color: '#203455', opacity: 0.30 },
    milkyWay: 1.0,
    mount: {
      ambient: '#4e66a0', ambientK: 0.32, sun: '#9fb8f0', sunK: 0.42, lightDir: [0.35, 0.60, 0.50],
      haze: '#1a2946', snow: 0.36, rock: 0.42, forest: 0.30,
      near: { snow: 1000, rock: 600, forest: 500 }, far: { snow: 9000, rock: 6000, forest: 5000 },
    },
  },
};

const NOISE_GLSL = `
float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
             mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm3(vec2 p) {
  float s = 0.0, a = 0.5;
  for (int k = 0; k < 3; k++) { s += a * vnoise(p); p = p * 2.03 + vec2(17.3, 9.1); a *= 0.5; }
  return s / 0.875;
}
`;

const DOME_VS = `
varying vec3 vDir;
void main() {
  vDir = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;
const DOME_FS = `
uniform vec3 uTop, uHorizon, uSunColor, uSunDir, uCloudColor, uCloudShadow;
uniform float uTime, uCloudCover, uCloudOpacity, uMilkyWay;
varying vec3 vDir;
${NOISE_GLSL}
void main() {
  vec3 d = normalize(vDir);
  float h = max(d.y, 0.0);
  vec3 col = mix(uHorizon, uTop, pow(h, 0.55));

  // subtle night Milky Way band (great-circle band with dusty mottling)
  if (uMilkyWay > 0.001) {
    vec3 bn = normalize(vec3(0.42, 0.55, -0.72));
    float bd = dot(d, bn);
    float band = exp(-bd * bd * 24.0);
    float dust = fbm3(d.xz * 6.0 + d.y * 4.0);
    float lane = smoothstep(0.38, 0.68, fbm3(d.xy * 9.0 + 2.0));
    float mw = band * (0.42 + 0.58 * dust) * (1.0 - 0.55 * lane) * smoothstep(0.03, 0.28, d.y);
    col += vec3(0.40, 0.48, 0.72) * mw * uMilkyWay * 0.30;
  }

  // soft procedural cumulus deck projected on the dome; fades into the horizon haze
  if (uCloudOpacity > 0.001 && d.y > 0.001) {
    vec2 cuv = d.xz / (d.y + 0.20) * 1.15;
    cuv += vec2(uTime * 0.006, uTime * 0.002);
    float density = fbm3(cuv) * 0.72 + fbm3(cuv * 2.1 + vec2(3.1, 1.7)) * 0.28;
    float cov = smoothstep(1.0 - uCloudCover, 1.0 - uCloudCover + 0.26, density);
    cov *= smoothstep(0.0, 0.10, d.y);
    vec2 sunOff = normalize(uSunDir.xz + vec2(1e-4, 0.0)) * 0.14;
    float lit = clamp((density - fbm3(cuv + sunOff)) * 2.4 + 0.74, 0.0, 1.0);
    float core = smoothstep(0.45, 0.95, cov);
    vec3 ccol = mix(uCloudShadow, uCloudColor, clamp(lit * 0.68 + core * 0.42, 0.0, 1.0));
    float sd0 = max(dot(d, normalize(uSunDir)), 0.0);
    ccol += uSunColor * pow(sd0, 6.0) * 0.18;
    col = mix(col, ccol, cov * uCloudOpacity * smoothstep(0.0, 0.08, d.y));
  }

  float sd = max(dot(d, normalize(uSunDir)), 0.0);
  col += uSunColor * (pow(sd, 600.0) * 1.3 + pow(sd, 10.0) * 0.16);
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// 3D Himalaya: vertex-coloured albedo (baked in the Blender exporter) + per-TOD ambient/sun +
// distance haze blended toward the horizon air (scene fog is too short for 400-2300 stud mountains).
const HIM_VS = `
attribute vec3 color;
varying vec3 vColor;
varying vec3 vN;
varying vec3 vWorld;
varying float vDepth;
void main() {
  vColor = color;
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vWorld = wp.xyz;
  vN = normalize(mat3(modelMatrix) * normal);
  vec4 mv = viewMatrix * wp;
  vDepth = -mv.z;
  gl_Position = projectionMatrix * mv;
}`;
const HIM_FS = `
uniform vec3 uAmbient, uSunColor, uHazeColor, uLightDir;
uniform float uHazeNear, uHazeFar, uHazeMax, uGain, uKind;
varying vec3 vColor;
varying vec3 vN;
varying vec3 vWorld;
varying float vDepth;
${NOISE_GLSL}
void main() {
  vec3 base = vColor;
  if (uKind > 2.5) {
    // supporting range (him_range): replace the pale baked blanket with altitude/slope-driven
    // snow on upper benches and dark rock ribs on steep faces
    vec3 wp = vWorld;
    float altN = clamp(wp.y / 520.0, 0.0, 1.2);
    float warp = fbm3(vec2(wp.x, wp.z) * 0.0016);
    float ribs = fbm3(vec2(wp.x * 0.0042 + wp.y * 0.0026, wp.z * 0.0016 + wp.y * 0.0011));
    float ridge = smoothstep(0.28, 0.72, ribs);
    float steep = 1.0 - clamp(vN.y, 0.0, 1.0);
    float snow = smoothstep(0.50, 0.78, altN * 0.62 + (warp - 0.5) * 0.55 + (ridge - 0.5) * 0.30);
    snow *= 1.0 - smoothstep(0.26, 0.62, steep) * 0.90;
    float streak = smoothstep(0.46, 0.78, fbm3(vec2(wp.x * 0.014 + wp.y * 0.008, wp.z * 0.012)));
    snow *= 1.0 - streak * 0.55 * (0.3 + 0.7 * steep);
    float lum = clamp(dot(vColor, vec3(0.33)) * 1.75, 0.0, 1.2);
    vec3 rockCol = mix(vec3(0.045, 0.055, 0.095), vec3(0.29, 0.275, 0.30), ridge) * (0.7 + 0.5 * lum);
    vec3 snowCol = vec3(0.74, 0.80, 0.90) * (0.8 + 0.25 * lum);
    base = mix(rockCol, snowCol, clamp(snow, 0.0, 1.0));
  } else if (uKind > 1.5) {
    // lift near-black baked rock veins on the snow peaks into cool shadowed rock
    float l = dot(vColor, vec3(0.299, 0.587, 0.114));
    base = mix(vec3(0.17, 0.20, 0.29) * (0.65 + 1.2 * l), vColor, smoothstep(0.05, 0.30, l));
  }
  float ndl = max(dot(normalize(vN), normalize(uLightDir)), 0.0);
  vec3 col = base * uGain * (uAmbient + uSunColor * ndl);
  float hz = clamp((vDepth - uHazeNear) / (uHazeFar - uHazeNear), 0.0, 1.0) * uHazeMax;
  col = mix(col, uHazeColor, hz);
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// gentle valley mist ribbons near the far shore / Rani Ban folds
const MIST_VS = `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;
const MIST_FS = `
uniform vec3 uColor;
uniform float uTime, uOpacity, uSeed;
varying vec2 vUv;
${NOISE_GLSL}
void main() {
  float edge = smoothstep(0.0, 0.22, vUv.x) * smoothstep(1.0, 0.78, vUv.x)
             * smoothstep(0.0, 0.38, vUv.y) * smoothstep(1.0, 0.58, vUv.y);
  vec2 q = vec2(vUv.x * 5.0 + uSeed + uTime * 0.012, vUv.y * 2.2 - uSeed * 0.7 + uTime * 0.004);
  float n = fbm3(q) * 0.7 + fbm3(q * 2.3 + vec2(uTime * 0.008, 1.7)) * 0.3;
  float a = edge * smoothstep(0.40, 0.78, n) * uOpacity;
  gl_FragColor = vec4(uColor, a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

// Distant telephoto framing: exporter mesh is in town world coords (far massif, peak at x=-1350,
// y=-3985, z=1320 -> Three x=-1350, z=3985). Scaling about the origin keeps it inside the camera's
// 4200 far plane (~13 deg apparent elevation) instead of clipping the summit.
const HIM_SCALE = 0.62;
const HIM_SHIFT_Z = 1000;

const himMats = new Map(); // material name -> { material, u, kind }

function himKind(name) {
  if (/range/.test(name)) return 'range';
  if (/snow|machhapuchhre|east_ridge/.test(name)) return 'snow';
  if (/rock|him_mid|foothills/.test(name)) return 'rock';
  return 'forest';
}

function himMaterial(srcName) {
  if (himMats.has(srcName)) return himMats.get(srcName).material;
  const u = {
    uAmbient: { value: new THREE.Color() }, uSunColor: { value: new THREE.Color() },
    uHazeColor: { value: new THREE.Color() }, uLightDir: { value: new THREE.Vector3(0, 1, 0) },
    uHazeNear: { value: 400 }, uHazeFar: { value: 2000 }, uHazeMax: { value: 0.3 },
  };
  const kind = himKind(srcName);
  u.uGain = { value: kind === 'snow' ? 1.12 : 1.0 };
  u.uKind = { value: { forest: 0, rock: 1, snow: 2, range: 3 }[kind] };
  const material = new THREE.ShaderMaterial({
    uniforms: u, vertexShader: HIM_VS, fragmentShader: HIM_FS, fog: false,
  });
  himMats.set(srcName, { material, u, kind });
  return material;
}

const loader = new GLTFLoader();

// The Blender export writes extra colour layers: COLOR_0 is a white placeholder while the baked
// palette lives in COLOR_1 (COLOR_2 on him_machhapuchhre, after its grayscale skirt mask). GLTFLoader
// only points the shader's `color` at COLOR_0, so bind the most chromatic layer instead.
function bakedColor(geo) {
  let best = null, bestSpread = 0;
  for (const [key, a] of Object.entries(geo.attributes)) {
    if (key !== 'color' && !key.startsWith('color_')) continue;
    const step = Math.max(1, Math.floor(a.count / 512));
    let spread = 0, n = 0;
    for (let i = 0; i < a.count; i += step) {
      const r = a.getX(i), g = a.getY(i), b = a.getZ(i);
      spread += Math.abs(r - g) + Math.abs(g - b);
      n++;
    }
    spread /= n;
    if (spread > bestSpread) { bestSpread = spread; best = a; }
  }
  return best;
}

export async function loadHimalaya(base, file) {
  const gltf = await loader.loadAsync(base + file);
  const root = gltf.scene;
  root.name = 'himalaya';
  root.traverse((o) => {
    if (!o.isMesh) return;
    const col = bakedColor(o.geometry);
    if (col) o.geometry.setAttribute('color', col);
    o.material = himMaterial(o.name || o.material?.name || 'him_forest');
    o.castShadow = false;
    o.receiveShadow = false;
    o.frustumCulled = false;
    o.matrixAutoUpdate = false;
    o.updateMatrix();
  });
  root.scale.setScalar(HIM_SCALE);
  root.position.set(0, 0, HIM_SHIFT_Z);
  root.updateMatrixWorld(true);
  return root;
}

export function createSky() {
  const group = new THREE.Group();
  group.name = 'sky';

  const domeU = {
    uTop: { value: new THREE.Color() }, uHorizon: { value: new THREE.Color() },
    uSunColor: { value: new THREE.Color() }, uSunDir: { value: new THREE.Vector3(0, 1, 0) },
    uCloudColor: { value: new THREE.Color('#ffffff') }, uCloudShadow: { value: new THREE.Color('#9fb6cf') },
    uTime: { value: 0 }, uCloudCover: { value: 0.4 }, uCloudOpacity: { value: 0.88 }, uMilkyWay: { value: 0 },
  };
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(2500, 32, 16),
    new THREE.ShaderMaterial({ uniforms: domeU, vertexShader: DOME_VS, fragmentShader: DOME_FS, side: THREE.BackSide, depthWrite: false, fog: false })
  );
  dome.renderOrder = -20;
  dome.frustumCulled = false;
  dome.matrixAutoUpdate = false;
  group.add(dome);

  // deterministic star field, only visible at night; ~40% clustered along the Milky Way band
  let a = 20261230 >>> 0;
  const rand = () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const STAR_COUNT = 900;
  const starPos = new Float32Array(STAR_COUNT * 3);
  const bn = new THREE.Vector3(0.42, 0.55, -0.72).normalize();
  const bu = new THREE.Vector3().crossVectors(bn, new THREE.Vector3(0, 1, 0)).normalize();
  const bv = new THREE.Vector3().crossVectors(bn, bu).normalize();
  const sdir = new THREE.Vector3();
  for (let i = 0; i < STAR_COUNT; i++) {
    let x, y, z;
    if (i < 520) {
      const az = rand() * Math.PI * 2;
      const el = 0.10 + rand() * 1.40;
      x = Math.cos(el) * Math.sin(az); y = Math.sin(el); z = Math.cos(el) * Math.cos(az);
    } else {
      for (let tries = 0; tries < 8; tries++) {
        const th = rand() * Math.PI * 2;
        const off = (rand() + rand() - 1) * 0.22;
        sdir.copy(bu).multiplyScalar(Math.cos(th)).addScaledVector(bv, Math.sin(th)).addScaledVector(bn, off);
        if (sdir.y > 0.10) break;
      }
      x = sdir.x; y = sdir.y; z = sdir.z;
    }
    starPos[i * 3] = x * 2400;
    starPos[i * 3 + 1] = y * 2400;
    starPos[i * 3 + 2] = z * 2400;
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
  const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({
    color: 0xdfe8ff, size: 1.5, sizeAttenuation: false, transparent: true, opacity: 0.82, depthWrite: false, fog: false,
  }));
  stars.renderOrder = -18;
  stars.frustumCulled = false;
  stars.visible = false;
  group.add(stars);

  // gentle valley mist ribbons drifting in front of the far shore / Rani Ban folds
  const mistMats = [];
  const mistDefs = [
    { x: -520, y: 30, z: 950, w: 1900, h: 34, seed: 1.7 },
    { x: 430, y: 24, z: 1180, w: 1700, h: 28, seed: 4.3 },
    { x: -140, y: 40, z: 1420, w: 2200, h: 44, seed: 8.9 },
  ];
  for (const m of mistDefs) {
    const u = { uColor: { value: new THREE.Color('#dbe8f2') }, uTime: { value: 0 }, uOpacity: { value: 0.25 }, uSeed: { value: m.seed } };
    const mesh = new THREE.Mesh(
      new THREE.PlaneGeometry(m.w, m.h),
      new THREE.ShaderMaterial({ uniforms: u, vertexShader: MIST_VS, fragmentShader: MIST_FS, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false })
    );
    mesh.position.set(m.x, m.y, m.z);
    mesh.renderOrder = 8;
    mesh.frustumCulled = false;
    mesh.matrixAutoUpdate = false;
    mesh.updateMatrix();
    mistMats.push(u);
    group.add(mesh);
  }

  function applyHimalaya(cfg) {
    const m = cfg.mount;
    for (const { u, kind } of himMats.values()) {
      const hk = kind === 'range' ? 'rock' : kind;
      u.uAmbient.value.set(m.ambient).multiplyScalar(m.ambientK);
      u.uSunColor.value.set(m.sun).multiplyScalar(m.sunK);
      u.uHazeColor.value.set(m.haze);
      u.uLightDir.value.set(m.lightDir[0], m.lightDir[1], m.lightDir[2]).normalize();
      u.uHazeMax.value = m[hk];
      u.uHazeNear.value = m.near[hk];
      u.uHazeFar.value = m.far[hk];
    }
  }

  let current = 'day';
  function setTOD(name) {
    const cfg = TODS[name];
    if (!cfg) throw new Error('unknown tod ' + name);
    current = name;
    domeU.uTop.value.set(cfg.skyTop);
    domeU.uHorizon.value.set(cfg.skyHorizon);
    domeU.uSunColor.value.set(cfg.sunColor);
    domeU.uSunDir.value.set(cfg.sunDir[0], cfg.sunDir[1], cfg.sunDir[2]).normalize();
    domeU.uCloudColor.value.set(cfg.cloud.color);
    domeU.uCloudShadow.value.set(cfg.cloud.shadow);
    domeU.uCloudCover.value = cfg.cloud.cover;
    domeU.uCloudOpacity.value = cfg.cloud.opacity;
    domeU.uMilkyWay.value = cfg.milkyWay;
    for (const u of mistMats) {
      u.uColor.value.set(cfg.mist.color);
      u.uOpacity.value = cfg.mist.opacity;
    }
    stars.visible = name === 'night';
    applyHimalaya(cfg);
  }
  function setHimalaya(root) {
    group.add(root);
    applyHimalaya(TODS[current]);
  }
  function update(t) {
    domeU.uTime.value = t % 600;
    for (const u of mistMats) u.uTime.value = t % 600;
  }

  return { group, setTOD, setHimalaya, update, get himalayaMaterials() { return himMats.size; } };
}
