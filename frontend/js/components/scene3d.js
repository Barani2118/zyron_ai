// A real-time 3D scene drawn on a plain canvas (no libraries, works offline):
// a golden wireframe icosahedron with a counter-rotating core, orbiting data particles, satellites with trails,
// a scanning ring that sweeps through it, and a parallax star field that reacts to the mouse.
const PHI = (1 + Math.sqrt(5)) / 2;
const GOLD = '255,201,0';
const WHITE = '245,243,239';

function unitSolid(vertices, edgeLength) {
  const edges = [];
  for (let i = 0; i < vertices.length; i++) {
    for (let j = i + 1; j < vertices.length; j++) {
      const d = Math.hypot(...vertices[i].map((v, k) => v - vertices[j][k]));
      if (Math.abs(d - edgeLength) < 0.01) edges.push([i, j]);
    }
  }
  const radius = Math.hypot(...vertices[0]);
  return { vertices: vertices.map((v) => v.map((c) => c / radius)), edges };
}

const ICOSAHEDRON = unitSolid([
  [-1, PHI, 0], [1, PHI, 0], [-1, -PHI, 0], [1, -PHI, 0], [0, -1, PHI], [0, 1, PHI],
  [0, -1, -PHI], [0, 1, -PHI], [PHI, 0, -1], [PHI, 0, 1], [-PHI, 0, -1], [-PHI, 0, 1]], 2);
const OCTAHEDRON = unitSolid([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], Math.SQRT2);

function rotate([x, y, z], ax, ay, az) {
  let c = Math.cos(ax), s = Math.sin(ax);
  [y, z] = [y * c - z * s, y * s + z * c];
  c = Math.cos(ay); s = Math.sin(ay);
  [x, z] = [x * c + z * s, -x * s + z * c];
  c = Math.cos(az); s = Math.sin(az);
  [x, y] = [x * c - y * s, x * s + y * c];
  return [x, y, z];
}

