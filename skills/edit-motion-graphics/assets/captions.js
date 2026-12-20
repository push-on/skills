/* House word-by-word captions on the root timeline. Copy to hf/assets/lib/captions.js; load after gsap.
 *
 *   Captions.build(tl, window.CAPS, {
 *     root: "#captions",               // a full-frame .clip div that spans the whole edit
 *     cuts: window.CUTS,               // output times of the cuts (media.py aroll writes them)
 *     accent: {3: "money"},            // group index -> the one accent word in that group
 *     place: (g, i) => ({left: 1180, top: 300, align: "left"}),  // per group, measured off the face
 *     font: "HN", size: 110, bangla: false,
 *   });
 *
 * CAPS is Scribe `-s caps` output ([{t0, t1, lines: [[[word, onset], ...], ...]}]) wrapped as
 * `window.CAPS = [...]` by caps_js.py. Each word rises 0.55 em, blurs 6.7 px -> 0 and fades in over
 * 0.7 s on the house After Effects curve, starting 0.08 s before its onset. A group that does not end
 * on a cut leaves word by word (0.32 s, 0.03 s apart); one that ends on a cut goes with the cut.
 * Visibility is GSAP autoAlpha on the root timeline, so every seek shows the right state. */
(function () {
  const bez = (x1, y1, x2, y2) => (p) => {
    if (p <= 0 || p >= 1) return Math.max(0, Math.min(1, p));
    const c = (u, a, b) => 3 * (1 - u) * u * ((1 - u) * a + u * b) + u ** 3;
    let lo = 0, hi = 1;
    for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (c(m, x1, x2) < p) lo = m; else hi = m; }
    return c((lo + hi) / 2, y1, y2);
  };
  const aeOffset = bez(0.001, 0, 0.8, 1), aeSelect = bez(0, 0, 1, 0);
  const aeSoften = (w) => { const be = 0.55, r = 1 - w; if (r >= be) return w; const f = r / be; return 1 - be * f ** 3 * (3 - 2 * f); };
  const aeReveal = (p) => 1 - aeSoften(aeSelect(1 - aeOffset(p)));

  function build(tl, groups, o = {}) {
    const root = document.querySelector(o.root || "#captions");
    const size = o.size || 110, cuts = o.cuts || [], accent = o.accent || {};
    const font = o.font || (o.bangla ? "BN" : "HN");
    const place = o.place || (() => ({ left: 0, top: 820, width: 1920, align: "center" }));
    groups.forEach((g, gi) => {
      const p = place(g, gi);
      const box = document.createElement("div");
      box.className = "cap-group";
      box.setAttribute("data-layout-allow-overlap", "");  // a leaving group may overlap the next one
      Object.assign(box.style, {
        position: "absolute", left: (p.left || 0) + "px", top: (p.top || 0) + "px",
        width: p.width ? p.width + "px" : "auto", textAlign: p.align || "left",
        fontFamily: font, fontWeight: o.bangla ? 600 : 500, fontSize: size + "px",
        letterSpacing: o.bangla ? "0" : "-0.045em", lineHeight: 1.08, color: o.color || "#ebebeb",
      });
      const words = [];
      g.lines.forEach((line) => {
        const row = document.createElement("div");
        line.forEach(([w, onset], wi) => {
          const outer = document.createElement("span");
          outer.style.display = "inline-block";
          if (wi) outer.style.marginLeft = "0.25em";
          const inner = document.createElement("span");
          inner.textContent = w;
          if (accent[gi] && w.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "") === String(accent[gi]).toLowerCase()) {
            inner.className = "accent tb";  // textbreak.js draws .tb words in the house red glow
            inner.style.color = o.accentColor || "#ff3434";
          }
          outer.appendChild(inner);
          row.appendChild(outer);
          words.push([outer, onset]);
        });
        box.appendChild(row);
      });
      root.appendChild(box);
      gsap.set(box, { autoAlpha: 0 });
      tl.set(box, { autoAlpha: 1 }, Math.max(0, g.t0 - 0.08));
      words.forEach(([el, onset]) => {
        tl.fromTo(el, { opacity: 0, y: 0.55 * size, filter: "blur(6.7px)" },
          { opacity: 1, y: 0, filter: "blur(0px)", duration: 0.7, ease: aeReveal }, Math.max(0, onset - 0.08));
      });
      const onCut = cuts.some((c) => Math.abs(c - g.t1) < 0.05);
      if (onCut) {
        tl.set(box, { autoAlpha: 0 }, g.t1);
      } else {
        words.forEach(([el], i) => tl.to(el, { opacity: 0, y: 0.3 * size, filter: "blur(6px)", duration: 0.32, ease: "expo.in" }, g.t1 + 0.03 * i));
        tl.set(box, { autoAlpha: 0 }, g.t1 + 0.03 * words.length + 0.32);
      }
    });
  }

  window.Captions = { build, aeReveal };
})();
