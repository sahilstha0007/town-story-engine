// Pokhara Town walkthrough — Three.js (GLB kits + heightmap terrain + sky/water shaders)
// and JoltPhysics (heightfield + static colliders + capsule character).
// Town space is x east, y north, z up; Three.js/Jolt use (x, z, -y).
import * as THREE from 'three';
import initJolt from 'jolt-physics';
import { loadTerrain } from './src/terrain.js';
import { loadKits, kitMaterial, LodInstancer } from './src/kits.js';
import { createSky, TODS, loadHimalaya } from './src/sky.js';
import { createWater } from './src/water.js';

const LAYER_NON_MOVING = 0;
const LAYER_MOVING = 1;
const RADIUS = 0.4;
const CYL_H = 1.2; // capsule cylinder height; total height = CYL_H + 2*RADIUS
const EYE = 1.55;
const CAM_DIST = 6.5;
const TOD_ORDER = ['morning', 'day', 'dusk', 'night'];
// HUD teleport / camera presets (town x/y coords unless free: true uses Three x/y/z)
const PRESET_KEYS = ['Digit5', 'Digit6', 'Digit7', 'Digit8', 'Digit9', 'Digit0', 'Minus'];
const PRESETS = [
  { id: 'aarati', label: 'Barahi Ghat Aarati', x: 16, y: -8.6, yaw: Math.PI, pitch: 0.02 },
  { id: 'tal_barahi', label: 'Tal Barahi Island', free: true, pos: [-62, 15, 56], look: [-40, 10, 95] },
  { id: 'harley', label: 'Sahil Harley Bay', x: -63, y: 5.2, yaw: Math.PI / 2, pitch: 0.03 },
  { id: 'bazaar', label: 'Bazaar Arch', x: -55, y: 46, yaw: 0, pitch: 0.02 },
  { id: 'hill', label: 'Hill Overlook', x: 71, y: 199, yaw: 2.78, pitch: -0.02 },
  { id: 'pame', label: 'Pame Wetlands', free: true, pos: [-1300, 30, 430], look: [-160, 18, 90] },
  { id: 'shanti', label: 'Shanti Stupa Overlook', free: true, pos: [-340, 165, 760], look: [-30, 25, -40] },
];
const presetEl = document.getElementById('presets');
PRESETS.forEach((p, i) => {
  const b = document.createElement('button');
  b.dataset.preset = p.id;
  b.textContent = p.label;
  b.title = `Key ${PRESET_KEYS[i].replace('Digit', '').replace('Minus', '-')}`;
  b.addEventListener('click', () => window.__viewer?.gotoPreset(p.id));
  presetEl.appendChild(b);
});
const LOD_DIST = {
  harley: 28, harley_touring: 28, rowboat: 45, tea_stall: 50, ticket_kiosk: 60, lamp_post: 55,
  chautari: 65, bazaar_arch: 120, bus: 120, broadleaf_tree: 80, pine_tree: 80,
  tal_barahi: 135,
};
const MAX_DIST = {
  harley: 70, harley_touring: 70, rowboat: 110, tea_stall: 100, ticket_kiosk: 110,
  lamp_post: 110, chautari: 150,
};
const NO_SHADOW = new Set(['rowboat']);

const statusEl = document.getElementById('status');
const statsEl = document.getElementById('stats');
function setStatus(t) {
  statusEl.textContent = t;
  statusEl.classList.remove('hidden');
}

// ---------------------------------------------------------------- renderer
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(68, window.innerWidth / window.innerHeight, 0.1, 12000);
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setClearColor('#0d1729');
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate = false; // static scenery: re-render on TOD change / when player moves far
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
document.getElementById('app').appendChild(renderer.domElement);
const canvas = renderer.domElement;
const finePointer = window.matchMedia?.('(pointer: fine)')?.matches !== false;

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

// ---------------------------------------------------------------- lights
const hemi = new THREE.HemisphereLight('#bcd7f2', '#6a5f4e', 0.9);
scene.add(hemi);
const sun = new THREE.DirectionalLight('#fff3dd', 3.0);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
const sc = sun.shadow.camera;
sc.left = -48; sc.right = 48; sc.top = 48; sc.bottom = -48; sc.near = 1; sc.far = 320;
sc.updateProjectionMatrix();
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.035;
scene.add(sun, sun.target);
const SUN_DIST = 150;
const sunDir = new THREE.Vector3(0.22, 0.86, 0.42).normalize();

// ---------------------------------------------------------------- input
const keys = new Set();
let jumpQueued = false;
let camYaw = 0;
let camPitch = 0.0;
let freeCam = null; // { pos, look } for presets outside the walkable terrain
let activePreset = null;
const joy = { active: false, id: -1, ox: 0, oy: 0, x: 0, y: 0 };
const joyEl = document.getElementById('joy'), joyKnob = document.getElementById('joy-knob');
const look = { id: null, x: 0, y: 0, touch: false };
const isTouch = (e) => e.pointerType === 'touch';
const clamp = THREE.MathUtils.clamp;

function applyLook(dx, dy, sens) {
  if (freeCam) return;
  camYaw -= dx * sens;
  camPitch = clamp(camPitch + dy * sens * 0.85, -0.15, 0.9);
}

