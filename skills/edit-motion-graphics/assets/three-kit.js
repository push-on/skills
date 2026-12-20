// three-kit.js: one WebGL renderer for every 3D cue in the HyperFrames page.
//
// Copy to hf/assets/lib/three-kit.js. Needs an import map for "three" and "three/addons/" (see
// hyperframes-project.md). Every 3D cue is a scene with a time range; one full-frame canvas
// (#gl3d) draws whichever scenes are live at the current time, so there is one WebGL context
// for the whole edit and nothing is rendered to its own file.
//
// Rules the render depends on:
// - draw only from the timeline (the root timeline's onUpdate calls draw(t)); no render loop,
//   no clocks, no Math.random (use rand(key));
// - every texture, model, font and environment goes through ready(), which feeds
//   window.__hf.buildReady, so no frame is captured before it has loaded;
// - each scene's update(lt) is a pure function of time: the same time always gives the same frame.

import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

export { THREE };

const pending = [];
const scenes = [];
let renderer = null, W = 1920, H = 1080, lastT = 0, isReady = false;

export function init({ canvas = '#gl3d', width = 1920, height = 1080 } = {}) {
  W = width; H = height;
  const el = typeof canvas === 'string' ? document.querySelector(canvas) : canvas;
  renderer = new THREE.WebGLRenderer({ canvas: el, antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(W, H, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.autoClear = false;
  renderer.setClearColor(0x000000, 0);
  return renderer;
}

// Hold the render until p settles. Returns p.
export function ready(p) {
  pending.push(p);
  const n = pending.length;
  window.__hf = window.__hf || {};
  window.__hf.buildReady = Promise.all(pending).then(async () => {
    if (n !== pending.length) return;  // a later ready() call owns the final setup
    for (const s of scenes) await renderer.compileAsync(s.scene, s.camera);
    for (const s of scenes) { s.update(0, s.start); renderer.render(s.scene, s.camera); } // first draw is the slow one
    renderer.clear();
    isReady = true;
    draw(lastT);
  });
  return p;
}

// Texture from a project path (e.g. 'assets/storyboard/C07/card_a.png'). Usable at once; fills on load.
export function tex(path, { srgb = true } = {}) {
  const t = new THREE.Texture();
  ready(new THREE.TextureLoader().loadAsync(path).then((img) => {
    t.image = img.image;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.anisotropy = 8;
    t.needsUpdate = true;
  }));
  return t;
}

// GLB model: returns a Group at once; the model is added to it on load.
export function glb(path) {
  const g = new THREE.Group();
  ready(new GLTFLoader().loadAsync(path).then((m) => {
    m.scene.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    g.add(m.scene);
  }));
  return g;
}

// Canvas texture for text or UI drawn in 2D (fonts must be declared with @font-face in the page).
export function canvasTex(w, h, paint, fonts = []) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const redraw = (...args) => { const ctx = c.getContext('2d'); ctx.clearRect(0, 0, w, h); paint(ctx, ...args); t.needsUpdate = true; };
  ready(Promise.all(fonts.map((f) => document.fonts.load(f))).then(() => redraw()));
  return { texture: t, redraw };
}

// Offline studio light: environment map from RoomEnvironment (no network), soft key with shadow.
export function studio(scene, { intensity = 1.6, ambient = 0.2, key = [-3, 4, 5] } = {}) {
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  pm.dispose();
  scene.add(new THREE.AmbientLight(0xffffff, ambient));
  const d = new THREE.DirectionalLight(0xffffff, intensity);
  d.position.set(...key); d.castShadow = true; d.shadow.mapSize.set(2048, 2048);
  scene.add(d);
  return d;
}

// Register a 3D cue. setup({scene, camera}) builds it and returns update(lt, t), lt = seconds since `start`.
// windows: optional [[t0, t1], ...] (absolute seconds) when one scene shows several times, e.g. a chapter
// board that returns at every chapter; lt keeps counting from `start`, so state carries over.
export function scene({ start, end, windows = null, fov = 30, near = 0.1, far = 200, background = null, setup }) {
  if (!renderer) throw new Error('three-kit: call init() first');
  const s = new THREE.Scene();
  if (background) s.background = new THREE.Color(background);
  const camera = new THREE.PerspectiveCamera(fov, W / H, near, far);
  const update = setup({ scene: s, camera }) || (() => {});
  scenes.push({ start, end, windows: windows || [[start, end]], scene: s, camera, update });
  ready(Promise.resolve());  // a scene with no assets still gets compiled and warmed
}

// Called from the root timeline's onUpdate with the timeline time.
export function draw(t) {
  lastT = t;
  if (!renderer || !isReady) return;
  renderer.clear();
  for (const s of scenes) {
    if (!s.windows.some(([a, b]) => t >= a && t < b)) continue;
    s.update(t - s.start, t);
    renderer.clearDepth();
    renderer.render(s.scene, s.camera);
  }
}

// ---- time helpers (pure functions of time) ----

const clamp01 = (x) => Math.min(1, Math.max(0, x));

// 0→1 between a and b seconds with a GSAP ease name or function. Default: fast attack, smooth settle.
export function seg(t, a, b, ease = 'expo.out') {
  const e = typeof ease === 'function' ? ease : gsap.parseEase(ease);
  return e(clamp01((t - a) / (b - a)));
}

// Damped spring 0→1 starting at t0 (seconds). stiffness 220 / damping 18 is the bouncy default.
export function spring(t, t0 = 0, { stiffness = 220, damping = 18, mass = 1 } = {}) {
  const x = t - t0;
  if (x <= 0) return 0;
  const w = Math.sqrt(stiffness / mass), z = damping / (2 * Math.sqrt(stiffness * mass));
  if (z < 1) {
    const wd = w * Math.sqrt(1 - z * z);
    return 1 - Math.exp(-z * w * x) * (Math.cos(wd * x) + (z * w / wd) * Math.sin(wd * x));
  }
  return 1 - Math.exp(-w * x) * (1 + w * x);
}

// Seeded random in [0,1) from any key: same key, same number, every render.
export function rand(key) {
  let h = 2166136261;
  for (const ch of String(key)) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); }
  h += 0x6d2b79f5; h = Math.imul(h ^ (h >>> 15), h | 1); h ^= h + Math.imul(h ^ (h >>> 7), h | 61);
  return ((h ^ (h >>> 14)) >>> 0) / 4294967296;
}

// Width and height of a plane that fills the frame at depth z (camera on +z looking at the origin).
export function fill(camZ, z, fovDeg, aspect = W / H, headroom = 1.15) {
  const h = 2 * (camZ - z) * Math.tan(THREE.MathUtils.degToRad(fovDeg / 2)) * headroom;
  return [h * aspect, h];
}
