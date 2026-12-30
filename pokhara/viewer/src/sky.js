// Sky dome gradient + sun glow + stars + 3D Himalaya (himalaya.glb, vertex-coloured, per-TOD tint/haze).
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

export const TODS = {
  morning: {
    label: 'Morning',
    skyTop: '#4d7fc4', skyHorizon: '#f3c99a', sunDir: [0.72, 0.34, 0.42],
    sunColor: '#ffcf9c', sunIntensity: 2.6,
    hemiSky: '#b7c8e4', hemiGround: '#5a4e42', hemiIntensity: 0.72,
    fog: '#e2c6a4', fogNear: 150, fogFar: 820, exposure: 1.02,
    waterDeep: '#16323f', waterShallow: '#3f6d77', skyWater: '#e7c8a6',
    lampGlow: 0.15,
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
    fog: '#c2d8ea', fogNear: 180, fogFar: 900, exposure: 1.0,
    waterDeep: '#0d3345', waterShallow: '#2a6a74', skyWater: '#b8d4ea',
    lampGlow: 0.0,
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
    fog: '#c47860', fogNear: 130, fogFar: 760, exposure: 1.05,
    waterDeep: '#142a3c', waterShallow: '#7a5a5a', skyWater: '#ff9a66',
    lampGlow: 0.7,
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
    fog: '#0d1729', fogNear: 100, fogFar: 620, exposure: 1.15,
    waterDeep: '#050f1c', waterShallow: '#13283e', skyWater: '#1c2c4a',
    lampGlow: 1.0,
    mount: {
      ambient: '#4e66a0', ambientK: 0.58, sun: '#9fb8f0', sunK: 0.62, lightDir: [0.35, 0.60, 0.50],
      haze: '#1a2946', snow: 0.36, rock: 0.42, forest: 0.30,
      near: { snow: 1000, rock: 600, forest: 500 }, far: { snow: 9000, rock: 6000, forest: 5000 },
    },
  },
};

const DOME_VS = `
varying vec3 vDir;
void main() {
  vDir = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;
const DOME_FS = `
uniform vec3 uTop, uHorizon, uSunColor, uSunDir;
varying vec3 vDir;
void main() {
  vec3 d = normalize(vDir);
  float h = max(d.y, 0.0);
  vec3 col = mix(uHorizon, uTop, pow(h, 0.55));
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
varying float vDepth;
void main() {
  vColor = color;
  vec4 wp = modelMatrix * vec4(position, 1.0);
  vN = normalize(mat3(modelMatrix) * normal);
  vec4 mv = viewMatrix * wp;
  vDepth = -mv.z;
  gl_Position = projectionMatrix * mv;
}`;
const HIM_FS = `
uniform vec3 uAmbient, uSunColor, uHazeColor, uLightDir;
uniform float uHazeNear, uHazeFar, uHazeMax, uGain;
varying vec3 vColor;
varying vec3 vN;
varying float vDepth;
void main() {
  vec3 base = vColor;
  float ndl = max(dot(normalize(vN), normalize(uLightDir)), 0.0);
  vec3 col = base * uGain * (uAmbient + uSunColor * ndl);
  float hz = clamp((vDepth - uHazeNear) / (uHazeFar - uHazeNear), 0.0, 1.0) * uHazeMax;
  col = mix(col, uHazeColor, hz);
  gl_FragColor = vec4(col, 1.0);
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
  if (/snow|machhapuchhre|east_ridge/.test(name)) return 'snow';
  if (/rock|range|him_mid|foothills/.test(name)) return 'rock';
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
  };
  const dome = new THREE.Mesh(
    new THREE.SphereGeometry(2500, 32, 16),
    new THREE.ShaderMaterial({ uniforms: domeU, vertexShader: DOME_VS, fragmentShader: DOME_FS, side: THREE.BackSide, depthWrite: false, fog: false })
  );
  dome.renderOrder = -20;
  dome.frustumCulled = false;
  dome.matrixAutoUpdate = false;
  group.add(dome);

  // deterministic star field, only visible at night
  let a = 20261230 >>> 0;
  const rand = () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const starPos = new Float32Array(320 * 3);
  for (let i = 0; i < 320; i++) {
    const az = rand() * Math.PI * 2;
    const el = 0.12 + rand() * 1.35;
    starPos[i * 3] = Math.cos(el) * Math.sin(az) * 2400;
    starPos[i * 3 + 1] = Math.sin(el) * 2400;
    starPos[i * 3 + 2] = Math.cos(el) * Math.cos(az) * 2400;
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
  const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({
    color: 0xdfe8ff, size: 1.6, sizeAttenuation: false, transparent: true, opacity: 0.85, depthWrite: false, fog: false,
  }));
  stars.renderOrder = -18;
  stars.frustumCulled = false;
  stars.visible = false;
  group.add(stars);

  function applyHimalaya(cfg) {
    const m = cfg.mount;
    for (const { u, kind } of himMats.values()) {
      u.uAmbient.value.set(m.ambient).multiplyScalar(m.ambientK);
      u.uSunColor.value.set(m.sun).multiplyScalar(m.sunK);
      u.uHazeColor.value.set(m.haze);
      u.uLightDir.value.set(m.lightDir[0], m.lightDir[1], m.lightDir[2]).normalize();
      u.uHazeMax.value = m[kind];
      u.uHazeNear.value = m.near[kind];
      u.uHazeFar.value = m.far[kind];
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
    stars.visible = name === 'night';
    applyHimalaya(cfg);
  }
  function setHimalaya(root) {
    group.add(root);
    applyHimalaya(TODS[current]);
  }

  return { group, setTOD, setHimalaya, get himalayaMaterials() { return himMats.size; } };
}
