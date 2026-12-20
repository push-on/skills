# /// script
# requires-python = ">=3.11,<3.15"
# dependencies = ["playwright>=1.55,<2", "pymupdf>=1.25,<2"]
# ///
"""Offline source capture and frame-accurate article inserts. Run with uv run highlight.py --help."""

import argparse
import base64
import hashlib
import json
import math
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from urllib.parse import unquote, urlparse

import editor
from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
MODES = ("panel", "lift", "strip")


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(f):
    with f.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, obj):
    path.write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def normalize(text):
    return " ".join(text.split())


def bounds(rects):
    x = min(r[0] for r in rects)
    y = min(r[1] for r in rects)
    return [x, y, max(r[0] + r[2] for r in rects) - x, max(r[1] + r[3] for r in rects) - y]


def same_row(a, b):
    return abs((a[1] + a[3] / 2) - (b[1] + b[3] / 2)) < 0.41 * min(a[3], b[3])


def rows(rects):
    result = []
    for r in sorted(rects, key=lambda x: (x[1] + x[3] * 0.5, x[0])):
        if result and same_row(result[-1], r):
            result[-1] = bounds([result[-1], r])
        else:
            result.append(r)
    return result


def fit(area, size, mx, my):
    x, y, w, h = area
    l = max(0, x - mx)
    t = max(0, y - my)
    return [l, t, min(x + w + mx, size[0]) - l, min(y + h + my, size[1]) - t]


def valid_rect(r, size):
    return (
        len(r) == 4
        and all(isinstance(v, (int, float)) and math.isfinite(v) for v in r)
        and min(r[:2]) >= 0
        and min(r[2:]) > 0
        and all(r[i] + r[i + 2] <= size[i] + 0.01 for i in (0, 1))
    )


def contains(r, s):
    return all(r[i] <= s[i] + 0.01 and r[i] + r[i + 2] >= s[i] + s[i + 2] - 0.01 for i in (0, 1))


def installed_browser():
    if os.environ.get("ARTICLE_CHROME"):
        b = Path(os.environ["ARTICLE_CHROME"])
        check(b.is_file(), "ARTICLE_CHROME must name a Chromium executable.")
        return str(b)

    def version(p):
        return tuple(map(int, re.findall(r"\d+", str(p.relative_to(cache)))))

    cache = Path.home() / ".cache" / "hyperframes" / "chrome"
    for name in ("chrome-headless-shell.exe", "chrome-headless-shell"):
        choices = sorted((p for p in cache.rglob(name) if p.is_file()), key=version, reverse=True)
        if choices:
            return str(choices[0])
    return None


@contextmanager
def engine():
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(
                executable_path=installed_browser(),
                headless=True,
                args=["--disable-background-networking", "--disable-extensions", "--disable-sync"],
            )
        except BrowserError as exc:
            raise ValueError(
                "Set ARTICLE_CHROME to a local Chromium executable or run the 'browser-install' command. "
                + str(exc)[:240]
            ) from exc
        try:
            yield browser
        finally:
            browser.close()