canvas.addEventListener('click', () => {
  if (finePointer && document.pointerLockElement !== canvas) canvas.requestPointerLock?.();
});
document.addEventListener('mousemove', (e) => {
  if (document.pointerLockElement === canvas) applyLook(e.movementX || 0, e.movementY || 0, 0.0026);
});
canvas.addEventListener('pointerdown', (e) => {
  if (isTouch(e)) {
    document.body.classList.add('touch');
    if (e.clientX < window.innerWidth * 0.45 && e.clientY > window.innerHeight * 0.25) {
      joy.active = true; joy.id = e.pointerId; joy.ox = e.clientX; joy.oy = e.clientY; joy.x = 0; joy.y = 0;
      joyEl.style.display = 'block';
      joyEl.style.left = e.clientX + 'px'; joyEl.style.top = e.clientY + 'px';
      joyKnob.style.transform = 'translate(0px, 0px)';
    } else {
      look.id = e.pointerId; look.x = e.clientX; look.y = e.clientY; look.touch = true;
    }
    e.preventDefault();
    return;
  }
  if (e.button === 0 && document.pointerLockElement !== canvas) {
    look.id = 'mouse'; look.x = e.clientX; look.y = e.clientY; look.touch = false;
  }
});
window.addEventListener('pointermove', (e) => {
  if (joy.active && e.pointerId === joy.id) {
    let dx = e.clientX - joy.ox, dy = e.clientY - joy.oy;
    const len = Math.hypot(dx, dy), R = 46;
    if (len > R) { dx *= R / len; dy *= R / len; }
    joy.x = dx / R; joy.y = dy / R;
    joyKnob.style.transform = `translate(${dx}px, ${dy}px)`;
    e.preventDefault();
    return;
  }
  if (look.id === e.pointerId || (look.id === 'mouse' && e.pointerType === 'mouse' && e.buttons)) {
    const dx = e.clientX - look.x, dy = e.clientY - look.y;
    look.x = e.clientX; look.y = e.clientY;
    applyLook(dx, dy, look.touch ? 0.0045 : 0.0034);
  }
});
function endPointer(e) {
  if (joy.active && e.pointerId === joy.id) {
    joy.active = false; joy.id = -1; joy.x = 0; joy.y = 0; joyEl.style.display = 'none';
  }
  if (look.id === e.pointerId || (look.id === 'mouse' && e.pointerType === 'mouse')) look.id = null;
}
window.addEventListener('pointerup', endPointer);
window.addEventListener('pointercancel', endPointer);

window.addEventListener('keydown', (e) => {
  keys.add(e.code);
  if (freeCam && (/^Key[WASD]$/.test(e.code) || /^Arrow/.test(e.code) || e.code === 'Space')) {
    freeCam = null; activePreset = null; syncPresetButtons();
  }
  if (e.code === 'Space') { if (!e.repeat) jumpQueued = true; e.preventDefault(); }
  if (e.code === 'KeyR') window.dispatchEvent(new Event('reset-player'));
  if (e.code === 'KeyP') { statsEl.classList.toggle('hidden'); e.preventDefault(); }
  if (/^Digit[1-4]$/.test(e.code)) setTOD(TOD_ORDER[Number(e.code.slice(5)) - 1]);
  const pk = PRESET_KEYS.indexOf(e.code);
  if (pk >= 0 && window.__viewer) { window.__viewer.gotoPreset(PRESETS[pk].id); e.preventDefault(); }
});
window.addEventListener('keyup', (e) => keys.delete(e.code));
window.addEventListener('blur', () => keys.clear());

const jumpBtn = document.getElementById('btn-jump');
jumpBtn.addEventListener('pointerdown', (e) => { jumpQueued = true; e.preventDefault(); e.stopPropagation(); });
document.getElementById('joy-zone').addEventListener('pointerdown', (e) => e.preventDefault());

