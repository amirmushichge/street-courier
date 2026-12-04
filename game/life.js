// Everything that makes the street feel alive but never touches the rules: birds, papers, steam, riders, sky traffic.
// Uses the globals of street.html (cx, U, GY, HX, W, H, G, B, X, Y, clock, mode).
const Life = (() => {
  const rnd = (a, b) => a + Math.random() * (b - a), birds = [], papers = [], leaves = [], riders = [], walkers = [], seen = new Set();
  let lastFront = 0, sky = [], started = false, nextPaper = 2, nextRider = 1.5, nextWalker = 0.5, nextPlane = 4, puff = null;
  const hash = n => Math.abs(Math.sin(n * 12.9898) * 43758.5453) % 1;
  async function load() {
    const j = await (await fetch('assets/life/life.json')).json(); B.life = j.life; const job = [];
    for (const n of Object.keys(j.life)) job.push(img(/^(rider|plane|balloon|news)/.test(n) ? `assets/toned/${n}.webp` : `assets/life/${n}.webp`).then(i => { B[n] = i; }));
    for (const [n, m] of Object.entries(j.cars)) {
      const s = n === 'micro' ? 0.74 : 0.84; B.meta.kit[n] = { x0: m.x0 * s, top: m.top * s, w: m.w * s, h: m.h * s, len: m.len * s };
      job.push(img(`assets/toned/${n}.webp`).then(i => { B[n] = i; }));
    }
    B.res = await (await fetch('assets/residents.json')).json();
    for (const n of Object.keys(B.res)) { for (const g of ['', '_grey']) job.push(img(g ? `assets/toned/res_${n}${g}.webp` : `assets/res_${n}${g}.webp`).then(i => { B['res_' + n + g] = i; })); job.push(img(`assets/toned/res_${n}_quiet.webp`).then(i => { B['res_' + n + '_quiet'] = i; })); }
    B.walk = await (await fetch('assets/walkers.json')).json(); B.win = await (await fetch('assets/win/win.json')).json();
    for (const n of Object.keys(B.walk)) for (const g of ['', '_grey']) job.push(img(`assets/toned/walk_${n}${g}.webp`).then(i => { B['walk_' + n + g] = i; }));
    for (const l of Object.values(B.win)) for (const m of l) job.push(img(`assets/toned/win/${m.k}.jpg`).then(i => { B['win_' + m.k] = i; }));
    await Promise.all(job);
    puff = document.createElement('canvas'); puff.width = puff.height = 128;
    const c = puff.getContext('2d'), g = c.createRadialGradient(64, 64, 4, 64, 64, 64);
    g.addColorStop(0, 'rgba(246,248,251,.95)'); g.addColorStop(0.5, 'rgba(240,244,249,.45)'); g.addColorStop(1, 'rgba(240,244,249,0)');
    c.fillStyle = g; c.fillRect(0, 0, 128, 128);
  }
  function busy() {
    return G.aim() || G.shots.length || G.houses.some(h => h.painting && h.paint < 1) || G.people.some(p => p.done && p.t0 !== undefined && clock - p.t0 < 1.2) || G.obs.some(o => Math.abs(o.y - G.y) < 0.3 && o.x > G.x && o.x < G.x + 2);
  }
  const frontBusy = () => cars.length + riders.length + walkers.length > 0;
  function reset() {
    birds.length = papers.length = leaves.length = riders.length = walkers.length = 0; seen.clear(); sky = []; started = false;
    nextPlane = clock + 4; nextPaper = clock + 2; nextRider = clock + 9; nextWalker = clock + 3; cars.length = 0; nextCar = clock + 6;
  }
  function spr(k, x, y, o = {}) {              // x, y = bottom centre (or centre with o.mid), size in hero heights
    const m = B.life[k], s = (o.s || 1) * U, w = m.w * s, h = m.h * s;
    cx.save(); cx.translate(x, y); if (o.rot) cx.rotate(o.rot); if (o.flip) cx.scale(-1, 1); if (o.sx) cx.scale(o.sx, 1);
    cx.globalAlpha = o.a ?? 1; cx.drawImage(B[k], -w / 2, o.mid ? -h / 2 : -h, w, h); cx.restore();
  }
  function step(dt) {
    const wide = W / U, right = G.x + (W - HX) / U, play = mode === 'play';
    // pigeons: small flocks on squares, pavements and roofs, decided once per place
    for (const h of G.houses) {
      if (seen.has(h.a) || h.a > right + 1 || h.b < G.x) continue;
      seen.add(h.a); const q = hash(h.a);
      const put = (x, y, n) => { for (let i = 0; i < n; i++) birds.push({ x: x + rnd(-0.8, 0.8), y, z: y ? 0.05 : rnd(0.15, 0.8), t: rnd(0, 9), fly: 0, flip: Math.random() < 0.5 }); };
      if (h.type === 'open') put(h.a + 1.4 + q * (h.b - h.a - 2.8), 0, 4);
      else {
        if (q > 0.75) put(h.a + 5 + q * 3, 0, 3);
        const top = Math.max(...h.parts.map(p => p.h)), pt = h.parts.find(p => p.h === top);
        if (q < 0.3) put(pt.a + 1.2 + q * (pt.b - pt.a - 1.6), top, 3);
      }
    }
    for (const b of birds) {
      b.t += dt;
      if (!b.fly && play && Math.abs(b.x - G.x - 0.5) < 1.45 && Math.abs(b.y - G.y) < 0.9) {
        b.fly = 0.001; Snd.play('wings', { pan: (b.x - G.x - 1.5) / 7, gap: 1.5 }); b.vx = Math.max(0.5, G.speedK) * StreetSim.BASE * rnd(0.75, 1.5); b.vy = rnd(1.2, 2.3); b.flip = false;
      }
      if (b.fly) { b.fly += dt; b.x += b.vx * dt; b.y += b.vy * dt; b.vy += 0.35 * dt; }
    }
    for (const a of [birds, papers, leaves]) for (let i = a.length - 1; i >= 0; i--) if (a[i].x < G.x - 5 || a[i].x > G.x + wide + 4 || a[i].y > 7) a.splice(i, 1);
    // wind: papers tumble over the road, leaves higher up
    if (clock > nextPaper) {
      nextPaper = clock + rnd(13, 18);
      papers.push({ x: right + 0.6, y: 0, z: rnd(0.15, 1.5), v: rnd(0.5, 0.9), t: rnd(0, 9), s: rnd(0, 99), air: Math.random() < 0.45, a: rnd(-0.3, 0.3), fl: 0, k: 'news' + (1 + Math.floor(Math.random() * 3)) });
      for (let i = 0; i < 2; i++) leaves.push({ x: right + rnd(0, 3), y: rnd(0.3, 2.6), v: rnd(0.3, 0.8), t: rnd(0, 9) });
    }
    for (const p of papers) {                 // carried by a gusty wind: skid, lift, glide, turn over, settle again
      p.t += dt; const g = Math.max(0, 0.55 + 0.45 * Math.sin(clock * 0.63 + p.s) + 0.3 * Math.sin(clock * 1.7 + p.s * 2.3));
      p.x -= p.v * (0.35 + g) * dt;
      const lift = p.air ? 0.35 + 0.55 * g + 0.25 * Math.sin(p.t * 0.9 + p.s) : Math.max(0, 0.5 * (g - 0.75));
      p.y += (lift - p.y) * (1 - Math.exp(-(lift > p.y ? 1.6 : 0.9) * dt));
      p.fl += dt * (0.6 + 2.6 * g) * (p.y > 0.08 ? 1 : 0.25);        // turning over, fast in the air, lazy on the ground
      p.a += (Math.sin(p.t * 1.3 + p.s) * 0.5 * Math.min(1, p.y * 3) - p.a) * (1 - Math.exp(-3 * dt));
    }
    for (const l of leaves) { l.t += dt; l.x -= l.v * dt; l.y += (Math.sin(l.t * 2.2) * 0.35 - 0.12) * dt; }
    // riders in front: near the hero's speed, so they drift across
    if (clock > nextRider && play && !frontBusy() && !busy()) {
      nextRider = clock + rnd(16, 22);
      const free = ['rider_bike', 'rider_scooter', 'rider_skate'].filter(n => !riders.some(r => r.k === n)), k = free[Math.floor(Math.random() * free.length)], fast = k !== 'rider_skate';
      Snd.play(k === 'rider_bike' ? 'bell' : 'moped', { pan: -0.4, gap: 3, at: k === 'rider_bike' ? 0.6 : 0, vol: k === 'rider_skate' ? 0 : 1 });
      riders.push({ k, x: fast ? G.x - HX / U - 1.2 : right + 1.2, v: fast ? 1.35 : 0.6, t: rnd(0, 9) });
    }
    // passers-by on the near pavement: they stroll the hero's way, so the bottom edge never moves faster than he does
    if (clock > nextWalker && play && !frontBusy() && !busy()) {
      nextWalker = clock + rnd(8, 12); const free = Object.keys(B.walk).filter(n => !walkers.some(w => w.k === n)), k = free[Math.floor(Math.random() * free.length)], on = Math.random() < 0.4;
      if (!walkers.some(w => w.x > right - 1)) walkers.push({ k, x: right + 0.8, d: rnd(0, 9), on, paint: on ? 1 : 0 });
    }
    for (const w of walkers) { const v = B.walk[w.k].stride * (w.k === 'gent' ? 0.85 : 1.1); w.x += v * dt; w.d += v * dt; if (w.on) w.paint = Math.min(1, w.paint + dt / 0.5); }
    for (let i = walkers.length - 1; i >= 0; i--) if (walkers[i].x < G.x - HX / U - 1.2) walkers.splice(i, 1);
    for (const r of riders) { r.t += dt; r.x += r.v * StreetSim.BASE * (play ? Math.max(0.3, G.speedK) : 0.3) * dt; }
    for (let i = riders.length - 1; i >= 0; i--) if (riders[i].x < G.x - HX / U - 2 || riders[i].x > right + 2) riders.splice(i, 1);
    if (clock > nextPlane && !sky.length) { nextPlane = clock + rnd(38, 50); sky.push({ k: 'plane', x: -0.1, y: rnd(0.06, 0.1), v: rnd(0.05, 0.065), t: 0 }); }
    if (!sky.length && clock < nextPlane) sky.push({ k: 'balloon', x: started ? 1.12 : 0.9, y: 0.12, v: -0.014, t: 0 });
    started = true;
    for (const s of sky) { s.t += dt; s.x += s.v * dt; }
    sky = sky.filter(s => s.x > -0.2 && s.x < 1.25);
  }
  function drawSky() {
    for (const s of sky) {
      const y = H * s.y + Math.sin(s.t * 0.8) * 0.05 * U;
      if (s.k === 'plane') {
        spr('plane', W * s.x, y, { mid: 1, s: 0.55, a: 0.8, rot: Math.sin(s.t * 0.7) * 0.04 });
        cx.fillStyle = 'rgba(90,70,60,.28)'; cx.beginPath(); cx.ellipse(W * s.x + 0.295 * U, y - 0.014 * U, 0.018 * U, 0.18 * U, 0, 0, 7); cx.fill();
      } else spr('balloon', W * s.x, y, { mid: 1, s: 0.7, a: 0.82 });
    }
  }
  function drawBirds() {
    for (const b of birds) {
      const x = X(b.x) - b.z * 0.45 * U, yb = b.z * 0.55 * U; if (x < -U || x > W + U) continue;
      if (!b.fly) { const peck = (b.t * 0.8 + hash(b.vx || 1)) % 1 < 0.45; spr(peck && b.t * 5 % 1 < 0.6 ? 'pg_peck' : 'pg_stand', x, Y(b.y) + yb + 1, { flip: b.flip }); }
      else spr(['pg_up', 'pg_mid', 'pg_down', 'pg_mid'][Math.floor(b.fly * 15 + b.t) % 4], x, Y(b.y + 0.1) + yb, { mid: 1, s: 1.05, a: Math.max(0, Math.min(1, (7 - b.y) / 1.5)), rot: -0.2 });
    }
    for (const l of leaves) spr('leaf', X(l.x), Y(l.y), { mid: 1, rot: l.t * 1.6, sx: Math.cos(l.t * 2.3) * 0.7 + 0.3 });
  }
  function drawSteam() {                       // one manhole per 14 units of road
    for (let k = Math.floor((G.x - 8) / 14); X(k * 14) < W + U; k++) {
      const x0 = X(k * 14) + 5.45 * U, y0 = GY + 0.93 * U; if (x0 < -2 * U || x0 > W + 2 * U) continue;
      for (let j = 0; j < 9; j++) {
        const a = (clock * 0.3 + j / 9 + hash(k + 0.5)) % 1, r = (0.16 + 0.5 * a) * U, sway = Math.sin(clock * 0.9 + j * 2.1) * 0.12 * a + a * a * 0.45;
        cx.globalAlpha = 0.3 * Math.min(1, a * 5) * (1 - a) ** 1.2; cx.drawImage(puff, x0 + sway * U - r, y0 - a * 1.35 * U - r, 2 * r, 2 * r);
      }
    }
    cx.globalAlpha = 1;
  }
  function drawFront() {
    for (const p of papers) {
      const x = X(p.x) - p.z * 0.45 * U, y = GY + (0.25 + p.z * 0.55) * U, sx = Math.cos(p.fl), up = Math.min(1, p.y * 1.5);
      cx.fillStyle = `rgba(${SHC},${0.2 * (1 - 0.7 * up)})`; cx.beginPath(); cx.ellipse(x + p.y * 0.3 * U, y, (0.16 + 0.1 * up) * U * Math.max(0.35, Math.abs(sx)), 0.04 * U, 0, 0, 7); cx.fill();
      spr(p.k, x, y - (0.06 + p.y) * U, { mid: 1, rot: p.a, sx: Math.abs(sx) < 0.06 ? 0.06 * Math.sign(sx || 1) : sx, s: 0.85 });
    }
    const base = Math.min(H - 0.02 * U, GY + 1.95 * U);
    for (const r of riders) {
      const x = X(r.x); cx.fillStyle = `rgba(${SHC},.28)`; cx.beginPath(); cx.ellipse(x, base - 0.02 * U, 0.5 * U, 0.06 * U, 0, 0, 7); cx.fill();
      spr(r.k, x, base + Math.sin(r.t * 7) * 0.008 * U, { rot: Math.sin(r.t * 2.1) * 0.012 });
    }
  }
  function drawWindows(h) {                    // LTX loops inside the painted house
    for (const [j, m] of (B.win[h.art] || []).entries()) {
      const d = Math.abs(h.a + m.x + m.w / m.px / 2 - G.x - 1.2), al = Math.max(0, Math.min(1, (4.6 - d) / 1.6)); if (al <= 0) continue;       // a window wakes up only near the hero
      cx.globalAlpha = al * 0.9; const i = Math.floor(clock * 6 + j * 7 + hash(h.a) * 40) % m.n, k = U / m.px;
      cx.drawImage(B['win_' + m.k], (i % m.cols) * m.w, Math.floor(i / m.cols) * m.h, m.w, m.h, X(h.a + m.x), Y(m.z), m.w * k, m.h * k); cx.globalAlpha = 1;
    }
  }
  function drawWalkers() {                     // along the house fronts, behind the hero's lane; grey clay until a delivery nearby, then the LTX frames
    for (const w of walkers) {
      const m = B.walk[w.k], k = U * 1.0 / m.px, x = X(w.x) - 0.06 * 0.45 * U, y = GY + 0.06 * 0.55 * U, i = Math.floor(w.d / m.stride * m.n) % m.n;
      cx.fillStyle = `rgba(${SHC},.22)`; cx.beginPath(); cx.ellipse(x, y, 0.24 * U, 0.045 * U, 0, 0, 7); cx.fill();
      swept(x - 0.45 * U, x + 0.45 * U, w.paint, p => cx.drawImage(B['walk_' + w.k + (p ? '' : '_grey')], i * m.w, 0, m.w, m.h, x - m.ax * k, y - m.base * k, m.w * k, m.h * k));
    }
  }
  function deliver() { for (const w of walkers) w.on = true; }
  return { busy, deliver, drawWalkers, drawWindows, load, reset, step, drawSky, drawBirds, drawSteam, drawFront };
})();