def html_source(f, opts):
    with engine() as b:
        ctx = b.new_context(
            viewport={"width": 1280, "height": 720},
            device_scale_factor=opts.density,
            service_workers="block",
            accept_downloads=False,
            reduced_motion="reduce",
        )
        skipped = set()

        def local(route):
            u = urlparse(route.request.url)
            if u.scheme == "https" and u.netloc == "source.invalid" and route.request.method == "GET":
                try:
                    dest = (f.parent / unquote(u.path).lstrip("/")).resolve()
                    suffix = dest.suffix.lower()
                    allowed = {
                        ".woff",
                        ".woff2",
                        ".ttf",
                        ".otf",
                        ".css",
                        ".jpg",
                        ".jpeg",
                        ".png",
                        ".webp",
                        ".avif",
                        ".gif",
                        ".svg",
                    }
                    if (
                        dest.is_relative_to(f.parent)
                        and dest.is_file()
                        and (
                            (dest == f and route.request.resource_type == "document")
                            or suffix in allowed
                        )
                    ):
                        ctype = mimetypes.guess_type(dest.name)[0] or "application/octet-stream"
                        if dest == f:
                            ctype = "text/html; charset=utf-8"
                        headers = {
                            "Content-Security-Policy": "default-src 'none'; script-src 'none'; style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data:; base-uri 'none'; form-action 'none'"
                        }
                        route.fulfill(path=str(dest), content_type=ctype, headers=headers)
                        return
                except (ValueError, OSError):
                    pass
            skipped.add(u.netloc or "other")
            route.abort()

        ctx.route("**/*", local)
        page = ctx.new_page()
        page.on(
            "console",
            lambda m: (
                skipped.add("blocked page resource")
                if "Content Security Policy" in m.text
                and any(k in m.text.lower() for k in ("image", "stylesheet", "font"))
                else None
            ),
        )
        page.set_default_timeout(15000)
        from urllib.parse import quote

        page.goto("https://source.invalid/" + quote(f.name), wait_until="load")
        # Keep the policy strict while avoiding unrelated CSP reports for remote media
        # being attributed to the style insertion by Playwright.
        page.evaluate("""async () => {
          const s=document.createElement('style');
          s.textContent='*{animation:none!important;transition:none!important;scroll-behavior:auto!important}';
          document.head.appendChild(s);
          await document.fonts.ready;
          await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
        }""")
        if getattr(opts, "extract", False):
            return page.evaluate(
                """selector=>{
                const nodes=[...document.querySelectorAll("h1,h2,h3,h4,h5,h6,p,li,blockquote,td,figcaption,dd,dt,pre,article,section,div,body")], rows=[];
                let heading="";
                for(const el of nodes){
                  if(!el.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))continue;
                  const text=el.innerText?.trim().replace(/\\s+/g," ");
                  if(!text)continue;
                  if(/^H[1-6]$/.test(el.tagName))heading=text;
                  if(!el.closest(selector)||el.querySelector("h1,h2,h3,h4,h5,h6,p,li,blockquote,td,figcaption,dd,dt,pre,article,section,div"))continue;
                  const tag=el.tagName.toLowerCase(), index=[...document.querySelectorAll(tag)].indexOf(el);
                  const key=el.id?"#"+CSS.escape(el.id):tag;
                  rows.push({text,section:heading,selector:key});
                }return rows
            }""",
                opts.selector,
            )
        measured = page.evaluate(
            (HERE / "measure.js").read_text(encoding="utf-8-sig"),
            {
                "selector": opts.selector,
                "quote": opts.quote,
                "occurrence": opts.occurrence,
                "marks": getattr(opts, "selections", []),
            },
        )
        check(
            normalize(measured["matched"]) == normalize(opts.quote),
            "Line breaks changed the selected text. Verify the exact passage or use manual boxes.",
        )
        image = page.screenshot(type="png", animations="disabled", caret="hide")
        meta = {k: measured[k] for k in ("title", "hits", "scroll", "viewport")}
        opts.measured = [rows(rs) for rs in measured["runs"]]
        missing = page.evaluate("""()=>Array.from(document.images).filter(el=>{
          const r=el.getBoundingClientRect();
          return !el.naturalWidth && r.width>2 && r.height>2 && r.bottom>0 && r.right>0 && r.top<innerHeight && r.left<innerWidth
        }).map(el=>{const r=el.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})""")
        if missing:
            editor.warn(
                "Unloaded image in the captured viewport. Check every visible crop or resupply a complete capture."
            )
        meta.update(
            selector=opts.selector, blocked_request_hosts=sorted(skipped), unloaded_images=missing
        )
        if skipped:
            print(
                "WARNING: external or absent resources were blocked. Compare layout, fonts and content with the source before use.",
                file=sys.stderr,
            )
        return image, measured["viewport"], rows(measured["rects"]), measured["paragraph"], meta


def merge_runs(parts):
    # Some PDF text layers store every word on a separate "line".
    # Only bridge short space-sized gaps on the same physical baseline.
    joined = []
    for r in parts:
        prior = joined[-1] if joined else None
        if (
            prior
            and same_row(r, prior)
            and -0.25 * prior[3] <= r[0] - prior[0] - prior[2] <= 1.4 * prior[3]
        ):
            joined[-1] = bounds([prior, r])
        else:
            joined.append(r)
    return joined


