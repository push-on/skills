// The root timeline: every cue, the captions and the 3D canvas run on this one paused timeline.
import * as K from './assets/lib/three-kit.js';
// One import per cue module (cues/C07.js exports default (tl, cue, K) => {...}).
// import C07 from './cues/C07.js';

const tl = gsap.timeline({ paused: true, onUpdate: () => K.draw(tl.time()) });
window.__timelines = window.__timelines || {};
window.__timelines.main = tl;

K.init({ canvas: '#gl3d', width: 1920, height: 1080 });
K.ready(document.fonts.ready);

const cue = Object.fromEntries((window.CUE_TIMES?.cues || []).map((c) => [c.id, c]));

// Cues, in output-timeline order. Each one places its own tweens at cue.start + offsets.
// C07(tl, cue.C07, K);

Captions.build(tl, window.CAPS || [], {
  root: '#captions',
  cuts: window.CUTS || [],
  accent: {},                 // {groupIndex: "word"}: one accent word per line, from placement.md heroes
  // place: (g, i) => ({ left, top, width, align }),  measured off the face for each group
});

tl.set({}, {}, window.EDIT_END || 1);  // the timeline is exactly as long as the cut
K.draw(0);
