// Street courier: game rules only, no drawing. Lengths are hero heights, seconds, y up, street at y = 0.
// Runs in the browser (window.StreetSim) and in node (fairness tests, scripts/test_street.cjs).
(function (root) {
const T = {
  STRIDE: 1.65, CYCLE: 10 / 11, GRAV: 10, JUMP_V: 4.8, CUT: 0.66, LEVEL: 1.4, AWNING_Y: 0.95, BOUNCE_V: 5.6,
  START_PARCELS: 5, MAX_PARCELS: 9, INVULN: 1.3, THROW_VX: 2.6, THROW_VY: 4, THROW_Y: 0.7, THROW_CD: 0.35, STREAK_HOUSE: 3,
  RELEASE: 0.12,               // the parcel leaves the hand this long after the press, as in the throw animation
};
const BASE = T.STRIDE / T.CYCLE;
const KINDS = { crate: [0.55, 0.42], scooter: [0.64, 0.46], dog: [0.6, 0.4], stall: [0.75, 0.68], pot: [0.4, 0.36], vent: [0.5, 0.45] };

class StreetSim {
  constructor(seed = 1) {
    this.s = seed >>> 0; this.x = 0; this.y = 0; this.vy = 0; this.air = false; this.seg = null; this.state = 'run';
    this.t = 0; this.speedK = 0; this.holding = false; this.buffer = 0; this.coyote = 0; this.parcels = T.START_PARCELS;
    this.invuln = 0; this.grace = 0; this.cd = 0; this.airTop = 0; this.launchY = 0; this.bounced = false;
    this.delivered = 0; this.score = 0; this.streak = 0; this.bestStreak = 0;
    this.segs = []; this.houses = []; this.obs = []; this.people = []; this.picks = []; this.shots = []; this.events = []; this.zones = [];
    this.genX = -12; this.addOpen(21, true); this.intro = true;
    this.addOb('crate', 3.4, 0); this.addPerson(8.4, 0, null);          // opening beats: empty street, one crate, one customer, stairs, reward
    while (this.genX < 34) this.gen();
  }
  rnd() { let t = this.s = (this.s + 0x6D2B79F5) >>> 0; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  r(a, b) { return a + this.rnd() * (b - a); }

  // ---------- the city
  addSeg(x0, y0, x1, y1, kind) { const g = { x0, y0, x1, y1, kind }; this.segs.push(g); return g; }
  zone(a, b, lvl = 0) { this.zones.push({ a, b, lvl }); }
  free(a, b, lvl) { return !this.zones.some(z => z.lvl === lvl && z.a < b && z.b > a); }
  addOb(kind, x, lvl) {
    const [w, h] = KINDS[kind];
    if (!this.free(x - 0.3, x + w + 0.3, lvl)) return false;
    this.obs.push({ kind, x, x0: x, w, h, y: lvl * T.LEVEL, hit: false, ph: this.rnd() * 6 });
    this.zone(x - 2.6, x + w + 2.6, lvl); return true;
  }
  addPerson(x, lvl, house) { this.people.push({ x, y: lvl * T.LEVEL, house, done: false, paint: 0, angry: 0, look: Math.floor(this.rnd() * 5) }); }
  addPick(x, y, n = 1) { this.picks.push({ x, y, n, got: false }); }
  // Beats: one thing at a time on each level. A customer owns the 3 units before him, where the throw happens.
  fillStreet(a, b, house) {
    const hard = Math.min(1, Math.max(0, a) / 160);
    const c = house ? a + this.r(3.6, b - a - 2.4) : a + (b - a) * 0.6;
    if (this.free(c - 0.4, c + 0.4, 0)) { this.addPerson(c, 0, house); this.zone(c - 3, c + 1, 0); }
    for (let x = a + this.r(1, 2); x < b - 1; x += this.r(4.8, 6.2) - 1.1 * hard) {
      const k = ['crate', 'scooter', 'dog', hard > 0.15 ? 'stall' : 'crate'][Math.floor(this.rnd() * 4)];
      if (this.addOb(k, x, 0) && this.rnd() < 0.3) this.addPick(x + 0.3, 1.2);
    }
    if (this.rnd() < 0.15) this.addPick(this.r(a + 1, b - 1), 0.45);
  }
  addOpen(w, quiet) {       // a square or crossing: nothing above, the view opens
    const a = this.genX; this.genX += w;
    this.houses.push({ type: 'open', a, b: a + w, paint: 0, parts: [] });
    if (!quiet) this.fillStreet(a, a + w, null);
  }
  gen() {
    const L = T.LEVEL, intro = this.intro, n = intro ? 3 : 2 + (this.rnd() < 0.5 ? 1 : 0), made = []; this.intro = false;
    let x = this.genX;
    for (let i = 0; i < n; i++) {
      const last = i === n - 1, a = x, b = x + (i === 0 ? 12 : 10);      // fixed widths: each house is one painted piece
      const h = { type: 'house', a, b, paint: 0, painting: false, tone: Math.floor(this.rnd() * 5), parts: [], art: i === 0 ? 'up' : 'flat', grey: i === 1 ? intro || this.rnd() < 0.75 : !intro && this.rnd() < 0.15 };   // one grey house per row: the goal
      let roofEdge = true;
      this.houses.push(h); made.push(h);
      if (i === 0) {                                           // the way up: stairs, terrace, stairs, roof
        this.addSeg(a + 1, 0, a + 3.2, L, 'stair'); this.zone(a - 0.8, a + 2.2);
        this.addSeg(a + 3.2, L, b, L, 'slab'); this.addSeg(a + 5, L, a + 7.2, 2 * L, 'stair'); this.addSeg(a + 7.2, 2 * L, b, 2 * L, 'roof');
        h.parts.push({ a: a + 3.2, b: a + 7.2, h: L }, { a: a + 7.2, b, h: 2 * L });
        this.zone(a + 3, a + 7, 1); this.zone(a + 7, a + 9.2, 2);
        for (const [x, y] of [[1.9, 1.32], [2.6, 1.77], [5.9, 2.72], [6.6, 3.17]]) this.addPick(a + x, y);      // crumbs lead the eye up
        if (intro || this.rnd() < 0.55) this.addPerson(b - 1, 2, h); else this.addPerson(b - 1.6, 1, h);
        this.addOb('pot', this.r(a + 8, a + 8.6), 1);
      } else {
        if (last && (intro || this.rnd() < 0.6)) {                        // the way down: roof, stairs, terrace, stairs
          roofEdge = false; h.art = 'down';
          this.addSeg(a, 2 * L, a + 3.5, 2 * L, 'roof'); this.addSeg(a + 3.5, 2 * L, a + 5.7, L, 'stair');
          this.addSeg(a, L, b - 2.4, L, 'slab'); this.addSeg(b - 2.4, L, b - 0.2, 0, 'stair');
          h.parts.push({ a, b: a + 3.5, h: 2 * L }, { a: a + 3.5, b: b - 2.4, h: L });
          this.zone(a + 4.2, b, 1); this.zone(b - 1.6, b + 1.2, 0); this.zone(a, a + 3.5, 2);
          this.addPick(a - 0.6, 2 * L + 1.05); this.addPerson(a + 2.4, 2, h);
        } else {
          this.addSeg(a, 2 * L, b, 2 * L, 'roof'); h.parts.push({ a, b, h: 2 * L });
          this.addSeg(a, L, b, L, 'slab');
          this.zone(a - 0.1, a + 1.6, 2); this.zone(b - 1.6, b, 2); this.zone(b - 1.6, b, 1);
          this.addOb('vent', this.r(a + 5.5, b - 2.6), 2); this.addPick(a - 0.6, 2 * L + 1.05);
          this.addPerson(a + 3, 2, h);                           // early on the house, so the repaint happens while the hero is on it
        }
        this.zone(a - 0.1, a + 1.6, 1);
        if (this.segs.some(g => g.kind === 'slab' && g.x0 === a)) {
          this.addOb('pot', this.r(a + 5.2, a + 6.4), 1); this.addPick(a + 7.4, L + 0.45);
        }
        if (h.art === 'down') this.addPerson(a + 6.4, 1, h); else if (h.grey) this.addPerson(a + 3.6, 1, h);
      }
      if (roofEdge) { this.addSeg(b - 0.1, T.AWNING_Y, b + 1.3, T.AWNING_Y, 'awning'); this.zone(b - 1, b + 3.2, 0); }
      x = b + (last ? 0 : 1.2);
    }
    for (const h of made) this.fillStreet(h.a, h.b, h);
    this.genX = x; this.addOpen(this.r(6, 9));
    this.zones = this.zones.filter(z => z.b > this.genX - 12);
  }

  // ---------- input
  press() {
    this.holding = true; if (this.state === 'over') return;
    if (!this.air) {
      const st = this.segs.find(g => g !== this.seg && g.kind === 'stair' && g.y1 > g.y0 && Math.abs(g.y0 - this.y) < 0.05 && this.x >= g.x0 && this.x <= g.x0 + 0.6);
      if (st) return this.attach(st);
    }
    if (!this.air || this.coyote > 0) this.jump(); else this.buffer = 0.14;
  }
  release() { this.holding = false; if (this.air && this.vy > 0 && !this.bounced) this.vy *= T.CUT; }
  attach(g) { this.seg = g; this.air = false; this.vy = 0; this.y = this.yOn(g, this.x); this.events.push('climb'); }
  jump() { this.air = true; this.vy = T.JUMP_V; this.seg = null; this.coyote = 0; this.buffer = 0; this.bounced = false; this.airTop = this.launchY = this.y; this.events.push('jump'); }
  yOn(g, x) { return g.y0 + (g.y1 - g.y0) * Math.max(0, Math.min(1, (x - g.x0) / (g.x1 - g.x0))); }
  throwParcel() {
    if (this.state === 'over' || this.cd > 0 || this.parcels <= 0) return false;
    this.parcels--; this.cd = T.THROW_CD; this.pending = T.RELEASE; this.events.push('throw'); return true;
  }
  newShot(ahead = 0) { return { x: this.x + 0.15 + ahead * BASE * this.speedK, y: this.y + T.THROW_Y, vx: BASE * Math.max(0.7, this.speedK) + T.THROW_VX, vy: T.THROW_VY, rot: 0 }; }
  catcher(s) { return this.people.find(p => !p.done && Math.abs(p.x - s.x) < 0.42 && s.y > p.y - 0.05 && s.y < p.y + 1.1); }
  floorUnder(x, y) {
    let f = 0;
    for (const g of this.segs) if (g.kind !== 'awning' && x >= g.x0 && x <= g.x1) { const v = this.yOn(g, x); if (v <= y + 0.02 && v > f) f = v; }
    return f;
  }
  aim() {                  // who would catch a parcel thrown right now
    const s = this.newShot(T.RELEASE);
    for (let i = 0; i < 60; i++) {
      const py = s.y; s.x += s.vx / 40; s.vy -= T.GRAV / 40; s.y += s.vy / 40;
      const p = this.catcher(s); if (p) return p;
      if (s.vy < 0 && s.y <= this.floorUnder(s.x, py)) return null;
    }
    return null;
  }

  // ---------- one step
  step(dt) {
    if (this.state === 'over') {
      const px = this.x; this.speedK -= this.speedK * Math.min(1, dt * 2.2); this.x += BASE * this.speedK * dt;
      if (this.air) this.fall(dt, px); else this.walk();
      this.moveShots(dt); this.fx(dt); return;
    }
    this.t += dt;
    for (const k of ['invuln', 'grace', 'cd', 'buffer', 'coyote']) this[k] = Math.max(0, this[k] - dt);
    const mul = 1 + 0.2 * Math.min(1, this.t / 150), target = this.invuln > T.INVULN - 0.65 ? mul * 0.7 : mul;
    this.speedK += (target - this.speedK) * Math.min(1, dt * (target > this.speedK ? 1.4 : 2.2));
    const px = this.x; this.x += BASE * this.speedK * dt;
    if (this.air) this.fall(dt, px); else this.walk();
    const fy = this.y + (this.air ? 0.14 : 0);
    for (const k of this.picks) if (!k.got && Math.abs(k.x - this.x) < 0.38 && k.y > this.y - 0.2 && k.y < this.y + 1.15) {
      k.got = true; this.parcels = Math.min(T.MAX_PARCELS, this.parcels + k.n); this.events.push('pick');
    }
    if (this.invuln <= 0 && this.grace <= 0) for (const o of this.obs) {
      if (o.hit || (this.air && this.vy > 0 && o.y > this.launchY + 0.5) || this.x + 0.12 < o.x + o.w * 0.18 || this.x - 0.10 > o.x + o.w * 0.82) continue;
      if (fy < o.y + o.h * 0.86 && this.y > o.y - 0.05) {   // things on a level above never hurt from below
        o.hit = true; this.streak = 0; this.invuln = T.INVULN; this.lastHit = o.kind; this.events.push('hit');
        if (this.parcels <= 0) { this.state = 'over'; this.events.push('over'); } else this.parcels = Math.max(0, this.parcels - 2);   // parcels spill
        break;
      }
    }
    this.moveShots(dt);
    for (const p of this.people) if (!p.done && !p.angry && p.x < this.x - 0.8) p.angry = 0.001;
    this.fx(dt);
    while (this.genX < this.x + 34) this.gen();
    const cut = this.x - 14;
    for (const k of ['segs', 'houses', 'obs', 'people', 'picks']) this[k] = this[k].filter(o => (o.x1 ?? o.b ?? o.x) > cut);
  }
  fx(dt) {
    for (const p of this.people) { if (p.done) p.paint = Math.min(1, p.paint + dt / 0.35); if (p.angry) p.angry += dt; }
    for (const h of this.houses) if (h.painting) h.paint = Math.min(1, h.paint + dt / 1.3);
    for (const g of this.segs) if (g.kick) g.kick = Math.max(0, g.kick - dt * 3);
  }
  walk() {
    if (this.holding) for (const g of this.segs)
      if (g !== this.seg && g.kind === 'stair' && g.y1 > g.y0 && Math.abs(g.y0 - this.y) < 0.05 && this.x >= g.x0 && this.x < g.x0 + 0.1) return this.attach(g);
    if (!this.seg) { this.y = 0; return; }
    if (this.x <= this.seg.x1) { this.y = this.yOn(this.seg, this.x); return; }
    const e = this.seg, next = this.segs.find(g => g !== e && g.kind !== 'awning' && Math.abs(g.x0 - e.x1) < 0.05 && Math.abs(g.y0 - e.y1) < 0.05);
    if (next) { this.seg = next; this.y = this.yOn(next, this.x); }
    else if (e.y1 < 0.05) { this.seg = null; this.y = 0; }
    else { this.y = e.y1; this.seg = null; this.air = true; this.vy = 0; this.coyote = 0.1; this.bounced = false; this.airTop = this.launchY = this.y; this.events.push('fall'); }
  }
  fall(dt, px) {
    const py = this.y; this.vy -= T.GRAV * dt; this.y += this.vy * dt; this.airTop = Math.max(this.airTop, this.y);
    let best = null, by = 0;
    for (const g of this.segs) {
      if (this.x < g.x0 || this.x > g.x1) continue;
      const v = this.yOn(g, this.x), pv = px < g.x0 ? g.y0 : this.yOn(g, px);
      if (this.vy > 0 && g.y1 <= g.y0) continue;               // rising hero only meets a stair that climbs faster than he does
      if (py >= pv - 0.03 && this.y <= v && (!best || v > by)) { best = g; by = v; }
    }
    if (this.vy > 0 && !best) return;
    if (!best && this.y > 0) return;
    this.y = best ? by : 0; this.events.push('land');
    if (this.airTop - this.y > 1.2) this.grace = 0.5;           // dropped a level: no unfair hit on touchdown
    if (best && best.kind === 'awning') {
      this.vy = T.BOUNCE_V; this.bounced = true; this.airTop = this.launchY = this.y; best.kick = 1; this.grace = 0; this.events.push('bounce'); return;
    }
    this.vy = 0; this.air = false; this.bounced = false; this.seg = best;
    if (this.buffer > 0) this.jump();
  }
  moveShots(dt) {
    if (this.pending > 0 && (this.pending -= dt) <= 0) this.shots.push(this.newShot());
    for (const s of this.shots) {
      const py = s.y; s.x += s.vx * dt; s.vy -= T.GRAV * dt; s.y += s.vy * dt; s.rot += dt * 7;
      const p = this.catcher(s);
      if (p) {
        p.done = true; s.dead = true; this.delivered++; this.streak++; this.bestStreak = Math.max(this.bestStreak, this.streak);
        p.pts = 10 * Math.min(5, this.streak); this.score += p.pts; this.events.push('deliver');
        if (p.house && this.streak >= T.STREAK_HOUSE) p.house.painting = true;
        if (this.streak % 3 === 0) { this.parcels = Math.min(T.MAX_PARCELS, this.parcels + 2); p.tip = 2; this.events.push('tip'); }
      } else if (s.vy < 0 && s.y <= this.floorUnder(s.x, py)) { s.dead = true; this.streak = 0; this.events.push('miss'); }
    }
    this.shots = this.shots.filter(s => !s.dead);
  }
}
StreetSim.T = T; StreetSim.BASE = BASE;
if (typeof module !== 'undefined') module.exports = StreetSim; else root.StreetSim = StreetSim;
})(typeof window !== 'undefined' ? window : globalThis);
