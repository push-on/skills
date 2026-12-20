# Real-3D recipes (three.js in the HyperFrames page)

Starting points for the shots the pack used to prompt from Kling or Seedance. Every value is a default to tune by eye against the storyboard. All motion follows [animation-system.md](animation-system.md): front-loaded ease-out, never frozen, simple camera.

Each recipe is a cue module (`hf/cues/C07.js`) that registers a scene with [three-kit.js](../assets/three-kit.js). All 3D cues draw into the one `#gl3d` canvas above the footage, so there are no separate renders and no alpha files ([hyperframes-project.md](hyperframes-project.md)). The kit's pattern (texture from `storyboard/`, box with per-face materials, spring flip, camera push) was smoke-tested; the larger recipes below are written from the same API and still need their first real render: check their frames and fix this file with what you learn.

## 0. The kit in one screen

```js
// K = the three-kit module, passed to every cue as the third argument
K.scene({ start, end, fov, background, setup: ({ scene, camera }) => update });  // update(lt, t): lt = seconds into the cue
K.tex('assets/storyboard/C07/front.png')      // THREE.Texture, usable at once, holds the render until loaded
K.glb('assets/storyboard/C07/hero.glb')       // THREE.Group, the model is added on load
K.canvasTex(w, h, (ctx) => { ... }, ['700 64px HN'])  // {texture, redraw}: text or UI drawn in 2D, after fonts load
K.studio(scene, { intensity })                // offline RoomEnvironment light + soft key with shadow
K.seg(lt, a, b, 'expo.out')                   // 0→1 between a and b seconds, any GSAP ease
K.spring(lt, t0, { stiffness: 220, damping: 18 })  // damped spring 0→1 from t0
K.rand('key')                                 // seeded random: same key, same number, every render
K.fill(camZ, z, fov)                          // [w, h] of a plane that fills the frame at depth z
const { THREE } = K;
```

Rules:
1. **`update(lt)` is a pure function of time.** Set every position, rotation, opacity and uniform from `lt` on every call. Never accumulate state between calls, never use clocks or a render loop: frames are seeked in any order across several workers.
2. **Load through the kit** (`tex`, `glb`, `canvasTex`, `K.ready(promise)` for anything else), so no frame is captured before its asset exists. Local files only.
3. **Text in 3D** goes on a `canvasTex` surface, or stays a 2D layer in `#g2d-top` above the canvas.
4. **Colour**: textures are sRGB (the kit sets it); take material colours from `brand.css` / `palette.json`, never pick them twice.
5. Want GSAP's feel inside a scene? `K.seg(lt, a, b, 'nmSoftOut')` takes any house ease by name.

## 1. Hero object: blank → object → text

The white-minimal entrance. The frame starts on the empty ground; the object arrives in the first ~0.8 s, then drifts. Text is a 2D word pop in `#g2d-top`, landing right after the object settles.

```js
export default function C04(tl, cue, K) {
  const { THREE } = K;
  const model = null; // or K.glb('assets/storyboard/C04/hero.glb')
  K.scene({ start: cue.start, end: cue.start + cue.dur, fov: 30, background: '#F4F3EF',
    setup: ({ scene, camera }) => {
      K.studio(scene);
      const mat = new THREE.MeshPhysicalMaterial({ color: '#26262a', roughness: 0.22, clearcoat: 1,
        clearcoatRoughness: 0.06, transparent: true });
      const hero = model || new THREE.Mesh(new THREE.SphereGeometry(0.9, 96, 96), mat); // stand-in until a model exists
      hero.castShadow = true;
      const g = new THREE.Group(); g.add(hero); scene.add(g);
      const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0 }));
      floor.rotation.x = -Math.PI / 2; floor.position.y = -1.05; floor.receiveShadow = true; scene.add(floor);
      return (lt) => {
        const p = K.seg(lt, 0, 0.8);                 // the fast part is over in ~0.8 s
        const d = lt / cue.dur;                       // never frozen
        g.scale.setScalar(0.9 + 0.1 * p);
        g.position.y = -0.12 * (1 - p);
        g.rotation.y = THREE.MathUtils.degToRad(-6 + 9 * d);   // at most ~10° over the cue
        mat.opacity = p; floor.material.opacity = 0.14 * p;
        camera.position.set(0, 0.15, 6.4 - 0.5 * p - 0.3 * d); camera.lookAt(0, 0, 0);
      };
    } });
}
```
- No spins, swoops or orbits.
- Hero models: the user's GLB, a modelled primitive, or a storyboard `texture` on a simple shape (a coin, a card, a phone slab). Without a model, a storyboard `hero` cutout on a plane (§4) with real light and shadow still reads as an object.

