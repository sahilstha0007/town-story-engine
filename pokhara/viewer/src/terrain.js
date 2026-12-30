// Heightmap terrain: 16-bit PNG decode (no deps), Three mesh, Jolt grid, splat material.
import * as THREE from 'three';

export async function loadHeightPng(url) {
  const buf = await (await fetch(url)).arrayBuffer();
  const dv = new DataView(buf);
  const u8 = new Uint8Array(buf);
  let p = 8, w = 0, h = 0, bitDepth = 0, colorType = 0;
  const idat = [];
  while (p < buf.byteLength) {
    const len = dv.getUint32(p);
    const type = String.fromCharCode(u8[p + 4], u8[p + 5], u8[p + 6], u8[p + 7]);
    if (type === 'IHDR') {
      w = dv.getUint32(p + 8); h = dv.getUint32(p + 12);
      bitDepth = u8[p + 16]; colorType = u8[p + 17];
      if (u8[p + 20] !== 0) throw new Error('interlaced PNG not supported');
    } else if (type === 'IDAT') {
      idat.push(u8.subarray(p + 8, p + 8 + len));
    } else if (type === 'IEND') break;
    p += 12 + len;
  }
  if (bitDepth !== 16 || colorType !== 0) throw new Error(`expected 16-bit grey PNG, got depth ${bitDepth} type ${colorType}`);
  let total = 0; for (const c of idat) total += c.length;
  const z = new Uint8Array(total); let o = 0;
  for (const c of idat) { z.set(c, o); o += c.length; }
  const raw = new Uint8Array(await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
  const bpp = 2, stride = w * bpp;
  if (raw.length !== h * (stride + 1)) throw new Error('unexpected PNG payload size');
  const out = new Uint16Array(w * h);
  const prev = new Uint8Array(stride), cur = new Uint8Array(stride);
  for (let y = 0; y < h; y++) {
    const base = y * (stride + 1);
    const f = raw[base];
    for (let i = 0; i < stride; i++) {
      const a = i >= bpp ? cur[i - bpp] : 0;
      const b = prev[i];
      const c = i >= bpp ? prev[i - bpp] : 0;
      let v = raw[base + 1 + i];
      if (f === 1) v += a;
      else if (f === 2) v += b;
      else if (f === 3) v += (a + b) >> 1;
      else if (f === 4) {
        const pp = a + b - c;
        const pa = Math.abs(pp - a), pb = Math.abs(pp - b), pc = Math.abs(pp - c);
        v += (pa <= pb && pa <= pc) ? a : (pb <= pc ? b : c);
      } else if (f !== 0) throw new Error('bad PNG filter ' + f);
      cur[i] = v & 255;
    }
    for (let x = 0; x < w; x++) out[y * w + x] = (cur[2 * x] << 8) | cur[2 * x + 1];
    prev.set(cur);
  }
  return { w, h, data: out };
}

export async function loadTerrain(terrain, base = '') {
  const { w, h, data } = await loadHeightPng(base + terrain.heightmap);
  const { x0, x1, y0, y1, zmin, zmax } = terrain;
  const dx = (x1 - x0) / (w - 1), dy = (y1 - y0) / (h - 1);
  const heights = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) heights[i] = zmin + (data[i] / 65535) * (zmax - zmin);

  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  // bilinear terrain height at town (x, y)
  function zAt(x, y) {
    const fc = clamp((x - x0) / dx, 0, w - 1);
    const fr = clamp((y1 - y) / dy, 0, h - 1);
    const c0 = Math.min(w - 2, Math.floor(fc)), r0 = Math.min(h - 2, Math.floor(fr));
    const tx = fc - c0, ty = fr - r0;
    const a = heights[r0 * w + c0], b = heights[r0 * w + c0 + 1];
    const c = heights[(r0 + 1) * w + c0], d = heights[(r0 + 1) * w + c0 + 1];
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty;
  }

  // Jolt heightfield must be a square power-of-2 grid: resample 256x256 over the same
  // footprint (Jolt col i -> x0 + i*scaleX, row j -> z = -y1 + j*scaleZ).
  const gridN = 256;
  const scaleX = (x1 - x0) / (gridN - 1), scaleZ = (y1 - y0) / (gridN - 1);
  const joltHeights = new Float32Array(gridN * gridN);
  for (let j = 0; j < gridN; j++) {
    const y = y1 - j * scaleZ;
    for (let i = 0; i < gridN; i++) joltHeights[j * gridN + i] = zAt(x0 + i * scaleX, y);
  }

  async function buildMesh(splatUrl) {
    const n = w * h;
    const pos = new Float32Array(n * 3), uv = new Float32Array(n * 2);
    for (let r = 0; r < h; r++) {
      const y = y1 - r * dy;
      for (let c = 0; c < w; c++) {
        const i = r * w + c;
        pos[i * 3] = x0 + c * dx;
        pos[i * 3 + 1] = heights[i];
        pos[i * 3 + 2] = -y;
        uv[i * 2] = c / (w - 1);
        uv[i * 2 + 1] = 1 - r / (h - 1);
      }
    }
    const idx = new Uint32Array((w - 1) * (h - 1) * 6);
    let k = 0;
    for (let r = 0; r < h - 1; r++) {
      for (let c = 0; c < w - 1; c++) {
        const a = r * w + c, b = (r + 1) * w + c, d = a + 1, e = b + 1;
        idx[k++] = a; idx[k++] = b; idx[k++] = d;
        idx[k++] = d; idx[k++] = b; idx[k++] = e;
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setIndex(new THREE.BufferAttribute(idx, 1));
    geo.computeVertexNormals();
    geo.computeBoundingSphere();
    geo.computeBoundingBox();

    const splat = await new THREE.TextureLoader().loadAsync(splatUrl);
    splat.colorSpace = THREE.NoColorSpace;
    splat.minFilter = THREE.LinearFilter;
    splat.magFilter = THREE.LinearFilter;
    splat.wrapS = splat.wrapT = THREE.ClampToEdgeWrapping;

    const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.96, metalness: 0 });
    mat.onBeforeCompile = (sh) => {
      sh.uniforms.uSplat = { value: splat };
      sh.uniforms.uColSettlement = { value: new THREE.Color('#96876d') };
      sh.uniforms.uColHill = { value: new THREE.Color('#5d7a3c') };
      sh.uniforms.uColPath = { value: new THREE.Color('#b9aa8d') };
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec2 vTerrUv;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvTerrUv = uv;');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
          varying vec2 vTerrUv;
          uniform sampler2D uSplat;
          uniform vec3 uColSettlement, uColHill, uColPath;`)
        .replace('#include <map_fragment>', `
          vec3 sp = texture2D(uSplat, vTerrUv).rgb;
          float ssum = max(sp.r + sp.g + sp.b, 0.001);
          vec3 tcol = (uColSettlement * sp.r + uColHill * sp.g + uColPath * sp.b) / ssum;
          float vr = sin(vTerrUv.x * 310.0) * sin(vTerrUv.y * 170.0) * 0.04
                   + sin(vTerrUv.x * 71.0 + vTerrUv.y * 53.0) * 0.035;
          diffuseColor.rgb *= tcol * (1.0 + vr);`);
    };
    mat.customProgramCacheKey = () => 'pokhara-terrain-splat';
    const mesh = new THREE.Mesh(geo, mat);
    mesh.receiveShadow = true;
    mesh.matrixAutoUpdate = false;
    mesh.updateMatrix();
    return mesh;
  }

  return { w, h, dx, dy, heights, zAt, gridN, scaleX, scaleZ, joltHeights, x0, x1, y0, y1, buildMesh };
}