def pdf_source(f, opts):
    import pymupdf

    check(opts.page is not None, "Specify --page, counted from 1.")
    with pymupdf.open(f) as doc:
        check(not doc.needs_pass, "Use an authorized, accessible PDF.")
        check(1 <= opts.page <= len(doc), "Check the PDF page number.")
        page = doc[opts.page - 1]
        check(
            not any(a.type[0] == pymupdf.PDF_ANNOT_REDACT for a in page.annots()),
            "Pending redactions detected. Use an approved, flattened image of the visible page.",
        )
        check(not page.rotation, "Rotated PDF. Use a correctly oriented screenshot with manual boxes.")
        content = page.get_text(
            "rawdict", flags=pymupdf.TEXTFLAGS_RAWDICT & ~pymupdf.TEXT_PRESERVE_IMAGES
        )
        hits = []
        for block in content["blocks"]:
            lines = block.get("lines", [])
            chars = []
            allrows = []
            for ln, line in enumerate(lines):
                x, y, r, b = line["bbox"]
                allrows.append([x, y, r - x, b - y])
                for span in line["spans"]:
                    for c in span["chars"]:
                        x, y, r, b = c["bbox"]
                        for ch in c["c"]:
                            if ch.isspace():
                                if chars and chars[-1][0] != " ":
                                    chars.append((" ", ln, None))
                            else:
                                chars.append((ch, ln, [x, y, r - x, b - y]))
                if chars and chars[-1][0] != " ":
                    chars.append((" ", ln, None))
            text = "".join(c[0] for c in chars)
            needle = normalize(opts.quote)
            for m in re.finditer(re.escape(needle), text):
                groups = {}
                for _, ln, r in chars[m.start() : m.end()]:
                    if r:
                        groups.setdefault(ln, []).append(r)
                hits.append(
                    (
                        [bounds(g) for g in groups.values()],
                        allrows,
                        [lines[j]["dir"] for j in groups],
                        chars[m.start() : m.end()],
                    )
                )
        check(
            hits,
            "No exact PDF text match in a single text block. Check punctuation, page, ligatures and hyphenation or mark a raster manually.",
        )
        check(
            len(hits) == 1 or opts.occurrence, "Several PDF matches. Give --occurrence, counted from 1."
        )
        check((opts.occurrence or 1) <= len(hits), "Occurrence exceeds the matches on that page.")
        rects, allrows, directions, captured = hits[(opts.occurrence or 1) - 1]
        opts.measured = []
        for mark in getattr(opts, "selections", []):
            pos = editor.occurrences(normalize(opts.quote), mark["phrase"])[mark.get("n", 1) - 1]
            segments = {}
            for _, ln, r in captured[pos : pos + len(mark["phrase"])]:
                if r:
                    segments.setdefault(ln, []).append(r)
            opts.measured.append(merge_runs([bounds(part) for part in segments.values()]))
        check(all(d[0] > 0.999 for d in directions), "Use manual boxes for rotated type.")
        rects = merge_runs(rects)
        scanned = any(
            pymupdf.Rect(d["bbox"]).get_area() > 0.6 * page.rect.get_area()
            for d in page.get_image_info()
        )
        if scanned:
            editor.warn(
                "Image-backed PDF. Its text layer may be displaced. Verify the scanned line visually and correct the boxes before delivery."
            )
        size = [page.rect.width, page.rect.height]
        check(max(size) * opts.density <= 10000, "Lower --density for this large PDF.")
        pix = page.get_pixmap(
            matrix=pymupdf.Matrix(opts.density, opts.density), alpha=False, annots=True
        )
        return (
            pix.tobytes("png"),
            size,
            rects,
            allrows,
            {"page": opts.page, "hits": len(hits), "annotations": True, "scan_check": scanned},
        )