// ---------------------------------------------------------------- audio (optional, starts on user click)
const audio = { ctx: null, master: null, on: false, nextHarley: 0 };
function ensureAudio() {
  if (audio.ctx) return;
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) throw new Error('Web Audio not available');
  const ctx = new AC();
  audio.ctx = ctx;
  const master = ctx.createGain(); master.gain.value = 0.0; master.connect(ctx.destination);
  audio.master = master;
  // deterministic noise buffer
  const len = ctx.sampleRate * 2;
  const buf = ctx.createBuffer(1, len, ctx.sampleRate);
  const d = buf.getChannelData(0); let s = 1234567;
  for (let i = 0; i < len; i++) { s = (s * 1664525 + 1013904223) >>> 0; d[i] = (s / 4294967296) * 2 - 1; }
  // lake breeze bed
  const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
  const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 420; lp.Q.value = 0.3;
  const g = ctx.createGain(); g.gain.value = 0.055;
  const lfo = ctx.createOscillator(); lfo.frequency.value = 0.13;
  const lfoG = ctx.createGain(); lfoG.gain.value = 0.025;
  lfo.connect(lfoG); lfoG.connect(g.gain);
  src.connect(lp); lp.connect(g); g.connect(master); src.start(); lfo.start();
  // water lapping
  const src2 = ctx.createBufferSource(); src2.buffer = buf; src2.loop = true; src2.playbackRate.value = 1.37;
  const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 950; bp.Q.value = 0.6;
  const g2 = ctx.createGain(); g2.gain.value = 0.02;
  src2.connect(bp); bp.connect(g2); g2.connect(master); src2.start();
}
function playHarley() {
  const ctx = audio.ctx;
  const t0 = ctx.currentTime;
  const osc = ctx.createOscillator(); osc.type = 'sawtooth'; osc.frequency.setValueAtTime(46, t0);
  const osc2 = ctx.createOscillator(); osc2.type = 'square'; osc2.frequency.setValueAtTime(69, t0);
  const lfo = ctx.createOscillator(); lfo.frequency.value = 12.5;
  const lfoF = ctx.createGain(); lfoF.gain.value = 5;
  lfo.connect(lfoF); lfoF.connect(osc.frequency); lfoF.connect(osc2.frequency);
  const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 340; lp.Q.value = 1.2;
  const g = ctx.createGain();
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(0.11, t0 + 1.3);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + 4.4);
  osc.connect(lp); osc2.connect(lp); lp.connect(g); g.connect(audio.master);
  osc.start(t0); osc2.start(t0); lfo.start(t0);
  osc.stop(t0 + 4.5); osc2.stop(t0 + 4.5); lfo.stop(t0 + 4.5);
}
async function setSound(on) {
  ensureAudio();
  audio.on = !!on;
  if (audio.on) {
    try { await audio.ctx.resume(); } catch { /* resume needs a gesture; click already is one */ }
    audio.master.gain.setTargetAtTime(0.9, audio.ctx.currentTime, 0.4);
    audio.nextHarley = audio.ctx.currentTime + 2.0;
  } else {
    audio.master.gain.setTargetAtTime(0.0, audio.ctx.currentTime, 0.25);
  }
  const b = document.getElementById('btn-sound');
  b.textContent = audio.on ? 'Sound: on' : 'Sound: off';
  b.classList.toggle('active', audio.on);
  b.setAttribute('aria-pressed', String(audio.on));
}
document.getElementById('btn-sound').addEventListener('click', () => { setSound(!audio.on).catch((e) => console.warn(e)); });
document.querySelectorAll('[data-tod]').forEach((b) => b.addEventListener('click', () => setTOD(b.dataset.tod)));

// ---------------------------------------------------------------- state shared with the frame loop
let sky = null;
let water = null;
let lampMat = null;
let instancers = [];
const heroLods = [];
let terrain = null;
let town = null;
let kitGeos = {};
let loadMode = 'fallback';
let currentTOD = 'day';
let shadowDirty = true;
let t0 = performance.now();

// ---------------------------------------------------------------- placements
const UP = new THREE.Vector3(0, 1, 0);
const _q = new THREE.Quaternion(), _p = new THREE.Vector3(), _s = new THREE.Vector3();

function addPlacements(lists) {
  const place = (kit, x, y, z, yawDeg = 0, scale = 1, tint = null) => {
    if (!kitGeos[kit]) return;
    _p.set(x, z, -y);
    _q.setFromAxisAngle(UP, THREE.MathUtils.degToRad(yawDeg));
    _s.setScalar(scale);
    const m = new THREE.Matrix4().compose(_p, _q, _s);
    (lists[kit] ||= []).push({ m, t: tint });
  };
  for (const h of town.houses) place(h.template, h.x, h.y, 0, h.yaw, 1);
  for (const h of town.hill_houses) place(h.template, h.x, h.y, h.z, h.yaw, h.scale);
  for (const t of town.trees) place(t.kit, t.x, t.y, t.z, 0, t.scale);
  for (const l of town.lamps) place(l.kit, l.x, l.y, l.z, l.yaw, 1);
  for (const b of town.boats) place(b.kit, b.x, b.y, b.z, b.yaw, 1, b.tint);
  for (const s of town.stalls) place(s.kit, s.x, s.y, s.z, s.yaw, 1);
  for (const s of town.harley_spots) place(s.kit, s.x, s.y, s.z, s.yaw, 1, s.tint);
  for (const c of town.chautari_spots) place(c.kit, c.x, c.y, c.z, c.yaw, 1);
  for (const a of town.arches) place(a.kit, a.x, a.y, a.z, a.yaw, 1);
  for (const k of town.kiosks) place(k.kit, k.x, k.y, k.z, k.yaw, 1);
  for (const b of town.parked_bus) place(b.kit, b.x, b.y, b.z, b.yaw, 1);
  return lists;
}

function buildInstancers(lists, material) {
  for (const [kit, items] of Object.entries(lists)) {
    const g = kitGeos[kit];
    if (!g || !items.length) continue;
    const lodDist = LOD_DIST[kit] ?? 85;
    const inst = new LodInstancer(kit, g.lod0, g.lod1, material, lodDist, !NO_SHADOW.has(kit), MAX_DIST[kit] ?? Infinity);
    for (const it of items) inst.add(it.m, it.t);
    inst.finalize(scene);
    instancers.push(inst);
  }
}

