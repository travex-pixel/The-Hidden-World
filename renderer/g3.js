// Real 3D for the Case Files: stylised diorama sets rendered with three.js (WebGL, software in headless Chromium).
// A scene file builds a stage once (E.g3.stage), then per frame asks for a picture (E.g3.frame): the kit moves a real
// perspective camera through the set, renders it with soft shadows, fog, depth of field and a light bloom, and hands
// the picture to the 2D engine as an <image>, so captions, labels, transitions and the look LUT work unchanged.
// Bundled on the fly by pipeline/g3.mjs (esbuild) and loaded before the episode's scene file; nothing here reads a
// clock or Math.random: every frame is a pure function of the time it is given.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { BokehPass } from 'three/examples/jsm/postprocessing/BokehPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

const E = window.HW, W = E.W, H = E.H, f1 = E.f1;
const D2R = Math.PI / 180;
let _r = null;
const stages = {};
const g3 = { THREE, dry: false, scale: 1, stats: { frames: 0, ms: 0 } };

function renderer() {
  if (_r) return _r;
  const c = document.createElement('canvas');
  _r = new THREE.WebGLRenderer({ canvas: c, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  _r.setPixelRatio(1); _r.setSize(Math.round(W * g3.scale), Math.round(H * g3.scale), false);
  _r.shadowMap.enabled = true; _r.shadowMap.type = THREE.VSMShadowMap;
  _r.toneMapping = THREE.ACESFilmicToneMapping; _r.toneMappingExposure = 1.0;
  return _r;
}

// depth of field that ignores light shafts and other additive effects (userData.noDepth) when it measures depth
class Dof extends BokehPass {
  render(...a) {
    const hid = []; this.scene.traverse(o => { if (o.userData.noDepth && o.visible) { o.visible = false; hid.push(o); } });
    super.render(...a); hid.forEach(o => { o.visible = true; });
  }
}

// ---------- the kit handed to a stage's build function
const K = { THREE };
K.mat = (col, o = {}) => new THREE.MeshStandardMaterial({ color: col, roughness: o.rough ?? 0.82, metalness: o.metal ?? 0, flatShading: !!o.flat,
  emissive: o.emissive || '#000000', emissiveIntensity: o.glow ?? (o.emissive ? 1 : 0), transparent: o.opacity !== undefined, opacity: o.opacity ?? 1,
  side: o.double ? THREE.DoubleSide : THREE.FrontSide, map: o.map || null });
K.glow = (col, k = 1) => { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(col).multiplyScalar(k) }); m.toneMapped = true; return m; };
// place: P(obj, x, y, z, rxDeg, ryDeg, rzDeg, scale)
const P = K.P = (o, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0, s) => { o.position.set(x, y, z); o.rotation.set(rx * D2R, ry * D2R, rz * D2R); if (s !== undefined) { if (Array.isArray(s)) o.scale.set(...s); else o.scale.setScalar(s); } return o; };
K.G = (...kids) => { const g = new THREE.Group(); kids.flat().forEach(k => k && g.add(k)); return g; };
K.box = (w, h, d, m, r = 0) => new THREE.Mesh(r > 0 ? new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2, h / 2, d / 2)) : new THREE.BoxGeometry(w, h, d), m);
K.cyl = (rt, rb, h, m, seg = 28, open = false) => new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg, 1, open), m);
K.sphere = (r, m, ws = 28, hs = 18) => new THREE.Mesh(new THREE.SphereGeometry(r, ws, hs), m);
K.capsule = (r, len, m) => new THREE.Mesh(new THREE.CapsuleGeometry(r, len, 6, 16), m);
K.cone = (r, h, m, seg = 28) => new THREE.Mesh(new THREE.ConeGeometry(r, h, seg), m);
K.torus = (R, r, m, arc = Math.PI * 2) => new THREE.Mesh(new THREE.TorusGeometry(R, r, 12, 40, arc), m);
K.plane = (w, h, m, sx = 1, sy = 1) => new THREE.Mesh(new THREE.PlaneGeometry(w, h, sx, sy), m);
K.shape = pts => { const s = new THREE.Shape(); pts.forEach((p, i) => (i ? s.lineTo(p[0], p[1]) : s.moveTo(p[0], p[1]))); s.closePath(); return s; };
// a flat outline (in x, y) pushed out along z, with a small bevel: signs, hulls, panels, cut-out shapes
K.extrude = (pts, depth, m, bevel = 0.01) => new THREE.Mesh(new THREE.ExtrudeGeometry(pts instanceof THREE.Shape ? pts : K.shape(pts),
  { depth, bevelEnabled: bevel > 0, bevelSize: bevel, bevelThickness: bevel, bevelSegments: 2, curveSegments: 16 }), m);
