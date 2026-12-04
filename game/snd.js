// Sound, ranked like the picture: hero and delivery in front, the street behind, the repaint ducks everything else for a moment.
// Effects: ElevenLabs takes, trimmed and levelled by scripts/sound_cut.py. Ambience and music: LTX-2.5 in audio-only mode.
// Keys: N mute, M music (on by default since 2026-12-04). Nothing plays before the first key or tap (browser rule).
const Snd = (() => {
  let ac = null, bus = {}, buf = {}, sets = {}, amb = null, town = null, mus = null, steam = null, ready = false, muted = false, music = true, lastStep = -1, hush = {};
  const log = []; let logging = false;
  try { muted = localStorage.getItem('street-mute') === '1'; music = localStorage.getItem('street-music') !== '0'; } catch (e) {}
  const save = () => { try { localStorage.setItem('street-mute', muted ? '1' : '0'); localStorage.setItem('street-music', music ? '1' : '0'); } catch (e) {} };
  // which takes are used: the rest were too quiet or had several hits in one take
  const USE = { step: ['step_3'], jump: ['jump_0', 'jump_1'], land: ['land_0'], throw: ['throw_0', 'throw_1'], catch: ['catch_0', 'catch_1', 'catch_2'], pick: ['pick_0', 'pick_1'], miss: ['miss_0', 'miss_1'], hit: ['hit_0'],
    bounce: ['bounce_0'], paint: ['paint_0', 'paint_1', 'paint_2'], over: ['over_0'], yay_baker: ['yay_baker_0', 'yay_baker_1'], yay_granny: ['yay_granny_0', 'yay_granny_1'], yay_teen: ['yay_teen_0', 'yay_teen_1'], hmph: ['hmph_0'],
    bark: ['bark_0', 'bark_1'], wings: ['wings_1'], moped: ['moped_0'], bell: ['bell_0'], car: ['car_0'], steam: ['steam_0'] };
  // Files are fetched as soon as the page loads (fetch needs no key press), music first, so the music can start on the
  // very key that starts the game; only decoding waits for the AudioContext.
  const pre = {}, fetchAB = f => (pre[f] ??= fetch(`assets/snd/${f}`).then(r => { if (!r.ok) throw new Error(f); return r.arrayBuffer(); }));
  if (!window.manual) { fetchAB('music.wav').catch(() => {}); fetchAB('amb.wav').catch(() => {}); fetchAB('town.wav').catch(() => {}); }
  async function init() {
    if (ac) { if (ac.state === 'suspended') ac.resume(); return; }
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return;
    try {
      ac = new C(); const lim = ac.createDynamicsCompressor(); lim.threshold.value = -8; lim.ratio.value = 8; lim.attack.value = 0.003; lim.release.value = 0.18;
      bus.master = ac.createGain(); bus.master.gain.value = muted ? 0 : 1; bus.master.connect(lim); lim.connect(ac.destination);
      for (const [n, v] of [['fx', 1], ['bed', 1], ['music', 0]]) { bus[n] = ac.createGain(); bus[n].gain.value = v; bus[n].connect(bus.master); }
      const get = async f => ac.decodeAudioData((await fetchAB(f)).slice(0));
      startBeds(get);                                                  // music and street first, effects in parallel
      await Promise.all([...new Set(Object.values(USE).flat())].map(async n => { try { buf[n] = await get(n + '.wav'); } catch (e) {} }));
      for (const [k, l] of Object.entries(USE)) sets[k] = l.filter(n => buf[n]);
      ready = true; if (buf.steam_0) steam = loop(buf.steam_0, bus.bed, 0);
    } catch (e) { ready = false; }
  }
  async function startBeds(get) {
    await Promise.all([
      get('music.wav').then(b => { mus = loop(b, bus.music, 0.5); bus.music.gain.setTargetAtTime(music ? 1 : 0, ac.currentTime, 0.15); }).catch(() => {}),
      get('amb.wav').then(b => { amb = loop(b, bus.bed, 0.85); }).catch(() => {}),
      get('town.wav').then(b => { town = loop(b, bus.bed, 0.9); }).catch(() => {}),     // bells, shutters, pigeons, a far radio
    ]);
  }
  function loop(b, to, v) { const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = b; s.loop = true; g.gain.value = v; s.connect(g); g.connect(to); s.start(); return g; }
  function play(k, o = {}) {
    const now = typeof clock === 'number' ? clock : 0, gap = o.gap ?? 0.04; if (hush[k] !== undefined && now - hush[k] < gap && now >= hush[k]) return; hush[k] = now;
    const l = USE[k], n = o.take !== undefined ? l[o.take % l.length] : l[Math.floor(Math.random() * l.length)], rate = (o.rate || 1) * (1 + (Math.random() - 0.5) * (o.vary ?? 0.06)), pan = Math.max(-0.7, Math.min(0.7, o.pan || 0)), vol = o.vol ?? 1;
    if (logging) log.push({ t: now + (o.at || 0), k: n, vol, rate, pan });
    if (!ready || !ac || !buf[n]) return;
    const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = buf[n]; s.playbackRate.value = rate; g.gain.value = vol; s.connect(g);
    if (ac.createStereoPanner) { const p = ac.createStereoPanner(); p.pan.value = pan; g.connect(p); p.connect(bus.fx); } else g.connect(bus.fx);
    s.start(ac.currentTime + (o.at || 0));
  }
  // a soft mallet note under every delivery; it climbs with the streak, so three in a row can be heard coming
  const SCALE = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25];
  function note(i, at = 0, v = 0.11) {
    const f = SCALE[Math.max(0, Math.min(SCALE.length - 1, i))]; if (logging) log.push({ t: clock + at, f, vol: v }); if (!ready) return;
    const t = ac.currentTime + at;
    for (const [m, a, d] of [[1, 1, 0.5], [3.93, 0.22, 0.12], [2, 0.18, 0.3]]) { const o = ac.createOscillator(), g = ac.createGain(); o.frequency.value = f * m; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v * a, t + 0.004); g.gain.exponentialRampToValueAtTime(0.0001, t + d); o.connect(g); g.connect(bus.fx); o.start(t); o.stop(t + d + 0.05); }
  }
  function duck(to, sec) {
    if (logging) log.push({ t: clock, duck: to, sec }); if (!ready) return; const t = ac.currentTime;
    for (const [b, full] of [[bus.bed, 1], [bus.music, music ? 1 : 0]]) { b.gain.cancelScheduledValues(t); b.gain.setTargetAtTime(full * to, t, 0.08); b.gain.setTargetAtTime(full, t + sec, 0.5); }
  }
  const panOf = x => (x - G.x - 1.5) / 7;
  function event(e) {
    if (e === 'jump') play('jump', { vol: 0.9 });
    else if (e === 'land') { hush.step = clock; play('land', { vol: G.y > 0.5 ? 0.9 : 1, rate: G.y > 2 ? 1.12 : 1 }); }          // the landing replaces the step on the same beat
    else if (e === 'throw') play('throw', { at: 0.06, pan: 0.1 });
    else if (e === 'pick') play('pick', { vol: 0.9, vary: 0.02 });
    else if (e === 'miss') play('miss', { pan: 0.3 });
    else if (e === 'hit') { play('hit'); duck(0.5, 0.5); }
    else if (e === 'bounce') play('bounce');
    else if (e === 'over') { play('over', { at: 0.35, vary: 0 }); duck(0.35, 2.5); }
  }
  function delivered(p, who) {
    const n = Math.min(7, G.streak - 1), pan = panOf(p.x); play('catch', { pan }); note(n, 0.05); play('yay_' + who, { at: 0.14, pan, vol: 0.9, vary: 0.03 });
    if (G.streak === 3) { note(5, 0.2, 0.09); note(7, 0.34, 0.08); }
  }
  function paint() { play('paint', { at: 0.12, vary: 0 }); duck(0.3, 1.6); }
  function angry(p) { play('hmph', { pan: panOf(p.x), gap: 2.5, vol: 0.7 }); }
  function frame() {                                 // footsteps on the two contact frames of the run; the next ones never depend on frame rate
    const j = Math.floor(Math.max(0, G.x) / T.STRIDE * 2);
    if (mode === 'play' && !G.air && G.speedK > 0.2 && j !== lastStep) play('step', { vol: 0.75 + (j % 2) * 0.12, rate: (G.y > 2 ? 1.14 : G.y > 0.5 ? 1.07 : 1) * (G.seg && G.seg.kind === 'stair' ? 1.06 : 1), vary: 0.1, gap: 0.16 });
    lastStep = j;
    if (steam) { const m = ((G.x + 1.5 - 5.45) % 14 + 14) % 14, d = Math.min(m, 14 - m); steam.gain.setTargetAtTime(Math.max(0, 1 - d / 4), ac.currentTime, 0.2); }
  }
  function toggle(w) {
    if (w === 'mute') { muted = !muted; if (ac) bus.master.gain.setTargetAtTime(muted ? 0 : 1, ac.currentTime, 0.03); } else { music = !music; if (ac) bus.music.gain.setTargetAtTime(music ? 1 : 0, ac.currentTime, 0.4); }
    save(); return w === 'mute' ? (muted ? 'Sound off' : 'Sound on') : (music ? 'Music on' : 'Music off');
  }
  for (const n of ['keydown', 'pointerdown', 'touchend']) addEventListener(n, init, { passive: true });
  document.addEventListener('visibilitychange', () => { if (!ac) return; document.hidden ? ac.suspend() : ac.resume(); });
  return { init, play, event, delivered, paint, angry, frame, toggle, log, record(v) { logging = v; log.length = 0; hush = {}; }, get state() { return { ready, muted, music, ctx: ac && ac.state, loaded: Object.keys(buf).length, amb: !!amb, mus: !!mus }; } };
})();
