// Sky dome gradient + curved Himalaya panorama band, switched per time of day.
import * as THREE from 'three';

export const TODS = {
  morning: {
    label: 'Morning', peak: 'peak_morning.jpg',
    skyTop: '#4d7fc4', skyHorizon: '#f3c99a', sunDir: [0.72, 0.34, 0.42],
    sunColor: '#ffcf9c', sunIntensity: 2.6,
    hemiSky: '#b7c8e4', hemiGround: '#5a4e42', hemiIntensity: 0.72,
    fog: '#e2c6a4', fogNear: 150, fogFar: 820, exposure: 1.02,
    waterDeep: '#16323f', waterShallow: '#3f6d77', skyWater: '#e7c8a6',
    lampGlow: 0.15,
  },
  day: {
    label: 'Day', peak: 'peak_day.jpg',
    skyTop: '#2f6fc4', skyHorizon: '#b8d4ea', sunDir: [0.22, 0.86, 0.42],
    sunColor: '#fff3dd', sunIntensity: 3.0,
    hemiSky: '#bcd7f2', hemiGround: '#6a5f4e', hemiIntensity: 0.9,
    fog: '#c2d8ea', fogNear: 180, fogFar: 900, exposure: 1.0,
    waterDeep: '#0d3345', waterShallow: '#2a6a74', skyWater: '#b8d4ea',
    lampGlow: 0.0,
  },
  dusk: {
    label: 'Dusk', peak: 'peak_dusk.jpg',
    skyTop: '#2a2c63', skyHorizon: '#ff8e58', sunDir: [-0.82, 0.24, 0.32],
    sunColor: '#ff9a5e', sunIntensity: 2.3,
    hemiSky: '#8a7aa8', hemiGround: '#4a3a34', hemiIntensity: 0.55,
    fog: '#c47860', fogNear: 130, fogFar: 760, exposure: 1.05,
    waterDeep: '#142a3c', waterShallow: '#7a5a5a', skyWater: '#ff9a66',
    lampGlow: 0.7,
  },
  night: {
    label: 'Night', peak: 'peak_night.jpg',
    skyTop: '#050b1c', skyHorizon: '#14233f', sunDir: [0.35, 0.72, 0.45],
    sunColor: '#9fb8e8', sunIntensity: 0.55,
    hemiSky: '#2a3c60', hemiGround: '#14161e', hemiIntensity: 0.5,
    fog: '#0d1729', fogNear: 100, fogFar: 620, exposure: 1.15,
    waterDeep: '#050f1c', waterShallow: '#13283e', skyWater: '#1c2c4a',
    lampGlow: 1.0,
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

const PEAK_VS = `
varying vec2 vUv;
void main() {
  vUv = uv;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;
const PEAK_FS = `
uniform sampler2D uMap;
uniform vec3 uHaze;
uniform float uV0, uV1;
varying vec2 vUv;
void main() {
  vec2 uv = vec2(1.0 - vUv.x, mix(uV0, uV1, vUv.y));
  vec3 t = texture2D(uMap, uv).rgb;
  vec3 col = mix(t, uHaze, 0.14);
  float a = smoothstep(0.0, 0.09, vUv.y) * smoothstep(1.0, 0.68, vUv.y);
  gl_FragColor = vec4(col, a * 0.97);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export async function createSky(base) {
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

  const entries = Object.entries(TODS);
  const texLoader = new THREE.TextureLoader();
  const peaks = {};
  await Promise.all(entries.map(async ([name, cfg]) => {
    const t = await texLoader.loadAsync(base + cfg.peak);
    t.colorSpace = THREE.SRGBColorSpace;
    peaks[name] = t;
  }));

  const peakU = { uMap: { value: null }, uHaze: { value: new THREE.Color() }, uV0: { value: 0.2 }, uV1: { value: 1.0 } };
  const ARC = 2.3, RAD = 1800, H = 640;
  const peak = new THREE.Mesh(
    new THREE.CylinderGeometry(RAD, RAD, H, 48, 1, true, Math.PI - ARC / 2, ARC),
    new THREE.ShaderMaterial({
      uniforms: peakU, vertexShader: PEAK_VS, fragmentShader: PEAK_FS,
      side: THREE.BackSide, transparent: true, depthWrite: false, fog: false,
    })
  );
  peak.position.y = H / 2 - 6;
  peak.renderOrder = -15;
  peak.frustumCulled = false;
  peak.matrixAutoUpdate = false;
  peak.updateMatrix();
  group.add(peak);

  // deterministic star field, only visible at night
  const rand = rng(20261230);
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

  function setTOD(name) {
    const cfg = TODS[name];
    if (!cfg) throw new Error('unknown tod ' + name);
    domeU.uTop.value.set(cfg.skyTop);
    domeU.uHorizon.value.set(cfg.skyHorizon);
    domeU.uSunColor.value.set(cfg.sunColor);
    domeU.uSunDir.value.set(cfg.sunDir[0], cfg.sunDir[1], cfg.sunDir[2]).normalize();
    peakU.uMap.value = peaks[name];
    peakU.uHaze.value.set(cfg.skyHorizon).lerp(new THREE.Color(cfg.fog), 0.5);
    stars.visible = name === 'night';
    peak.visible = true;
  }

  return { group, setTOD };
}