K.lathe = (pts, m, seg = 36) => new THREE.Mesh(new THREE.LatheGeometry(pts.map(p => new THREE.Vector2(p[0], p[1])), seg), m);
K.tube = (pts, r, m, seg = 48) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), seg, r, 10, false), m);
K.shadows = (o, cast = true, recv = true) => { o.traverse(c => { if (c.isMesh && !c.userData.noDepth) { c.castShadow = cast; c.receiveShadow = recv; } }); return o; };

// a procedural surface texture (deterministic): fine speckle plus a few soft stains, so big surfaces never look like flat CG
K.speckle = (base, o = {}) => {
  const n = o.size || 512, c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'), r = E.mulberry32(o.seed || 7);
  x.fillStyle = base; x.fillRect(0, 0, n, n);
  for (let i = 0; i < (o.stains ?? 26); i++) { const px = r() * n, py = r() * n, rad = 30 + r() * 110, g = x.createRadialGradient(px, py, 0, px, py, rad), dk = r() < 0.6;
    g.addColorStop(0, dk ? `rgba(0,0,0,${0.05 + r() * 0.08})` : `rgba(255,255,255,${0.03 + r() * 0.05})`); g.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g; x.fillRect(0, 0, n, n); }
  for (let i = 0; i < (o.dots ?? 5000); i++) { x.fillStyle = r() < 0.5 ? `rgba(0,0,0,${r() * (o.grain ?? 0.1)})` : `rgba(255,255,255,${r() * (o.grain ?? 0.1) * 0.7})`; x.fillRect(r() * n, r() * n, 1 + r() * 2, 1 + r() * 2); }
  if (o.draw) o.draw(x, n, r);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(o.repeat || 1, o.repeat2 || o.repeat || 1); t.anisotropy = 4; return t;
};
// a painted texture from a canvas draw function (signs, stripes, panel lines)
K.paint = (w, h, draw) => { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
K.ground = (col, size = 120, o = {}) => { const m = K.mat('#ffffff', { rough: o.rough ?? 0.94, map: K.speckle(col, { repeat: o.repeat || size / 8, seed: o.seed, grain: o.grain, stains: o.stains, draw: o.draw }) });
  const g = K.plane(size, size, m); g.rotation.x = -Math.PI / 2; g.receiveShadow = true; return g; };
// a sky dome: vertical gradient, untouched by fog (the horizon colour should match the fog colour)
K.sky = (top, horizon, radius = 90) => {
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { a: { value: new THREE.Color(top) }, b: { value: new THREE.Color(horizon) } },
    vertexShader: 'varying float h; void main(){ h = normalize(position).y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 a; uniform vec3 b; varying float h; void main(){ float k = smoothstep(0.0, 0.55, h); gl_FragColor = vec4(mix(b, a, k), 1.0); }' });
  const s = new THREE.Mesh(new THREE.SphereGeometry(radius, 32, 16), m); s.userData.noDepth = false; s.renderOrder = -10; return s;
};
// a visible shaft of light (additive, soft edged): apex at the lamp, opening downwards along -y; rotate/position it like any object
K.shaft = (len, r, col = '#fff0cc', op = 0.22) => {
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    uniforms: { c: { value: new THREE.Color(col) }, op: { value: op } },
    vertexShader: 'varying float v; varying vec3 n; varying vec3 e; void main(){ v = uv.y; n = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position, 1.0); e = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform vec3 c; uniform float op; varying float v; varying vec3 n; varying vec3 e; void main(){ float f = pow(abs(dot(normalize(n), normalize(e))), 1.6); float a = op * f * pow(v, 1.3) * smoothstep(0.0, 0.12, v); gl_FragColor = vec4(c * a, a); }' });
  const g = new THREE.CylinderGeometry(0.04, r, len, 40, 1, true); g.translate(0, -len / 2, 0);
  const s = new THREE.Mesh(g, m); s.userData.noDepth = true; s.userData.shaft = m; return s;
};
// soft additive disc (a pool of light on the ground, a glow behind a lamp)
K.pool = (r, col = '#fff0cc', op = 0.35) => {
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, uniforms: { c: { value: new THREE.Color(col) }, op: { value: op } },
    vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 c; uniform float op; varying vec2 u; void main(){ float d = length(u - 0.5) * 2.0; float a = op * pow(max(0.0, 1.0 - d), 2.0); gl_FragColor = vec4(c * a, a); }' });
  const s = new THREE.Mesh(new THREE.CircleGeometry(r, 40), m); s.userData.noDepth = true; s.userData.shaft = m; return s;
};
// lights: {hemi:[sky, ground, k], key:{pos, at, col, k, angle, soft, shadow:px|false, range}, rim:{pos, col, k}, fill:{pos, col, k}, points:[{pos, col, k, range}]}
K.lights = (scene, o) => {
  const L = {};
  if (o.hemi) { L.hemi = new THREE.HemisphereLight(o.hemi[0], o.hemi[1], o.hemi[2] ?? 0.6); scene.add(L.hemi); }
  if (o.key) { const k = o.key, s = new THREE.SpotLight(k.col || '#fff0cc', k.k ?? 300, k.range || 60, (k.angle || 30) * D2R, k.soft ?? 0.6, k.decay ?? 1.6);
    s.position.set(...k.pos); s.target.position.set(...(k.at || [0, 0, 0]));
    if (k.shadow !== false) { s.castShadow = true; s.shadow.mapSize.set(k.shadow || 2048, k.shadow || 2048); s.shadow.bias = -0.0004; s.shadow.normalBias = 0.02; s.shadow.radius = k.blur ?? 5; s.shadow.blurSamples = 12; s.shadow.camera.near = 0.5; s.shadow.camera.far = k.range || 60; }
    scene.add(s, s.target); L.key = s; }
  if (o.sun) { const k = o.sun, s = new THREE.DirectionalLight(k.col || '#fff4e0', k.k ?? 2); s.position.set(...k.pos); s.target.position.set(...(k.at || [0, 0, 0]));
    if (k.shadow !== false) { s.castShadow = true; s.shadow.mapSize.set(k.shadow || 2048, k.shadow || 2048); const e = k.extent || 14, c = s.shadow.camera; c.left = -e; c.right = e; c.top = e; c.bottom = -e; c.near = 0.5; c.far = k.far || 80; s.shadow.bias = -0.0005; s.shadow.normalBias = 0.03; s.shadow.radius = k.blur ?? 4; s.shadow.blurSamples = 12; }
    scene.add(s, s.target); L.sun = s; }
  for (const n of ['rim', 'fill']) if (o[n]) { const d = new THREE.DirectionalLight(o[n].col || '#8fb8dc', o[n].k ?? 1); d.position.set(...o[n].pos); if (o[n].at) { d.target.position.set(...o[n].at); scene.add(d.target); } scene.add(d); L[n] = d; }
  L.points = (o.points || []).map(p => { const l = new THREE.PointLight(p.col || '#ffd9a0', p.k ?? 20, p.range || 12, p.decay ?? 1.8); l.position.set(...p.pos); scene.add(l); return l; });
  return L;
};

