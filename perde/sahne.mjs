/* Three.js sahneleri. Yalnız etkin bölüm çizilir, geometri ve malzemeler tekrar kullanılır. */
import * as T from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
const amber = 0xff9d57,
  ice = 0x68dfec,
  ivory = 0xffefd1,
  red = 0xff5125;
const TAU = Math.PI * 2,
  V = (...a) => new T.Vector3(...a);
function add(parent, obj, x = 0, y = 0, z = 0) {
  parent.add(obj);
  obj.position.set(x, y, z);
  return obj;
}
function group(parent, ...coords) {
  return add(parent, new T.Group(), ...coords);
}
function metal(color, m = 0.75, r = 0.29) {
  return new T.MeshStandardMaterial({ color, metalness: m, roughness: r, side: T.DoubleSide });
}
function shine(c) {
  return new T.MeshBasicMaterial({ color: c });
}
function mesh(g, geometry, material, ...p) {
  return add(g, new T.Mesh(geometry, material), ...p);
}
const bead = new T.SphereGeometry(1, 20, 14);
function orb(g, pos, r, m) {
  const o = mesh(g, bead, m, ...pos);
  o.scale.setScalar(r);
  return o;
}
function ring(g, r, w, m, z = 0, x = 0, y = 0) {
  return mesh(g, new T.TorusGeometry(r, w, 8, 112), m, x, y, z);
}
function lines(g, arr, color, opacity = 1) {
  const geom = new T.BufferGeometry().setFromPoints(arr.map((p) => V(...p)));
  return add(
    g,
    new T.LineSegments(
      geom,
      new T.LineBasicMaterial({ color, opacity, transparent: true, depthWrite: false }),
    ),
  );
}
function arc(g, a, b, mid, color, width = 0.009) {
  const curve = new T.QuadraticBezierCurve3(V(...a), V(...mid), V(...b));
  mesh(g, new T.TubeGeometry(curve, 32, width, 6, false), shine(color));
  return curve;
}
function lightMap() {
  const c = document.createElement("canvas");
  c.width = c.height = 96;
  const ctx = c.getContext("2d");
  const gr = ctx.createRadialGradient(48, 48, 0, 48, 48, 48);
  for (const [n, a] of [
    [0, 1],
    [0.13, 0.7],
    [0.4, 0.19],
    [0.76, 0.04],
    [1, 0],
  ])
    gr.addColorStop(n, "rgba(255,255,255," + a + ")");
  ctx.fillStyle = gr;
  ctx.fillRect(0, 0, 96, 96);
  return new T.CanvasTexture(c);
}
const glowMap = lightMap();
function glow(g, pos, size, color, opacity = 0.7) {
  const o = add(
    g,
    new T.Sprite(
      new T.SpriteMaterial({
        color,
        opacity,
        map: glowMap,
        transparent: true,
        blending: T.AdditiveBlending,
        depthWrite: false,
      }),
    ),
    ...pos,
  );
  o.scale.setScalar(size);
  return o;
}
function cloud(g, v, color, size, opacity = 1) {
  const data = new T.BufferGeometry();
  data.setAttribute("position", new T.Float32BufferAttribute(v, 3));
  return add(
    g,
    new T.Points(
      data,
      new T.PointsMaterial({
        color,
        size,
        map: glowMap,
        blending: T.AdditiveBlending,
        transparent: true,
        opacity,
        depthWrite: false,
      }),
    ),
  );
}
function label(g, text, pos, scale = 0.28, tone = "#ffdcad") {
  const c = document.createElement("canvas");
  c.width = 768;
  c.height = 100;
  const ctx = c.getContext("2d");
  ctx.fillStyle = tone;
  ctx.font = 'bold 53px "DM Sans Variable", sans-serif';
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.shadowColor = "#000";
  ctx.shadowBlur = 10;
  ctx.fillText(text, 384, 50);
  const map = new T.CanvasTexture(c);
  map.colorSpace = T.SRGBColorSpace;
  const obj = add(
    g,
    new T.Sprite(new T.SpriteMaterial({ map, transparent: true, depthTest: false, depthWrite: false })),
    ...pos,
  );
  obj.scale.set(7.68 * scale, scale, 1);
  obj.renderOrder = 20;
  return obj;
}
function disk(g, r, d, m, z) {
  const obj = mesh(g, new T.CylinderGeometry(r, r, d, 112), m, 0, 0, z);
  obj.rotation.x = Math.PI / 2;
  return obj;
}
function reel(root) {
  const axis = group(root),
    rotor = group(axis);
  const bronze = metal(0xc77a46, 0.89, 0.24),
    carb = metal(0x29242a, 0.88, 0.3),
    edge = metal(0xffc084, 0.84, 0.23),
    enamel = metal(0x472c24, 0.7, 0.32);
  const body = new T.Shape();
  body.absarc(0, 0, 2.06, 0, TAU, false);
  const hole = (x, y, r) => {
    const p = new T.Path();
    p.absarc(x, y, r, 0, TAU, true);
    body.holes.push(p);
  };
  for (let i = 0; i < 6; i++) {
    let a = (i * TAU) / 6;
    hole(Math.cos(a) * 1.27, Math.sin(a) * 1.27, 0.512);
  }
  hole(0, 0, 0.27);
  const disc = new T.ExtrudeGeometry(body, {
    depth: 0.06,
    curveSegments: 52,
    bevelThickness: 0.028,
    bevelSize: 0.023,
    bevelSegments: 4,
  });
  for (const side of [1, -1]) {
    mesh(rotor, disc, bronze, 0, 0, side * 0.425 - 0.03);
    ring(rotor, 2.068, 0.03, edge, side * 0.46);
  }
  for (let i = 0; i < 6; i++) {
    const a = (i * TAU) / 6;
    ring(rotor, 0.535, 0.018, edge, 0.493, Math.cos(a) * 1.27, Math.sin(a) * 1.27);
    const x = 0.63 * Math.cos(a),
      y = 0.63 * Math.sin(a);
    orb(rotor, [x, y, 0.486], 0.042, carb);
  }
  disk(rotor, 1.867, 0.735, carb, 0);
  for (let k = 0; k < 22; k++) ring(rotor, 0.74 + 0.05 * k, 0.009, k % 3 === 0 ? enamel : carb, 0.373);
  for (const r of [0.558, 0.702, 1.849, 1.89, 2.01]) ring(rotor, r, 0.012, edge, 0.49);
  disk(rotor, 0.504, 0.121, carb, 0.54);
  ring(rotor, 0.478, 0.026, edge, 0.6);
  disk(rotor, 0.363, 0.126, bronze, 0.59);
  disk(rotor, 0.175, 0.14, carb, 0.6);
  ring(rotor, 0.185, 0.012, shine(amber), 0.66);
  const marks = [];
  for (let i = 0; i < 180; i++) {
    const a = (i * TAU) / 180;
    for (let r of [1.92, i % 5 === 0 ? 2.003 : 1.956]) marks.push([Math.cos(a) * r, Math.sin(a) * r, 0.492]);
  }
  lines(rotor, marks, ivory, 0.85);
  const trail = group(axis);
  // 35 mm şeridin delikli kenarları, kare ayırıcıları ve tabanı aynı sarmalı izler.
  const strip = (t, h) => {
    let a = -1.95 + t * 4.4,
      r = 1.88 + t * t * 1.24;
    return [r * Math.cos(a), r * Math.sin(a), h + 0.14 * Math.sin(4 * t) + t * t * 0.9];
  };
  const vertices = [],
    idx = [],
    seams = [];
  for (let i = 0; i <= 200; i++) {
    let t = i / 200;
    vertices.push(...strip(t, -0.34), ...strip(t, 0.34));
    if (i) {
      let n = i * 2;
      idx.push(n - 2, n - 1, n, n - 1, n + 1, n);
    }
    if (i % 10 === 0) seams.push(strip(t, -0.22), strip(t, 0.22));
    for (let j of [-1, 1]) {
      if (i % 2 === 0) seams.push(strip(t, j * 0.245), strip(t, j * 0.309));
      if (i > 0) seams.push(strip((i - 1) / 200, j * 0.34), strip(t, j * 0.34));
    }
  }
  const geom = new T.BufferGeometry();
  geom.setIndex(idx);
  geom.setAttribute("position", new T.Float32BufferAttribute(vertices, 3));
  geom.computeVertexNormals();
  mesh(trail, geom, metal(0x52251a, 0.58, 0.2));
  lines(trail, seams, 0xffcd92);
  glow(axis, [2, 1.1, -1], 5, red, 0.5);
  axis.rotation.order = "YXZ";
  axis.rotation.x = -0.32;
  axis.rotation.y = -0.57;
  return (t, s) => {
    rotor.rotation.z = t * 0.25;
    axis.rotation.y = -0.57 + 0.22 * Math.sin(t * 0.43);
    trail.rotation.z = 0.18 * Math.sin(t * 0.6);
  };
}
function stack(root) {
  const a = group(root);
  a.rotation.set(0.31, -0.54, 0.03);
  const plates = [];
  for (let k = 0; k < 4; k++) {
    const plate = group(a),
      tone = [ice, 0xa7dbcb, amber, red][k];
    const board = mesh(plate, new T.BoxGeometry(3.5, 0.098, 2.3), metal(0x2c343e, 0.78, 0.26));
    add(
      plate,
      new T.LineSegments(new T.EdgesGeometry(board.geometry), new T.LineBasicMaterial({ color: tone })),
    );
    const pts = [];
    for (let x = 0; x < 21; x++)
      for (let y = 0; y < 13; y++) pts.push((x - 10) * 0.15, 0.068, (y - 6) * 0.15);
    cloud(plate, pts, tone, 0.092);
    const chip = mesh(plate, new T.BoxGeometry(1.05, 0.12, 0.84), metal(0x393134), 0, 0.12, 0);
    add(
      plate,
      new T.LineSegments(new T.EdgesGeometry(chip.geometry), new T.LineBasicMaterial({ color: tone })),
      0,
      0.12,
      0,
    );
    const paths = [];
    for (let i = 0; i < 8; i++)
      for (const d of [-1, 1]) {
        let z = (i - 3.5) * 0.086;
        paths.push(
          [d * 0.53, 0.07, z],
          [d * 0.89, 0.07, z],
          [d * 0.89, 0.07, z],
          [d * 1.34, 0.07, z * 2.3],
          [d * 1.34, 0.07, z * 2.3],
          [d * 1.72, 0.07, z * 2.3],
        );
      }
    lines(plate, paths, tone, 0.8);
    plates.push(plate);
  }
  return (t, s) => {
    a.rotation.y = -0.54 + t * 0.145;
    plates.forEach((p, k) => {
      const selected = s.deploy ? (s.runtime === 1 ? k === 3 : k < 3) : s.layer === k;
      const target =
        (k - 1.5) * (s.spread && !s.deploy ? 0.45 : 1.01) +
        Math.sin(t * 1.2 + k) * 0.04 +
        (selected ? 0.12 : 0);
      p.position.y += (target - p.position.y) * (s.still ? 1 : 0.128);
      p.position.x += ((selected ? -0.44 : 0) - p.position.x) * (s.still ? 1 : 0.11);
      p.children[0].material.emissive.setHex(selected ? 0xb44012 : 0x060503);
    });
  };
}
function knn(g) {
  const object = group(g),
    centers = [
      [-1.32, 0, 0],
      [1.32, 0, 0],
    ],
    links = [];
  const mat = [shine(amber), shine(ice)];
  centers.forEach((v, k) => {
    orb(object, v, 0.16, mat[k]);
    glow(object, v, 1.2, k ? ice : amber);
    for (let j = 1; j <= 4; j++) {
      const r = ring(object, 0.33 + j * 0.225, 0.005, metal(k ? ice : amber, 0.4), 0, v[0]);
      r.rotation.y = 0.4 * j;
      r.rotation.x = 0.18 * j;
    }
    const pts = [];
    for (let j = 0; j < 650; j++) {
      let f = j * 0.389,
        n = j * 0.041,
        r = 0.58 + 0.55 * Math.sin(j * 2.95);
      pts.push(v[0] + Math.cos(f) * Math.sin(n) * r, Math.cos(n) * r, Math.sin(f) * Math.sin(n) * r);
    }
    cloud(object, pts, k ? ice : amber, 0.066);
  });
  for (let j = 0; j < 54; j++) {
    const th = (TAU * j) / 54;
    const c = arc(
      object,
      ...centers,
      [0, Math.sin(th) * 2, Math.cos(th) * 2],
      j % 3 ? 0xff9750 : 0xffddb2,
      0.004,
    );
    links.push([object.children.at(-1), c, orb(object, [0, 0, 0], 0.026, shine(ivory))]);
  }
  label(object, "Film A", [-1.32, -1.54, 0], 0.37);
  label(object, "Film B", [1.32, -1.54, 0], 0.37, "#aceafa");
  return (t, s) => {
    object.rotation.set(0.05 * Math.sin(t), Math.sin(t * 0.47) * 0.42, 0);
    links.forEach(([wire, c, pt], i) => {
      wire.visible = pt.visible = i < Math.round(s.w * 54);
      pt.position.copy(c.getPoint((t * 0.25 + i * 0.081) % 1));
    });
  };
}
function space(g, d) {
  const grid = group(g);
  grid.rotation.x = 0.08;
  const ax = [];
  for (let i = -4; i <= 4; i++) {
    ax.push([-2, -1.45, i / 2], [2, -1.45, i / 2], [i / 2, -1.45, -2], [i / 2, -1.45, 2]);
  }
  lines(grid, ax, 0xb4e9ed, 0.25);
  const coords = d.text.flat(),
    other = d.graph.flat(),
    a = cloud(grid, coords, ice, 0.093),
    b = cloud(grid, coords, amber, 0.13);
  const channel = a.geometry.attributes.position;
  b.geometry.setAttribute("position", channel);
  b.geometry.setDrawRange(0, 340);
  const targets = [amber, ice].map((tone) => {
    const item = orb(grid, [0, 0, 0], 0.09, shine(tone));
    glow(item, [0, 0, 0], 9, tone);
    return item;
  });
  const link = lines(
    grid,
    [
      [0, 0, 0],
      [0, 0, 0],
    ],
    ivory,
  );
  link.frustumCulled = false;
  const endpoints = link.geometry.attributes.position;
  const tags = [label(grid, "Seçim", [0, 0, 0], 0.32), label(grid, "Ucuz Roman", [0, 0, 0], 0.32, "#94edff")];
  let mix = 0;
  return (t, s) => {
    grid.rotation.y = t * 0.16;
    mix += (s.space - mix) * (s.still ? 1 : 0.085);
    for (let i = 0; i < coords.length; i++) channel.array[i] = coords[i] * (1 - mix) + other[i] * mix;
    channel.needsUpdate = true;
    [s.pick, 5].forEach((idx, i) => {
      const point = targets[i].position.fromBufferAttribute(channel, idx);
      tags[i].position.copy(point);
      tags[i].position.y += i ? -0.32 : 0.32;
      endpoints.setXYZ(i, point.x, point.y, point.z);
    });
    endpoints.needsUpdate = true;
  };
}
function graph(g) {
  const nodes = [],
    edges = [],
    signals = [];
  const m = [metal(0xfa8650, 0.36), metal(ice, 0.35)];
  const col = [amber, ice];
  for (let k = 0; k < 4; k++) {
    const layer = [],
      count = [1, 4, 9, 18][k];
    for (let i = 0; i < count; i++) {
      const a = (i * TAU) / count + k * 0.59,
        r = k === 0 ? 0 : k === 1 ? 0.92 : k === 2 ? 1.49 : 2;
      const p = [(k - 1.5) * 1.16, r * Math.cos(a), r * Math.sin(a)];
      const obj = orb(g, p, k ? 0.117 : 0.214, m[k % 2]);
      const aura = glow(g, p, k ? 0.65 : 1.4, col[k % 2]);
      layer.push({ obj, p, aura });
      if (k)
        for (let pk of new Set([
          Math.floor((i * nodes[k - 1].length) / count),
          (i * 5 + 3) % nodes[k - 1].length,
        ])) {
          const u = nodes[k - 1][pk].p;
          const wire = lines(g, [u, p], col[k % 2], 0.54);
          edges.push({ wire, k });
          signals.push({ obj: orb(g, p, 0.039, shine(ivory)), u: V(...u), v: V(...p), k });
        }
    }
    nodes.push(layer);
  }
  return (t, s) => {
    g.rotation.x = 0.36 + t * 0.24;
    g.rotation.y = 0.24 * Math.cos(t * 0.33);
    nodes.forEach((l, k) =>
      l.forEach(({ aura, obj }) => {
        aura.visible = k <= s.depth;
        obj.scale.setScalar(k === 0 ? 0.215 : k <= s.depth ? 0.133 : 0.057);
      }),
    );
    edges.forEach(({ wire, k }) => (wire.material.opacity = k <= s.depth ? 0.65 : 0.09));
    signals.forEach(({ obj, u, v, k }) => {
      obj.visible = k <= s.depth;
      obj.position.lerpVectors(u, v, (t * 0.61 + 1 - k * 0.31 + 1) % 1);
    });
  };
}
function attention(g, d) {
  const bars = [];
  const base = group(g);
  base.rotation.set(0.52, -0.56, 0);
  const slab = new T.BoxGeometry(0.64, 1, 0.64);
  for (let i = 0; i < 5; i++)
    for (let j = 0; j < 5; j++) {
      const tile = mesh(base, slab, metal(i < j ? 0x323033 : ice, 0.25), (j - 2) * 0.78, 0, (i - 2) * 0.78);
      const border = add(
        tile,
        new T.LineSegments(
          new T.EdgesGeometry(slab),
          new T.LineBasicMaterial({ color: i < j ? 0x4a3d38 : ivory, transparent: true, opacity: 0.5 }),
        ),
      );
      bars.push({ i, j, tile });
    }
  for (let i = 0; i < 5; i++) label(base, String(i + 1), [(i - 2) * 0.78, -0.91, 2.27], 0.31);
  return (t, s) => {
    base.rotation.y = -0.56 + 0.14 * Math.sin(t * 0.84);
    for (const { i, j, tile } of bars) {
      const val = d.attention[s.order][s.head][i][j],
        h = 0.052 + val * 2.76;
      tile.scale.y += (h - tile.scale.y) * (s.still ? 1 : 0.14);
      tile.position.y = tile.scale.y / 2 - 0.94;
      if (j <= i) {
        tile.material.color.setHex(i === 4 ? amber : ice);
        tile.material.emissive.setHex(i === 4 ? 0x752a0d : 0x064149);
      }
    }
  };
}
function pool(g, d) {
  const dots = [],
    colors = [shine(amber), shine(ice)],
    cage = group(g);
  for (let i = 0; i < 70; i++) {
    const c = d.trace[i],
      n = c.source,
      k = dots.filter((q) => q.n === n).length;
    const a = k * 2.4,
      r = n ? 1.32 : 2.25;
    const start = V(Math.sin(a) * r, Math.cos(a) * r, (k / (n ? 20 : 50) - 0.5) * 2.6);
    const end = V(((i % 10) - 4.5) * 0.46, (3 - Math.floor(i / 10)) * 0.52, 0);
    const ball = orb(cage, [0, 0, 0], 0.093, colors[n]);
    dots.push({ n, start, end, ball, light: glow(ball, [0, 0, 0], 5, n ? ice : amber, 0.5) });
  }
  for (let r of [1.32, 2.25]) ring(cage, r, 0.008, metal(0x796557));
  let u = 0;
  return (t, s) => {
    u += (s.sorted - u) * (s.still ? 1 : 0.082);
    cage.rotation.set(0.47 * (1 - u), 0.61 * (1 - u), Math.sin(t * 0.35) * 0.61 * (1 - u));
    cage.children.slice(-2).forEach((r) => (r.visible = u < 0.48));
    dots.forEach(({ ball, start, end }, i) => {
      ball.position.lerpVectors(start, end, u);
      ball.scale.setScalar(0.099 + u * (i < 10 ? 0.045 : -0.042));
    });
  };
}
function tree(g, d) {
  const diagram = group(g);
  const layouts = [];
  for (let tree of d.trees) {
    const layer = group(diagram),
      nodes = [];
    let idx = 0,
      depth = 0;
    function place(node, h) {
      depth = Math.max(depth, h);
      const leaf = typeof node === "number",
        v = { h, node };
      if (leaf) v.x = idx++;
      else {
        v.kids = [place(node[3], h + 1), place(node[4], h + 1)];
        v.x = (v.kids[0].x + v.kids[1].x) * 0.5;
      }
      nodes.push(v);
      return v;
    }
    const top = place(tree, 0);
    for (let n of nodes) {
      n.p = [(n.x / (idx - 1) - 0.5) * 4.6, (0.5 - n.h / depth) * 3.65, 0.37 * Math.sin(n.x * 0.66)];
      n.ball = orb(layer, n.p, 0.078, metal(0x71969d, 0.44));
      n.halo = glow(layer, n.p, 0.7, amber);
      n.edges = (n.kids || []).map((k) => lines(layer, [n.p, k.p], ice, 0.6));
    }
    layouts.push({ layer, nodes, top });
  }
  return (t, s) => {
    diagram.rotation.set(0.04, Math.sin(t * 0.55) * 0.34, 0);
    layouts.forEach(({ layer, nodes, top }, i) => {
      layer.visible = i === s.tree;
      if (!layer.visible) return;
      const trail = new Set();
      let v = top;
      while (v) {
        trail.add(v);
        if (!v.kids) break;
        v = v.kids[d.trace[s.film].x[v.node[0]] <= v.node[1] ? 0 : 1];
      }
      for (let n of nodes) {
        const lit = trail.has(n);
        n.ball.material.emissive.setHex(lit ? 0xf36220 : 0x0a353b);
        n.halo.visible = lit;
        n.ball.scale.setScalar(lit ? 0.105 + 0.022 * Math.cos(t * 4 - n.h) : 0.065);
        n.edges.forEach((e, j) => {
          const bright = lit && trail.has(n.kids[j]);
          e.material.color.setHex(bright ? amber : ice);
          e.material.opacity = bright ? 1 : 0.35;
        });
      }
    });
  };
}
function studio(data, state) {
  const renderer = new T.WebGLRenderer({ alpha: true, antialias: true, powerPreference: "high-performance" });
  const canvas = renderer.domElement;
  canvas.setAttribute("aria-hidden", "true");
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.16;
  const world = new T.Scene(),
    cam = new T.PerspectiveCamera(38, 1, 0.1, 60);
  cam.position.z = 9.8;
  const room = new RoomEnvironment(),
    env = new T.PMREMGenerator(renderer);
  world.environment = env.fromScene(room, 0.035).texture;
  room.dispose();
  env.dispose();
  const key = add(world, new T.DirectionalLight(0xffe7c6, 3), 3, 5, 4);
  add(world, new T.DirectionalLight(0xff6a2c, 3.1), -3, -2, 1);
  add(world, new T.DirectionalLight(0xadecff, 2), 2, 0, -3);
  const stage = group(world),
    spin = group(stage),
    dust = [];
  for (let i = 0; i < 740; i++)
    dust.push(Math.sin(i * 82.123) * 5, Math.sin(i * 9.682) * 4, Math.cos(i * 3.17) * 3.4);
  const field = cloud(world, dust, 0xffbe8d, 0.038, 0.6);
  const library = { reel, stack, knn, space, graph, attention, pool, tree };
  let slot,
    play,
    angle = 0,
    tilt = 0,
    anchor,
    frame,
    now = 0,
    last = 0,
    initial = 0;
  const cache = new Map();
  function resize() {
    if (!slot) return;
    const w = slot.clientWidth,
      h = slot.clientHeight;
    if (!w || !h) return;
    if (
      canvas.width !== Math.floor(w * renderer.getPixelRatio()) ||
      canvas.height !== Math.floor(h * renderer.getPixelRatio())
    )
      renderer.setSize(w, h, false);
    cam.aspect = w / h;
    cam.updateProjectionMatrix();
  }
  new ResizeObserver(() => {
    resize();
    redraw();
  }).observe(canvas);
  const redraw = () => {
    if (!frame && slot && !document.hidden && !document.body.classList.contains("live"))
      frame = requestAnimationFrame(tick);
  };
  function tick(time) {
    frame = null;
    if (!slot || document.hidden || document.body.classList.contains("live")) return;
    const delta = Math.min(0.045, Math.max(0, (time - last) / 1000));
    last = time;
    if (!state.still && !anchor) {
      now += delta;
    }
    const p = state.still ? 1 : Math.min(1, (time - initial) / 1080),
      ease = 1 - (1 - p) ** 4;
    stage.rotation.y = angle + (1 - ease) * 1.35;
    stage.rotation.x = tilt + (1 - ease) * 0.32;
    stage.scale.setScalar(0.48 + 0.52 * ease);
    stage.position.z = -2.4 * (1 - ease);
    field.rotation.z = now * 0.023;
    field.position.z = 3 * (1 - ease);
    key.position.x = 4 * Math.sin(now * 0.46 + 0.9);
    play(now, state);
    renderer.render(world, cam);
    if (!state.still) redraw();
  }
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId);
    anchor = [e.clientX, e.clientY, angle, tilt];
  };
  canvas.onpointermove = (e) => {
    if (!anchor) return;
    angle = anchor[2] + (e.clientX - anchor[0]) * 0.011;
    tilt = Math.max(-1.2, Math.min(1.2, anchor[3] + (e.clientY - anchor[1]) * 0.011));
    redraw();
  };
  canvas.onlostpointercapture = canvas.onpointercancel = canvas.onpointerup = () => (anchor = null);
  document.addEventListener("visibilitychange", redraw);
  new MutationObserver(redraw).observe(document.body, { attributes: true, attributeFilter: ["class"] });
  function show(next) {
    slot = next;
    angle = tilt = 0;
    anchor = null;
    if (!slot) {
      canvas.remove();
      return;
    }
    slot.prepend(canvas);
    const name = slot.dataset.scene;
    if (!cache.has(name)) {
      const obj = group(spin);
      cache.set(name, { obj, play: library[name](obj, data) });
    }
    cache.forEach(({ obj }, id) => (obj.visible = id === name));
    play = cache.get(name).play;
    initial = performance.now();
    resize();
    redraw();
  }
  return {
    show,
    redraw,
    reset() {
      angle = tilt = 0;
      initial = performance.now();
      redraw();
    },
  };
}
window.makeStudio = studio;
