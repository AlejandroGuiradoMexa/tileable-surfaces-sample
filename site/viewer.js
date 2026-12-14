// 3D view of the tilings (three.js). The page ships one prototile mesh per surface and the rigid motions;
// every tile drawn here is that mesh moved by one motion, exactly as in the Python code.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const PALETTE = { web: [0x0f7b6c, 0x5b4fc4, 0xe09f3e, 0xd1495b, 0x3a86c8, 0x8a9a5b, 0xb07aa1, 0x777777],
                  paper: [0x274c77, 0x6096ba, 0xa3cef1, 0xd9d4c7, 0x8b8c89, 0xc9ada7, 0xe8dcc9, 0x9a8c98] };
const CAM = { plane: [1.6, -2.4, 2.2], octa: [2.4, 1.8, 1.6], lune: [3.0, 1.6, 1.2], torus: [1.8, -2.4, 2.4] };

export function makeViewer(el, D, style) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  el.appendChild(renderer.domElement);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, 1, 0.05, 100);
  camera.up.set(0, 0, 1);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  scene.add(new THREE.HemisphereLight(0xffffff, 0x556070, 1.15));
  const sun = new THREE.DirectionalLight(0xffffff, 1.5); sun.position.set(2, -3, 5); scene.add(sun);
  const group = new THREE.Group(); scene.add(group);
  let needs = true;

  function build(key, mode) {
    group.clear();
    const v = D.A[key].view, n = v.n, pts = v.points, nr = v.normals, pal = PALETTE[style];
    const idx = [];
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const a = i * (n + 1) + j, b = a + n + 1;
      idx.push(a, b, b + 1, a, b + 1, a + 1);
    }
    const sideIdx = { t0: i => i * (n + 1), t1: i => i * (n + 1) + n, s0: i => i, s1: i => n * (n + 1) + i };
    const id = { R: [[1, 0, 0], [0, 1, 0], [0, 0, 1]], d: [0, 0, 0] };
    const list = mode === "one" ? [[id, 0]] : mode === "corona" ? [[id, 0], ...v.corona.map(g => [g, 1])] : v.motions.map((g, i) => [g, v.colours[i]]);
    const seen = new Set();
    list.forEach(([g, c]) => {
      const sig = g.R.flat().concat(g.d).map(x => x.toFixed(6)).join(",");
      if (seen.has(sig)) return; seen.add(sig);
      const pos = new Float32Array(pts.length * 3), nor = new Float32Array(pts.length * 3);
      pts.forEach((p, k) => { for (let r = 0; r < 3; r++) {
        pos[3 * k + r] = g.R[r][0] * p[0] + g.R[r][1] * p[1] + g.R[r][2] * p[2] + g.d[r];
        nor[3 * k + r] = g.R[r][0] * nr[k][0] + g.R[r][1] * nr[k][1] + g.R[r][2] * nr[k][2]; } });
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
      geo.setAttribute("normal", new THREE.BufferAttribute(nor, 3));
      geo.setIndex(idx);
      group.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: pal[c % pal.length], roughness: 0.62, metalness: 0.05, side: THREE.DoubleSide,
        polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1 })));
      v.sides.forEach(sd => {
        const lp = [];
        for (let i = 0; i <= n; i++) { const k = sideIdx[sd](i); lp.push(new THREE.Vector3(pos[3 * k], pos[3 * k + 1], pos[3 * k + 2])); }
        group.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(lp), new THREE.LineBasicMaterial({ color: style === "paper" ? 0x111111 : 0x10151f })));
      });
    });
    const box = new THREE.Box3().setFromObject(group), c = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length() / 2;
    const dir = new THREE.Vector3(...CAM[key]).normalize();
    controls.target.copy(c);
    camera.position.copy(c).addScaledVector(dir, r * 2.1);
    needs = true;
  }
  function resize() {
    const w = el.clientWidth, h = el.clientHeight; if (!w || !h) return;
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); needs = true;
  }
  new ResizeObserver(resize).observe(el); resize();
  controls.addEventListener("change", () => { needs = true; });
  (function loop() { controls.update(); if (needs) { renderer.render(scene, camera); needs = false; } requestAnimationFrame(loop); })();
  return { build };
}
