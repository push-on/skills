/* Text Break — the WebGL title from 01 Assets/01 RAW/text-break, embedded per word.
   Same shaders, same settings, same 1232x693 design space and 2x mask; frozen at the settled frame
   (no light sweep). Changes for compositing over footage: the canvas has alpha (luminance-keyed,
   premultiplied, face always opaque), the font is passed in (HN Bold / Li Ador Bold), and Bangla is
   drawn as one shaped string instead of letter by letter. */
(() => {
  "use strict";
  const STYLE = {
    fontSize: 132, tracking: -6,
    ramp: { from: [289.6, 857.2], to: [794.5, 1236.4], startColor: [255, 26, 26], endColor: [174, 0, 0] },
    sweep: { center: [1028.5, 1023.1], angle: -89, width: 48.4, intensity: 0, edgeIntensity: 52.3, edgeThickness: 2.1, approach: 134 },
    glow: { radius: 263, exposure: 0.08 },
  };
  const W = 1232, H = 693, SCALE = 2;
  const CX = 604.3, BASE = 308 + STYLE.fontSize * 0.356;   // text centre x and baseline y in design space

  const SH = {
    vertex: `#version 300 es
    out vec2 uv;
    void main() { vec2 position = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); uv = position; gl_Position = vec4(position * 2.0 - 1.0, 0.0, 1.0); }`,
    bevel: `#version 300 es
    precision highp float;
    in vec2 uv; uniform sampler2D uMask; uniform float uThickness; out vec4 color;
    void main() {
      vec2 dp = 1.0 / vec2(1232.0, 693.0);
      float face = texture(uMask, uv).a;
      if (face <= 0.0) { color = vec4(0.0); return; }
      float side = 0.0; float caps = 0.0;
      for (int i = 0; i < 12; i++) {
        float t = (float(i) + 0.5) / 12.0;
        vec2 dx = vec2(t * uThickness * 2.6 * dp.x, 0.0);
        vec2 dy = vec2(0.0, (0.45 + t * uThickness * 1.15) * dp.y);
        side += 1.0 - texture(uMask, uv - dx).a;
        caps += 1.0 - min(texture(uMask, uv + dy).a, texture(uMask, uv - dy).a);
      }
      color = vec4(face, face * side / 12.0, face * caps / 12.0, 1.0);
    }`,
    blur: `#version 300 es
    precision highp float; precision highp sampler2D;
    in vec2 uv; uniform sampler2D uInput; uniform vec2 uStep; out vec4 color;
    void main() {
      vec4 sum = vec4(0.0); float total = 0.0;
      for (int k = -6; k <= 6; k++) { float j = float(k); float weight = exp(-0.125 * j * j); sum += weight * texture(uInput, uv + j * uStep); total += weight; }
      color = sum / total;
    }`,
    finish: `#version 300 es
    precision highp float; precision highp sampler2D;
    in vec2 uv;
    uniform sampler2D uLayers[9];
    uniform vec2 uRampFrom, uRampTo, uCenter;
    uniform vec3 uStart, uEnd;
    uniform float uAngle, uWidth, uSweep, uEdge, uExposure;
    out vec4 color;
    void main() {
      vec2 st = vec2(uv.x, 1.0 - uv.y);
      vec2 point = (st * vec2(1232.0, 693.0) - vec2(605.0, 308.0)) / 1.25 + vec2(540.0, 1023.1);
      vec2 ramp = uRampTo - uRampFrom;
      float t = clamp(dot(point - uRampFrom, ramp) / max(dot(ramp,ramp), 0.001), 0.0, 1.0);
      vec3 pigment = mix(uStart, uEnd, t);
      vec2 direction = vec2(cos(uAngle), sin(uAngle));
      float phase = dot(point - uCenter, direction) / max(0.01, uWidth);
      float light = exp(-0.565 * phase * phase);
      vec3 s0 = texture(uLayers[0], st).rgb; vec3 s1 = texture(uLayers[1], st).rgb; vec3 s2 = texture(uLayers[2], st).rgb;
      vec3 s3 = texture(uLayers[3], st).rgb; vec3 s4 = texture(uLayers[4], st).rgb; vec3 s5 = texture(uLayers[5], st).rgb;
      vec3 s6 = texture(uLayers[6], st).rgb; vec3 s7 = texture(uLayers[7], st).rgb; vec3 s8 = texture(uLayers[8], st).rgb;
      float capMix = smoothstep(0.04, 0.24, s1.b) * (1.0 - smoothstep(0.06, 0.35, s1.g));
      float face = mix(mix(s0.r, s1.r, 0.36), clamp(1.2 * s1.r - 0.09, 0.0, 1.0), capMix);
      float side = mix(s0.g, s1.g, 0.46);
      float caps = 0.52 * s0.b * (1.0 - s0.b) + 0.18 * s1.b;
      float edge = uEdge * light * (side + caps * capMix);
      vec3 base = min(vec3(face), pigment * face + edge + uSweep * light * face);
      float energy = dot(vec4(s1.r, s2.r, s3.r, s4.r), vec4(1.25, 0.56, 2.22, 1.88)) + dot(vec4(s5.r, s6.r, s7.r, s8.r), vec4(0.86, 2.49, 2.55, 0.018));
      float redGlow = 0.347 * (1.0 - exp(-energy * pigment.r * 1.04));
      float softGlow = dot(vec4(s5.r, s6.r, s7.r, s8.r), vec4(0.02, 0.27, 1.44, 0.055));
      float edgeGlow = dot(vec4(s2.g, s3.g, s4.g, s5.g), vec4(0.197, 0.305, 0.86, 0.091)) + 0.133 * s6.g + 1.55 * s7.g + 0.04 * s2.b + 0.147 * s3.b + 0.395 * s8.b;
      vec2 spill = (pigment.gb + 0.07) * softGlow + uEdge * light * edgeGlow;
      vec3 bloom = uExposure * vec3(redGlow, spill);
      vec3 result = 1.0 - (1.0 - base) * (1.0 - clamp(bloom, 0.0, 1.0));
      float noise = fract(52.982 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5;
      result += (1.6 / 255.0) * noise * smoothstep(0.0, 0.018, result.r);
      /* over footage: what the original showed over black becomes light with matching alpha; letters stay solid */
      float a = clamp(max(max(result.r, result.g), result.b), 0.0, 1.0);
      a = max(a, clamp(s0.r, 0.0, 1.0));
      color = vec4(min(max(result, 0.0), vec3(a)), a);
    }`,
  };

  function drawType(text, family, shaped) {
    const mask = document.createElement("canvas");
    mask.width = W * SCALE; mask.height = H * SCALE;
    const c = mask.getContext("2d");
    c.font = "700 " + (STYLE.fontSize * SCALE) + "px " + family;
    c.textRendering = "geometricPrecision";
    c.fillStyle = "white";
    c.translate(CX * SCALE, 308 * SCALE);
    const y = STYLE.fontSize * 0.356 * SCALE;
    if (shaped) {   /* Bangla: one shaped run, so conjuncts and vowel signs join */
      const w = c.measureText(text).width;
      const fit = Math.min(1, (W - 80) * SCALE / Math.max(1, w));
      c.scale(fit, fit); c.fillText(text, -w / 2, y);
    } else {        /* Latin: letter by letter with the title's tracking, as in the original */
      c.fontKerning = "none";
      const letters = Array.from(text);
      const adv = letters.map(ch => c.measureText(ch).width + STYLE.tracking * SCALE);
      const width = adv.reduce((a, b) => a + b, 0) - STYLE.tracking * SCALE;
      const fit = Math.min(1, (W - 80) * SCALE / Math.max(1, width));
      c.scale(fit, fit);
      let x = -width / 2;
      letters.forEach((ch, i) => { c.fillText(ch, x, y); x += adv[i]; });
    }
    return mask;
  }

  function render(canvas, text, family, shaped) {
    const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: true, antialias: false, depth: false, stencil: false, preserveDrawingBuffer: true });
    if (!gl) throw new Error("WebGL 2 unavailable");
    const hdr = !!gl.getExtension("EXT_color_buffer_float");
    const U = (p, n) => gl.getUniformLocation(p, n);
    const compile = (type, code) => { const s = gl.createShader(type); gl.shaderSource(s, code); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    const vertex = compile(gl.VERTEX_SHADER, SH.vertex);
    const link = code => { const p = gl.createProgram(), f = compile(gl.FRAGMENT_SHADER, code); gl.attachShader(p, vertex); gl.attachShader(p, f); gl.linkProgram(p); gl.deleteShader(f); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); return p; };
    const bevel = link(SH.bevel), blur = link(SH.blur), finish = link(SH.finish);
    gl.bindVertexArray(gl.createVertexArray());
    const texture = (w, h, pixels) => {
      const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      if (pixels) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, pixels); else gl.texStorage2D(gl.TEXTURE_2D, 1, hdr ? gl.RGBA16F : gl.RGBA8, w, h);
      return { w, h, tex };
    };
    const fb = gl.createFramebuffer();
    const pass = (program, input, w, h) => {
      const out = texture(w, h);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, out.tex, 0);
      gl.viewport(0, 0, w, h); gl.useProgram(program); gl.bindTexture(gl.TEXTURE_2D, input.tex); gl.drawArrays(gl.TRIANGLES, 0, 3);
      return out;
    };
    const mask = texture(W * SCALE, H * SCALE, drawType(text, family, shaped));
    gl.useProgram(bevel); gl.uniform1f(U(bevel, "uThickness"), STYLE.sweep.edgeThickness);
    const layers = [pass(bevel, mask, mask.w, mask.h)];
    gl.deleteTexture(mask.tex);
    gl.useProgram(blur);
    const step = U(blur, "uStep"), radius = STYLE.glow.radius / 263;
    for (let i = 1; i < 9; i++) {
      const prev = layers[i - 1], w = Math.ceil(prev.w / 2), h = Math.ceil(prev.h / 2);
      gl.uniform2f(step, radius / prev.w, 0); const row = pass(blur, prev, w, prev.h);
      gl.uniform2f(step, 0, radius / prev.h); layers.push(pass(blur, row, w, h)); gl.deleteTexture(row.tex);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(fb);
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.useProgram(finish);
    layers.forEach(({ tex }, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tex); });
    const L = n => U(finish, n), { ramp, sweep, glow } = STYLE;
    gl.uniform1iv(L("uLayers[0]"), Int32Array.from(layers, (_, i) => i));
    gl.uniform2fv(L("uRampFrom"), ramp.from); gl.uniform2fv(L("uRampTo"), ramp.to);
    gl.uniform3fv(L("uStart"), ramp.startColor.map(v => v / 255)); gl.uniform3fv(L("uEnd"), ramp.endColor.map(v => v / 255));
    gl.uniform1f(L("uAngle"), sweep.angle * Math.PI / 180); gl.uniform1f(L("uWidth"), sweep.width);
    gl.uniform1f(L("uSweep"), sweep.intensity / 100); gl.uniform1f(L("uEdge"), sweep.edgeIntensity / 52.3);
    gl.uniform1f(L("uExposure"), glow.radius > 0 ? glow.exposure / 0.08 : 0);
    gl.uniform2f(L("uCenter"), sweep.center[0], sweep.center[1]);   /* settled light, progress = 1: no sweep */
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.finish();
    layers.forEach(({ tex }) => gl.deleteTexture(tex));
  }

  /* one canvas per .tb word, sized so the design-space 132 px type lands at the word's CSS size and baseline */
  function mount(tb) {
    const cs = getComputedStyle(tb);
    const fs = parseFloat(cs.fontSize);
    const shaped = /BN/.test(cs.fontFamily);
    const family = shaped ? '"BN"' : '"HN"';
    const m = document.createElement("canvas").getContext("2d");
    m.font = "700 " + fs + "px " + family;
    const mt = m.measureText("Hগ");
    const asc = mt.fontBoundingBoxAscent, desc = mt.fontBoundingBoxDescent;
    const lh = cs.lineHeight === "normal" ? asc + desc : parseFloat(cs.lineHeight);
    const baseline = (lh - asc - desc) / 2 + asc;
    const k = fs / (STYLE.fontSize * 1920 / W);
    const cw = Math.round(1920 * k), ch = Math.round(1080 * k);
    const cv = document.createElement("canvas");
    cv.className = "tbc"; cv.width = cw * 2; cv.height = ch * 2;
    cv.style.width = cw + "px"; cv.style.height = ch + "px";
    cv.style.left = "calc(50% - " + (cw * CX / W).toFixed(1) + "px)";
    cv.style.top = (baseline - ch * BASE / H).toFixed(1) + "px";
    render(cv, tb.textContent, family, shaped);
    /* bake to an image and drop the GL context: the page keeps no live WebGL, so motion blur keeps its normal path */
    const img = new Image();
    img.className = "tbc"; img.alt = "";
    ["width", "height", "left", "top"].forEach(k2 => { img.style[k2] = cv.style[k2]; });
    img.src = cv.toDataURL("image/png");
    const lose = cv.getContext("webgl2").getExtension("WEBGL_lose_context"); if (lose) lose.loseContext();
    tb.appendChild(img);
    tb.classList.add("tbOn");
    return img.decode().catch(() => {});
  }

  window.TextBreak = { mountAll(list) { const done = []; list.forEach(tb => { try { done.push(mount(tb)); } catch (e) { console.error("textbreak", e); } }); return Promise.all(done).then(() => done.length); } };
})();
