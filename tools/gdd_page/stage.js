/* A model of the game in the GDD page: turn it, dress it, play its clips. What it shows comes from a ```stage block (tools/gdd_show.py). */
import * as T from './three.min.js';

const INK = { defaultThickness: 0.0035, defaultColor: [0.05, 0.03, 0.03] };

export async function open(box) {
  const show = JSON.parse(box.dataset.show), canvas = box.querySelector('canvas'), ui = box.querySelector('.stage-ui');
  ui.textContent = 'Loading...';
  const loader = new T.GLTFLoader(), renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const ink = new T.OutlineEffect(renderer, INK), scene = new T.Scene(), camera = new T.PerspectiveCamera(30, 1, 0.05, 100);
  scene.add(new T.HemisphereLight(0xfff1dc, 0x6a564c, 3.4));
  const key = new T.DirectionalLight(0xffe2b8, 3.4), rim = new T.DirectionalLight(0x9fd8a0, 1.6);
  key.position.set(3, 5, 4); rim.position.set(-4, 3, -4); scene.add(key, rim);

  const [body, sheet, ...models] = await Promise.all([show.cast ? together(loader, show.cast) : loader.loadAsync(show.body), show.sheet ? new T.TextureLoader().loadAsync(show.sheet) : null,
    ...Object.values(show.worn || {}).map((p) => loader.loadAsync(p[0]))]);
  const it = new T.Group(), rig = body.scene;
  it.add(rig); scene.add(it);
  rig.traverse((n) => { if (n.isMesh) { n.frustumCulled = false; matte(n.material); } });
  if (sheet) { sheet.flipY = false; sheet.colorSpace = T.SRGBColorSpace; }
  const all = rig.children.slice();
  const bounds = new T.Box3().setFromObject(rig);
  let tall = bounds.max.y - bounds.min.y;

  /* Each part was modelled where it sits on the body at rest: put it there, then let the bone carry it. */
  const worn = {}, turning = [];
  rig.updateMatrixWorld(true);
  let holder = rig;
  rig.traverse((n) => { if (n.isSkinnedMesh) holder = n.parent; });
  Object.entries(show.worn || {}).forEach(([name, [, bone, turns]], i) => {
    const part = models[i].scene, on = rig.getObjectByName(T.PropertyBinding.sanitizeNodeName(bone));
    part.traverse((n) => { if (n.isMesh) { if (sheet) n.material = new T.MeshStandardMaterial({ map: sheet, side: 2 }); matte(n.material); } });
    holder.add(part); part.updateMatrixWorld(true); on.attach(part);
    worn[name] = part;
    if (turns) turning.push(part.getObjectByName(turns));
  });

  const mixer = new T.AnimationMixer(rig), clips = Object.fromEntries(body.animations.map((c) => [c.name, c]));
  let action = null, queue = [], left = 0, whirl = false, has = new Set(), rest = 'idle-loop', size = 1;
  function play(name) {
    if (!clips[name]) return;
    const next = mixer.clipAction(clips[name]);
    if (next === action) { next.reset().play(); return; }
    next.reset().setLoop(name.endsWith('-loop') ? T.LoopRepeat : T.LoopOnce); next.clampWhenFinished = true;
    next.play(); if (action) next.crossFadeFrom(action, 0.12); action = next;
  }
  function advance() { const step = queue.shift(); if (step) { play(step[0]); left = step[1]; } else { left = Infinity; whirl = false; play(rest); mark('move', null); } }
  function dress() {
    for (const n in worn) worn[n].visible = has.has(n) && !Object.entries(show.instead || {}).some(([a, b]) => b === n && has.has(a));
    ui.querySelectorAll('[data-worn]').forEach((b) => b.classList.toggle('on', has.has(b.dataset.worn)));
  }
  function mark(row, on) { ui.querySelectorAll(`[data-row="${row}"]`).forEach((b) => b.classList.toggle('on', b === on)); }

  ui.textContent = '';
  function row(title, buttons) {
    const div = document.createElement('div'), b = document.createElement('b'); b.textContent = title; div.append(b);
    buttons.forEach(([label, set, click]) => { const x = document.createElement('button'); x.textContent = label; Object.assign(x.dataset, set); x.onclick = () => click(x); div.append(x); });
    if (buttons.length) ui.append(div);
  }
  function wear(look, button) { has = new Set(look[1]); size = look[2] || 1; rest = look[3] || 'idle-loop'; queue = []; advance(); dress(); mark('look', button); }
  row('Look', (show.looks || []).map((l) => [l[0], { row: 'look' }, (x) => wear(l, x)]));
  row('Wears', Object.keys(worn).map((n) => [n, { worn: n }, () => { has.has(n) ? has.delete(n) : has.add(n); mark('look', null); dress(); }]));
  row('Does', (show.moves || []).map((m) => [m[0], { row: 'move' }, (x) => {
    if (m[1] && !has.has(m[1])) { has.add(m[1]); mark('look', null); dress(); }
    queue = m[2].map((s) => s.slice()); advance(); whirl = m[3] === 'whirl'; mark('move', x); }]));

  const controls = new T.OrbitControls(camera, canvas);
  controls.enablePan = false; controls.minDistance = tall * 1.2; controls.maxDistance = tall * 6;
  controls.target.set(0, tall * 0.52, 0); camera.position.set(tall * 0.8, tall * 0.95, tall * 2.35); controls.autoRotate = true; controls.autoRotateSpeed = 1.2;
  controls.addEventListener('start', () => { controls.autoRotate = false; });
  let stir = () => {};
  if (show.cast) {
    /* Each of them that has clips moves by itself: stands, and does what is picked once it is alone. */
    const does = document.createElement('div'); let shown = -1;
    const actors = all.map((m, i) => {
      const own = body.each[i], mix = own.length && new T.AnimationMixer(m), at = {};
      own.forEach((c) => { at[c.name] = mix.clipAction(c); });
      const up = own.flatMap((c) => c.tracks.filter((t) => t.name === 'hips.position').map((t) => { let top = 0; for (let k = 1; k < t.values.length; k += 3) top = Math.max(top, t.values[k] - t.values[1]); return top; }));
      const who = { mix, rise: Math.max(0, ...up), names: Object.keys(at), now: null, play(name) {
        const next = at[name]; if (!next) return;
        next.reset().setLoop(name.endsWith('-loop') ? T.LoopRepeat : T.LoopOnce); next.clampWhenFinished = true; next.play();
        if (who.now && who.now !== next) next.crossFadeFrom(who.now, 0.15); who.now = next; } };
      if (mix) { mix.addEventListener('finished', () => setTimeout(() => { if (!who.now.isRunning()) { who.play('idle-loop'); if (shown === i) mark('does', does.querySelector('button')); } }, 500)); who.play('idle-loop'); }
      return who; });
    stir = (dt) => actors.forEach((a) => a.mix && a.mix.update(dt));
    const offer = (n) => { shown = n; does.textContent = ''; const a = actors[n]; if (!a || !a.mix || !a.names.includes('idle-loop') || a.names.length > 30) return;
      const b = document.createElement('b'); b.textContent = 'Does'; does.append(b);
      a.names.sort((x, y) => (y === 'idle-loop') - (x === 'idle-loop')).forEach((name) => { const x = document.createElement('button'); x.dataset.row = 'does'; x.textContent = { idle: 'stand' }[name.replace('-loop', '')] || name.replace('-loop', '').replaceAll('_', ' ');
        x.onclick = () => { a.play(name); mark('does', x); }; does.append(x); });
      a.play('idle-loop'); mark('does', does.querySelector('button')); };
    const see = (n, x) => { // one of them close by, or the whole row
      all.forEach((m, i) => { m.visible = n < 0 ? show.cast[i][2] !== null : i === n; m.position.x = n < 0 ? show.cast[i][2] : 0; });
      const b = new T.Box3(); all.forEach((m) => { if (m.visible) b.expandByObject(m); });
      const s = b.getSize(new T.Vector3()), far = n < 0 ? Math.max(s.y, s.x / 1.55) : Math.max(s.x, s.y, s.z);
      tall = far; controls.minDistance = far * 0.6; controls.maxDistance = far * 6; const rise = n >= 0 && actors[n].mix ? actors[n].rise : 0;
      controls.target.set(0, s.y * 0.5 + rise * 0.6, 0);
      camera.position.set(n < 0 ? 0 : far * 0.8, s.y * 0.6 + far * 0.35, far * (n >= 0 && actors[n].mix ? 3.2 : 2.3) + rise * 2.6); controls.autoRotate = n >= 0; mark('cast', x); offer(n); };
    row('Show', [['All', -1], ...show.cast.map((c, i) => [c[0], i])].map(([name, i]) => [name, { row: 'cast' }, (x) => see(i, x)]));
    ui.append(does);
    see(-1, ui.querySelector('[data-row="cast"]'));
  } else if (show.looks) wear(show.looks[0], ui.querySelector('[data-row="look"]')); else { advance(); dress(); }

  let last = performance.now();
  renderer.setAnimationLoop((now) => {
    const dt = Math.min((now - last) / 1000, 0.1); last = now;
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w) return; // its page is not the one shown
    if (canvas.width !== Math.floor(w * renderer.getPixelRatio()) || canvas.height !== Math.floor(h * renderer.getPixelRatio())) { renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
    left -= dt; if (left <= 0) advance();
    it.scale.setScalar(it.scale.x + (size - it.scale.x) * Math.min(1, dt * 6));
    it.rotation.y = whirl && action && action.getClip().name.endsWith('-loop') ? it.rotation.y + 13 * dt : 0;
    turning.forEach((n) => n.rotateY(dt * (whirl ? 34 : 2)));
    mixer.update(dt); stir(dt); controls.update(); ink.render(scene, camera);
  });
}

/* Several models as one body; what clips each has is kept in `each`. */
async function together(loader, cast) {
  const scene = new T.Group();
  const them = await Promise.all(cast.map((c) => loader.loadAsync(c[1])));
  them.forEach((g, i) => { g.scene.position.y = -new T.Box3().setFromObject(g.scene).min.y; scene.add(g.scene); });
  return { scene, animations: [], each: them.map((g) => g.animations) };
}

function matte(m) { m.metalness = 0; m.roughness = 0.9; if (m.transparent) m.userData.outlineParameters = { visible: false }; }  // no ink on clear skin: it would fill it in