// ---------- figures: faceless articulated figurines (generic by construction: no face, no insignia). Facing +z, feet at y = 0.
// o: {col (body), head, vest, cap, legs, h (height, default 1.76), sil (a dark silhouette figure)}
K.limb = (r0, r1, len, m) => K.G(P(K.cyl(r0, r1, len, m, 18), 0, -len / 2, 0), K.sphere(r0, m, 18, 12), P(K.sphere(r1, m, 18, 12), 0, -len, 0));   // hangs from its origin along -y, round at both ends
K.figure = (o = {}) => {
  const body = o.sil ? '#0c1014' : (o.col || '#2a3440'), M = K.mat(body, { rough: o.sil ? 0.95 : 0.86 });
  const HM = K.mat(o.sil ? body : (o.head || '#8d98a2'), { rough: 0.9 }), LM = o.legs && !o.sil ? K.mat(o.legs, { rough: 0.88 }) : M;
  const root = new THREE.Group(), hips = new THREE.Group(); hips.position.y = 0.92; root.add(hips);
  const spine = new THREE.Group(); spine.position.y = 0.0; hips.add(spine);
  // the torso: one turned shape (hem, waist, chest, shoulders, collar), flattened front to back
  const hem = o.coat ? -0.3 : -0.07;
  spine.add(P(K.lathe([[0, hem], [0.165, hem], [0.18, hem + 0.05], [0.172, 0.0], [0.16, 0.16], [0.17, 0.3], [0.2, 0.42], [0.2, 0.48], [0.15, 0.545], [0.06, 0.585], [0, 0.59]], M, 28), 0, 0, 0, 0, 0, 0, [1.16, 1, 0.74]));
  spine.add(P(K.cyl(0.052, 0.06, 0.1, HM, 14), 0, 0.61, 0));                               // neck
  if (o.vest && !o.sil) spine.add(P(K.lathe([[0.168, 0.1], [0.18, 0.16], [0.19, 0.3], [0.215, 0.41], [0.212, 0.47], [0.16, 0.535]], K.mat(o.vest, { rough: 0.7, double: true }), 28), 0, 0, 0, 0, 0, 0, [1.17, 1, 0.76]));
  const head = new THREE.Group(); head.position.y = 0.65; spine.add(head);
  head.add(P(K.sphere(0.13, HM, 32, 22), 0, 0.125, 0.008, 0, 0, 0, [0.95, 1.1, 1.0]));
  if (o.cap) { const CM = K.mat(o.sil ? body : o.cap, { rough: 0.8 }); head.add(P(K.cyl(0.126, 0.13, 0.08, CM), 0, 0.215, 0), P(K.box(0.19, 0.018, 0.13, CM, 0.008), 0, 0.182, 0.135, 6)); }
  if (o.hood) head.add(P(K.sphere(0.152, M, 28, 18), 0, 0.12, -0.028, 0, 0, 0, [1, 1.1, 1.05]));
  const arm = sx => { const sh = new THREE.Group(); sh.position.set(sx * 0.238, 0.47, 0); sh.add(K.limb(0.066, 0.054, 0.29, M));
    const el = new THREE.Group(); el.position.y = -0.29; sh.add(el); el.add(K.limb(0.054, 0.044, 0.25, M), P(K.sphere(0.054, o.sil ? M : (o.hands ? K.mat(o.hands) : HM), 16, 12), 0, -0.285, 0, 0, 0, 0, [0.85, 1.1, 1]));
    spine.add(sh); return { sh, el }; };
  const leg = sx => { const hp = new THREE.Group(); hp.position.set(sx * 0.094, 0.0, 0); hp.add(K.limb(0.09, 0.072, 0.43, LM));
    const kn = new THREE.Group(); kn.position.y = -0.43; hp.add(kn); kn.add(K.limb(0.072, 0.056, 0.41, LM), P(K.box(0.11, 0.08, 0.27, o.sil ? M : K.mat(o.shoes || '#14181c'), 0.035), 0, -0.445, 0.06));
    hips.add(hp); return { hp, kn }; };
  const J = { root, hips, spine, head, aL: arm(1), aR: arm(-1), lL: leg(1), lR: leg(-1) };
  root.scale.setScalar((o.h || 1.76) / 1.76); K.shadows(root);
  root.userData.J = J; root.pose = p => { K.pose(root, p); return root; };
  return root;
};
// pose in degrees. arms: [forward, out, elbow]; legs: [forward, knee, out]; lean/twist/tilt on the spine; nod/turn on the head;
// y: hips offset (crouch), sway: hips roll
K.pose = (fig, p = {}) => {
  const J = fig.userData.J, a = (v, i, d = 0) => ((v && v[i] !== undefined) ? v[i] : d) * D2R;
  J.hips.position.y = 0.92 + (p.y || 0); J.hips.rotation.set((p.pitch || 0) * D2R, (p.yaw || 0) * D2R, (p.sway || 0) * D2R);
  J.spine.rotation.set((p.lean || 0) * D2R, (p.twist || 0) * D2R, (p.tilt || 0) * D2R);
  J.head.rotation.set((p.nod || 0) * D2R, (p.turn || 0) * D2R, (p.cock || 0) * D2R);
  J.aL.sh.rotation.set(-a(p.aL, 0), 0, a(p.aL, 1, 7)); J.aL.el.rotation.x = -a(p.aL, 2, 6);
  J.aR.sh.rotation.set(-a(p.aR, 0), 0, -a(p.aR, 1, 7)); J.aR.el.rotation.x = -a(p.aR, 2, 6);
  J.lL.hp.rotation.set(-a(p.lL, 0), 0, a(p.lL, 2)); J.lL.kn.rotation.x = a(p.lL, 1);
  J.lR.hp.rotation.set(-a(p.lR, 0), 0, -a(p.lR, 2)); J.lR.kn.rotation.x = a(p.lR, 1);
  return fig;
};
// two-bone reach: turn one arm ('aL' | 'aR') so that its hand meets a world point; call it after pose()
K.reachTo = (fig, side, p) => {
  const J = fig.userData.J, A = J[side], L1 = 0.29, L2 = 0.285; fig.updateMatrixWorld(true);
  const t = J.spine.worldToLocal(new THREE.Vector3(p[0], p[1], p[2])).sub(A.sh.position), d = Math.min(t.length(), L1 + L2 - 0.004);
  const th = Math.PI - Math.acos(Math.max(-1, Math.min(1, (L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2))));
  A.el.rotation.x = -th; A.sh.quaternion.setFromUnitVectors(new THREE.Vector3(0, -(L1 + L2 * Math.cos(th)), L2 * Math.sin(th)).normalize(), t.normalize());
  return fig;
};
const lerp = (a, b, k) => a + (b - a) * k;
K.mix = (A, B, k) => { const o = {}; for (const n of new Set([...Object.keys(A), ...Object.keys(B)])) { const x = A[n], y = B[n];
  if (Array.isArray(x) || Array.isArray(y)) { const xa = x || [], ya = y || [], dflt = (n[0] === 'a') ? [0, 7, 6] : [0, 0, 0]; o[n] = [0, 1, 2].map(i => lerp(xa[i] ?? dflt[i], ya[i] ?? dflt[i], k)); }
  else o[n] = lerp(x || 0, y || 0, k); } return o; };