def prepare(opts):
    f = opts.source.resolve()
    check(f.is_file(), "Source file is missing.")
    check(0 < len(normalize(opts.quote)) <= 1600, "Give an exact short quote.")
    check(opts.credit.strip(), "Give a legible credit.")
    check(opts.occurrence is None or opts.occurrence > 0, "Occurrence starts at 1.")
    check(not opts.folder.exists(), "Choose a new shot folder. Existing work is preserved.")
    ext = f.suffix.lower()
    check(opts.page is None or ext == ".pdf", "Use --page only with PDFs.")
    check(opts.selector == "body" or ext in (".html", ".htm"), "Use --selector only with HTML.")
    check(
        not opts.occurrence or ext not in (".png", ".jpg", ".jpeg"),
        "Image boxes are manual. Omit --occurrence.",
    )
    if ext in (".html", ".htm"):
        data, size, rects, paragraph, meta = html_source(f, opts)
        pic = "source.png"
    elif ext == ".pdf":
        data, size, rects, paragraph, meta = pdf_source(f, opts)
        pic = "source.png"
    elif ext in (".png", ".jpg", ".jpeg"):
        check(
            opts.units and opts.rect and opts.lines,
            "For an image, supply --units W H, --rect X Y W H per line and --lines X Y W H for the full excerpt.",
        )
        data, size, rects, paragraph = f.read_bytes(), opts.units, opts.rect, []
        meta = {"manual": True}
        pic = "source" + ext
    else:
        raise ValueError("Use a local HTML, PDF, PNG or JPEG source.")
    check(
        ext in (".png", ".jpg", ".jpeg") or not (opts.rect or opts.units),
        "Use manual --rect and --units only with image inputs.",
    )
    check(
        rects and all(valid_rect(r, size) for r in rects),
        "Passage exceeds the frame. Use a smaller selection or capture a different section.",
    )
    if opts.lines:
        lines = opts.lines
    else:
        covered = [r for r in paragraph if any(same_row(r, t) for t in rects)]
        box = bounds(covered + rects)
        em = min(r[3] for r in rects)
        lines = fit(box, size, min(14, em * 0.46), em * 0.10)
    n = len(rects)
    cues = (
        opts.cues
        if opts.cues
        else [round((0.44 if opts.mode == "strip" else 1.16) + 0.31 * i, 4) for i in range(n)]
    )
    duration = (
        opts.duration
        if opts.duration is not None
        else max(5.5 if opts.mode == "lift" else 3.6, max(cues) + 2.4)
    )
    cfg = {
        "schema": 1,
        "image": pic,
        "units": size,
        "rects": rects,
        "lines": lines,
        "start": opts.start,
        "focus": opts.focus,
        "source": dict(
            file=f.name,
            locator=opts.locator or f.name,
            quote=opts.quote,
            occurrence=opts.occurrence or 1,
            sha256=digest(f),
            **meta,
        ),
        "image_sha256": hashlib.sha256(data).hexdigest(),
        "mode": opts.mode,
        "credit": opts.credit.strip(),
        "duration": duration,
        "fps": opts.fps,
        "cues": cues,
        "sweep": 0.57,
        "lift_at": opts.lift_at if opts.lift_at is not None else max(2.05, max(cues) + 0.64),
        "lift_duration": 0.68,
        "move_start": 0.10,
        "move_duration": 1.75,
        "ink": "#064945" if opts.dark else "#70F4E2",
        "dark": opts.dark,
        "edge": "#48F4E1",
        "font": "Helvetica Neue, Helvetica, Arial, sans-serif",
        "background": "grid",
        "bg_offset": 0,
        "direction": "ltr",
        "host_space": opts.host_space,
    }
    if ext in (".html", ".htm", ".pdf"):
        cfg["source"]["quote_rects"] = rects
        if not opts.lines and len(rects) == 1 and not meta.get("scan_check"):
            r = rects[0]
            cfg["quote_crop"] = fit(r, size, r[3] * 0.082, r[3] * 0.085)
    if meta.get("scan_check"):
        opts.notes["checks"].append("Scan detected. Compare marks with the printed glyphs.")
    if meta.get("unloaded_images"):
        opts.notes["checks"].append(
            "Visible external media was blocked. Reframe or supply a complete capture."
        )
    editor.finish(opts, cfg, getattr(opts, "measured", []))
    if (
        cfg.get("brand", {}).get("layout") == "page"
        and opts.mode == "panel"
        and not opts.masthead
        and not opts.focus
        and opts.notes["intent"] == "headline"
        and ext in (".html", ".htm")
    ) and opts.selector.lower() in ("h1", "h2", "h3"):
        cfg["start"] = opts.start or [0, 0, *size]
        cfg["focus"] = fit(cfg["lines"], size, 9, 1)
    validate(cfg)
    opts.folder.mkdir(parents=True)
    (opts.folder / pic).write_bytes(data)
    editor.install_plate(opts, cfg, opts.folder, digest)
    write_json(opts.folder / "shot.json", cfg)
    print(
        f"{opts.folder / 'shot.json'} | {len(cfg['rects'])} mark(s) | {opts.mode} | {cfg['duration']}s"
    )


