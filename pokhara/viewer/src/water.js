// Animated GLSL Phewa Lake water plane (town x/y rect exported from townplan.LAKE in town.json).
import * as THREE from 'three';

const VS = `
varying vec3 vWorld;
void main() {
  vec4 w = modelMatrix * vec4(position, 1.0);
  vWorld = w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;

const FS = `
uniform float uTime;
uniform vec3 uDeep, uShallow, uSky, uSkyTop, uSkyHorizon, uSunDir, uSunColor, uFogColor;
uniform float uFogNear, uFogFar, uShoreZ, uSunPower;
varying vec3 vWorld;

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
float fbm(vec2 p) {
  float s = 0.0, a = 0.5;
  for (int k = 0; k < 3; k++) { s += a * vnoise(p); p = p * 2.03 + vec2(17.3, 9.1); a *= 0.5; }
  return s / 0.875;
}

void main() {
  vec3 V = normalize(cameraPosition - vWorld);
  vec2 p = vWorld.xz;
  float t = uTime;
  float dist = length(cameraPosition - vWorld);
  // distance-aware fade: fine ripples vanish before they alias into shimmer at 1-2 km
  float nearK = 1.0 - smoothstep(220.0, 1400.0, dist);
  float midK = 1.0 - smoothstep(900.0, 3200.0, dist);

  // wave gradient: broad swell always on, medium chop mid-range, fine ripples near only
  vec2 g = vec2(0.0);
  g += vec2(cos(p.x * 0.006 + p.y * 0.004 + t * 0.25), cos(p.y * 0.007 - p.x * 0.003 - t * 0.21)) * 0.55;
  g += vec2(cos(p.x * 0.021 - p.y * 0.016 + t * 0.55), cos(p.y * 0.024 + p.x * 0.014 - t * 0.47)) * 0.35 * midK;
  g += vec2(cos(p.x * 0.11 + t * 0.9), cos(p.y * 0.13 - t * 0.7)) * 0.30 * nearK;
  g += vec2(cos(p.x * 0.31 - p.y * 0.23 + t * 1.7), cos(p.y * 0.37 + p.x * 0.19 - t * 1.3)) * 0.14 * nearK;
  // large-scale noise ripple (breaks up the regular sine ridges across the huge plane)
  vec2 qBig = p * 0.0035 + vec2(t * 0.006, -t * 0.004);
  float eB = 0.3;
  g += vec2(vnoise(qBig + vec2(eB, 0.0)) - vnoise(qBig - vec2(eB, 0.0)),
            vnoise(qBig + vec2(0.0, eB)) - vnoise(qBig - vec2(0.0, eB))) * 1.8;
  vec2 qMid = p * 0.017 + vec2(-t * 0.03, t * 0.02);
  float eM = 0.35;
  g += vec2(vnoise(qMid + vec2(eM, 0.0)) - vnoise(qMid - vec2(eM, 0.0)),
            vnoise(qMid + vec2(0.0, eM)) - vnoise(qMid - vec2(0.0, eM))) * 0.85 * midK;

  vec3 N = normalize(vec3(-g.x * 0.30, 1.0, -g.y * 0.30));
  float ndv = max(dot(N, V), 0.0);
  float fres = pow(1.0 - ndv, 4.0);

  float shallow = 1.0 - smoothstep(uShoreZ, uShoreZ + 48.0, vWorld.z);
  vec3 base = mix(uDeep, uShallow, shallow * 0.8 + 0.12);
  // slow tonal patches: deep/shallow mixing drifts across the lake instead of one flat sheet
  float patchN = fbm(p * 0.0022 + vec2(t * 0.005, 0.0));
  base = mix(base, mix(uDeep, uShallow, 0.78), smoothstep(0.52, 0.86, patchN) * 0.22);

  // analytic sky reflection (no planar render pass): ray reflected off wave normal samples the
  // horizon -> zenith gradient, with soft cloud mottling and an inverted far-shore silhouette band
  vec3 R = reflect(-V, N);
  float ry = clamp(R.y, 0.0, 1.0);
  vec3 skyRef = mix(uSkyHorizon, mix(uSky, uSkyTop, 0.35), pow(ry, 0.55));
  float cloudN = fbm(p * 0.0015 + R.xz * 0.35 + vec2(t * 0.004, 0.0));
  skyRef = mix(skyRef, mix(uSkyHorizon, vec3(1.0), 0.30), smoothstep(0.52, 0.80, cloudN) * 0.20);
  float ridgeN = vnoise(vec2(p.x * 0.011 + 3.7, 1.3)) * 0.55 + vnoise(vec2(p.x * 0.029, 7.1)) * 0.45;
  float ridge = 0.030 + ridgeN * 0.075;
  float shoreBand = 1.0 - smoothstep(ridge * 0.70, ridge * 1.30 + 0.025, R.y);
  vec3 shoreCol = mix(uSkyTop, uDeep, 0.60) * 0.85;
  skyRef = mix(skyRef, shoreCol, shoreBand * 0.42);
  vec3 col = mix(base, skyRef, clamp(fres * 0.92, 0.0, 0.92));

  vec3 L = normalize(uSunDir);
  float spec = pow(max(dot(reflect(-L, N), V), 0.0), 90.0);
  float glint = pow(max(dot(N, normalize(L + V)), 0.0), 220.0);
  float sheen = pow(max(dot(N, normalize(L + V)), 0.0), 10.0);
  col += uSunColor * (spec * 0.9 + glint * 0.35) * uSunPower * mix(0.35, 1.0, nearK);
  col += uSunColor * sheen * 0.05 * uSunPower * midK;

  float foamWave = sin(p.x * 0.35 + t * 1.2) * 0.5 + sin(p.x * 0.13 - t * 0.7) * 0.6;
  float foam = smoothstep(uShoreZ + 0.4, uShoreZ, vWorld.z + foamWave) * 0.5;
  col = mix(col, vec3(0.82, 0.88, 0.90), clamp(foam, 0.0, 0.55));
  col = mix(col, uFogColor, smoothstep(uFogNear, uFogFar, dist));
  gl_FragColor = vec4(col, mix(0.90, 0.985, shallow));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export function createWater(water) {
  const w = water.x1 - water.x0, d = water.y1 - water.y0;
  const geo = new THREE.PlaneGeometry(w, d, 1, 1);
  const uniforms = {
    uTime: { value: 0 },
    uDeep: { value: new THREE.Color(water.deep) },
    uShallow: { value: new THREE.Color(water.shallow) },
    uSky: { value: new THREE.Color('#b8d4ea') },
    uSkyTop: { value: new THREE.Color('#2f6fc4') },
    uSkyHorizon: { value: new THREE.Color('#b8d4ea') },
    uSunDir: { value: new THREE.Vector3(0, 1, 0) },
    uSunColor: { value: new THREE.Color('#fff3dd') },
    uFogColor: { value: new THREE.Color('#c2d8ea') },
    uFogNear: { value: 20 }, uFogFar: { value: 2400 },
    uShoreZ: { value: -water.y1 }, // three z of the shore (town y1 = -12 -> z = +12)
    uSunPower: { value: 1 },
  };
  const mesh = new THREE.Mesh(geo, new THREE.ShaderMaterial({
    uniforms, vertexShader: VS, fragmentShader: FS, transparent: true, depthWrite: false, fog: false,
  }));
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.set((water.x0 + water.x1) / 2, water.z, -(water.y0 + water.y1) / 2);
  mesh.renderOrder = 5;
  mesh.matrixAutoUpdate = false;
  mesh.updateMatrix();

  function setTOD(cfg) {
    uniforms.uDeep.value.set(cfg.waterDeep);
    uniforms.uShallow.value.set(cfg.waterShallow);
    uniforms.uSky.value.set(cfg.skyWater);
    uniforms.uSkyTop.value.set(cfg.skyTop);
    uniforms.uSkyHorizon.value.set(cfg.skyHorizon);
    uniforms.uFogColor.value.set(cfg.fog);
    uniforms.uFogNear.value = cfg.fogNear;
    uniforms.uFogFar.value = cfg.fogFar;
    uniforms.uSunDir.value.set(cfg.sunDir[0], cfg.sunDir[1], cfg.sunDir[2]).normalize();
    uniforms.uSunColor.value.set(cfg.sunColor);
    uniforms.uSunPower.value = cfg.sunIntensity / 3.0;
  }
  return {
    mesh,
    setTOD,
    update(t) { uniforms.uTime.value = t % 600; },
  };
}