K.poses = {
  stand: { aL: [2, 7, 8], aR: [-2, 7, 8] },
  // ph: cycle phase in turns (1 = two steps); k: stride size (1 = walk, 1.6 = run)
  walk: (ph, k = 1) => { const s = Math.sin(ph * Math.PI * 2), c = Math.cos(ph * Math.PI * 2), run = Math.max(0, k - 1);
    return { y: -0.015 * k - 0.02 * k * Math.abs(c), lean: 3 + 12 * run, twist: 5 * s * k, sway: 2 * s,
      lL: [26 * s * k, Math.max(0, -c) * 38 * k + 6 + 30 * run * Math.max(0, -c)], lR: [-26 * s * k, Math.max(0, c) * 38 * k + 6 + 30 * run * Math.max(0, c)],
      aL: [-24 * s * k, 8, 14 + 50 * run], aR: [24 * s * k, 8, 14 + 50 * run], nod: 2 }; },
  reach: { lean: 16, aR: [72, 6, 12], aL: [10, 8, 20], nod: 8, lL: [8, 6], lR: [-10, 8] },
  point: { aR: [84, 4, 2], aL: [0, 8, 10], twist: -6 },
  handsUp: { aL: [165, 18, 20], aR: [165, 18, 20], nod: -4 },
  headDown: { nod: 26, lean: 6, aL: [4, 5, 6], aR: [4, 5, 6] },
  cuffed: { nod: 22, lean: 5, aL: [-22, -4, 24], aR: [-22, -4, 24] },
  crouch: { y: -0.3, lean: 30, lL: [70, 96], lR: [44, 100], aL: [50, 8, 40], aR: [56, 8, 30], nod: -8 },
  kneel: { y: -0.44, lean: 14, lL: [84, 96], lR: [-6, 96], aL: [40, 8, 30], aR: [46, 8, 26], nod: 8 },
  sit: { y: -0.38, lL: [84, 86], lR: [84, 86], aL: [38, 8, 50], aR: [38, 8, 50] },
  lift: { lean: 8, aL: [56, 10, 62], aR: [56, 10, 62], nod: 6 },
  torch: { aR: [50, 6, 40], aL: [0, 8, 10], nod: 10, lean: 6 },
  armsCrossed: { aL: [30, -14, 110], aR: [30, -14, 110] },
};