function buildFallbackHouses(material) {
  const boxGeo = new THREE.BoxGeometry(1, 1, 1);
  const add = (items, colorFn) => {
    if (!items.length) return;
    const mesh = new THREE.InstancedMesh(boxGeo, material, items.length);
    const dummy = new THREE.Object3D(), col = new THREE.Color();
    items.forEach((it, i) => {
      const t = town.templates[it.template] || { w: 5, d: 4, body_h: 6 };
      const bodyH = t.body_h * (it.scale || 1), w = t.w * (it.scale || 1), d = t.d * (it.scale || 1);
      dummy.position.set(it.x, (it.z || 0) + bodyH / 2, -it.y);
      dummy.rotation.set(0, THREE.MathUtils.degToRad(it.yaw || 0), 0);
      dummy.scale.set(w, bodyH, d);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(i, col.set(colorFn(t)));
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    mesh.castShadow = true; mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    scene.add(mesh);
  };
  add(town.houses, (t) => t.wall || '#d6cec0');
  add(town.hill_houses, (t) => t.wall || '#d6cec0');
}

// ---------------------------------------------------------------- sky / TOD
function updateSun() {
  sun.target.position.set(player.position.x, player.position.y, player.position.z);
  sun.position.copy(sun.target.position).addScaledVector(sunDir, SUN_DIST);
  sun.target.updateMatrixWorld();
  sun.updateMatrixWorld();
}

function setTOD(name) {
  const cfg = TODS[name];
  if (!cfg || !sky || !water) return;
  currentTOD = name;
  sunDir.set(cfg.sunDir[0], cfg.sunDir[1], cfg.sunDir[2]).normalize();
  sun.color.set(cfg.sunColor); sun.intensity = cfg.sunIntensity;
  hemi.color.set(cfg.hemiSky); hemi.groundColor.set(cfg.hemiGround); hemi.intensity = cfg.hemiIntensity;
  scene.fog.color.set(cfg.fog); scene.fog.near = cfg.fogNear; scene.fog.far = cfg.fogFar;
  renderer.toneMappingExposure = cfg.exposure;
  sky.setTOD(name);
  water.setTOD(cfg);
  if (lampMat) { lampMat.visible = cfg.lampGlow > 0.05; lampMat.opacity = Math.max(0.2, cfg.lampGlow); }
  if (window.__pkStats) window.__pkStats.tod = name;
  document.querySelectorAll('[data-tod]').forEach((b) => b.classList.toggle('active', b.dataset.tod === name));
  updateSun();
  shadowDirty = true;
}

// ---------------------------------------------------------------- Jolt + character (set up in main)
let Jolt = null, jolt = null, physicsSystem = null, bodyInterface = null, character = null;
let movingBPFilter = null, movingLayerFilter = null, bodyFilter = null, shapeFilter = null, updateSettings = null;
let tmpVec = null, tmpRVec = null;
let player = null;
let vy = 0;
const startPos = new THREE.Vector3();
let startCamYaw = 0;
const lastShadowPos = new THREE.Vector3(1e9, 1e9, 1e9);

function updateCamera() {
  if (freeCam) {
    camera.position.copy(freeCam.pos);
    camera.lookAt(freeCam.look);
    return;
  }
  const camTarget = _p.set(player.position.x, player.position.y + EYE, player.position.z);
  const cp = Math.cos(camPitch), sp = Math.sin(camPitch);
  camera.position.set(
    camTarget.x + Math.sin(camYaw) * cp * CAM_DIST,
    camTarget.y + sp * CAM_DIST + 0.05,
    camTarget.z + Math.cos(camYaw) * cp * CAM_DIST
  );
  camera.lookAt(camTarget);
}

function refreshLods(force = false) {
  for (const inst of instancers) inst.update(camera.position, force);
}

function respawn() {
  tmpRVec.Set(startPos.x, startPos.y + 0.1, startPos.z);
  character.SetPosition(tmpRVec);
  tmpVec.Set(0, 0, 0);
  character.SetLinearVelocity(tmpVec);
  vy = 0;
  camYaw = startCamYaw;
  camPitch = 0.0;
  freeCam = null;
  activePreset = null;
  syncPresetButtons();
  shadowDirty = true;
}
window.addEventListener('reset-player', respawn);

const fwd = new THREE.Vector3(), right = new THREE.Vector3(), wish = new THREE.Vector3();

function syncPresetButtons() {
  document.querySelectorAll('[data-preset]').forEach((b) => b.classList.toggle('active', b.dataset.preset === activePreset));
}

function gotoPreset(id) {
  const p = PRESETS.find((q) => q.id === id);
  if (!p || !character) return null;
  activePreset = p.id;
  syncPresetButtons();
  if (p.free) {
    freeCam = { pos: new THREE.Vector3(...p.pos), look: new THREE.Vector3(...p.look) };
    updateCamera();
    refreshLods(true);
    return { preset: p.id, free: true, cam: camera.position.toArray().map((n) => +n.toFixed(2)) };
  }
  freeCam = null;
  return { preset: p.id, ...window.__viewer.teleport(p.x, p.y, p.yaw, p.pitch) };
}

function step(dt) {
  const pos = character.GetPosition();
  fwd.set(-Math.sin(camYaw), 0, -Math.cos(camYaw));
  right.set(Math.cos(camYaw), 0, -Math.sin(camYaw));
  const kf = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
  const kr = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0);
  const f = clamp(kf + (joy.active ? -joy.y : 0), -1, 1);
  const r = clamp(kr + (joy.active ? joy.x : 0), -1, 1);
  wish.set(0, 0, 0).addScaledVector(fwd, f).addScaledVector(right, r);
  const wl = wish.length();
  if (wl > 1) wish.multiplyScalar(1 / wl);
  const moving = wl > 0.05;
  const speed = keys.has('ShiftLeft') || keys.has('ShiftRight') ? 10.5 : 6.2;

  const onGround = character.GetGroundState() === Jolt.EGroundState_OnGround;
  const jumpNow = jumpQueued;
  jumpQueued = false;
  const lin = character.GetLinearVelocity();
  const curVx = lin.GetX(), curVz = lin.GetZ();

  if (onGround) {
    if (jumpNow) { vy = 8.6; vy += -26 * dt; }
    else vy = -2.0; // keep glued to steps and slopes
    tmpVec.Set(moving ? wish.x * speed : 0, vy, moving ? wish.z * speed : 0);
    character.SetLinearVelocity(tmpVec);
  } else {
    vy -= 26 * dt;
    tmpVec.Set(curVx + (wish.x * speed - curVx) * 0.35 * dt * 6, vy, curVz + (wish.z * speed - curVz) * 0.35 * dt * 6);
    character.SetLinearVelocity(tmpVec);
  }

  character.ExtendedUpdate(dt, character.GetUp(), updateSettings, movingBPFilter, movingLayerFilter,
    bodyFilter, shapeFilter, jolt.GetTempAllocator());

  const np = character.GetPosition();
  const nx = np.GetX(), ny = np.GetY(), nz = np.GetZ();
  if (!Number.isFinite(nx) || ny < -3.0 || ny > 70) { respawn(); }
  else {
    player.position.set(nx, ny, nz);
    if (player.position.distanceToSquared(lastShadowPos) > 144) { shadowDirty = true; lastShadowPos.copy(player.position); }
  }
  void pos;
  updateCamera();
  updateSun();
}

// ---------------------------------------------------------------- boot
async function main() {
  setStatus('Loading town data…');
  town = await (await fetch('town.json')).json();
  scene.fog = new THREE.Fog('#b8d4ea', 20, 2400);

  const manifestRef = town.models;
  const { kits, manifest } = await loadKits('', manifestRef.manifest, (name) => setStatus(`Loading 3D kits… ${name}`));
  kitGeos = kits;
  loadMode = 'glb';
  const kitMaterialShared = kitMaterial();

  setStatus('Loading terrain…');
  terrain = await loadTerrain(town.terrain, '');
  const terrainMesh = await terrain.buildMesh(town.terrain.splat);
  scene.add(terrainMesh);

  setStatus('Loading sky and lake…');
  sky = createSky();
  scene.add(sky.group);
  if (manifest.himalaya && manifest.himalaya.file) {
    try {
      sky.setHimalaya(await loadHimalaya('', manifest.himalaya.file));
    } catch (err) {
      console.warn('[pokhara] himalaya load failed:', err);
    }
  }
  water = createWater(town.water);
  water.setTOD(TODS.day);
  scene.add(water.mesh);

  // ---- ground surfaces + kerbs / walls / steps / paint as instanced boxes
  const boxMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9, metalness: 0 });
  const boxGeo = new THREE.BoxGeometry(1, 1, 1);
  const dummy = new THREE.Object3D(), col = new THREE.Color();
  function addBoxes(items, castShadow, lift = 0) {
    if (!items.length) return null;
    const mesh = new THREE.InstancedMesh(boxGeo, boxMat, items.length);
    items.forEach((b, i) => {
      dummy.position.set(b.x, (b.z0 + b.z1) / 2 - lift, -b.y);
      dummy.rotation.set(0, THREE.MathUtils.degToRad(b.yaw || 0), 0);
      dummy.scale.set(b.w, b.z1 - b.z0, b.d);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(i, col.set(b.color));
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    mesh.castShadow = castShadow;
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    scene.add(mesh);
    return mesh;
  }
  addBoxes(town.ground, false, 0.03); // sitting 3 cm lower avoids z-fighting with the heightmap
  addBoxes(town.boxes.filter((b) => b.shadow), true);
  addBoxes(town.boxes.filter((b) => !b.shadow), false);

  // ---- prayer flags + festoon bulbs (instanced boxes)
  const flagColors = town.flags.colors;
  const flagItems = [];
  town.flags.strings.forEach((s, sIdx) => {
    for (let i = 0; i < s.n; i++) {
      const t = (i + 0.5) / s.n;
      flagItems.push({
        x: s.x, y: s.y0 + (s.y1 - s.y0) * t, z: s.z_end - s.sag * Math.sin(Math.PI * t),
        w: 0.08, h: s.height, d: s.width, color: flagColors[(i + sIdx) % flagColors.length],
      });
    }
  });
  for (const pts of town.flags.festoons) for (const p of pts) flagItems.push({ x: p[0], y: p[1], z: p[2], w: 0.14, h: 0.16, d: 0.14, color: flagColors[4] });
  {
    const mesh = new THREE.InstancedMesh(boxGeo, boxMat, flagItems.length);
    flagItems.forEach((f, i) => {
      dummy.position.set(f.x, f.z, -f.y);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.set(f.w, f.h, f.d);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(i, col.set(f.color));
    });
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
    mesh.castShadow = false; mesh.receiveShadow = false;
    mesh.matrixAutoUpdate = false;
    scene.add(mesh);
  }

  // ---- lamp glows (visible at dusk/night)
  {
    const lampGeo = new THREE.SphereGeometry(0.17, 8, 6);
    lampMat = new THREE.MeshBasicMaterial({ color: 0xffd28a, transparent: true, opacity: 0.8, fog: false });
    const mesh = new THREE.InstancedMesh(lampGeo, lampMat, town.lamps.length);
    town.lamps.forEach((l, i) => {
      dummy.position.set(l.x, l.z + 1.24, -l.y);
      dummy.rotation.set(0, 0, 0);
      dummy.scale.setScalar(1);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
    });
    mesh.instanceMatrix.needsUpdate = true;
    mesh.visible = false;
    mesh.frustumCulled = false;
    mesh.matrixAutoUpdate = false;
    scene.add(mesh);
  }

  // ---- GLB kits: instanced LOD meshes + hero THREEE.LOD landmarks
  if (kits) {
    const lists = addPlacements({});
    buildInstancers(lists, kitMaterialShared);
    for (const lm of (town.landmarks || [])) {
      const g = kitGeos[lm.kit];
      if (!g) continue;
      const lod = new THREE.LOD();
      const m0 = new THREE.Mesh(g.lod0, kitMaterialShared); m0.castShadow = true; m0.receiveShadow = true;
      const m1 = new THREE.Mesh(g.lod1, kitMaterialShared); m1.castShadow = true; m1.receiveShadow = true;
      lod.addLevel(m0, 0); lod.addLevel(m1, 135);
      lod.position.set(lm.x, lm.z, -lm.y);
      lod.rotation.y = THREE.MathUtils.degToRad(lm.yaw || 0);
      lod.updateMatrix();
      lod.matrixAutoUpdate = false;
      scene.add(lod);
      heroLods.push(lod);
    }
  } else {
    buildFallbackHouses(boxMat);
    loadMode = 'fallback';
  }

  // ---- Jolt physics
  setStatus('Starting Jolt physics…');
  Jolt = await initJolt();
  const objectFilter = new Jolt.ObjectLayerPairFilterTable(2);
  objectFilter.EnableCollision(LAYER_NON_MOVING, LAYER_MOVING);
  objectFilter.EnableCollision(LAYER_MOVING, LAYER_MOVING);
  const bpInterface = new Jolt.BroadPhaseLayerInterfaceTable(2, 2);
  bpInterface.MapObjectToBroadPhaseLayer(LAYER_NON_MOVING, new Jolt.BroadPhaseLayer(0));
  bpInterface.MapObjectToBroadPhaseLayer(LAYER_MOVING, new Jolt.BroadPhaseLayer(1));
  const joltSettings = new Jolt.JoltSettings();
  joltSettings.mMaxWorkerThreads = 2;
  joltSettings.mObjectLayerPairFilter = objectFilter;
  joltSettings.mBroadPhaseLayerInterface = bpInterface;
  joltSettings.mObjectVsBroadPhaseLayerFilter = new Jolt.ObjectVsBroadPhaseLayerFilterTable(bpInterface, 2, objectFilter, 2);
  jolt = new Jolt.JoltInterface(joltSettings);
  Jolt.destroy(joltSettings);
  physicsSystem = jolt.GetPhysicsSystem();
  bodyInterface = physicsSystem.GetBodyInterface();

  const JOLT_UP = new Jolt.Vec3(0, 1, 0);
  const idQuat = Jolt.Quat.prototype.sIdentity();
  function addStatic(shape, x, y, z, rotation) {
    const cs = new Jolt.BodyCreationSettings(shape, new Jolt.RVec3(x, y, z), rotation, Jolt.EMotionType_Static, LAYER_NON_MOVING);
    const body = bodyInterface.CreateBody(cs);
    bodyInterface.AddBody(body.GetID(), Jolt.EActivation_Activate);
    Jolt.destroy(cs);
  }
  function addStaticBox(x, y, z, hx, hy, hz, yawRad) {
    const shape = new Jolt.BoxShape(new Jolt.Vec3(hx, hy, hz), 0.03, null);
    const rot = yawRad ? Jolt.Quat.prototype.sRotation(JOLT_UP, yawRad) : idQuat;
    addStatic(shape, x, y, z, rot);
  }

  // terrain heightfield collider (256x256, footprint x[-256,256] z[-272,16])
  try {
    const hfArr = new Jolt.ArrayFloat();
    for (let i = 0; i < terrain.joltHeights.length; i++) hfArr.push_back(terrain.joltHeights[i]);
    const hf = new Jolt.HeightFieldShapeSettings();
    hf.mSampleCount = terrain.gridN;
    hf.mHeightSamples = hfArr;
    hf.mScale = new Jolt.Vec3(terrain.scaleX, 1, terrain.scaleZ);
    hf.mOffset = new Jolt.Vec3(terrain.x0, 0, -terrain.y1);
    const res = hf.Create();
    if (res.IsValid && !res.IsValid()) console.warn('[pokhara] heightfield create returned invalid result');
    addStatic(res.Get(), 0, 0, 0, idQuat);
    window.__pkHeightfield = true;
  } catch (err) {
    console.warn('[pokhara] heightfield collider failed:', err);
    window.__pkHeightfield = false;
  }

  // kerbs, steps, walls, jetty, drains...
  for (const b of town.boxes) {
    if (!b.collider) continue;
    addStaticBox(b.x, (b.z0 + b.z1) / 2, -b.y, b.w / 2, (b.z1 - b.z0) / 2, b.d / 2, THREE.MathUtils.degToRad(b.yaw || 0));
  }
  // houses + hill houses
  for (const h of town.houses) {
    const t = town.templates[h.template] || { w: 5, d: 4, body_h: 6 };
    addStaticBox(h.x, t.body_h / 2, -h.y, t.w / 2, t.body_h / 2, t.d / 2, THREE.MathUtils.degToRad(h.yaw || 0));
  }
  for (const h of town.hill_houses) {
    const t = town.templates[h.template] || { w: 5, d: 4, body_h: 6 };
    const bh = t.body_h * h.scale;
    addStaticBox(h.x, h.z + bh / 2, -h.y, (t.w * h.scale) / 2, bh / 2, (t.d * h.scale) / 2, THREE.MathUtils.degToRad(h.yaw || 0));
  }
  for (const k of town.kiosks) addStaticBox(k.x, k.z + k.h / 2, -k.y, k.w / 2, k.h / 2, k.d / 2, THREE.MathUtils.degToRad(k.yaw || 0));
  for (const b of town.parked_bus) addStaticBox(b.x, b.z + b.h / 2, -b.y, b.w / 2, b.h / 2, b.d / 2, THREE.MathUtils.degToRad(b.yaw || 0));

  // ---- player capsule + CharacterVirtual
  const start = town.start;
  startPos.set(start.x, start.z, -start.y);
  // town.start.yaw is the town-space look heading; camYaw 0 looks north (-Z), pi looks south (+Z, out over the lake)
  startCamYaw = Math.PI + start.yaw;
  camYaw = startCamYaw;
  player = new THREE.Group();
  const bodyGeo = new THREE.CapsuleGeometry(RADIUS, CYL_H, 6, 12);
  bodyGeo.translate(0, CYL_H / 2 + RADIUS, 0);
  const bodyMesh = new THREE.Mesh(bodyGeo, new THREE.MeshStandardMaterial({ color: '#e8b04a', roughness: 0.6 }));
  bodyMesh.castShadow = true;
  const headMesh = new THREE.Mesh(new THREE.SphereGeometry(RADIUS * 0.82, 16, 12), new THREE.MeshStandardMaterial({ color: '#d9a07a', roughness: 0.7 }));
  headMesh.position.y = CYL_H + 2 * RADIUS + RADIUS * 0.55;
  headMesh.castShadow = true;
  player.add(bodyMesh, headMesh);
  player.position.copy(startPos);
  scene.add(player);

  const charShape = new Jolt.RotatedTranslatedShapeSettings(
    new Jolt.Vec3(0, CYL_H / 2 + RADIUS, 0), idQuat,
    new Jolt.CapsuleShapeSettings(CYL_H / 2, RADIUS)
  ).Create().Get();
  const charSettings = new Jolt.CharacterVirtualSettings();
  charSettings.mMass = 80;
  charSettings.mMaxSlopeAngle = THREE.MathUtils.degToRad(50);
  charSettings.mMaxStrength = 100;
  charSettings.mShape = charShape;
  charSettings.mBackFaceMode = Jolt.EBackFaceMode_CollideWithBackFaces;
  charSettings.mCharacterPadding = 0.02;
  charSettings.mPenetrationRecoverySpeed = 1.0;
  charSettings.mPredictiveContactDistance = 0.1;
  charSettings.mSupportingVolume = new Jolt.Plane(Jolt.Vec3.prototype.sAxisY(), -RADIUS);
  character = new Jolt.CharacterVirtual(charSettings, new Jolt.RVec3(startPos.x, startPos.y + 0.05, startPos.z), idQuat, physicsSystem);

  movingBPFilter = new Jolt.DefaultBroadPhaseLayerFilter(jolt.GetObjectVsBroadPhaseLayerFilter(), LAYER_MOVING);
  movingLayerFilter = new Jolt.DefaultObjectLayerFilter(jolt.GetObjectLayerPairFilter(), LAYER_MOVING);
  bodyFilter = new Jolt.BodyFilter();
  shapeFilter = new Jolt.ShapeFilter();
  updateSettings = new Jolt.ExtendedUpdateSettings();
  tmpVec = new Jolt.Vec3();
  tmpRVec = new Jolt.RVec3();

  jolt.Step(1 / 60, 1);
  for (let i = 0; i < 8; i++) {
    tmpVec.Set(0, i === 0 ? -2 : 0, 0);
    if (i === 0) character.SetLinearVelocity(tmpVec);
    character.ExtendedUpdate(1 / 60, character.GetUp(), updateSettings, movingBPFilter, movingLayerFilter, bodyFilter, shapeFilter, jolt.GetTempAllocator());
  }
  {
    const sp = character.GetPosition();
    player.position.set(sp.GetX(), sp.GetY(), sp.GetZ());
  }

  // ---- initial TOD + camera + LODs
  water.update(0);
  sky.update(0);
  setTOD('day');
  updateCamera();
  updateSun();
  if (kits) refreshLods(true);

  try { await renderer.compileAsync(scene, camera); } catch (err) { console.warn('[pokhara] compileAsync:', err); }

  t0 = performance.now();
  shadowDirty = true;
  requestAnimationFrame(frame);

  setStatus(`Jolt ready · ${instancers.reduce((a, i) => a + i.items.length, 0)} kit instances · LOD0/LOD1 · WASD to walk`);
  setTimeout(() => statusEl.classList.add('hidden'), 7000);

  // ---- debug / test hooks
  window.__pkStats = {
    calls: 0, triangles: 0, textures: 0, geometries: 0, fps: 0, mode: loadMode, tod: currentTOD,
    pos: [0, 0, 0], kits: Object.keys(kitGeos).length, heightfield: !!window.__pkHeightfield,
    houses: town.houses.length, hillHouses: town.hill_houses.length, trees: town.trees.length,
    instances: instancers.reduce((a, i) => a + i.items.length, 0),
  };
  window.__viewer = {
    scene, camera, renderer, town, terrain, sky, water, character, jolt, instancers, heroLods,
    get pos() { return player.position.clone(); },
    get tod() { return currentTOD; },
    get preset() { return activePreset; },
    get audioOn() { return audio.on; },
    get audioState() { return audio.ctx ? audio.ctx.state : 'none'; },
    setTOD, setSound, gotoPreset,
    presets: PRESETS.map((p) => ({ id: p.id, label: p.label })),
    // camYaw convention: 0 faces north (-Z), +90deg faces west (-X), -90deg faces east (+X)
    setLook(yawRad, pitchRad) {
      if (yawRad !== undefined) camYaw = yawRad;
      if (pitchRad !== undefined) camPitch = clamp(pitchRad, -0.15, 0.9);
      updateCamera();
      refreshLods(true);
    },
    teleport(tx, ty, yawRad, pitchRad) {
      const z = terrain.zAt(tx, ty) + 0.15;
      tmpRVec.Set(tx, z, -ty);
      character.SetPosition(tmpRVec);
      tmpVec.Set(0, 0, 0);
      character.SetLinearVelocity(tmpVec);
      vy = 0;
      if (yawRad !== undefined) camYaw = yawRad;
      if (pitchRad !== undefined) camPitch = clamp(pitchRad, -0.15, 0.9);
      for (let i = 0; i < 10; i++) character.ExtendedUpdate(1 / 60, character.GetUp(), updateSettings, movingBPFilter, movingLayerFilter, bodyFilter, shapeFilter, jolt.GetTempAllocator());
      const sp = character.GetPosition();
      player.position.set(sp.GetX(), sp.GetY(), sp.GetZ());
      updateCamera();
      updateSun();
      refreshLods(true);
      shadowDirty = true;
      return { x: +player.position.x.toFixed(3), y: +player.position.y.toFixed(3), townY: +(-player.position.z).toFixed(3) };
    },
    // run the real character controller synchronously with keys held ("KeyW" etc.)
    simulate(keyNames, seconds, yawRad) {
      if (yawRad !== undefined) camYaw = yawRad;
      const saved = new Set(keys);
      keys.clear();
      for (const k of keyNames) keys.add(k);
      const n = Math.max(1, Math.round(seconds * 60));
      for (let i = 0; i < n; i++) {
        step(1 / 60);
        jolt.Step(1 / 60, 1);
      }
      keys.clear();
      for (const k of saved) keys.add(k);
      const tx = player.position.x, ty = -player.position.z;
      return {
        x: +tx.toFixed(3), y: +player.position.y.toFixed(3), townY: +ty.toFixed(3),
        zErr: +(player.position.y - terrain.zAt(tx, ty)).toFixed(3),
        onGround: character.GetGroundState() === Jolt.EGroundState_OnGround,
      };
    },
    stats() { return { ...window.__pkStats }; },
  };
  window.__pkReady = true;
}

// ---------------------------------------------------------------- frame loop
let lastFrame = 0, elapsed = 0, fpsFrames = 0, fpsStart = 0, statAt = 0, loggedInfo = false;

function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min((now - lastFrame) / 1000, 1 / 20);
  lastFrame = now;
  if (dt > 0) {
    step(dt);
    jolt.Step(dt, dt > 1 / 55 ? 2 : 1);
    elapsed += dt;
  }
  water.update(elapsed);
  sky.update(elapsed);
  refreshLods();
  if (audio.on && audio.ctx && audio.ctx.currentTime > audio.nextHarley) {
    playHarley();
    audio.nextHarley = audio.ctx.currentTime + 15;
  }
  if (shadowDirty) { renderer.shadowMap.needsUpdate = true; shadowDirty = false; }
  renderer.render(scene, camera);

  fpsFrames++;
  if (fpsStart === 0) fpsStart = now;
  if (now - statAt > 400) {
    const fps = fpsFrames * 1000 / Math.max(1, now - fpsStart);
    fpsFrames = 0; fpsStart = now; statAt = now;
    const info = renderer.info;
    const s = window.__pkStats;
    if (s) {
      s.calls = info.render.calls;
      s.triangles = info.render.triangles;
      s.textures = info.memory.textures;
      s.geometries = info.memory.geometries;
      s.fps = +fps.toFixed(1);
      s.tod = currentTOD;
      const p = player.position;
      s.pos = [+p.x.toFixed(1), +p.y.toFixed(1), +(p.z * -1).toFixed(1)]; // [x, height, town y]
      statsEl.textContent =
        `${s.calls} calls · ${(s.triangles / 1000).toFixed(1)}k tris\n` +
        `${s.textures} tex · ${s.geometries} geo · ${s.fps} fps\n` +
        `TOD ${currentTOD} · ${s.mode} · h=${p.y.toFixed(1)}`;
    }
    if (!loggedInfo) {
      loggedInfo = true;
      console.info(`[pokhara] draw calls ${info.render.calls}, triangles ${info.render.triangles}, textures ${info.memory.textures}, geometries ${info.memory.geometries}, mode ${loadMode}`);
    }
  }
}

main().catch((err) => {
  console.error(err);
  setStatus('Failed to load: ' + (err && err.message ? err.message : err));
  window.__pkError = String((err && err.stack) || err);
});
