// GLB kit loading: each kit has <kit>_LOD0 / <kit>_LOD1 nodes with several solid-colour
// primitives. We bake every primitive's colour into a vertex colour attribute so an
// entire kit LOD is ONE BufferGeometry -> one draw call per InstancedMesh.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const loader = new GLTFLoader();
const IDENTITY = new THREE.Matrix4();
const _v = new THREE.Vector3();
const _nm = new THREE.Matrix3();

function mergeLod(root) {
  if (!root) throw new Error('missing LOD node');
  root.updateMatrixWorld(true);
  const pos = [], nor = [], uvs = [], col = [], idx = [];
  let vbase = 0;
  root.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry;
    const p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv, ix = g.index;
    if (!p || !n || !u) throw new Error('kit mesh missing position/normal/uv');
    const c = o.material.color;
    const m = o.matrixWorld;
    const ident = m.equals(IDENTITY);
    _nm.getNormalMatrix(m);
    for (let i = 0; i < p.count; i++) {
      _v.fromBufferAttribute(p, i);
      if (!ident) _v.applyMatrix4(m);
      pos.push(_v.x, _v.y, _v.z);
      _v.fromBufferAttribute(n, i);
      if (!ident) _v.applyMatrix3(_nm).normalize();
      nor.push(_v.x, _v.y, _v.z);
      uvs.push(u.getX(i), u.getY(i));
      col.push(c.r, c.g, c.b);
    }
    if (ix) for (let i = 0; i < ix.count; i++) idx.push(vbase + ix.getX(i));
    else for (let i = 0; i < p.count; i++) idx.push(vbase + i);
    vbase += p.count;
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(vbase > 65535 ? new THREE.Uint32BufferAttribute(idx, 1) : new THREE.Uint16BufferAttribute(idx, 1));
  g.computeBoundingSphere();
  g.computeBoundingBox();
  return g;
}

export async function loadKits(base, manifestPath, onKit) {
  const manifest = await (await fetch(base + manifestPath)).json();
  const kits = {};
  for (const [name, info] of Object.entries(manifest.kits)) {
    const gltf = await loader.loadAsync(base + info.file);
    const l0 = gltf.scene.getObjectByName(name + '_LOD0');
    const l1 = gltf.scene.getObjectByName(name + '_LOD1') || l0;
    kits[name] = { lod0: mergeLod(l0), lod1: mergeLod(l1) };
    onKit?.(name);
  }
  return { kits, manifest };
}

export function kitMaterial() {
  return new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.87, metalness: 0.02 });
}

// Instanced kit with automatic LOD0/LOD1 swap by camera distance.
export class LodInstancer {
  constructor(kit, geo0, geo1, material, lodDist, castShadow = true, maxDist = Infinity) {
    this.kit = kit;
    this.lodDist = lodDist;
    this.maxDist = maxDist;
    this.geo0 = geo0;
    this.geo1 = geo1;
    this.items = [];
    this.meshes = null;
    this.material = material;
    this.castShadow = castShadow;
    this._lastCam = new THREE.Vector3(1e9, 1e9, 1e9);
    this._c = new THREE.Color();
  }

  add(matrix, tint) {
    this.items.push({ m: matrix.clone(), t: tint || null });
  }

  finalize(scene) {
    const n = this.items.length;
    if (!n) return;
    this.cap = n;
    this.meshes = [this.geo0, this.geo1].map((geo) => {
      const mesh = new THREE.InstancedMesh(geo, this.material, n);
      mesh.castShadow = this.castShadow;
      mesh.receiveShadow = true;
      mesh.frustumCulled = false;
      mesh.matrixAutoUpdate = false;
      mesh.count = 0;
      mesh.visible = false;
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.setColorAt(0, this._c.setRGB(1, 1, 1)); // allocate instanceColor
      mesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
      scene.add(mesh);
      return mesh;
    });
    this.update(new THREE.Vector3(), true);
  }

  // Partition instances into near (LOD0) and far (LOD1) by camera distance.
  update(camPos, force = false) {
    if (!this.meshes) return;
    if (!force && camPos.distanceToSquared(this._lastCam) < 4.0) return; // moved < 2 studs
    this._lastCam.copy(camPos);
    const near = [], far = [];
    const lim = this.lodDist * this.lodDist;
    const limFar = this.maxDist === Infinity ? Infinity : this.maxDist * this.maxDist;
    for (const it of this.items) {
      const e = it.m.elements;
      const dx = e[12] - camPos.x, dy = e[13] - camPos.y, dz = e[14] - camPos.z;
      const d2 = dx * dx + dy * dy + dz * dz;
      if (d2 > limFar) continue; // tiny props drop out past maxDist
      (d2 <= lim ? near : far).push(it);
    }
    const write = (mesh, list) => {
      mesh.count = list.length;
      mesh.visible = list.length > 0;
      for (let i = 0; i < list.length; i++) {
        mesh.setMatrixAt(i, list[i].m);
        if (list[i].t) mesh.setColorAt(i, this._c.setRGB(list[i].t[0], list[i].t[1], list[i].t[2]));
        else mesh.setColorAt(i, this._c.setRGB(1, 1, 1));
      }
      if (list.length) {
        mesh.instanceMatrix.needsUpdate = true;
        mesh.instanceColor.needsUpdate = true;
      }
    };
    write(this.meshes[0], near);
    write(this.meshes[1], far);
  }
}