// ---------- stages and shots
// build(K) -> { scene, update(state, t), ...anything the scene file wants to keep }
g3.stage = (key, build) => { stages[key] = { build, live: null }; };
function live(key) {
  const st = stages[key]; if (!st) throw new Error('g3: no stage "' + key + '"');
  if (st.live) return st.live;
  const r = renderer(), built = st.build(K);
  const cam = new THREE.PerspectiveCamera(30, W / H, 0.1, 400);
  const rt = new THREE.WebGLRenderTarget(r.domElement.width, r.domElement.height, { samples: 4, type: THREE.HalfFloatType });
  const comp = new EffectComposer(r, rt);
  comp.addPass(new RenderPass(built.scene, cam));
  const dof = new Dof(built.scene, cam, { focus: 10, aperture: 0.001, maxblur: 0.008 }); comp.addPass(dof);
  const bloom = new UnrealBloomPass(new THREE.Vector2(r.domElement.width, r.domElement.height), 0.3, 0.7, 0.85); comp.addPass(bloom);
  comp.addPass(new OutputPass());
  return (st.live = { ...built, cam, comp, dof, bloom });
}
// camera spec: {pos:[x,y,z], look:[x,y,z], fov, roll (deg), focus (distance; default: distance to `look`), dof (0..1.5), bloom (0..1), exposure}
function aim(L, c) {
  const cam = L.cam; cam.fov = c.fov || 30; cam.position.set(...c.pos); cam.up.set(0, 1, 0); cam.lookAt(...c.look); if (c.roll) cam.rotateZ(c.roll * D2R);
  cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
}
const V = new THREE.Vector3();
// world point -> screen px (in the engine's 1080 x 1920 space) for the stage's current camera
g3.px = (key, p) => { const L = live(key); V.set(p[0], p[1], p[2]).project(L.cam); return [f1((V.x * 0.5 + 0.5) * W), f1((-V.y * 0.5 + 0.5) * H), V.z < 1 ? 1 : -1]; };
g3.shoot = (key, state, c, t) => {
  const L = live(key); L.update && L.update(state || {}, t ?? 0); aim(L, c);
  if (g3.dry) return `<rect width="${W}" height="${H}" fill="#101418"/>`;
  const r = renderer(), t0 = performance.now();
  const focus = c.focus ?? Math.hypot(c.pos[0] - c.look[0], c.pos[1] - c.look[1], c.pos[2] - c.look[2]), k = c.dof ?? 0.6;
  L.dof.enabled = k > 0; L.dof.uniforms.focus.value = focus; L.dof.uniforms.aperture.value = 0.0011 * k * (30 / (c.fov || 30)); L.dof.uniforms.maxblur.value = 0.0075 * Math.min(1.5, Math.max(k, 0.6));
  const b = c.bloom ?? 0.3; L.bloom.enabled = b > 0; L.bloom.strength = b; L.bloom.radius = 0.7; L.bloom.threshold = c.bloomAt ?? 0.92;
  r.toneMappingExposure = c.exposure ?? 1.0;
  L.comp.render();
  const url = r.domElement.toDataURL('image/png');
  g3.stats.frames++; g3.stats.ms += performance.now() - t0;
  return `<image href="${url}" x="0" y="0" width="${W}" height="${H}" preserveAspectRatio="none"/>`;
};
// camera path helper: keys [{t, pos, look, fov, roll, focus, dof}] eased between (inOut by default); returns the camera at time t
g3.camPath = (keys, t, easing) => {
  if (t <= keys[0].t) return keys[0]; const n = keys.length; if (t >= keys[n - 1].t) return keys[n - 1];
  let i = 0; while (i < n - 2 && t >= keys[i + 1].t) i++;
  const a = keys[i], b = keys[i + 1], e = (b.ease || easing || E.ease.inOut)((t - a.t) / (b.t - a.t)), mixv = (x, y) => x.map((v, j) => lerp(v, y[j], e)), o = { pos: mixv(a.pos, b.pos), look: mixv(a.look, b.look) };
  for (const n2 of ['fov', 'roll', 'focus', 'dof', 'bloom', 'exposure']) if (a[n2] !== undefined || b[n2] !== undefined) o[n2] = lerp(a[n2] ?? b[n2], b[n2] ?? a[n2], e);
  return o;
};
// a slow handheld breath for a camera (deterministic): returns the camera spec nudged by a few millimetres
g3.breathe = (c, t, a = 0.012) => ({ ...c, pos: [c.pos[0] + a * (Math.sin(t * 1.31) + 0.5 * Math.sin(t * 2.7 + 1.7)), c.pos[1] + a * 0.8 * (Math.sin(t * 1.07 + 2.1) + 0.4 * Math.sin(t * 3.2)), c.pos[2]] });

