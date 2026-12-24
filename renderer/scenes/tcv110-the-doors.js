/* Case File 110 (premium look, ENGINE V11 "ONE SMUGGLER, TOLD AS TURNS"), the first Case File in REAL 3D: every picture
   is a three.js diorama (renderer/g3.js) seen through a moving perspective camera, with soft shadows, fog and depth of
   field; the 2D engine still draws the captions, labels, cards, the tag and the bug on top.
   THE HIDDEN WORLD · CASE FILE 110. Lane: smuggling. THE DOORS.
   THE CASE: 5 September 2025, the Port of Harwich: Border Force stopped a lorry off a ferry from the Hook of Holland and
   X-rayed it. The load was genuine (28 pallets of Skims clothing; the exporter, importer and brand had no connection).
   A hide built into the skin of the rear trailer doors held 90 one-kilo packages of cocaine. The driver, Jakub Jan
   Konkel, 40, first denied knowing anything; his tachograph showed a 16-minute stop he had not declared (investigators
   think the drugs were loaded then). He pleaded guilty, admitted a fee of 4,500 euros, and was jailed for 13 years and
   6 months at Chelmsford Crown Court on 18 May 2026 (research.md).
   Structure: frame 0 = THE HALF-REVEAL: a floodlit quay at night, the back of the trailer with its doors open; a gloved
   officer has prised the inner skin of the near door away at its free edge, pale blocks in the gap; a second officer's
   torch on it; the camera is already travelling round the door. On line 2 the skin comes further off and the rows show.
   GOTCHA as turns: wide on the quay (the lorry rolls through the scanner's portal); then the scan itself (our own
   drawing: the lorry as a ghost, the cartons clear, and on "doors" the camera has come round to the back, where the
   doors burn solid). PERSON: beside the cab his dark figure turns its palms out; then inside the cab, the tachograph
   feeding out a strip with a stop marked on it. CONSEQUENCE: into the trailer between the doors (the pallets; a turn);
   the court (the 13 YEARS counter). CALLBACK on frame 1's set: the skin eases back to frame 1's gap, the camera returns.
   Smoothness: cuts and dissolves, one zoom (the end); one slow camera move per shot; no shake.
   Content rules: Konkel is named only on a label and drawn only as a dark faceless figure (NOT A LIKENESS). Officers and
   the judge are faceless generic figures with no badge, patch, crest, flag, agency name or insignia; no weapon; no
   force. The lorry, scanner, ferry and port are generic (no haulier, plate, ship name, signage); the cartons are plain
   (no logo or packaging design); the hide's construction, the packages' wrapping, how they were split between the doors
   and how the door was opened are not reported and are drawn generic; the scan is our own drawing; the tachograph strip
   is our own typed graphic. The time of day is not reported: night under floodlights; no caption states a time.
   Stages (E.g3.stage): doors110_quay (the port: lorry, doors, scanner, officers), doors110_scan (the lorry as a scan),
   doors110_cab (the tachograph), doors110_court. */