def validate(c):
    check(c["schema"] == 1 and c["mode"] in MODES, "Unknown schema or mode.")
    u = c["units"]
    check(
        len(u) == 2 and all(isinstance(v, (float, int)) and math.isfinite(v) and v > 0 for v in u),
        "Invalid page units.",
    )
    check(0 < len(c["rects"]) == len(c["cues"]), "Give one cue in seconds per highlight rectangle.")
    for r in c["rects"]:
        check(
            valid_rect(r, u) and contains(c["lines"], r),
            "Each mark must be inside the excerpt and source image.",
        )
    check(valid_rect(c["lines"], u), "Excerpt exceeds the image.")
    if c.get("start") is not None:
        check(valid_rect(c["start"], u), "Opening crop must fit the source.")
    if c.get("focus") is not None:
        check(
            valid_rect(c["focus"], u) and contains(c["focus"], c["lines"]),
            "Focus must contain the entire excerpt.",
        )
    fps = Fraction(str(c["fps"]))
    check(1 <= fps <= 120, "Use a valid frame rate, e.g. 30000/1001.")
    d = c["duration"]
    check(0.5 <= d <= 120, "Clip length must be 0.5–120 seconds.")
    check(
        c["cues"] == sorted(c["cues"]) and c["cues"][0] >= 0,
        "Give nonnegative cue times in reading order.",
    )
    check(
        c["sweep"] > 0 and c["move_start"] >= 0 and c["move_duration"] > 0,
        "Check movement and sweep timings.",
    )
    end = c["cues"][-1] + c["sweep"]
    if c["mode"] == "lift":
        check(c["lift_at"] >= 0 and c["lift_duration"] > 0, "Check lift timing.")
        end = max(end, c["lift_at"] + c["lift_duration"])
    check(
        end <= d - 1 / float(fps),
        "The last motion needs more time. Extend the shot or move the cues earlier.",
    )
    if d - end < 0.75:
        print("WARNING: less than 0.75 s after the last highlight or lift.", file=sys.stderr)
    if c.get("host_space"):
        check(c["mode"] != "strip", "Use a panel or lift when reserving space for the presenter.")
    if c["mode"] == "strip":
        check(
            not (c.get("start") or c.get("focus")),
            "Strip uses --lines for framing. Omit --start and --focus.",
        )
    check(
        c["direction"] in ("ltr", "rtl") and c["background"] in ("grid", "brand", "transparent"),
        "Check direction and background.",
    )
    check(
        c["credit"].strip() and c["source"]["quote"].strip(), "Keep the exact quote and source credit."
    )
    check(all(re.fullmatch(r"#[0-9a-fA-F]{6}", c[k]) for k in ("ink", "edge")), "Colors use #RRGGBB.")
    if c.get("brand"):
        editor.validate_profile(c["brand"])
    return fps