// one finished frame for the 2D engine: the 3D picture, a grade, a vignette, the scene's 2D overlays (which may be
// anchored to 3D points through px), film grain, the illustration tag and the series bug.
// spec: {stage, state, cam, overlays: [...] | (px) => [...], tag, grade: [colour, opacity], vig (0..1), film (0..1), under: svg, over: svg}
g3.frame = (ctx, spec) => {
  const pic = g3.shoot(spec.stage, spec.state, spec.cam, ctx.t), px = p => g3.px(spec.stage, p);
  let s = `<defs><filter id="cineSoft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="22"/></filter><filter id="fgBlur" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="5"/></filter>` +
    `<radialGradient id="g3Vig" cx="50%" cy="46%" r="80%"><stop offset="0.58" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#04060a" stop-opacity="${f1(spec.vig ?? 0.5)}"/></radialGradient></defs>` + E.fig.figDefs + E.doc.defs;
  s += pic;
  if (spec.grade && spec.grade[1] > 0) s += `<rect width="${W}" height="${H}" fill="${spec.grade[0]}" opacity="${spec.grade[1]}" style="mix-blend-mode:soft-light"/>`;
  if (spec.under) s += typeof spec.under === 'function' ? spec.under(px) : spec.under;
  s += `<rect width="${W}" height="${H}" fill="url(#g3Vig)"/>`;
  const ov = typeof spec.overlays === 'function' ? spec.overlays(px) : (spec.overlays || []);
  for (const o of ov) if (o) s += E.cine.overlay(o, ctx, { x: 0, y: 0, z: 1 });
  if (spec.over) s += typeof spec.over === 'function' ? spec.over(px) : spec.over;
  return s + E.doc.film(ctx.t, spec.film ?? 0.14) + E.doc.tag(spec.tag || 'ILLUSTRATION · NOT A PHOTOGRAPH') + E.doc.bug(ctx.ep);
};
g3.live = live;   // the built stage (its scene, camera and whatever build() returned)
g3.K = K;
E.g3 = g3;
