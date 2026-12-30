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
uniform vec3 uDeep, uShallow, uSky, uSunDir, uSunColor, uFogColor;
uniform float uFogNear, uFogFar, uShoreZ, uSunPower;
varying vec3 vWorld;

void main() {
  vec3 V = normalize(cameraPosition - vWorld);
  vec2 p = vWorld.xz;
  float t = uTime;
  vec2 g = vec2(0.0);
  g += vec2(cos(p.x * 0.11 + t * 0.9), cos(p.y * 0.13 - t * 0.7)) * 0.5;
  g += vec2(cos(p.x * 0.31 - p.y * 0.23 + t * 1.7), cos(p.y * 0.37 + p.x * 0.19 - t * 1.3)) * 0.25;
  g += 0.08 * vec2(cos((p.x + p.y) * 0.9 + t * 2.6), cos((p.x - p.y) * 0.8 - t * 2.1));
  vec3 N = normalize(vec3(-g.x * 0.35, 1.0, -g.y * 0.35));
  float ndv = max(dot(N, V), 0.0);
  float fres = pow(1.0 - ndv, 4.0);
  float shallow = 1.0 - smoothstep(uShoreZ, uShoreZ + 48.0, vWorld.z);
  vec3 base = mix(uDeep, uShallow, shallow * 0.8 + 0.12);
  vec3 col = mix(base, uSky, clamp(fres * 0.85, 0.0, 0.85));
  vec3 L = normalize(uSunDir);
  float spec = pow(max(dot(reflect(-L, N), V), 0.0), 90.0);
  float glint = pow(max(dot(N, normalize(L + V)), 0.0), 220.0);
  col += uSunColor * (spec * 0.9 + glint * 0.35) * uSunPower;
  float foamWave = sin(p.x * 0.35 + t * 1.2) * 0.5 + sin(p.x * 0.13 - t * 0.7) * 0.6;
  float foam = smoothstep(uShoreZ + 0.4, uShoreZ, vWorld.z + foamWave) * 0.5;
  col = mix(col, vec3(0.82, 0.88, 0.90), clamp(foam, 0.0, 0.55));
  float dist = length(cameraPosition - vWorld);
  col = mix(col, uFogColor, smoothstep(uFogNear, uFogFar, dist));
  gl_FragColor = vec4(col, mix(0.80, 0.96, shallow));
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