export function createScene(canvas, options = {}) {
  const opts = { speed: 1, scale: 0.3, offsetX: 0, mouse: true, ...options };
  const ctx = canvas.getContext('2d');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mouse = { x: 0, y: 0, tx: 0, ty: 0 };
  const stars = Array.from({ length: 80 }, () => ({ x: Math.random() * 2 - 1, y: Math.random() * 2 - 1, z: 0.2 + Math.random() * 0.8, p: Math.random() * 6.28 }));
  const ring = Array.from({ length: 140 }, (_, i) => ({ a: (i / 140) * Math.PI * 2, r: 1.45 + Math.random() * 0.22, y: (Math.random() - 0.5) * 0.12, big: Math.random() > 0.9 }));
  const satellites = [{ a: 0, speed: 0.9, r: 1.9, tilt: 0.5 }, { a: 2.1, speed: -0.7, r: 2.1, tilt: -0.9 }, { a: 4.2, speed: 0.55, r: 1.75, tilt: 1.3 }];
  let width = 0, height = 0, dpr = 1, raf = 0, last = performance.now(), clock = 0, speed = opts.speed, stopped = false;

  function resize() {
    const box = canvas.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = Math.max(box.width, 10);
    height = Math.max(box.height, 10);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function onPointer(event) {
    const box = canvas.getBoundingClientRect();
    mouse.tx = ((event.clientX - box.left) / box.width - 0.5) * 2;
    mouse.ty = ((event.clientY - box.top) / box.height - 0.5) * 2;
  }

  function draw() {
    const size = Math.min(width, height) * opts.scale;
    const cx = width / 2 + opts.offsetX * width;
    const cy = height / 2;
    mouse.x += (mouse.tx - mouse.x) * 0.05;
    mouse.y += (mouse.ty - mouse.y) * 0.05;
    const ax = clock * 0.00022 + mouse.y * 0.5;
    const ay = clock * 0.00031 + mouse.x * 0.7;
    const project = (p) => { const k = 4 / (4 + p[2]); return [cx + p[0] * size * k, cy + p[1] * size * k, p[2], k]; };
    ctx.clearRect(0, 0, width, height);

    for (const star of stars) {                                   // star field with parallax
      const twinkle = 0.35 + 0.65 * Math.abs(Math.sin(clock * 0.0006 + star.p));
      ctx.fillStyle = `rgba(${WHITE},${(0.5 * twinkle * star.z).toFixed(3)})`;
      ctx.beginPath();
      ctx.arc(cx + star.x * width * 0.62 - mouse.x * 26 * star.z, cy + star.y * height * 0.62 - mouse.y * 18 * star.z, 0.6 + star.z * 1.1, 0, 6.283);
      ctx.fill();
    }

    const glow = ctx.createRadialGradient(cx, cy, 0, cx, cy, size * 2);   // warm glow behind the shape
    glow.addColorStop(0, `rgba(${GOLD},0.22)`);
    glow.addColorStop(0.45, `rgba(${GOLD},0.06)`);
    glow.addColorStop(1, `rgba(${GOLD},0)`);
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, width, height);

    const sweep = Math.sin(clock * 0.0007) * size * 0.95;           // the scanning ring
    const half = size * 1.2 * Math.sqrt(Math.max(0, 1 - (sweep / (size * 1.15)) ** 2));
    ctx.strokeStyle = `rgba(${GOLD},${(0.25 + 0.25 * Math.abs(Math.cos(clock * 0.0007))).toFixed(3)})`;
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.ellipse(cx, cy + sweep, half, half * 0.16, 0, 0, 6.283);
    ctx.stroke();

    const drawSolid = (solid, rx, ry, rz, scale, color, baseAlpha, glowBlur) => {   // wireframe + glowing corners
      const pts = solid.vertices.map((v) => project(rotate(v.map((c) => c * scale), rx, ry, rz)));
      ctx.lineWidth = 1.3;
      ctx.shadowColor = `rgba(${color},0.9)`;
      ctx.shadowBlur = glowBlur;
      for (const [i, j] of solid.edges) {
        const depth = (pts[i][2] + pts[j][2]) / 2;
        ctx.strokeStyle = `rgba(${color},${(baseAlpha * (0.3 + 0.7 * (1 - (depth + 1) / 2))).toFixed(3)})`;
        ctx.beginPath(); ctx.moveTo(pts[i][0], pts[i][1]); ctx.lineTo(pts[j][0], pts[j][1]); ctx.stroke();
      }
      ctx.shadowBlur = 0;
      for (const p of pts) {
        const near = 1 - (p[2] + 1) / 2;
        ctx.fillStyle = `rgba(${color},${(0.35 + 0.65 * near).toFixed(3)})`;
        ctx.beginPath(); ctx.arc(p[0], p[1], 1.6 + near * 2.6, 0, 6.283); ctx.fill();
      }
    };

    drawSolid(OCTAHEDRON, -ax * 1.6, -ay * 1.3, ax * 0.5, 0.52, WHITE, 0.7, 6);       // counter-rotating core
    drawSolid(ICOSAHEDRON, ax, ay, 0, 1, GOLD, 1, 12);                                // outer shape

    for (const dot of ring) {                                       // orbiting data ring
      const a = dot.a + clock * 0.00028 * speed;
      const p = project(rotate([Math.cos(a) * dot.r, dot.y, Math.sin(a) * dot.r], 1.15 + mouse.y * 0.2, ay * 0.4, 0.35));
      const near = 1 - (p[2] + 2) / 4;
      ctx.fillStyle = `rgba(${dot.big ? WHITE : GOLD},${(0.15 + 0.7 * near).toFixed(3)})`;
      ctx.beginPath(); ctx.arc(p[0], p[1], (dot.big ? 2.2 : 1.1) * p[3], 0, 6.283); ctx.fill();
    }

    for (const sat of satellites) {                                 // bright satellites with trails
      for (let k = 14; k >= 0; k--) {
        const a = sat.a + (clock * 0.0005 * speed) * sat.speed - k * 0.07 * Math.sign(sat.speed);
        const p = project(rotate([Math.cos(a) * sat.r, 0, Math.sin(a) * sat.r], sat.tilt, ay * 0.2, 0.4));
        const alpha = (1 - k / 15) * (0.2 + 0.8 * (1 - (p[2] + 2) / 4));
        ctx.fillStyle = `rgba(${k === 0 ? WHITE : GOLD},${alpha.toFixed(3)})`;
        ctx.beginPath(); ctx.arc(p[0], p[1], (k === 0 ? 3.4 : 1.8 * (1 - k / 18)) * p[3], 0, 6.283); ctx.fill();
      }
    }
  }

  function frame(now) {
    if (stopped || !canvas.isConnected) { stop(); return; }
    clock += Math.min(now - last, 60) * speed;
    last = now;
    draw();
    raf = requestAnimationFrame(frame);
  }

  function stop() {
    stopped = true;
    cancelAnimationFrame(raf);
    window.removeEventListener('pointermove', onPointer);
    observer.disconnect();
  }

  const observer = new ResizeObserver(() => { resize(); if (reduce) draw(); });
  observer.observe(canvas);
  resize();
  if (opts.mouse) window.addEventListener('pointermove', onPointer, { passive: true });
  if (reduce) { clock = 3000; draw(); } else raf = requestAnimationFrame(frame);

  return { stop, setSpeed(value) { speed = value; } };
}