## 2. Chapter board: card flips while the camera pans

The Iman 5-card board. One scene covers the intro reveal and every chapter. It is registered once with a time window per appearance, and chapters are times inside it (seconds from the cue's start), so continuity is automatic and flipped cards stay flipped. Between windows the face is back and the canvas draws nothing.

```js
// cue-times.js entry: {"id": "C02", "start": 8.0, "dur": 180.0,
//   "chapters": [{"card": 0, "at": 0.0, "show": 4.5}, {"card": 1, "at": 46.2, "show": 4.0}, ...]}
export default function C02(tl, cue, K) {
  const { THREE } = K;
  const CW = 1.4, CH = 2.1, GAP = 0.35, N = 5, MOVE = 2.0;        // "over the course of two seconds"
  const xs = [...Array(N)].map((_, i) => (i - (N - 1) / 2) * (CW + GAP));
  const back = K.tex('assets/storyboard/C02/back.png');
  const fronts = xs.map((_, i) => K.tex(`assets/storyboard/C02/front-${i + 1}.png`));
  const keys = [{ t: 0, x: 0, z: 9.5 }, ...cue.chapters.map((c) => ({ t: c.at, x: xs[c.card], z: 4.6 }))];
  const flipAt = xs.map((_, i) => {
    const k = cue.chapters.findIndex((c) => c.card === i);
    return k < 0 ? Infinity : keys[k + 1].t + 0.35 * MOVE;       // the flip lands mid-pan
  });
  const windows = cue.chapters.map((c) => [cue.start + c.at, cue.start + c.at + c.show]);
  K.scene({ start: cue.start, end: cue.start + cue.dur, windows, fov: 28, background: '#050505',
    setup: ({ scene, camera }) => {
      K.studio(scene, { intensity: 1.2 });
      const edge = new THREE.MeshStandardMaterial({ color: '#0b0b0b' });
      const cards = xs.map((x, i) => {
        const m = new THREE.Mesh(new THREE.BoxGeometry(CW, CH, 0.03), [edge, edge, edge, edge,
          new THREE.MeshStandardMaterial({ map: back, roughness: 0.6 }),        // faces the camera first
          new THREE.MeshStandardMaterial({ map: fronts[i], roughness: 0.6 })]); // revealed by the flip
        m.position.x = x; m.castShadow = true; scene.add(m); return m;
      });
      return (lt) => {
        let x = keys[0].x, z = keys[0].z;
        for (let k = 1; k < keys.length; k++) {
          const p = K.seg(lt, keys[k].t, keys[k].t + MOVE, 'nmMoveSoft');
          x += (keys[k].x - x) * p; z += (keys[k].z - z) * p;
        }
        z -= 0.25 * (lt / cue.dur);                                   // ambient push under everything
        cards.forEach((c, i) => {
          const arrive = K.seg(lt, 0.15 * i, 0.15 * i + 0.7);           // intro build-on, left to right
          c.position.y = -0.4 * (1 - arrive);
          c.rotation.y = Math.PI * K.spring(lt, flipAt[i], { stiffness: 140, damping: 20 });
          c.visible = arrive > 0;
        });
        camera.position.set(x, 0.35, z); camera.lookAt(x, 0, 0);
      };
    } });
}
```
- Card faces come from edit-storyboard as flat `texture` PNGs (front with the lesson and keyword in the accent, back with the shared design). Title text is a 2D layer in `#g2d-top`.
- Feel: the flip is quick, the camera smooth, the tempo slow and cinematic. Nothing rigid, nothing fast.
- Each chapter window opens on the previous chapter's end state (camera on the last card, earlier cards flipped), which is the Iman traversal rule: shot N starts on shot N-1's last frame.

## 3. Diagram / CGI reveal

Hero first out of a particle burst, then elements one second apart in diagonal order, then an alive idle.

```js
export default function C09(tl, cue, K) {
  const { THREE } = K;
  const heroTex = K.tex('assets/storyboard/C09/hero.png');
  const sats = ['ring', 'icon-a', 'icon-b', 'icon-c'].map((n) => K.tex(`assets/storyboard/C09/${n}.png`));
  const ORDER = [[1.9, 1.1], [-1.9, -1.1], [1.9, -1.1], [-1.9, 1.1]];   // top-right, bottom-left, bottom-right, top-left
  const COUNT = 700;
  K.scene({ start: cue.start, end: cue.start + cue.dur, fov: 30,
    setup: ({ scene, camera }) => {
      camera.position.set(0, 0, 6); camera.lookAt(0, 0, 0);
      const plane = (tex, s) => new THREE.Mesh(new THREE.PlaneGeometry(s, s),
        new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false }));
      const hero = plane(heroTex, 1.6); scene.add(hero);
      const satMeshes = sats.map((t) => { const m = plane(t, 0.8); scene.add(m); return m; });
      // particles: fixed seeded directions, radius grows with the burst
      const dir = new Float32Array(COUNT * 3), pos = new Float32Array(COUNT * 3);
      for (let i = 0; i < COUNT; i++) {
        const r = 0.25 + K.rand(`r${i}`) * 1.7, th = K.rand(`t${i}`) * Math.PI * 2, ph = Math.acos(2 * K.rand(`p${i}`) - 1);
        dir.set([r * Math.sin(ph) * Math.cos(th), r * Math.sin(ph) * Math.sin(th), r * Math.cos(ph) * 0.4], i * 3);
      }
      const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      const pts = new THREE.Points(geo, new THREE.PointsMaterial({ size: 0.018, color: '#ffd27a', transparent: true,
        depthWrite: false, blending: THREE.AdditiveBlending }));
      scene.add(pts);
      return (lt) => {
        const b = K.seg(lt, 0, 1.5);
        for (let i = 0; i < COUNT * 3; i++) pos[i] = dir[i] * b;
        geo.attributes.position.needsUpdate = true;
        pts.material.opacity = 0.85 * (1 - 0.5 * b);
        const h = K.seg(lt, 0, 1.0);
        hero.scale.setScalar(Math.max(1e-3, h * (1 + 0.02 * Math.sin(lt * 1.3))));   // breathes ±2 % after
        satMeshes.forEach((m, i) => {
          const t0 = 1.2 + i, s = K.spring(lt, t0, { stiffness: 160, damping: 16 });
          const [x, y] = ORDER[i];
          m.position.set(x * (0.8 + 0.2 * s), y * (0.8 + 0.2 * s), 0);
          m.scale.setScalar(Math.max(1e-3, s));
          m.rotation.z = lt > t0 ? 0.15 * Math.sin((lt - t0) * 0.6) : 0;           // idle, never frozen
        });
      };
    } });
}
```
- Reveal order follows the design's attention ranking: hero, then the rings, then the icons. The animation teaches the hierarchy.
- Register: premium CGI (additive point sprites, clean light), never choppy.

## 4. Depth planes: collage parallax and the living painting

The storyboard's `plate`, `hero` and `props` stacked at real depths, with a perspective camera pushing in. This is the Vox 5-layer stack (paper → flat shapes → cutout → data → annotation) and the Iman living painting.

```js
// layers: [{file: 'C12/plate.png', z: -3}, {file: 'C12/hero.png', z: -1, onTwos: 0.004}, {file: 'C12/props.png', z: 0.5}]
export default function C12(tl, cue, K) {
  const { THREE } = K;
  const layers = cue.layers, side = cue.captionSide || 0;      // -1 | 0 | 1: drift toward the caption side
  const texs = layers.map((l) => K.tex(`assets/storyboard/${l.file}`));
  const fov = 30, camZ0 = 6;
  K.scene({ start: cue.start, end: cue.start + cue.dur, fov,
    setup: ({ scene, camera }) => {
      const meshes = layers.map((l, i) => {
        const [w, h] = K.fill(camZ0, l.z, fov);
        const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h),
          new THREE.MeshBasicMaterial({ map: texs[i], transparent: true, toneMapped: false }));
        m.position.z = l.z; scene.add(m); return m;
      });
      return (lt) => {
        const d = lt / cue.dur, step = Math.floor(lt * 12);        // on twos at 24 fps: a new pose every 1/12 s
        meshes.forEach((m, i) => {
          const j = layers[i].onTwos || 0;
          m.position.x = j * (K.rand(`x${i}.${step}`) - 0.5);
          m.position.y = j * (K.rand(`y${i}.${step}`) - 0.5);
        });
        camera.position.set(0.25 * side * d, 0, camZ0 - 0.6 * d);  // pushes in slowly, never stops
        camera.lookAt(0.25 * side * d, 0, -2);
      };
    } });
}
```
- Vox annotations (pen circles, highlighter, arrows) draw on as SVG in `#g2d-top` above the scene.
- **Limit:** a still cannot act. Walking, toasting or turning to camera needs 2–3 storyboard states cut on the beat (wide → medium → macro eyes), a held moment carried by the camera and sound, or footage from edit-broll. Tell the user instead of faking it.

## 5. Notebook chapter device

The page reveals a scribbled line as handwriting, with a different camera journey per chapter and wind on the paper.

```js
// cue-times.js entry adds: "n": 3, "band": [0.52, 0.60], "journey": "orbit" | "track45" | "crane" | "tiltReveal"
export default function C15(tl, cue, K) {
  const { THREE } = K;
  const A = K.tex(`assets/storyboard/notebook/page-${cue.n - 1}-written-${cue.n}-scribbled.png`);
  const B = K.tex(`assets/storyboard/notebook/page-${cue.n}-written.png`);
  K.scene({ start: cue.start, end: cue.start + cue.dur, fov: 32,
    setup: ({ scene, camera }) => {
      const mat = new THREE.ShaderMaterial({
        uniforms: { a: { value: A }, b: { value: B }, uReveal: { value: 0 }, uTime: { value: 0 },
                    band: { value: new THREE.Vector2(...cue.band) } },
        vertexShader: `uniform float uTime; varying vec2 vUv;
          void main(){ vUv = uv; vec3 p = position;
            p.z += 0.01 * sin(uTime * 2.3 + position.x * 4.0) * uv.x;   // wind lifts the free edge
            gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.0); }`,
        fragmentShader: `uniform sampler2D a, b; uniform float uReveal; uniform vec2 band; varying vec2 vUv;
          void main(){ float inBand = step(band.x, vUv.y) * step(vUv.y, band.y);
            float m = inBand * (1.0 - smoothstep(uReveal - 0.02, uReveal, vUv.x));
            gl_FragColor = mix(texture2D(a, vUv), texture2D(b, vUv), m);
            #include <colorspace_fragment>
          }`,
      });
      const page = new THREE.Mesh(new THREE.PlaneGeometry(2.1, 2.8, 48, 48), mat);
      page.rotation.x = -Math.PI / 2; scene.add(page);
      const ang = { orbit: [-4, 4], track45: [-22.5, 22.5], crane: [0, 0], tiltReveal: [0, 0] }[cue.journey];
      const el = { orbit: [35, 38], track45: [40, 40], crane: [15, 80], tiltReveal: [55, 70] }[cue.journey];
      const poi = new THREE.Vector3(0, 0, -((cue.band[0] + cue.band[1]) / 2 - 0.5) * 2.8);  // the line being written
      return (lt) => {
        mat.uniforms.uReveal.value = K.seg(lt, 0.3, 2.0);        // writes out within ~2 s
        mat.uniforms.uTime.value = lt;
        const d = K.seg(lt, 0, cue.dur, 'nmMoveSoft');
        const r = 2.6 * (cue.journey === 'tiltReveal' ? 1 + 0.5 * d : 1);   // pull back to show the list
        const a = THREE.MathUtils.degToRad(ang[0] + (ang[1] - ang[0]) * d);
        const e = THREE.MathUtils.degToRad(el[0] + (el[1] - el[0]) * d);
        camera.position.set(poi.x + r * Math.cos(e) * Math.sin(a), poi.y + r * Math.sin(e), poi.z + r * Math.cos(e) * Math.cos(a));
        camera.lookAt(poi);
      };
    } });
}
```
- Page textures come from edit-storyboard: state N-1 (lines 1..N-1 written, line N scribbled) and state N (lines 1..N written). Proofread every earlier line in each new texture.
- A fresh camera journey for each chapter: small orbit around the line, ~45° tracking rotation, a crane from low angle to top-down, or a zoom-and-tilt that reveals the whole list. The mechanic stays the same; the journey changes.
- The notebook opening is a hinge: the cover is a box in a group whose origin sits on the spine, rotating about it, starting one second in, quick then smooth.
- Wind and paper rattle get their own sound event (`kind: "paper"` in `cue-times.js`).

## 6. The two old CSS-3D house recipes

- **Shot → card → wall** (house-motion.md): the footage stays in `#cam` (scale ~0.46, radius 54, white ring and deep shadow as 2D CSS on `#cam`). The tilted, drifting wall of portfolio videos behind it is a three.js scene: one plane per tile at a 22°→10° tilt, rows drifting ±400 px, `THREE.VideoTexture` only if HyperFrames' frame extraction covers it (untested), otherwise storyboard stills of each video. Put `#gl3d` under `#cam` for this cue with a z-index tween, or use stills on the wall.
- **3D folder**: a box group hinged at the front's bottom edge (rotation.x −24°), cards as thin boxes rising and fanning ±9°. Exit reverses it.

## Checking

- `snapshot --at <entrance peak>,<settle>,<last frame>`; then `--at <t>,0,<t>` to prove the scene is seek-stable (the two stills at t must match).
- Check that the hero is the brightest element, nothing is frozen, letters are crisp and no texture is missing (a black or white card face means a texture didn't load: is its path under `assets/storyboard/`?).
- Heavy scenes: lower geometry segments, `COUNT` and shadow map size before anything else. They are never rendered to their own clips.