(function () {
  const E = window.HW; const { W, H, ease, seg, clamp, lerp, f1 } = E; const g3 = E.g3;
  const LS = (ctx, i, d = 0) => (ctx.lines[i] ? ctx.lines[i].start : d);
  const WT = (ctx, li, wi, d = 0) => { const l = ctx.lines[li]; if (!l) return d; const w = (l.words || [])[wi]; return w ? l.start + w.start : l.start; };
  const TAG = 'ILLUSTRATION · GENERIC FIGURES · GENERIC LORRY';
  const TAG_FIG = 'ILLUSTRATION · FIGURE · NOT A LIKENESS';
  const ACC = '#e8a33a', FOG = '#0c151c';
  const DW = 1.275, DH = 2.7, FY = 1.25, TL = 13.6;      // door width and height, trailer floor height, trailer length (m, generic)
  const OPEN = 150;                                      // the doors' display angle (deg)
  const R = s => E.mulberry32(s);
  const PEEL0 = 0.3, PEEL1 = 0.96;                       // the skin's peel at frame 1, and fully away

  // ---------- the lorry (generic): returns the group and the parts the shots animate. xray: draw it as a scan.
  function lorry(K, xray) {
    const T = K.THREE, P = K.P;
    const XR = (col, a0, a1, pw = 2.2) => { const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide, fog: false,
      uniforms: { c: { value: new T.Color(col) }, a0: { value: a0 }, a1: { value: a1 }, k: { value: 1 }, pw: { value: pw } },
      vertexShader: 'varying vec3 n; varying vec3 e; void main(){ n = normalize(normalMatrix * normal); vec4 mv = modelViewMatrix * vec4(position, 1.0); e = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
      fragmentShader: 'uniform vec3 c; uniform float a0; uniform float a1; uniform float k; uniform float pw; varying vec3 n; varying vec3 e; void main(){ float f = 1.0 - abs(dot(normalize(n), normalize(e))); float a = (a0 + a1 * pow(f, pw)) * k; gl_FragColor = vec4(c * a, a); }' }); return m; };
    const nd = o => { o.traverse(c => { c.userData.noDepth = true; }); return o; };
    const M = xray ? {
      body: XR('#6fd0e8', 0.012, 0.34), frame: XR('#6fd0e8', 0.05, 0.5), wheel: XR('#6fd0e8', 0.07, 0.5), cab: XR('#6fd0e8', 0.02, 0.4), glass: XR('#6fd0e8', 0.01, 0.2),
      carton: XR('#8fe0f0', 0.006, 0.2, 2.6), pallet: XR('#8fe0f0', 0.02, 0.25), skin: XR('#6fd0e8', 0.02, 0.3), block: XR('#ffb040', 0.16, 0.42, 1.4), lamp: XR('#6fd0e8', 0.05, 0.4), hub: XR('#6fd0e8', 0.08, 0.5)
    } : {
      body: K.mat('#ffffff', { rough: 0.62, map: K.speckle('#8e979d', { seed: 21, stains: 30, grain: 0.07, repeat: 3, repeat2: 1, draw: (x, n) => { x.strokeStyle = 'rgba(0,0,0,0.13)'; x.lineWidth = 2; for (let i = 0; i <= 6; i++) { x.beginPath(); x.moveTo(i * n / 6, 0); x.lineTo(i * n / 6, n); x.stroke(); } x.fillStyle = 'rgba(40,30,20,0.16)'; x.fillRect(0, n * 0.86, n, n * 0.14); } }) }),
      frame: K.mat('#1c2227', { rough: 0.7 }), wheel: K.mat('#101214', { rough: 0.9 }), hub: K.mat('#7b858e', { rough: 0.45, metal: 0.5 }),
      cab: K.mat('#2b4a60', { rough: 0.42, metal: 0.15 }), glass: K.mat('#0a1016', { rough: 0.12, metal: 0.3 }),
      carton: K.mat('#ffffff', { rough: 0.9, map: K.paint(256, 256, (x, w, h) => { x.fillStyle = '#b39164'; x.fillRect(0, 0, w, h); x.fillStyle = 'rgba(0,0,0,0.10)'; for (let i = 0; i < 40; i++) x.fillRect(0, i * 6.4, w, 1); x.fillStyle = '#c9ad84'; x.fillRect(0, h * 0.46, w, h * 0.08); x.strokeStyle = 'rgba(0,0,0,0.34)'; x.lineWidth = 4; x.strokeRect(2, 2, w - 4, h - 4); for (const q of [1 / 3, 2 / 3]) { x.beginPath(); x.moveTo(w * q, 0); x.lineTo(w * q, h); x.stroke(); } }) }),
      pallet: K.mat('#7d5f3e', { rough: 0.9 }),
      skin: K.mat('#5f6a72', { rough: 0.72, metal: 0.25, double: true }),
      inner: K.mat('#3e474e', { rough: 0.65, metal: 0.3 }),
      block: K.mat('#ffffff', { rough: 0.55, map: K.paint(128, 160, (x, w, h) => { x.fillStyle = '#cfc9b8'; x.fillRect(0, 0, w, h); x.fillStyle = '#9c7748'; x.fillRect(0, h * 0.4, w, h * 0.2); x.fillRect(w * 0.4, 0, w * 0.2, h); x.strokeStyle = 'rgba(0,0,0,0.35)'; x.lineWidth = 5; x.strokeRect(2, 2, w - 4, h - 4); }) }),
      lamp: K.glow('#ff3a2a', 1.6)
    };
    const g = new T.Group();
    // trailer shell (hollow, so the load shows through the open doors)
    const shell = K.G(P(K.box(0.05, DH, TL, M.body), -DW + 0.025, FY + DH / 2, -TL / 2), P(K.box(0.05, DH, TL, M.body), DW - 0.025, FY + DH / 2, -TL / 2),
      P(K.box(2 * DW, 0.05, TL, M.body), 0, FY + DH - 0.025, -TL / 2), P(K.box(2 * DW, 0.12, TL, M.frame), 0, FY - 0.06, -TL / 2), P(K.box(2 * DW, DH, 0.05, M.body), 0, FY + DH / 2, -TL + 0.025));
    // rear frame, bumper, lamps, chassis rails, landing legs
    shell.add(P(K.box(2 * DW + 0.08, 0.09, 0.1, M.frame), 0, FY + DH + 0.02, -0.03), P(K.box(0.09, DH, 0.1, M.frame), -DW, FY + DH / 2, -0.03), P(K.box(0.09, DH, 0.1, M.frame), DW, FY + DH / 2, -0.03),
      P(K.box(2.4, 0.16, 0.12, M.frame, 0.03), 0, 0.62, -0.1), P(K.box(0.1, 0.5, 0.1, M.frame), -0.9, 0.9, -0.12), P(K.box(0.1, 0.5, 0.1, M.frame), 0.9, 0.9, -0.12),
      P(K.box(0.42, 0.14, 0.06, M.lamp, 0.02), -0.92, 1.02, -0.03), P(K.box(0.42, 0.14, 0.06, M.lamp, 0.02), 0.92, 1.02, -0.03),
      P(K.box(0.16, 0.3, TL - 2.2, M.frame), -0.55, FY - 0.25, -TL / 2 - 0.6), P(K.box(0.16, 0.3, TL - 2.2, M.frame), 0.55, FY - 0.25, -TL / 2 - 0.6),
      P(K.box(0.12, 0.95, 0.12, M.frame), -0.85, 0.5, -TL + 2.6), P(K.box(0.12, 0.95, 0.12, M.frame), 0.85, 0.5, -TL + 2.6));
    g.add(shell);
    const wheels = [];
    const wheel = (x, z, r = 0.52) => { const w = K.G(P(K.cyl(r, r, 0.34, M.wheel, 26), 0, 0, 0, 0, 0, 90), P(K.cyl(r * 0.5, r * 0.5, 0.36, M.hub, 18), 0, 0, 0, 0, 0, 90)); P(w, x, r, z); wheels.push(w); g.add(w); };
    for (const z of [-1.55, -2.9, -4.25]) { wheel(-1.02, z); wheel(1.02, z); g.add(P(K.box(2.5, 0.06, 1.2, M.frame, 0.02), 0, 1.13, z)); }
    // the load: 28 pallets of plain cartons (2 wide, 14 deep)
    const load = new T.Group();
    for (let r = 0; r < 14; r++) for (let c = 0; c < 2; c++) { const x = (c ? 0.61 : -0.61), z = -0.62 - r * 0.93, hh = 1.55 + ((r * 7 + c * 3) % 4) * 0.12;
      load.add(P(K.box(1.14, 0.14, 0.84, M.pallet), x, FY + 0.07, z));
      const rows = xray ? 1 : 4; for (let k = 0; k < rows; k++) load.add(P(K.box(1.1, hh / rows - 0.012, 0.8, M.carton, xray ? 0 : 0.012), x, FY + 0.14 + (k + 0.5) * hh / rows, z)); }
    g.add(load);
    // tractor unit
    const cab = K.G(P(K.box(2.46, 2.75, 2.25, M.cab, 0.16), 0, 2.45, -TL - 1.9), P(K.box(2.3, 0.5, 1.5, M.cab, 0.12), 0, 3.95, -TL - 1.55, -9),
      P(K.box(2.2, 0.95, 0.06, M.glass, 0.02), 0, 2.95, -TL - 3.035), P(K.box(0.06, 0.7, 0.9, M.glass, 0.02), -1.235, 2.95, -TL - 2.2), P(K.box(0.06, 0.7, 0.9, M.glass, 0.02), 1.235, 2.95, -TL - 2.2),
      P(K.box(2.3, 0.5, 0.2, M.frame, 0.05), 0, 0.85, -TL - 2.98), P(K.box(1.5, 0.75, 0.05, M.frame, 0.02), 0, 1.75, -TL - 3.035),
      P(K.box(0.12, 0.5, 0.1, M.frame, 0.03), -1.42, 3.0, -TL - 2.9), P(K.box(0.12, 0.5, 0.1, M.frame, 0.03), 1.42, 3.0, -TL - 2.9),
      P(K.box(0.9, 0.3, 4.6, M.frame), -0.5, 0.95, -TL + 0.2), P(K.box(0.9, 0.3, 4.6, M.frame), 0.5, 0.95, -TL + 0.2), P(K.cyl(0.6, 0.6, 0.12, M.frame, 24), 0, 1.16, -TL + 1.3),
      P(K.box(0.7, 0.6, 1.1, M.hub, 0.1), -1.0, 0.9, -TL - 0.2), P(K.box(0.7, 0.6, 1.1, M.hub, 0.1), 1.0, 0.9, -TL - 0.2));
    const head = xray ? XR('#6fd0e8', 0.2, 0.5) : K.glow('#fff2d0', 2.6);
    cab.add(P(K.box(0.36, 0.16, 0.06, head, 0.03), -0.86, 1.08, -TL - 3.06), P(K.box(0.36, 0.16, 0.06, head, 0.03), 0.86, 1.08, -TL - 3.06));
    g.add(cab); wheel(-1.05, -TL - 2.1); wheel(1.05, -TL - 2.1); wheel(-1.0, -TL + 1.25); wheel(1.0, -TL + 1.25); wheel(-1.0, -TL + 0.1); wheel(1.0, -TL + 0.1);
    // the doors. side = +1: the right door (hinge at x = +DW), -1: the left. Local frame: hinge at the origin, the door running
    // along -side * x, outer face at z = +0.07, inner face at z = -0.07 (towards the load when shut).
    const blocks = [];
    const door = side => {
      const piv = new T.Group(); piv.position.set(side * DW, 0, 0); const d = new T.Group(); piv.add(d); const cx = -side * DW / 2, cy = FY + DH / 2;
      d.add(P(K.box(DW - 0.01, DH - 0.01, 0.025, M.body), cx, cy, 0.0575));                                        // outer skin
      for (const [w, h, x, y] of [[DW - 0.01, 0.06, cx, FY + 0.03], [DW - 0.01, 0.06, cx, FY + DH - 0.03], [0.06, DH - 0.01, -side * 0.03, cy], [0.06, DH - 0.01, -side * (DW - 0.035), cy]]) d.add(P(K.box(w, h, 0.14, xray ? M.frame : M.inner), x, y, 0));
      for (const fx of [0.32, 0.92]) { d.add(P(K.cyl(0.022, 0.022, DH - 0.2, xray ? M.frame : M.hub, 10), -side * DW * fx, cy, 0.09)); d.add(P(K.box(0.2, 0.05, 0.05, xray ? M.frame : M.hub, 0.015), -side * (DW * fx - 0.08), FY + 1.0, 0.105)); }   // lock rods and handles
      // the hide: 5 x 9 one-kilo blocks in the cavity (generic arrangement; how they were packed is not reported)
      const bw = 0.218, bh = 0.276; for (let r = 0; r < 9; r++) for (let c = 0; c < 5; c++) { const b = K.box(bw - 0.012, bh - 0.012, 0.085, M.block, xray ? 0 : 0.015);
        P(b, -side * (0.095 + bw / 2 + c * bw), FY + 0.09 + bh / 2 + r * bh, -0.005); d.add(b); blocks.push(b); }
      // the inner skin: an upper sheet that stays, a lower sheet that bends away from its free edge (peel 0..1)
      const sw = DW - 0.13, lowH = 1.42, mk = (h, y) => { const geo = new T.PlaneGeometry(sw, h, 26, 1), m = new T.Mesh(geo, M.skin); m.userData.y = y; m.userData.h = h; d.add(m); return m; };
      const up = mk(DH - lowH - 0.1, FY + lowH + (DH - lowH - 0.1) / 2 + 0.04), low = mk(lowH, FY + 0.06 + lowH / 2);
      const bend = (m, p) => { const pos = m.geometry.attributes.position, n = 27, ds = sw / 26, xs = [0], zs = [0]; let a = 0;
        for (let i = 1; i < n; i++) { const u = i / 26; a = p * 2.15 * E.ease.inOut(clamp((u - 0.1) / 0.9, 0, 1)); xs.push(xs[i - 1] + Math.cos(a) * ds); zs.push(zs[i - 1] + Math.sin(a) * ds); }
        for (let i = 0; i < n; i++) for (const row of [0, 1]) { const idx = row * n + i; pos.setXYZ(idx, -side * (0.065 + xs[i]), m.userData.y + (row ? -1 : 1) * m.userData.h / 2, -0.071 - zs[i]); }
        m.userData.end = [0.065 + xs[n - 1], 0.071 + zs[n - 1]];   // the free edge: distance along the door from the hinge, and out from its inner face
        pos.needsUpdate = true; m.geometry.computeVertexNormals(); };
      bend(up, 0); bend(low, 0);
      return { piv, low, up, bend, set: deg => { piv.rotation.y = side * deg * Math.PI / 180; } };
    };
    const dR = door(1), dL = door(-1); g.add(dR.piv, dL.piv);
    if (xray) nd(g); else { K.shadows(g); dR.low.castShadow = false; dL.low.castShadow = false; }
    return { g, M, dR, dL, wheels, blocks, load, cab };
  }

  // ---------- stage 1: the quay at night
  g3.stage('doors110_quay', K => {
    const T = K.THREE, P = K.P, scene = new T.Scene(); scene.background = new T.Color(FOG); scene.fog = new T.Fog(FOG, 16, 120);
    scene.add(K.sky('#04070b', '#14212b', 180));
    const ground = K.ground('#1b2127', 260, { seed: 4, repeat: 26, rough: 0.58, stains: 40, grain: 0.09, draw: (x, n) => { x.strokeStyle = 'rgba(214,176,70,0.5)'; x.lineWidth = 5; x.beginPath(); x.moveTo(n * 0.5, 0); x.lineTo(n * 0.5, n); x.stroke(); } }); scene.add(ground);
    const L = lorry(K, false); scene.add(L.g);
    // containers either side (depth), a shed and a ferry in the haze, cranes, flood masts
    const cols = ['#2f4a55', '#573831', '#3c4838', '#454b55', '#5a4a2c'], rr = R(110);
    const corr = c => K.mat('#ffffff', { rough: 0.75, map: K.paint(256, 64, (x, w, h) => { x.fillStyle = c; x.fillRect(0, 0, w, h); for (let i = 0; i < 32; i++) { x.fillStyle = i % 2 ? 'rgba(0,0,0,0.16)' : 'rgba(255,255,255,0.05)'; x.fillRect(i * 8, 0, 4, h); } }) });
    const CM = cols.map(corr), boxes = new T.Group();
    for (const [x, ry] of [[-10.5, 0], [12.5, 0], [-17, 0], [19.5, 0]]) for (let z = -52; z <= 62; z += 6.5) { const n = 1 + Math.floor(rr() * 3); if (rr() < 0.18) continue;
      for (let k = 0; k < n; k++) boxes.add(P(K.box(2.45, 2.6, 6.06, CM[Math.floor(rr() * CM.length)]), x + (rr() - 0.5) * 0.2, 1.3 + k * 2.6, z, 0, ry)); }
    scene.add(K.shadows(boxes, true, true));
    const ferry = K.G(P(K.box(70, 9, 16, K.mat('#121a21')), 0, 4.5, 0), P(K.box(52, 6.5, 12, K.mat('#aab4bb', { rough: 0.8 })), -3, 12.2, 0), P(K.box(30, 3, 9, K.mat('#aab4bb')), -6, 17, 0), P(K.cyl(2.2, 2.6, 5.5, K.mat('#1a2630'), 18), -10, 21, 0));
    const winM = K.glow('#ffd9a0', 1.5); for (let r = 0; r < 2; r++) for (let i = 0; i < 22; i++) ferry.add(P(K.box(1.1, 0.7, 0.2, winM), -27 + i * 2.2, 11 + r * 2.4, 6.1));
    P(ferry, 10, 0, -95, 0, 14, 0); scene.add(ferry);
    const shed = K.G(P(K.box(60, 11, 20, K.mat('#1a222a')), 0, 5.5, 0)); for (let i = 0; i < 9; i++) shed.add(P(K.box(3.2, 1.2, 0.2, K.glow('#bcd4ea', 0.9)), -24 + i * 6, 8.3, -10.1)); P(shed, -14, 0, 96); scene.add(shed);
    const crane = (x, z) => { const m = K.mat('#1c2a35'), c = K.G(P(K.box(0.9, 34, 0.9, m), -5, 17, 0), P(K.box(0.9, 34, 0.9, m), 5, 17, 0), P(K.box(12, 1.2, 1.2, m), 0, 30, 0), P(K.box(1.2, 1.2, 46, m), 0, 34, -8), P(K.sphere(0.35, K.glow('#ff4030', 3)), 0, 35.2, -30)); P(c, x, 0, z); scene.add(c); };
    crane(-34, -70); crane(38, -62); crane(-30, 70);
    const mast = (x, z, h = 13) => { const c = K.G(P(K.cyl(0.14, 0.2, h, K.mat('#232c34'), 10), 0, h / 2, 0), P(K.box(1.6, 0.35, 0.5, K.glow('#eaf2ff', 3.2), 0.05), 0, h + 0.1, 0)); P(c, x, 0, z); scene.add(c); };
    mast(8, 9); mast(-9, -8); mast(9.5, -24); mast(-8, 30); mast(8.5, 40);
    // the key light (re-aimed per shot), the blue rim, practical glows
    const Li = K.lights(scene, { hemi: ['#5d7890', '#0c1014', 0.5], key: { pos: [8, 13, 9], at: [1.8, 2, 0.4], col: '#e6efff', k: 900, angle: 30, soft: 0.75, shadow: 2048, blur: 5, range: 70 },
      rim: { pos: [-8, 7, -14], col: '#6fa4d6', k: 1.5 }, fill: { pos: [-6, 4, 12], col: '#42586c', k: 0.5 } });
    const shaft = K.shaft(17, 5.2, '#dfeaff', 0.075); scene.add(shaft);
    // the scanner portal (generic)
    const SZ = 24, scanM = K.glow('#5fd6f0', 2.4), sm = K.mat('#252d35', { rough: 0.6, metal: 0.3 });
    const portal = K.G(P(K.box(0.7, 5.6, 1.6, sm, 0.06), -2.75, 2.8, 0), P(K.box(0.7, 5.6, 1.6, sm, 0.06), 2.75, 2.8, 0), P(K.box(6.2, 0.7, 1.6, sm, 0.06), 0, 5.75, 0),
      P(K.box(0.06, 4.6, 0.16, scanM), -2.38, 2.7, 0), P(K.box(0.06, 4.6, 0.16, scanM), 2.38, 2.7, 0), P(K.box(4.7, 0.06, 0.16, scanM), 0, 5.38, 0),
      P(K.box(0.5, 0.3, 0.3, K.glow('#ffb040', 2)), -2.75, 5.95, 0.7));
    P(portal, 0, 0, SZ); scene.add(K.shadows(portal));
    const scanL = new T.PointLight('#5fd6f0', 0, 9, 1.6); scanL.position.set(0, 3, SZ); scene.add(scanL);
    const scanSheet = K.plane(4.7, 4.5, new T.MeshBasicMaterial({ color: '#5fd6f0', transparent: true, opacity: 0.0, side: T.DoubleSide, depthWrite: false, blending: T.AdditiveBlending, fog: false })); P(scanSheet, 0, 2.9, SZ); scanSheet.userData.noDepth = true; scene.add(scanSheet);
    // cones for foreground parallax
    const cone = (x, z) => scene.add(K.shadows(K.G(P(K.cone(0.17, 0.52, K.mat('#d2601c', { rough: 0.6 }), 16), x, 0.3, z), P(K.box(0.36, 0.04, 0.36, K.mat('#17191c'), 0.01), x, 0.02, z), P(K.cyl(0.085, 0.115, 0.1, K.mat('#e8e4da'), 16), x, 0.3, z))));
    cone(-1.55, 3.3); cone(3.9, 2.5); cone(-2.4, 6.2); cone(4.6, -11.2);
    // people: two officers at the door, one at the scanner, one at the cab; the driver as a dark figure
    const OFF = { col: '#1b2733', legs: '#151c25', cap: '#151c25', head: '#59636c', vest: '#b9ad38', hands: '#15181b' };
    const oA = K.figure(OFF), oB = K.figure({ ...OFF, vest: null }), oC = K.figure(OFF), oD = K.figure({ ...OFF, vest: null }), man = K.figure({ sil: true });
    scene.add(oA, oB, oC, oD, man);
    // the torch in the second officer's hand: a small warm spot, a visible beam, a glow
    const torch = new T.SpotLight('#ffdcae', 0, 14, 0.34, 1.0, 1.5); scene.add(torch, torch.target);
    const beam = K.shaft(3.2, 0.5, '#ffdcae', 0.16); scene.add(beam); const tGlow = K.sphere(0.03, K.glow('#fff0d0', 3)); scene.add(tGlow);
    const inFill = new T.PointLight('#ffd0a0', 0, 9, 1.8); inFill.position.set(0, 3.4, -1.2); scene.add(inFill);
    const hide = new T.PointLight('#ffc070', 0, 3.2, 1.6); scene.add(hide);
    const aimShaft = (s, from, to) => { s.position.set(...from); s.lookAt(...to); s.rotateX(-Math.PI / 2); };
    // a point by the right door: u = distance from the hinge along the door (m), y, off = distance out from its inner face
    const onDoor = (z0, deg, u, y, off = 0) => { const a = deg * Math.PI / 180; return [DW - Math.cos(a) * u - Math.sin(a) * off, y, z0 + Math.sin(a) * u - Math.cos(a) * off]; };
    const face = (f, to) => { f.rotation.y = Math.atan2(to[0] - f.position.x, to[2] - f.position.z); };
    return { scene, L, onDoor,
      // s: {z (the lorry's position), open / openL (deg), peel (0..1), key ('door' | 'scan' | 'cab'), keyK, scan (0..1), inFill, hideK,
      //     peeler (officer A grips the skin's free edge), oB: {at: [u, off] by the door | pos: [x, z], aim: [x, y, z], k}, show: {oC, oD, man}, shrug}
      update(s, t) {
        const z0 = s.z || 0; L.g.position.z = z0; const open = s.open ?? OPEN; L.dR.set(open); L.dL.set(s.openL ?? open); L.dR.bend(L.dR.low, s.peel || 0);
        for (const w of L.wheels) w.rotation.x = -(z0 / 0.52);
        const kp = s.key === 'scan' ? [[9, 13, 14], [0, 2, 22]] : s.key === 'cab' ? [[10, 10, -9], [2.2, 1.2, -15.2]] : [[7, 12, 10], [1.6, 2, 0.4]];
        Li.key.position.set(...kp[0]); Li.key.target.position.set(...kp[1]); Li.key.intensity = s.keyK ?? 380; aimShaft(shaft, kp[0], kp[1]);
        const sh = s.show || {}; oA.visible = !!s.peeler; oB.visible = !!s.oB; oC.visible = !!sh.oC; oD.visible = !!sh.oD; man.visible = !!sh.man;
        // officer A: both hands on the free edge of the skin, body just to the hinge side of it, stepping back as it comes away
        if (s.peeler) { const [eu, eo] = L.dR.low.userData.end, b = onDoor(z0, open, eu - 0.25, 0, eo + 0.22), e = onDoor(z0, open, eu, 1.6, eo);
          oA.position.set(b[0], 0, b[2]); face(oA, e); const st = Math.sin(Math.PI * clamp(((s.peel || 0) - PEEL0) / (PEEL1 - PEEL0), 0, 1));
          oA.pose({ lean: 7 - 5 * st, nod: -6, lL: [14 * st, 16 * st, 4], lR: [-12 * st, 6 * st, 4], y: -0.01 * st });
          K.reachTo(oA, 'aR', onDoor(z0, open, eu, 1.82, eo + 0.03)); K.reachTo(oA, 'aL', onDoor(z0, open, eu, 1.56, eo + 0.03)); }
        // officer B: the torch
        const B = s.oB; torch.intensity = B ? (B.k ?? 20) : 0; beam.visible = tGlow.visible = !!B;
        if (B) { const bp = B.at ? onDoor(z0, open, B.at[0], 0, B.at[1]) : [B.pos[0], 0, z0 + B.pos[1]], to = B.at ? onDoor(z0, open, B.aim[0], B.aim[1], B.aim[2] || 0) : [B.aim[0], B.aim[1], z0 + B.aim[2]];
          oB.position.set(bp[0], 0, bp[2]); face(oB, to); oB.pose({ lean: 4, nod: -4, twist: 2 * Math.sin(t * 0.9), aL: [2, 8, 12] });
          const d = [to[0] - bp[0], to[2] - bp[2]], dl = Math.hypot(d[0], d[1]) || 1, fr = [bp[0] + d[0] / dl * 0.4 - d[1] / dl * 0.2, 1.5, bp[2] + d[1] / dl * 0.4 + d[0] / dl * 0.2];
          K.reachTo(oB, 'aR', fr); torch.position.set(...fr); torch.target.position.set(...to); aimShaft(beam, fr, to); tGlow.position.set(...fr);
          beam.scale.set(1, Math.hypot(to[0] - fr[0], to[1] - fr[1], to[2] - fr[2]) / 3.2, 1); }
        inFill.intensity = s.inFill || 0; inFill.position.z = z0 - 1.2;
        const hp = onDoor(z0, open, 0.8, FY + 0.9, 0.75); hide.position.set(...hp); hide.intensity = (s.hideK ?? 0) * 1.6;
        // scanner
        scanM.color.set('#5fd6f0').multiplyScalar(1.2 + 1.6 * (s.scan || 0)); scanL.intensity = 60 * (s.scan || 0); scanSheet.material.opacity = 0.10 * (s.scan || 0) * (0.8 + 0.2 * Math.sin(t * 22));
        if (oC.visible) { P(oC, 4.4, 0, SZ - 3.4, 0, 300, 0); oC.pose({ ...K.poses.stand, aR: [38, 6, 70], turn: 10 + 8 * Math.sin(t * 0.7), nod: 2 }); }
        // beside the cab: the driver's figure and an officer, apart, facing each other
        if (man.visible) { P(man, 2.3, 0, z0 - TL - 2.3, 0, 0, 0); face(man, [2.75, 0, z0 - TL - 0.75]); const q = s.shrug || 0; man.pose(K.mix(K.poses.stand, { aL: [34, 30, 78], aR: [34, 30, 78], cock: 7, nod: -4, lean: -3 }, q)); }
        if (oD.visible) { P(oD, 2.75, 0, z0 - TL - 0.75, 0, 0, 0); face(oD, [2.3, 0, z0 - TL - 2.3]); oD.pose({ ...K.poses.stand, aR: [24, 4, 80], aL: [4, 8, 10], nod: 4 + 2 * Math.sin(t * 1.1) }); }
      } };
  });

  // ---------- stage 2: the scan (our own drawing of an X-ray picture: the lorry as a ghost on a dark table)
  g3.stage('doors110_scan', K => {
    const T = K.THREE, P = K.P, scene = new T.Scene(); scene.background = new T.Color('#040a0f');
    const L = lorry(K, true); scene.add(L.g); L.dR.set(0); L.dL.set(0);
    const grid = new T.GridHelper(90, 60, '#1c5a6e', '#0f2f3a'); grid.material.transparent = true; grid.material.opacity = 0.55; grid.material.fog = false; grid.userData.noDepth = true; scene.add(grid);
    const ringM = new T.MeshBasicMaterial({ color: '#7fe6ff', transparent: true, opacity: 0.5, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide });
    const ring = K.G(P(K.box(3.6, 0.05, 0.05, ringM), 0, 4.5, 0), P(K.box(3.6, 0.05, 0.05, ringM), 0, 0.1, 0), P(K.box(0.05, 4.4, 0.05, ringM), -1.8, 2.3, 0), P(K.box(0.05, 4.4, 0.05, ringM), 1.8, 2.3, 0));
    const sheet = K.plane(3.6, 4.4, new T.MeshBasicMaterial({ color: '#5fd6f0', transparent: true, opacity: 0.07, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide })); sheet.position.y = 2.3; ring.add(sheet);
    ring.traverse(o => { o.userData.noDepth = true; }); scene.add(ring);
    return { scene, L, update(s, t) {
      ring.position.z = s.ringZ ?? 0; ring.visible = (s.ringOp ?? 1) > 0.01; ringM.opacity = 0.5 * (s.ringOp ?? 1); sheet.material.opacity = 0.07 * (s.ringOp ?? 1);
      L.M.block.uniforms.k.value = s.blocks ?? 0.12; L.M.carton.uniforms.k.value = s.cartons ?? 1; L.M.body.uniforms.k.value = s.body ?? 1; L.M.skin.uniforms.k.value = s.body ?? 1;
    } };
  });

  // ---------- stage 3: inside the cab: the tachograph (generic unit) feeding out our own typed strip
  g3.stage('doors110_cab', K => {
    const T = K.THREE, P = K.P, scene = new T.Scene(); scene.background = new T.Color('#06090d'); scene.fog = new T.Fog('#06090d', 3, 60);
    const dashM = K.mat('#ffffff', { rough: 0.85, map: K.speckle('#1d2227', { seed: 9, stains: 6, dots: 9000, grain: 0.12, repeat: 3 }) }), trim = K.mat('#2a3138', { rough: 0.5, metal: 0.2 }), dark = K.mat('#0d1013', { rough: 0.6 });
    scene.add(P(K.box(2.4, 0.5, 0.7, dashM, 0.08), 0, 1.0, 0), P(K.box(2.4, 0.16, 0.5, dashM, 0.06), 0, 1.3, -0.14, 14), P(K.box(2.6, 0.06, 1.4, dark), 0, 0.72, 0.6));
    // the unit: a slot-in recorder with a small display and a paper slot (generic; no maker's design)
    const unit = K.G(P(K.box(0.4, 0.13, 0.06, trim, 0.012), 0, 0, 0), P(K.box(0.15, 0.05, 0.012, K.glow('#9fe3b0', 1.3), 0.004), -0.085, 0.018, 0.031), P(K.box(0.2, 0.012, 0.016, dark), 0.07, -0.032, 0.03));
    for (let i = 0; i < 4; i++) unit.add(P(K.box(0.03, 0.022, 0.012, K.mat('#59636c', { rough: 0.4 }), 0.004), 0.03 + i * 0.04, 0.026, 0.032));
    P(unit, 0.2, 1.08, 0.36); scene.add(unit);
    // steering wheel (soft, in the foreground) and a seat edge
    const wheel = K.G(K.torus(0.21, 0.02, dark), P(K.box(0.4, 0.035, 0.02, dark, 0.008), 0, 0, 0), P(K.cyl(0.05, 0.05, 0.05, dark, 18), 0, 0, 0, 90)); P(wheel, -0.42, 1.2, 0.62, -24, 8, 0); scene.add(wheel);
    // the windscreen: the quay's lights far off, out of focus
    const rr = R(77); for (let i = 0; i < 26; i++) scene.add(P(K.sphere(0.22 + rr() * 0.3, K.glow(rr() < 0.3 ? '#ffb46a' : '#cfe4ff', 1.6 + rr())), -20 + rr() * 40, 1 + rr() * 9, -26 - rr() * 18));
    scene.add(P(K.box(2.6, 0.05, 0.05, dark), 0, 2.02, -0.42), P(K.box(0.06, 0.8, 0.06, dark), -1.25, 1.62, -0.4, 0, 0, -12), P(K.box(0.06, 0.8, 0.06, dark), 1.25, 1.62, -0.4, 0, 0, 12));
    // the strip: 57 mm paper, feeding out and curling down; the print is our own typed graphic
    const tex = K.paint(256, 1024, (x, w, h) => { x.fillStyle = '#f2efe6'; x.fillRect(0, 0, w, h); x.fillStyle = '#23262a'; x.font = '700 30px "Courier Prime", monospace'; x.textAlign = 'center';
      x.fillText('ACTIVITY', w / 2, 54); x.fillRect(24, 70, w - 48, 3); x.font = '700 22px "Courier Prime", monospace';
      const rows = [['DRIVE', 150, 0], ['DRIVE', 110, 0], ['STOP', 130, 1], ['DRIVE', 170, 0], ['DRIVE', 120, 0], ['REST', 90, 0]]; let y = 100;
      for (const [nm, hh, hot] of rows) { x.fillStyle = hot ? '#e8a33a' : '#c9c6bc'; x.fillRect(44, y, 60, hh - 10); x.fillStyle = '#23262a'; x.textAlign = 'left'; x.fillText(nm, 120, y + 30);
        if (hot) { x.font = '700 40px "Courier Prime", monospace'; x.fillText('16 MIN', 112, y + 82); x.font = '700 22px "Courier Prime", monospace'; x.strokeStyle = '#e8a33a'; x.lineWidth = 6; x.strokeRect(30, y - 8, w - 60, hh + 6); }
        for (let k = 0; k < hh - 10; k += 14) x.fillRect(30, y + k, 8, 2); y += hh; } });
    const SW = 0.057, LT = 0.4, YEND = 0.72, strip = new T.Mesh(new T.PlaneGeometry(SW, 0.26, 1, 30), K.mat('#c9c4b6', { rough: 0.85, map: tex, double: true })); scene.add(strip); strip.castShadow = true;
    const slot = [0.27, 1.048, 0.392], pts = []; let cur = 0.02;
    // the paper leaves the slot and curls down; the print is fixed to the paper (the canvas is LT metres long; its fraction YEND is the free end)
    const feed = len => { const pos = strip.geometry.attributes.position, uv = strip.geometry.attributes.uv, n = 31; let a = 0.35, y = 0, z = 0; cur = len;
      for (let i = 0; i < n; i++) { const d = (i / 30) * len; if (i) { const ds = len / 30; a = 0.35 + 1.25 * ease.inOut(clamp(d / 0.2, 0, 1)); z += Math.cos(a) * ds; y -= Math.sin(a) * ds; }
        pts[i] = [slot[0], slot[1] + y, slot[2] + z];
        for (const c of [0, 1]) { const idx = i * 2 + c; pos.setXYZ(idx, slot[0] + (c ? SW / 2 : -SW / 2), slot[1] + y, slot[2] + z); uv.setXY(idx, c, 1 - (YEND - (len - d) / LT)); } }
      pos.needsUpdate = true; uv.needsUpdate = true; strip.geometry.computeVertexNormals(); };
    // where the STOP row (canvas fraction 0.415) is on the paper now
    const mark = () => { const d = clamp(cur - (YEND - 0.415) * LT, 0, cur), i = Math.round(d / Math.max(cur, 1e-6) * 30); return pts[clamp(i, 0, 30)]; };
    feed(0.02);
    // an officer's gloved hand comes in to hold the strip
    const glove = K.mat('#16191d', { rough: 0.7 }), hand = K.G(P(K.capsule(0.042, 0.3, glove), 0, 0, 0.2, 90), P(K.sphere(0.05, glove), 0, 0, 0, 0, 0, 0, [1, 0.7, 1.2]), P(K.capsule(0.016, 0.05, glove), -0.028, -0.012, -0.06, 90), P(K.capsule(0.016, 0.055, glove), 0.012, 0.02, -0.065, 90)); scene.add(K.shadows(hand));
    const Li = K.lights(scene, { hemi: ['#6d8aa4', '#14181c', 1.1], key: { pos: [0.9, 1.9, 1.2], at: [0.25, 1.0, 0.4], col: '#ffe2bd', k: 4.4, angle: 38, soft: 0.8, shadow: 1024, blur: 4, range: 8 }, rim: { pos: [-2, 2, -3], col: '#7fb0e0', k: 1.4 }, points: [{ pos: [0.12, 1.11, 0.46], col: '#9fe3b0', k: 0.05, range: 0.6 }] });
    K.shadows(scene, true, true);
    return { scene, slot, mark, update(s, t) { const len = s.len ?? 0.02; feed(len); const q = s.hand ?? 0; P(hand, slot[0] + 0.075 + 0.5 * (1 - q), slot[1] - 0.17 - 0.05 * (1 - q), slot[2] + 0.1 + 0.2 * (1 - q), -20, -52, 8); hand.visible = q > 0.01; } };
  });

  // ---------- stage 4: the court (generic: no crest, flag or insignia)
  g3.stage('doors110_court', K => {
    const T = K.THREE, P = K.P, scene = new T.Scene(), CF = '#0e1217'; scene.background = new T.Color(CF); scene.fog = new T.Fog(CF, 12, 38);
    const grainDraw = (x, n, r) => { x.strokeStyle = 'rgba(0,0,0,0.16)'; x.lineWidth = 1; for (let i = 0; i < 70; i++) { const y = r() * n; x.beginPath(); x.moveTo(0, y); x.bezierCurveTo(n * 0.3, y + r() * 10 - 5, n * 0.6, y + r() * 10 - 5, n, y + r() * 6 - 3); x.stroke(); } };
    const wood = (c, seed) => K.mat('#ffffff', { rough: 0.7, map: K.speckle(c, { seed, stains: 10, dots: 1500, grain: 0.06, draw: grainDraw }) });
    const W1 = wood('#4a3324', 11), W2 = wood('#39261b', 12), W3 = wood('#5a3f2c', 13);
    const floor = K.plane(60, 60, K.mat('#ffffff', { rough: 0.55, map: K.speckle('#2a2019', { seed: 5, repeat: 10, stains: 12, dots: 1200, grain: 0.05, draw: (x, n) => { x.strokeStyle = 'rgba(0,0,0,0.35)'; x.lineWidth = 2; for (let i = 0; i <= 8; i++) { x.beginPath(); x.moveTo(0, i * n / 8); x.lineTo(n, i * n / 8); x.stroke(); } } }) })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
    const wall = K.G(P(K.box(30, 13, 0.4, W2), 0, 6.5, -7));
    for (let i = -7; i <= 7; i++) wall.add(P(K.box(0.12, 7, 0.1, W1), i * 1.9 + 0.95, 3.5, -6.76), P(K.box(1.5, 2.6, 0.06, W1, 0.02), i * 1.9, 1.6, -6.78), P(K.box(1.5, 3.2, 0.06, W1, 0.02), i * 1.9, 4.9, -6.78));
    wall.add(P(K.box(30, 0.3, 0.3, W3, 0.04), 0, 7.0, -6.7), P(K.box(30, 0.35, 0.25, W3, 0.04), 0, 0.18, -6.72)); scene.add(K.shadows(wall, false, true));
    const winM = K.glow('#aac4dc', 1.15);
    for (const x of [-5.5, 0, 5.5]) { scene.add(P(K.box(1.4, 3.0, 0.1, winM, 0.04), x, 9.4, -6.76), P(K.box(0.06, 3.0, 0.12, W2), x, 9.4, -6.72), P(K.box(1.4, 0.06, 0.12, W2), x, 9.4, -6.72)); const s = K.shaft(13, 2.8, '#bcd4ea', 0.07); P(s, x, 9.4, -6.6); s.rotation.set(-0.62, 0, x * 0.012); scene.add(s); }
    const bench = K.G(P(K.box(7.5, 0.5, 3.2, W2, 0.03), 0, 0.25, -4.6), P(K.box(6.4, 1.35, 0.9, W1, 0.03), 0, 1.17, -3.6), P(K.box(6.7, 0.1, 1.1, W3, 0.03), 0, 1.89, -3.6));
    for (let i = -2; i <= 2; i++) bench.add(P(K.box(1.0, 0.9, 0.05, W3, 0.02), i * 1.2, 1.17, -3.13));
    bench.add(P(K.box(2.4, 3.9, 0.2, W1, 0.04), 0, 3.8, -6.4), P(K.box(2.8, 0.3, 0.6, W3, 0.05), 0, 5.85, -6.3), P(K.box(0.95, 1.7, 0.12, W2, 0.05), 0, 2.4, -4.75)); scene.add(K.shadows(bench));
    const judge = K.figure({ col: '#17191e', coat: true, head: '#8d98a2' }); P(judge, 0, 0.92, -4.3); judge.pose({ ...K.poses.sit, aL: [62, 6, 56], aR: [62, 6, 56], nod: 12 }); scene.add(judge);
    scene.add(P(K.cyl(0.03, 0.05, 0.4, K.mat('#8a6a3a', { metal: 0.6, rough: 0.4 })), 2.1, 2.14, -3.5), P(K.sphere(0.12, K.glow('#ffd9a0', 2.0)), 2.1, 2.4, -3.5));
    const dock = K.G(P(K.box(2.2, 1.05, 0.12, W1, 0.03), 0, 0.525, 0.7), P(K.box(0.12, 1.05, 1.5, W1, 0.03), -1.1, 0.525, 0), P(K.box(0.12, 1.05, 1.5, W1, 0.03), 1.1, 0.525, 0), P(K.box(2.44, 0.09, 0.22, W3, 0.03), 0, 1.09, 0.7), P(K.box(0.22, 0.09, 1.7, W3, 0.03), -1.1, 1.09, 0), P(K.box(0.22, 0.09, 1.7, W3, 0.03), 1.1, 1.09, 0));
    for (let i = -1; i <= 1; i++) dock.add(P(K.box(0.56, 0.7, 0.04, W3, 0.02), i * 0.68, 0.52, 0.77));
    P(dock, 2.6, 0, 1.2, 0, -28, 0); scene.add(K.shadows(dock));
    const man = K.figure({ sil: true }); P(man, 2.5, 0, 1.0, 0, 152, 0); scene.add(man);
    const guard = K.figure({ col: '#1c2733', legs: '#161d26', cap: '#161d26', head: '#8a95a0' }); P(guard, 4.5, 0, 0.3, 0, 172, 0); guard.pose(K.poses.stand); scene.add(guard);
    for (let r = 0; r < 2; r++) { const b = K.G(P(K.box(5.4, 0.1, 0.55, W3, 0.03), 0, 0.5, 0), P(K.box(5.4, 0.75, 0.1, W1, 0.03), 0, 0.85, 0.28), P(K.box(0.1, 0.5, 0.55, W2), -2.6, 0.25, 0), P(K.box(0.1, 0.5, 0.55, W2), 2.6, 0.25, 0)); P(b, -2.4, 0, 5.4 + r * 1.5); scene.add(K.shadows(b)); }
    K.lights(scene, { hemi: ['#9fb6cc', '#2a2018', 1.0], key: { pos: [5.5, 9.5, 5.5], at: [2.4, 1.0, 0.8], col: '#ffe9c8', k: 430, angle: 25, soft: 0.8, shadow: 2048, blur: 6 }, rim: { pos: [-6, 6, -6], col: '#9cc0e4', k: 2.2 }, fill: { pos: [-4, 5, 10], col: '#6f8296', k: 0.8 }, points: [{ pos: [2.1, 2.6, -3.3], col: '#ffc88a', k: 5, range: 6 }] });
    const sh = K.shaft(11, 2.3, '#ffe9c8', 0.11); P(sh, 5.5, 9.5, 5.5); sh.lookAt(2.4, 1.0, 0.8); sh.rotateX(-Math.PI / 2); scene.add(sh);
    return { scene, update(s) { man.pose(K.mix(K.poses.stand, K.poses.headDown, s.down || 0)); } };
  });

  // ---------- the shots
  const QUAY = 'doors110_quay';
  // frame 1's camera: a push-in on the open right door from behind the lorry (the callback returns along it). In door terms:
  // [distance along the door from the hinge, out from its inner face, height]
  const hookCam = u => { const k = ease.inOut(u), a = OPEN * Math.PI / 180, on = (al, off, y) => [DW - Math.cos(a) * al - Math.sin(a) * off, y, Math.sin(a) * al - Math.cos(a) * off];
    return { pos: on(lerp(2.75, 1.95, k), lerp(5.3, 2.55, k), lerp(1.7, 1.95, k)), look: on(lerp(0.7, 0.8, k), 0, lerp(2.3, 2.0, k)), fov: lerp(44, 40, k), dof: 0.7, bloom: 0.3, exposure: lerp(1.2, 0.95, k) }; };
  const HOOK_U = t => 0.04 + 0.96 * seg(t, -0.9, 3.75);   // the push-in is already under way at frame 1
  const doorState = (peel, t, extra = {}) => ({ open: OPEN, peel, key: 'door', peeler: true, hideK: 0.25 + 0.3 * peel, inFill: 1.0,
    oB: { at: [2.15, 1.55], aim: [0.86 + 0.05 * Math.sin(t * 0.8), FY + 0.62 + 0.04 * Math.sin(t * 1.1), 0], k: 4.0 + 0.4 * peel }, ...extra });

  E.registerScenes({
    // HOOK (frame 0): the half-reveal, already moving
    sc110_hook(ctx) {
      const t = ctx.t, l2 = LS(ctx, 1, 2.85), kg = WT(ctx, 1, 0, 2.9);
      const peel = lerp(PEEL0, PEEL1, ease.inOut(seg(t, l2 - 0.3, l2 + 0.8))) + 0.01 * Math.sin(t * 3.1);
      const u = HOOK_U(t);
      return g3.frame(ctx, { stage: QUAY, state: doorState(peel, t), cam: hookCam(u), tag: TAG, vig: 0.55,
        overlays: px => [{ type: 'label', at: Math.max(3.0, kg + 0.1), x: 60, y: 1460, text: '90 PACKAGES · 1 KG EACH', fs: 36, typeDur: 0.5, sub: 'In the skin of the trailer doors · Harwich, 2025' }] });
    },
    // GOTCHA 1: the lorry rolls through the scanner
    sc110_xray(ctx) {
      const t = ctx.t, l1 = LS(ctx, 0, 0.3), u = t / ctx.T, z = lerp(40.5, 30.5, u);
      const cam = { pos: [lerp(9.2, 8.2, u), lerp(2.0, 2.5, u), lerp(4.6, 6.0, u)], look: [0.5, 2.7, 21], fov: lerp(43, 39, u), focus: 15, dof: 0.55, bloom: 0.4, exposure: 1.0 };
      return g3.frame(ctx, { stage: QUAY, state: { z, open: 0, peel: 0, key: 'scan', keyK: 330, scan: 0.75 + 0.25 * Math.sin(t * 9), show: { oC: true } }, cam, tag: TAG, vig: 0.55,
        overlays: [{ type: 'label', at: Math.max(0.2, l1 + 0.05), x: 60, y: 560, text: 'PORT OF HARWICH · 5 SEPT 2025', fs: 34, typeDur: 0.5, sub: 'Off a ferry from the Hook of Holland' }] });
    },
    // GOTCHA 2: the scan itself; the camera comes round to the doors
    sc110_scan(ctx) {
      const t = ctx.t, cl = WT(ctx, 0, 3, 1.14), dr = WT(ctx, 0, 6, 1.95), nt = WT(ctx, 0, 8, 2.5), u = ease.inOut(seg(t, 0, dr + 0.45));
      const ang = lerp(-1.0, 0.42, u), rad = lerp(15.5, 8.2, u), cz = lerp(-7.0, -1.2, u);
      const cam = { pos: [Math.cos(ang) * rad * 0.82, lerp(4.6, 3.3, u), cz + Math.sin(ang) * rad + lerp(0, 4.6, u)], look: [0, lerp(2.4, 2.55, u), cz + lerp(0, 1.0, u)], fov: lerp(46, 40, u), dof: 0, bloom: 0.55, bloomAt: 0.72, exposure: 1.0 };
      const hot = ease.out(seg(t, dr - 0.05, dr + 0.4)), pulse = 0.85 + 0.15 * Math.sin((t - dr) * 9);
      return g3.frame(ctx, { stage: 'doors110_scan', state: { ringZ: lerp(-16.5, 0.4, seg(t, 0, dr)), ringOp: 1 - seg(t, dr, dr + 0.3), blocks: 0.1 + 0.95 * hot * pulse, cartons: 1 + 0.9 * Math.sin(Math.PI * seg(t, cl - 0.5, cl + 0.5)), body: 1 - 0.35 * hot }, cam,
        tag: 'ILLUSTRATION · OUR DRAWING OF A SCAN', vig: 0.6, film: 0.1, grade: ['#3aa0c0', 0.06],
        overlays: px => { const p = px([0, FY + 1.6, 0.0]); return [
          { type: 'label', at: Math.max(0.25, cl - 0.35), until: dr - 0.1, x: 60, y: 560, text: 'THE LOAD: NOTHING HIDDEN', fs: 34, typeDur: 0.45, sub: '28 pallets of clothing (NCA)' },
          { type: 'impact', at: nt - 0.05, x: p[0], y: p[1] },
          { type: 'callout', at: dr + 0.25, target: [p[0], p[1]], label: [1030, 640], anchor: 'end', w: 560, fs: 34, text: 'A HIDE IN THE DOOR SKIN', sub: '90 one-kilo packages (NCA)', r: 110 }]; } });
    },
    // PERSON: the denial beside the cab; then the tachograph
    sc110_tacho(ctx) {
      const t = ctx.t, l1 = LS(ctx, 0, 0.37), l2 = LS(ctx, 1, 2.08), kn = WT(ctx, 0, 3, 0.8), lg = WT(ctx, 1, 4, 3.05), sx = WT(ctx, 1, 6, 3.54), st = WT(ctx, 1, 7, 4.25), cut = l2 - 0.12;
      if (t < cut) {
        const u = t / cut, cam = { pos: [lerp(8.7, 8.0, u), lerp(1.45, 1.55, u), lerp(-14.5, -15.0, u)], look: [2.3, 1.38, -15.15], fov: 36, dof: 0.7, bloom: 0.3, exposure: 1.05 };
        return g3.frame(ctx, { stage: QUAY, state: { z: 0, open: OPEN, peel: PEEL1, key: 'cab', keyK: 420, show: { man: true, oD: true }, shrug: ease.inOut(seg(t, kn - 0.35, kn + 0.25)) }, cam, tag: TAG_FIG, vig: 0.55,
          overlays: [{ type: 'label', at: Math.max(0.25, l1 - 0.05), x: 60, y: 520, text: 'JAKUB JAN KONKEL, 40', fs: 34, typeDur: 0.5, sub: 'Pleaded guilty · figure, not a likeness' }] });
      }
      const v = t - cut, VT = ctx.T - cut, u = ease.inOut(seg(v, 0, VT)), len = lerp(0.045, 0.235, ease.inOut(seg(t, cut - 0.2, sx + 0.45)));
      const cam = { pos: [lerp(-0.08, 0.1, u), lerp(1.42, 1.2, u), lerp(1.22, 0.98, u)], look: [lerp(0.18, 0.27, u), lerp(1.07, 0.99, u), 0.42], fov: lerp(36, 31, u), dof: 1.0, bloom: 0.3, exposure: 1.0 };
      return g3.frame(ctx, { stage: 'doors110_cab', state: { len, hand: ease.out(seg(t, st + 0.05, st + 0.6)) }, cam, tag: 'ILLUSTRATION · OUR OWN TYPED STRIP', vig: 0.6,
        overlays: px => { const p = px(g3.live('doors110_cab').mark()); return [
          { type: 'label', at: 0, until: cut + 0.5, x: 60, y: 520, text: 'JAKUB JAN KONKEL, 40', fs: 34, typeDur: 0.01, sub: 'Pleaded guilty · figure, not a likeness' },
          { type: 'callout', at: sx + 0.15, target: [p[0], p[1]], label: [1040, 860], anchor: 'end', w: 600, fs: 36, text: 'STOP · 16 MIN', sub: 'On the tachograph · not declared', r: 64 },
          { type: 'funfact', at: st + 0.2, y: 470, fs: 38, rows: [{ text: 'INVESTIGATORS THINK' }, { text: 'THE DRUGS WENT ON' }, { text: 'DURING THAT STOP' }] }]; } });
    },
    // CONSEQUENCE (a turn): into the trailer; the pallets of plain cartons
    sc110_cargo(ctx) {
      const t = ctx.t, km = WT(ctx, 0, 2, 0.96), gn = WT(ctx, 0, 6, 2.72), u = t / ctx.T, e = 0.5 * u + 0.5 * ease.inOut(u);
      const cam = { pos: [lerp(-0.7, -0.1, e), lerp(1.9, 2.5, e), lerp(8.2, 3.4, e)], look: [lerp(0.25, 0, e), lerp(2.45, 2.4, e), -3], fov: lerp(46, 42, e), focus: lerp(8.4, 3.8, e), dof: 0.6, bloom: 0.3, exposure: 1.0 };
      const sw = Math.sin(t * 1.25);
      return g3.frame(ctx, { stage: QUAY, state: { z: 0, open: OPEN, openL: OPEN - 8, peel: PEEL1, key: 'door', keyK: 300, hideK: 0.8, inFill: 1.6,
          oB: { pos: [-1.75, 3.1], aim: [0.1 + 0.75 * sw, 2.45 + 0.3 * Math.sin(t * 0.9), -0.3], k: 26 } }, cam, tag: 'ILLUSTRATION · PLAIN CARTONS · NO LOGO', vig: 0.55,
        overlays: [{ type: 'label', at: Math.max(0.5, km - 0.1), x: 60, y: 560, text: '28 PALLETS OF SKIMS CLOTHING', fs: 34, typeDur: 0.5, sub: 'A genuine load' },
          { type: 'label', at: gn, x: 60, y: 720, text: 'NO CONNECTION TO THE DRUGS', fs: 32, typeDur: 0.5, sub: 'Exporter, importer and brand (NCA; Skims)' }] });
    },
    // CONSEQUENCE: the court
    sc110_court(ctx) {
      const t = ctx.t, l1 = LS(ctx, 0, 0.29), gl = WT(ctx, 0, 2, 0.87), th = WT(ctx, 1, 0, 1.92), k = ease.inOut(seg(t, 0, ctx.T));
      const cam = { pos: [-1.5 + 2.2 * k, 2.6 - 0.5 * k, 12.5 - 3.5 * k], look: [1.5, 2.3 - 0.5 * k, 0], fov: 46 - 8 * k, focus: 11.5 - 3.3 * k, dof: 0.8, bloom: 0.32, exposure: 1.4 };
      return g3.frame(ctx, { stage: 'doors110_court', state: { down: ease.inOut(seg(t, gl - 0.1, gl + 0.6)) }, cam, tag: TAG_FIG, vig: 0.55,
        overlays: [{ type: 'label', at: Math.max(0.3, l1 + 0.05), x: 60, y: 1240, text: 'CHELMSFORD CROWN COURT', fs: 34, typeDur: 0.5, sub: 'Sentenced 18 May 2026' },
          { type: 'counter', at: th - 0.05, dur: 0.8, from: 0, to: 13, prefix: '', suffix: ' YEARS', label: 'AND 6 MONTHS', y: 520, fs: 120 }] });
    },
    // CALLBACK (the loop): frame 1's doors; the skin eases back to frame 1's gap and the camera returns to frame 1
    sc110_end(ctx) {
      const t = ctx.t, fe = WT(ctx, 0, 2, 1.4), u = t / ctx.T, back = ease.inOut(seg(t, 0.15, ctx.T - 0.1));
      const peel = lerp(PEEL1, PEEL0, back) + 0.01 * Math.sin((t - ctx.T) * 3.1);
      const cu = lerp(0.8, HOOK_U(0), ease.inOut(u));
      return g3.frame(ctx, { stage: QUAY, state: doorState(peel, t - ctx.T), cam: hookCam(cu), tag: TAG, vig: 0.55,
        overlays: [{ type: 'counter', at: fe - 0.1, dur: 0.6, from: 0, to: 4500, prefix: '€', suffix: '', label: 'THE FEE HE ADMITTED', y: 680, fs: 110 }] });
    }
  });
})();