def render(args):
    manifest = args.manifest.resolve()
    c = json.loads(manifest.read_text(encoding="utf-8-sig"))
    fps = validate(c)
    if c.get("second"):
        secondary = c["second"]
        check(
            validate(secondary) == fps and secondary["duration"] == c["duration"],
            "The two excerpts must share one timebase.",
        )
        check(
            secondary["credit"] == c["credit"]
            and secondary["source"]["locator"] == c["source"]["locator"],
            "The second excerpt needs its own credit or matching source.",
        )
        check(secondary["cues"][0] > c["cues"][-1], "The second excerpt must follow the first.")
    if c.get("comparison"):
        g = [c["groups"][0], c["second"]["groups"][0]] if c.get("second") else c["groups"]
        expected = editor.chart_pair(g)
        check(
            all(c["comparison"].get(k) == v for k, v in expected.items()),
            "Chart values must match the verified phrases and start at zero.",
        )
    image = (manifest.parent / c["image"]).resolve()
    check(
        image.parent == manifest.parent and image.suffix.lower() in (".jpeg", ".jpg", ".png"),
        "Use a local shot image.",
    )
    check(
        digest(image) == c["image_sha256"],
        "The source pixels changed. Prepare a fresh shot and measure again.",
    )
    target = args.output.resolve()
    still = args.at is not None
    alpha = args.alpha or c["background"] == "transparent"
    if alpha:
        c["background"] = "transparent"
    suffix = ".png" if still else (".mov" if alpha else ".mp4")
    check(target.suffix.lower() == suffix, "Use " + suffix + " for this output.")
    check(not target.exists(), "Output exists. Use a new filename to preserve earlier work.")
    check(target != image and target != manifest, "Use a separate export path.")
    frames = max(1, round(Fraction(str(c["duration"])) * fps))
    if still:
        check(0 <= args.at < c["duration"], "Pick a frame within this clip.")
    else:
        check(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Add ffmpeg and ffprobe to PATH.")
    target.parent.mkdir(parents=True, exist_ok=True)
    width = args.width
    height = width * 9 // 16
    uri = (
        "data:"
        + ("image/png" if image.suffix.lower() == ".png" else "image/jpeg")
        + ";base64,"
        + base64.b64encode(image.read_bytes()).decode()
    )
    plate = None
    if c.get("plate"):
        platepath = (manifest.parent / c["plate"]).resolve()
        check(
            platepath.parent == manifest.parent and digest(platepath) == c["plate_sha256"],
            "Plate changed or is missing.",
        )
        plate = (
            "data:"
            + {
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".png": "image/png",
                ".webp": "image/webp",
                ".svg": "image/svg+xml",
            }[platepath.suffix.lower()]
            + ";base64,"
            + base64.b64encode(platepath.read_bytes()).decode()
        )
    extras = editor.artwork(c, manifest.parent, digest) if c.get("brand") else {}
    with engine() as browser, tempfile.TemporaryDirectory(dir=target.parent, prefix=".clip-") as temp:
        tmp = Path(temp) / ("insert" + suffix)
        page = browser.new_page(viewport={"width": width, "height": height})
        page.route("**/*", lambda route: route.abort())
        page.set_content('<!doctype html><meta charset="utf-8"><canvas></canvas>')
        page.evaluate(
            (HERE / ("styles.js" if c.get("brand") else "scene.js")).read_text(encoding="utf-8-sig")
        )
        report = page.evaluate(
            "v => window.prepareStage(v)",
            {"c": c, "uri": uri, "width": width, "height": height, "plate": plate, "extras": extras},
        )
        print(json.dumps(report, ensure_ascii=False), flush=True)
        for msg in report["warnings"]:
            print("WARNING: " + msg, file=sys.stderr)

        def frame(t):
            return base64.b64decode(page.evaluate("t=>window.drawFrame(t)", t))

        if still:
            tmp.write_bytes(frame(args.at))
        else:
            cmd = [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-f",
                "image2pipe",
                "-framerate",
                str(fps),
                "-c:v",
                "png",
                "-i",
                "pipe:0",
                "-an",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                "-color_range",
                "tv",
                "-threads",
                "6",
            ]
            if alpha:
                cmd += [
                    "-vf",
                    "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuva444p10le",
                    "-c:v",
                    "prores_ks",
                    "-profile:v",
                    "4",
                    "-alpha_bits",
                    "16",
                ]
            else:
                cmd += [
                    "-vf",
                    "scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-crf",
                    "15",
                    "-movflags",
                    "+faststart",
                ]
            with subprocess.Popen(
                cmd + [str(tmp)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL
            ) as proc:
                try:
                    for n in range(frames):
                        proc.stdin.write(frame(float(n / fps)))
                    proc.stdin.close()
                    check(proc.wait() == 0, "ffmpeg did not finish correctly.")
                except BaseException:
                    proc.kill()
                    raise
            probe = subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=width,height,nb_frames,pix_fmt,avg_frame_rate",
                    "-of",
                    "json",
                    str(tmp),
                ]
            )
            stream = json.loads(probe)["streams"][0]
            check(
                stream["width"] == width
                and stream["height"] == height
                and int(stream["nb_frames"]) == frames
                and Fraction(stream["avg_frame_rate"]) == fps,
                "Unexpected rendered size, frame count or frame rate.",
            )
            check(not alpha or "yuva" in stream["pix_fmt"], "The overlay lost its alpha channel.")
            print(f"{frames} frames | {fps} fps | {width}x{height} | {stream['pix_fmt']}")
        check(not target.exists(), "Output path has been taken since the start of the render.")
        tmp.rename(target)
    print(str(target))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    cap = subs.add_parser(
        "prepare", help="Locate an exact excerpt in saved HTML or a PDF, or mark a local image"
    )
    cap.add_argument("source", type=Path)
    cap.add_argument(
        "folder", type=Path, help="A NEW shot directory for source pixels and editable shot.json"
    )
    cap.add_argument("--quote", required=True)
    cap.add_argument("--credit", required=True)
    cap.add_argument("--locator", help="Original URL or citation, stored locally in shot.json")
    cap.add_argument("--mode", choices=MODES, default="panel")
    cap.add_argument("--selector", default="body", help="CSS scope for static HTML")
    cap.add_argument("--page", type=int, help="PDF page counted from 1")
    cap.add_argument(
        "--occurrence", type=int, help="Choose an exact match, counted from 1 inside the selected scope"
    )
    cap.add_argument(
        "--density",
        type=int,
        default=2,
        choices=range(1, 6),
        help="Raster pixels per CSS px or PDF point",
    )
    cap.add_argument(
        "--units", nargs=2, type=float, metavar=("W", "H"), help="Coordinate basis of a manual image"
    )
    for arg, h in [
        ("rect", "Image only. Repeat for each marked line"),
        ("lines", "Crop of the intact text lines, with clear margins"),
        ("focus", "Settled crop containing all selected lines"),
        ("start", "Opening crop for a panel or lift"),
    ]:
        cap.add_argument(
            "--" + arg,
            action="append" if arg == "rect" else "store",
            nargs=4,
            type=float,
            metavar=("X", "Y", "W", "H"),
            help=h,
        )
    cap.add_argument("--duration", type=float, help="Seconds")
    cap.add_argument("--fps", default="30000/1001")
    cap.add_argument("--cues", nargs="+", type=float, help="Start of each marker in local shot seconds")
    cap.add_argument("--lift-at", type=float)
    cap.add_argument(
        "--host-space",
        action="store_true",
        help="Shift the page left and lift the quote above a separate presenter inset",
    )
    cap.add_argument("--dark", action="store_true", help="Screen ink for light text on dark paper")
    ren = subs.add_parser(
        "render", help="Make a silent MP4 insert, a transparent MOV, or one inspection PNG"
    )
    ren.add_argument("manifest", type=Path)
    ren.add_argument("output", type=Path)
    ren.add_argument("--width", type=int, choices=[1920, 3840], default=1920, help="16:9 frame width")
    ren.add_argument("--at", type=float, help="Render one PNG at this local time in seconds")
    ren.add_argument(
        "--alpha", action="store_true", help="Remove grid and export ProRes 4444 MOV or RGBA PNG"
    )
    subs.add_parser("browser-install", help="Optional one-time Playwright Chromium shell installation")
    editor.args(cap, subs)
    opts = parser.parse_args()
    if opts.command == "restyle":
        editor.restyle(opts, validate, digest, write_json)
    elif opts.command == "pair":
        editor.pair(opts, validate, digest, write_json)
    elif opts.command == "find":
        editor.find(opts, html_source)
    elif opts.command == "study":
        import study

        study.run(opts)
    elif opts.command == "prepare":
        editor.attach(opts)
        prepare(opts)
    elif opts.command == "render":
        render(opts)
    else:
        subprocess.run(
            [sys.executable, "-m", "playwright", "install", "--only-shell", "chromium"], check=True
        )


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        IndexError,
        ZeroDivisionError,
        BrowserError,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit(
            "article-highlights: "
            + (str(exc).split("\n    at ")[0] if isinstance(exc, BrowserError) else str(exc))
        )
