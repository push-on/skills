"""Separate editorial evidence from art direction. No cloud service or client history."""

import itertools
import json
import math
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
BRANDS = HERE.parent / "assets" / "brands"
PROFILES = json.loads((BRANDS / "profiles.json").read_text(encoding="utf-8-sig"))
LAYOUTS = ("page", "clipping", "image", "compare", "poster", "steps", "archive")
MARKERS = ("underline", "bracket", "swipe", "window", "circle", "focus", "none")
INTENTS = (
    "auto",
    "quote",
    "amount",
    "compare",
    "condition",
    "correction",
    "steps",
    "headline",
    "context",
)
NUMBER = r"(?:[$€£]\s?)?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
UNIT = r"(?:percentage points?|basis points?|minutes?|hours?|seconds?|milliseconds?|min|secs?|Earth days?|days?|weeks?|months?|years?|people|teams?|users?|riders?|miles?|kilomet(?:er|re)s?|dollars?|euros?|GB|MB|Mbps|GHz|kWh|km|cm|kg|ms|°C|°F|times|million|billion|trillion|thousand|x|%)"
AMOUNT = re.compile(
    r"(?<![\w.,])(?:(?:up to|at least|at most|just over|about|around|nearly|roughly|more than|less than|fewer than|under|over|approximately|estimated at)\s+)?"
    + NUMBER
    + r"(?:\s?"
    + UNIT
    + r")?(?:\s+(?:people|users?|riders?|teams?|dollars?))?(?!\w)",
    re.IGNORECASE,
)
CAVEAT = re.compile(
    r"\b(?:only|except|unless|excluding|subject to|limited to|provided that|if|when|on condition that|without)\b[^.;:!?\n]{1,86}",
    re.IGNORECASE,
)
NEG = re.compile(
    r"\b(?:did not|does not|not|never|no longer|cannot|can['’]t|doesn['’]t|isn['’]t|aren['’]t|didn['’]t|wasn['’]t|without)\b",
    re.IGNORECASE,
)
STOP = {
    "a",
    "an",
    "the",
    "to",
    "for",
    "after",
    "more",
    "before",
    "is",
    "was",
    "would",
    "this",
    "on",
    "in",
    "of",
    "so",
    "it",
    "with",
    "at",
    "by",
    "or",
    "and",
    "will",
    "into",
    "as",
    "be",
    "were",
    "has",
    "do",
    "have",
    "from",
    "than",
    "about",
    "its",
    "our",
    "i",
    "they",
    "he",
    "she",
    "we",
    "now",
    "that",
    "came",
    "went",
    "where",
    "does",
    "did",
    "how",
    "us",
    "what",
    "much",
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def warn(s):
    print("WARNING: " + s, file=sys.stderr)


def norm(t):
    return " ".join(t.split())


def tokens(t):
    return [
        s
        for s in re.findall(r"\d+(?:[.,]\d+)*(?:%|\b)|[^\W\d_]+(?:['’][^\W\d_]+)?", t.casefold())
        if s not in STOP
    ]


def nums(t):
    return [x.replace(",", "") for x in re.findall(NUMBER + r"%?", t)]


def clip(s):
    return s.strip(" \t.,:;?!")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def profile(source, intent="quote"):
    if source == "siraj":
        return None
    if source in PROFILES:
        p = dict(PROFILES[source])
    else:
        path = Path(source)
        need(
            path.is_file() and path.suffix.lower() == ".json",
            "Choose a listed brand or a project profile JSON.",
        )
        changes = read(path)
        key = changes.pop("extends", "neutral")
        rules = changes.pop("by_intent", {})
        need(isinstance(rules, dict) and not set(rules) - set(INTENTS[1:]), "Invalid by_intent rules.")
        for category, vals in rules.items():
            need(
                isinstance(vals, dict)
                and not set(vals)
                - {"marker", "layout", "motion", "sweep", "move_duration", "radius", "border", "grain"},
                "Invalid brand variation for " + category,
            )
        changes.update(rules.get(intent, {}))
        need(key in PROFILES, "Unknown profile base.")
        p = dict(PROFILES[key])
        need(
            not (changes.keys() - p.keys()),
            "Unknown brand fields: " + str(sorted(changes.keys() - p.keys())),
        )
        p.update(changes)
    validate_profile(p)
    return p


def validate_profile(p):
    need(p["layout"] in LAYOUTS and p["marker"] in MARKERS, "Unknown layout or mark.")
    need(p["motion"] in ["quiet", "smooth", "direct", "paper", "punch"], "Unknown motion style.")
    for k in ["ground", "ink", "highlight", "accent"]:
        need(re.fullmatch(r"#[0-9A-Fa-f]{6}", p[k]), "Choose a six-digit hex color for " + k)

    def lum(hex_color):
        c = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        return sum(
            k * (n / 12.92 if n <= 0.04045 else ((n + 0.055) / 1.055) ** 2.4)
            for k, n in zip((0.2126, 0.7152, 0.0722), c)
        )

    a, b = sorted((lum(p["ink"]), lum(p["ground"])))
    need((b + 0.05) / (a + 0.05) >= 3, "The visible credit needs more contrast against the ground.")
    for key, lo, hi in [
        ("move_duration", 0.08, 10),
        ("sweep", 0.06, 6),
        ("grain", 0, 0.24),
        ("border", 0, 16),
        ("radius", 0, 120),
    ]:
        need(lo <= p[key] <= hi, "Invalid " + key)
    for key in ("name", "face", "credit_face"):
        need(isinstance(p[key], str) and 0 < len(p[key]) < 160 and "\n" not in p[key], "Invalid " + key)


def occurrences(whole, phrase):
    return [m.start() for m in re.finditer(re.escape(phrase), whole)]


CHANGE = re.compile(
    r"\b(?:(?:more than|less than|almost|nearly|about|roughly|at least|approximately)\s+)?(?:doubl(?:ed|ing)|tripl(?:ed|ing)|quadrupl(?:ed|ing)|halv(?:ed|ing))\b",
    re.IGNORECASE,
)
SINCE = re.compile(
    r"\b(?:since|between|from|before|after|as of|by)\s+\d{4}(?:\s+(?:to|and|through)\s+\d{4})?\b",
    re.IGNORECASE,
)


def action_parts(q):
    m = re.search(
        r"(?:^|[,;]\s+)((?:choose|click|tap|open|set|press|run|enter|start|select|type|pick|save|copy|drag|use|add)\b.{1,64}?)\s*[,;]?\s+then\s+([^.;!?]{2,65})",
        q,
        re.IGNORECASE,
    )
    return [clip(x) for x in m.groups()] if m else []


def compare_fields(q):
    a = list(AMOUNT.finditer(q))
    for first, second in itertools.pairwise(a):
        link = q[first.end() : second.start()].strip().casefold()
        if link in {
            "to",
            "versus",
            "vs",
            "vs.",
            "compared with",
            "compared to",
            "instead of",
            "rather than",
        }:
            return [first.group(), second.group()]
    return []


def propose(q, voice, intent):
    metrics = compare_fields(q)
    amounts = AMOUNT.findall(q)
    limits = CAVEAT.findall(q)
    actions = action_parts(q)
    neg = NEG.search(q)
    shifts = list(CHANGE.finditer(q))
    date = SINCE.search(q)
    if intent == "auto":
        if neg and (NEG.search(voice) or not metrics):
            intent = "correction"
        elif limits and (CAVEAT.search(voice) or not (metrics or actions or amounts)):
            intent = "condition"
        elif actions:
            intent = "steps"
        elif metrics:
            intent = "compare"
        elif amounts or shifts:
            intent = "amount"
        else:
            intent = "quote"
    result = []
    reason = "Keep the exact passage intact."
    if intent == "compare" and metrics:
        result = metrics
        reason = "The passage explicitly compares two values. Cue the baseline, then the other value."
    elif intent == "condition" and limits:
        result = [clip(max(limits, key=lambda s: len(set(tokens(s)) & set(tokens(voice)))))]
        reason = "The restriction changes who or when the claim applies to. Keep it attached."
    elif intent == "correction" and neg:
        left = clip(re.split(r"[.!?;]", q[: neg.start()])[-1])
        right = clip(re.split(r"[.!?;]", q[neg.start() :])[0])
        if left and len(left.split()) <= 5 and re.search(r"[,;]\s*$", q[: neg.start()]):
            result = [left, right]
        else:
            result = [right]
        reason = "Keep the negation visible and distinguish the rejected interpretation."
    elif intent == "steps" and actions:
        result = actions
        reason = "Two actions occur in order. Follow the spoken verbs one at a time."
    elif intent == "amount" and len(shifts) == 1 and not neg:
        m = shifts[0]
        result = [m.group()]
        if date:
            result = [date.group()] + result if date.start() < m.start() else result + [date.group()]
        reason = (
            "Emphasize the change with its qualifying words. Place the time window on its own beat."
        )
    elif intent == "amount" and amounts:
        supported = [a for a in amounts if set(nums(a)) & set(nums(voice))]
        if len(amounts) > 1 and len(supported) != 1:
            result = metrics or []
            reason = "Several amounts are present. Show the comparison or retain the context."
        else:
            picked = (supported or amounts)[0]
            result = [date.group() if date and picked in date.group() else picked]
            reason = "Keep the measured amount, unit and any explicit bound together."
    elif intent == "context":
        result = [q]
        reason = "Show context without adding a marker."
    if not result:
        result = [q]
        if intent not in ("headline", "quote", "context"):
            reason = "No reliable phrase boundary for this intent. Preserve the whole quote and review."
    if any(len(occurrences(q, x)) != 1 for x in result):
        result = [q]
    return intent, [{"phrase": x} for x in result], reason


def select(opts):
    q = norm(opts.quote)
    voice = norm(getattr(opts, "spoken", None) or "")
    inferred, selected, why = propose(q, voice, opts.intent)
    if opts.mark or opts.marks:
        need(not (opts.mark and opts.marks), "Choose --mark or --marks.")
        selected = read(opts.marks) if opts.marks else [{"phrase": s} for s in opts.mark]
        why = "Editor-selected verbatim spans within the visible evidence."
    need(isinstance(selected, list) and 0 < len(selected) <= 12, "Use 1 to 12 short, timed spans.")
    if opts.beats:
        need(
            not opts.cues and not opts.marks and len(opts.beats) == len(selected),
            "Give one --beats onset per phrase, or use --cues per line, or --marks by file.",
        )
        for m, t in zip(selected, opts.beats):
            m["at"] = t
    spans = []
    for it in selected:
        need(isinstance(it, dict) and isinstance(it.get("phrase"), str), "Each mark needs a phrase.")
        phrase = norm(it["phrase"])
        need(phrase, "Empty mark.")
        it["phrase"] = phrase
        found = occurrences(q, phrase)
        n = it.get("n")
        need(
            found and (len(found) == 1 or n),
            "Missing or repeated mark. Specify the exact phrase and its occurrence within this passage.",
        )
        need(
            n is None or (isinstance(n, int) and 1 <= n <= len(found)),
            "Mark occurrence is outside this passage.",
        )
        pos = found[(n or 1) - 1]
        end = pos + len(phrase)
        need(
            not any(a < end and b > pos for a, b in spans),
            "Overlapping emphasis. Give each phrase a single job.",
        )
        spans.append((pos, end))
        need(it.get("marker", "swipe") in MARKERS, "Unknown custom mark style.")
        if it.get("at") is not None:
            need(math.isfinite(it["at"]) and it["at"] >= 0, "Invalid marker time.")
        if re.search(
            r"(?:\b(?:not|never|nearly|under|about|up to|less than|more than|at least|only|fewer than|maximum of)\s+|[$€£])$",
            q[:pos],
            re.IGNORECASE,
        ) and (re.match(r"\d", phrase) or NEG.search(q[:pos].split(".")[-1])):
            raise ValueError(
                "The mark drops a qualifier, currency or negation. Include the limiting words."
            )
        if re.search(r"\d$", phrase) and re.match(r"^\s?" + UNIT + r"(?!\w)", q[end:], re.IGNORECASE):
            raise ValueError("Keep the unit with the marked number.")
        if (pos and q[pos - 1].isalnum() and phrase[0].isalnum()) or (
            end < len(q) and q[end].isalnum() and phrase[-1].isalnum()
        ):
            raise ValueError("Mark complete words and numbers.")
    flags = []
    if voice:
        if set(nums(voice)) - set(nums(q)):
            flags.append("A numeric token in the narration is missing from the selected text.")
        if bool(NEG.search(voice)) != bool(NEG.search(q)):
            flags.append("Check the polarity of the narration against the source.")
        if CAVEAT.search(q) and not CAVEAT.search(voice):
            flags.append(
                "The source contains a restriction. Confirm the surrounding narration keeps it."
            )
    if len(q.split()) > 38 or len(selected) > 4:
        flags.append("Consider dividing this passage at a natural thought boundary.")
    if inferred == "context" and opts.profile:
        opts.profile["marker"] = "none"
    opts.selections = selected
    opts.notes = {"intent": inferred, "reason": why, "checks": flags, "spoken": voice}
    for s in flags:
        warn(s)
    return selected


def attach(opts):
    shared = opts.folder.resolve().parent / "article-brand.json"
    origin = "command" if opts.brand else "project" if shared.is_file() else "fallback"
    opts.brand = opts.brand or (str(shared) if shared.is_file() else "neutral")
    category = propose(norm(opts.quote), norm(opts.spoken or ""), opts.intent)[0]
    p = profile(opts.brand, category)
    opts.profile = p
    if p:
        if opts.marker:
            p["marker"] = opts.marker
        if opts.layout:
            p["layout"] = opts.layout
        validate_profile(p)
    else:
        need(
            not (opts.layout or opts.marker or opts.plate or opts.intent == "context"),
            "For a custom layout choose a brand profile. Siraj uses the original compositor.",
        )
    need(
        not opts.beats or opts.source.suffix.lower() not in (".png", ".jpg", ".jpeg"),
        "Use --cues for image boxes.",
    )
    need(
        not (opts.mark or opts.marks) or opts.source.suffix.lower() not in (".jpg", ".png", ".jpeg"),
        "Use --rect manually on images. Automatic spans require measurable text.",
    )
    if opts.source.suffix.lower() in (".jpg", ".png", ".jpeg"):
        opts.selections = []
        opts.notes = {
            "intent": "manual",
            "reason": "Manually verified screenshot coordinates.",
            "checks": [],
            "spoken": opts.spoken or "",
        }
    else:
        select(opts)
    opts.notes["style_source"] = origin
    opts.notes["profile"] = Path(opts.brand).name
    if origin == "fallback":
        warn(
            "Using neutral styling. For branded work use an approved profile or project article-brand.json."
        )
    if p and opts.intent == "context":
        p.update(layout="page", marker="none")
    if p and (opts.dark and opts.marker is None and p["marker"] == "swipe"):
        p["marker"] = "underline"
    if opts.mode == "strip" and p:
        p["layout"] = "clipping"
    if opts.mode == "lift" and p:
        p["layout"] = "page"
    need(not opts.chart or (p and p["layout"] == "compare"), "--chart requires the compare layout.")
    if opts.photo_mode != "natural" or opts.photo_credit or opts.reverse_title:
        need(opts.plate, "Photo options require a local --plate.")
    if opts.masthead:
        need(
            p
            and p["layout"] == "page"
            and not opts.host_space
            and opts.mode == "panel"
            and opts.masthead.is_file()
            and opts.masthead.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"),
            "Use one original masthead crop with a panel and no presenter.",
        )
    if opts.plate:
        need(
            opts.plate.is_file()
            and opts.plate.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".svg"),
            "Use a local PNG, JPEG, WebP or SVG plate.",
        )
        need(
            p and p["layout"] in ("image", "clipping", "poster", "steps"),
            "Plates need image, clipping, steps or poster layouts.",
        )
        if opts.photo_mode != "natural":
            need(
                {"image": "horizon", "clipping": "subject", "steps": "focus"}.get(p["layout"])
                == opts.photo_mode,
                "Choose horizon with image, subject with clipping, or focus with steps.",
            )
        if opts.reverse_title:
            need(p["layout"] == "image", "Reverse only monochrome image-layout captions.")


def when(words, query, offset, after):
    def spoken_tokens(s):
        return re.findall(
            r"\d+(?:[.,]\d+)*(?:%|\b)|[^\W\d_]+(?:'[^\W\d_]+)?", s.casefold().replace("’", "'")
        )

    want = spoken_tokens(query)
    if not want:
        return None
    data = []
    for row in words:
        text = row.get("word", row.get("text", ""))
        sec = float(row["start"]) - offset
        if sec >= after - 0.005:
            data.extend((t, sec) for t in spoken_tokens(text))
    for i in range(len(data) - len(want) + 1):
        if [d[0] for d in data[i : i + len(want)]] == want:
            return round(max(0, data[i][1]), 4)
    return None


def finish(opts, c, measured):
    if not hasattr(opts, "profile"):
        return
    p = opts.profile
    if p:
        c.update(
            brand=p,
            background="brand",
            ink=p["highlight"],
            edge=p["accent"],
            font=p["credit_face"],
            move_duration=p["move_duration"],
            sweep=p["sweep"],
        )
    c["editor"] = opts.notes
    if opts.label:
        need(0 < len(opts.label.strip()) <= 84, "Use a short editorial label or omit it.")
        c["label"] = opts.label.strip()
    if opts.plate:
        c["plate"] = "plate" + opts.plate.suffix.lower()
        c.update(photo_credit=opts.photo_credit or "", plate_treatment=opts.photo_mode)
        if opts.reverse_title:
            c.update(photo_title="reverse")
            p.update(marker="underline")
    if not opts.selections:
        need(not opts.chart, "Charts require measurable, verified text.")
        if p and p["layout"] in ("compare", "steps", "image", "poster"):
            p["layout"] = "page"
            opts.notes["checks"].append(
                "Manual screenshot uses page framing. Check every box visually."
            )
        need(not opts.words, "Manual image rectangles require --cues.")
        c["groups"] = [
            {
                "phrase": opts.quote,
                "first": 0,
                "count": len(c["rects"]),
                "timing": "manual" if opts.cues else "provisional",
            }
        ]
        return
    need(len(opts.selections) == len(measured), "Some emphasis could not be measured.")
    explicit = opts.cues or []
    need(
        not explicit or len(explicit) == sum(map(len, measured)),
        "--cues takes one start per visual line. Use a marks file for one start per phrase.",
    )
    words = read(opts.words) if opts.words else []
    if isinstance(words, dict):
        words = words["words"]
    need(isinstance(words, list), "Supply a list of word timestamps.")
    rects = []
    groups = []
    cues = []
    for i, (m, rr) in enumerate(zip(opts.selections, measured)):
        need(rr, "A selected phrase has no visible text.")
        g = dict(m, first=len(rects), count=len(rr))
        source = "provisional"
        at = (
            when(words, m.get("spoken", m["phrase"]), opts.origin, cues[-1] + 0.01 if cues else 0)
            if words
            else None
        )
        if at is not None:
            source = "words"
        if m.get("at") is not None:
            at = m["at"]
            source = "manual"
        if explicit:
            at = explicit[len(rects)]
            source = "manual"
        if at is None:
            if words:
                opts.notes["checks"].append(
                    "No exact word timing for " + m["phrase"] + ". Verify the estimated cue."
                )
                warn(opts.notes["checks"][-1])
            at = (
                (0.42 if opts.mode == "strip" else min(1.15, c["move_duration"] * 0.82))
                if not cues
                else cues[-1] + max(0.68, c["sweep"] + 0.14)
            )
        g["timing"] = source
        g["at"] = round(at, 4)
        groups.append(g)
        for j, r in enumerate(rr):
            cues.append(round(explicit[len(rects)] if explicit else at + j * 0.31, 4))
            rects.append(r)
    c.update(groups=groups, rects=rects, cues=cues)
    if opts.lift_at is None:
        c["lift_at"] = max(2.05, max(cues) + c["sweep"] + 0.08)
    if not opts.duration:
        c["duration"] = round(
            max(3.6, cues[-1] + c["sweep"] + 1.65, (c["lift_at"] + 2.38 if c["mode"] == "lift" else 0)),
            4,
        )
    if p:
        if p["layout"] == "compare":
            # A chart must be supported by an actual paired value with the same unit and a meaningful zero.
            match = compare_fields(norm(opts.quote))
            if len(groups) == 2 and match == [m["phrase"] for m in groups]:
                parsing = [
                    re.fullmatch(r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*(" + UNIT + r")", s, re.IGNORECASE)
                    for s in match
                ]
                if (
                    all(parsing)
                    and parsing[0][2].lower() == parsing[1][2].lower()
                    and parsing[0][2].lower()
                    in {
                        "minutes",
                        "hours",
                        "seconds",
                        "days",
                        "users",
                        "teams",
                        "miles",
                        "people",
                        "riders",
                        "km",
                        "kg",
                        "months",
                        "milliseconds",
                        "ms",
                        "gb",
                        "mb",
                        "%",
                        "weeks",
                    }
                ):
                    values = [float(a[1].replace(",", "")) for a in parsing]
                    if (
                        0 < max(values) < 1e14
                        and max(len(m["phrase"]) for m in groups) <= 22
                        and opts.chart
                    ):
                        c["comparison"] = {"values": values, "unit": parsing[0][2], "zero": 0}
            if "comparison" not in c:
                if opts.chart:
                    raise ValueError(
                        "A chart requires two comparable values in an explicit pair, with the same supported unit. Use text if in doubt."
                    )
                opts.notes["checks"].append("A chart was not confirmed. Keeping the original page.")
                p["layout"] = "page"
        elif opts.chart:
            raise ValueError("--chart requires the compare layout.")
        if p["layout"] == "steps" and (len(groups) != 2 or any(len(g["phrase"]) > 42 for g in groups)):
            p["layout"] = "page"
            opts.notes["checks"].append(
                "Use two short actions for the step layout. Switched to the source page."
            )
        if p["layout"] == "image" and len(groups) > 1:
            p["layout"] = "clipping"
            opts.notes["checks"].append("Several marked phrases. Using the full clipping on the image.")
        if p["layout"] in ("image", "poster") and any(len(g["phrase"]) > 48 for g in groups):
            p["layout"] = "page"
            opts.notes["checks"].append("The display excerpt is too long. Keeping the source page.")
    if p and p["layout"] == "page" and p["move_duration"] + c["move_start"] > c["duration"] - 0.35:
        c["move_duration"] = max(0.08, c["duration"] - c["move_start"] - 0.4)
    if any(g["timing"] == "provisional" for g in groups):
        opts.notes["checks"].append("Some cue times are provisional. Confirm them against the edit.")
    if p and opts.host_space and p["layout"] != "page":
        raise ValueError(
            "For a presenter inset choose --layout page and check the composition in the timeline."
        )


def install_plate(opts, c, folder, digest):
    if opts.masthead:
        name = "masthead" + opts.masthead.suffix.lower()
        shutil.copyfile(opts.masthead, folder / name)
        c["masthead"] = {"image": name, "image_sha256": digest(folder / name)}
    if c.get("plate"):
        target = folder / c["plate"]
        shutil.copyfile(opts.plate, target)
        c["plate_sha256"] = digest(target)


def photo_args(parser):
    parser.add_argument(
        "--photo-mode",
        choices=["natural", "focus", "subject", "horizon"],
        default="natural",
        help="For an approved plate. Focus illustrates focus lock. Subject uses a centered black plate. Horizon uses a landscape subject to the right.",
    )
    parser.add_argument("--photo-credit", help="Credit attached to the approved shot photograph")


def args(cap, subs):
    photo_args(cap)
    cap.add_argument(
        "--masthead",
        type=Path,
        help="A genuine masthead crop for one isolated headline on the same publication",
    )
    cap.add_argument(
        "--reverse-title",
        action="store_true",
        help="Image layout only. Reverse an isolated black-on-white heading as a light caption over dark negative space.",
    )
    cap.add_argument(
        "--brand",
        help="neutral, editorial, analyst, reportage, cinema, creator, instruction, archive, siraj, or a project JSON",
    )
    cap.add_argument("--layout", choices=LAYOUTS)
    cap.add_argument("--marker", choices=MARKERS)
    cap.add_argument("--label", help="Optional, factual editorial heading separate from the source")
    cap.add_argument(
        "--plate", type=Path, help="Approved still for an image, clipping or poster background"
    )
    cap.add_argument("--spoken", help="Narration at the cut, used to choose what to emphasize")
    cap.add_argument("--intent", choices=INTENTS, default="auto")
    cap.add_argument(
        "--chart",
        action="store_true",
        help="Confirm matching metric, comparable periods and meaningful zero. Only then make bars.",
    )
    cap.add_argument(
        "--beats",
        nargs="+",
        type=float,
        help="One local onset per phrase. Wrapped lines follow automatically.",
    )
    cap.add_argument(
        "--mark",
        action="append",
        help="Exact subphrase in the selected passage. Repeat in voice order.",
    )
    cap.add_argument(
        "--marks", type=Path, help="JSON list with phrase, optional n, at, spoken or marker per beat"
    )
    cap.add_argument(
        "--words", type=Path, help="Local word-level JSON transcript with start in seconds"
    )
    cap.add_argument(
        "--origin", type=float, default=0, help="Edit-time start of this insert for absolute word times"
    )
    f = subs.add_parser(
        "find", help="Rank candidate passages in accessible local HTML, PDF and text sources"
    )
    f.add_argument("sources", nargs="+", type=Path)
    f.add_argument("--claim", required=True)
    f.add_argument("--limit", type=int, default=5)
    f.add_argument("--page", type=int)
    f.add_argument("--selector", default="body")
    f.add_argument("--out", type=Path)
    alt = subs.add_parser(
        "restyle", help="Test another brand on the same measured excerpt with unchanged phrase times"
    )
    alt.add_argument("manifest", type=Path)
    alt.add_argument("folder", type=Path)
    alt.add_argument("--brand", required=True)
    alt.add_argument("--label")
    alt.add_argument("--marker", choices=MARKERS)
    pr = subs.add_parser(
        "pair",
        help="Connect two distinct measured excerpts from one publication as steps or a checked comparison",
    )
    photo_args(pr)
    pr.add_argument("first", type=Path)
    pr.add_argument("second", type=Path)
    pr.add_argument("folder", type=Path)
    pr.add_argument("--label", required=True)
    pr.add_argument("--beats", nargs=2, type=float, required=True)
    pr.add_argument("--duration", type=float, required=True)
    pr.add_argument("--brand")
    pr.add_argument("--plate", type=Path)
    pr.add_argument(
        "--chart",
        action="store_true",
        help="Confirm a meaningful zero and comparable quantities in one unit",
    )
    pr.add_argument("--names", nargs=2, help="Two contextual measurement labels in reading order")
    st = subs.add_parser(
        "study", help="Measure color and movement in approved reference moments, for editorial review"
    )
    st.add_argument("reference", type=Path)
    st.add_argument(
        "--at",
        nargs="+",
        type=float,
        required=True,
        help="Seconds in comparable source inserts. A still uses 0.",
    )
    st.add_argument(
        "--region",
        nargs=4,
        type=float,
        metavar=("X", "Y", "W", "H"),
        default=[0, 0, 1, 1],
        help="Normalized rectangle in the frame",
    )
    st.add_argument("--out", type=Path)


def candidate_rows(opts, html_source):
    import pymupdf

    for f in opts.sources:
        f = f.resolve()
        ext = f.suffix.lower()
        if ext in {".html", ".htm"}:
            for r in html_source(f, SimpleNamespace(density=1, selector=opts.selector, extract=True)):
                yield f.name, r["text"], {"section": r["section"], "selector": r["selector"]}
        elif ext == ".pdf":
            with pymupdf.open(f) as d:
                need(not d.needs_pass, "The PDF must be accessible.")
                if opts.page:
                    need(1 <= opts.page <= len(d), "Check the PDF page.")
                for j in [opts.page - 1] if opts.page else range(len(d)):
                    page = d[j]
                    if any(a.type[0] == pymupdf.PDF_ANNOT_REDACT for a in page.annots()):
                        warn("Skipping a page with pending redactions.")
                        continue
                    for block in page.get_text("blocks"):
                        if block[6] == 0:
                            yield f.name, norm(block[4]), {"page": j + 1}
        elif ext in {".txt", ".md"}:
            for j, s in enumerate(f.read_text(encoding="utf-8-sig").splitlines()):
                if s.strip():
                    yield f.name, norm(s), {"line": j + 1}
        else:
            raise ValueError("Find supports local HTML, PDF, TXT or Markdown. Inspect images visually.")


def find(opts, html_source):
    need(1 <= opts.limit <= 50, "Limit must be from 1 to 50.")
    need(not opts.out or not opts.out.exists(), "Choose a fresh output filename.")
    pool = list(candidate_rows(opts, html_source))
    query = norm(opts.claim)
    key = set(tokens(query))
    need(key, "Provide some searchable words or numbers.")
    numbers = set(nums(query))
    counts = Counter(t for _, s, _ in pool for t in set(tokens(s)))
    weights = {t: 1 + math.log((len(pool) + 1) / (counts[t] + 1)) for t in key}
    items = []
    for src, t, where in pool:
        hit = key & set(tokens(t))
        if not hit:
            continue
        missing = numbers - set(nums(t))
        score = sum(weights[w] for w in hit) / sum(weights.values())
        if query.casefold() in t.casefold():
            score += 0.6
        if missing:
            score *= 0.42
        if bool(NEG.search(query)) != bool(NEG.search(t)):
            score *= 0.86
        flags = []
        if missing:
            flags.append("Check numbers, units or scope. Missing " + ", ".join(sorted(missing)))
        if bool(NEG.search(query)) != bool(NEG.search(t)):
            flags.append("Check for reversed meaning.")
        if CAVEAT.search(t):
            flags.append("Read the limiting clause.")
        intent, marks, _ = propose(t, query, "auto")
        items.append(
            {
                "source": src,
                "location": where,
                "rank": round(score, 4),
                "passage": t,
                "possible_intent": intent,
                "suggestions": [m["phrase"] for m in marks],
                "checks": flags,
            }
        )
    items.sort(key=lambda x: -x["rank"])
    data = {
        "claim": query,
        "note": "Lexical matches, not verified claims. Inspect the page, time period and adjoining text before preparing a shot.",
        "candidates": items[: opts.limit],
    }
    s = json.dumps(data, ensure_ascii=False, indent=2)
    if opts.out:
        opts.out.parent.mkdir(parents=True, exist_ok=True)
        with opts.out.open("x", encoding="utf-8") as fp:
            fp.write(s + "\n")
    print(s)


def artwork(c, folder, digest):
    from base64 import b64encode

    def url(path):
        mime = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
            ".woff2": "font/woff2",
        }[path.suffix.lower()]
        return "data:" + mime + ";base64," + b64encode(path.read_bytes()).decode()

    data = {}
    root = HERE.parent / "assets" / "fonts"
    fonts = [
        ("Manrope", "normal", "400 800", "manrope-latin.woff2"),
        ("Barlow Condensed", "normal", "800", "barlow-condensed-800-latin.woff2"),
        ("Newsreader", "normal", "500", "newsreader-500-latin.woff2"),
        ("Newsreader", "italic", "500", "newsreader-500-italic-latin.woff2"),
    ]
    data["fonts"] = [
        (name, style, weight, url(root / file))
        for name, style, weight, file in fonts
        if name in (c["brand"]["face"] + c["brand"]["credit_face"])
    ]
    for key in ("masthead", "second"):
        if key not in c:
            continue
        item = c[key]
        path = (folder / item["image"]).resolve()
        need(
            path.parent == folder
            and path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
            and digest(path) == item["image_sha256"],
            "Changed or missing additional image.",
        )
        data[key] = url(path)
    return data


def chart_pair(groups):
    # Zero-based, same-unit measures only. Preserve names, including Earth days.
    rex = r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*(Earth days|minutes|hours|seconds|days|weeks|months|years|users|teams|miles|people|riders|km|kg|milliseconds|ms|gb|mb|%)"
    pair = [re.fullmatch(rex, g["phrase"], re.IGNORECASE) for g in groups]
    need(
        len(pair) == 2 and all(pair) and pair[0][2].casefold() == pair[1][2].casefold(),
        "Use two measured amounts with the same full unit. Keep approximations and inequalities as text.",
    )
    numbers = [float(x[1].replace(",", "")) for x in pair]
    need(0 < max(numbers) < 1e14, "Check comparison values.")
    return {"values": numbers, "unit": pair[0][2], "zero": 0}


def pair(opts, validate, digest, write_json):
    from copy import deepcopy

    need(not opts.folder.exists(), "Choose a new shot folder.")
    shots = [read(o) for o in (opts.first, opts.second)]
    paths = []
    for data, loc in zip(shots, [opts.first, opts.second]):
        validate(data)
        path = (loc.resolve().parent / data["image"]).resolve()
        need(
            path.parent == loc.resolve().parent and digest(path) == data["image_sha256"],
            "Source file or hash changed.",
        )
        need(
            len(data.get("groups", [])) == 1 and "second" not in data,
            "Each paired shot needs a single measured phrase.",
        )
        paths.append(path)
    a, b = deepcopy(shots)
    need(
        a["source"]["locator"] == b["source"]["locator"] and a["credit"] == b["credit"],
        "Use a pair for two excerpts from one publication with identical locator and credit. Use separately credited shots for distinct sources.",
    )
    need(
        a["source"].get("sha256") == b["source"].get("sha256")
        or a["source"]["locator"] != a["source"]["file"],
        "Supply the same verified citation for distinct source captures.",
    )
    need(a["dark"] == b["dark"], "Use a consistent page theme for a paired insert.")
    need(
        len(opts.beats) == 2
        and opts.beats[1] > opts.beats[0] >= 0
        and opts.duration > opts.beats[1] + 0.65,
        "Check the order and length of the two beats.",
    )
    intent = "compare" if opts.chart else "steps"
    key = opts.brand or ("analyst" if opts.chart else "instruction")
    profile_data = profile(key, intent)
    need(profile_data is not None, "This paired format needs a profile with a custom layout.")
    profile_data["layout"] = intent
    groups = [a["groups"][0], b["groups"][0]]
    if opts.chart:
        need(
            not any(s["source"].get("manual") for s in (a, b)),
            "A pair of manual screenshots cannot be promoted to a chart.",
        )
        a["comparison"] = chart_pair(groups)
        need(
            opts.names and all(0 < len(n) <= 28 for n in opts.names),
            "Identify both measurements with --names.",
        )
        a["comparison"]["names"] = opts.names
    else:
        need(all(len(g["phrase"]) <= 40 for g in groups), "Use two short phrases for steps.")
    for n, s in enumerate((a, b)):
        for mark in (
            "plate",
            "plate_sha256",
            "masthead",
            "photo_credit",
            "photo_title",
            "plate_treatment",
        ):
            s.pop(mark, None)
        if "quote_crop" in s:
            s["lines"] = s["quote_crop"]
        s.update(
            image="extract-" + str(n + 1) + paths[n].suffix.lower(),
            cues=[round(opts.beats[n] + 0.28 * j, 4) for j in range(len(s["rects"]))],
            duration=opts.duration,
            mode="panel",
            brand=profile_data,
            sweep=profile_data["sweep"],
            host_space=False,
            background="brand",
            ink=profile_data["highlight"],
            edge=profile_data["accent"],
            font=profile_data["credit_face"],
            move_duration=profile_data["move_duration"],
        )
        s["groups"][0].update(at=opts.beats[n], timing="manual")
        s["editor"]["checks"] = [
            item for item in s["editor"]["checks"] if not item.startswith("Some cue times")
        ]
        validate(s)
    a.update(second=b, label=opts.label, paired=True)
    a["editor"].update(
        intent=intent,
        reason="Two separately verified excerpts. Establish the first, then reveal the second.",
    )
    need(opts.photo_mode in ("natural", "focus"), "Use natural or focus for paired instructions.")
    if opts.photo_credit or opts.photo_mode == "focus":
        need(opts.plate, "Pair photo options need a --plate.")
    if opts.plate:
        need(
            not opts.chart
            and opts.plate.is_file()
            and opts.plate.suffix.lower() in (".png", ".webp", ".jpg", ".jpeg"),
            "The focus demonstration needs an approved photo.",
        )
        a.update(
            plate="plate" + opts.plate.suffix.lower(),
            plate_sha256=digest(opts.plate),
            plate_treatment=opts.photo_mode,
            photo_credit=opts.photo_credit or "",
        )
    opts.folder.mkdir(parents=True)
    for s, path in zip([a, b], paths):
        shutil.copyfile(path, opts.folder / s["image"])
    if opts.plate:
        shutil.copyfile(opts.plate, opts.folder / a["plate"])
    write_json(opts.folder / "shot.json", a)
    print(opts.folder / "shot.json")


def restyle(opts, validate, digest, write_json):
    """Keep the source, mark geometry and spoken onsets. Discard styling borrowed from another brand."""
    need(not opts.folder.exists(), "Use a new review folder for the alternate treatment.")
    c = read(opts.manifest)
    validate(c)
    need(
        c.get("groups") and "second" not in c,
        "For paired excerpts choose --brand with pair. Prepare legacy source manifests again before restyling.",
    )
    src = opts.manifest.resolve().parent
    pic = (src / c["image"]).resolve()
    need(
        pic.parent == src
        and pic.suffix.lower() in (".png", ".jpg", ".jpeg")
        and digest(pic) == c["image_sha256"],
        "Remeasure the changed source before restyling.",
    )
    intent = c.get("editor", {}).get("intent", "quote")
    b = profile(opts.brand, intent)
    need(b is not None, "Choose --brand siraj during prepare to use its original compositor.")
    if opts.marker:
        b["marker"] = opts.marker
    if intent == "context":
        b.update(layout="page", marker="none")
    for g in c["groups"]:
        g.pop("marker", None)
    if b["layout"] == "compare":
        need(
            c.get("comparison"),
            "Re-prepare and verify units and zero with --chart before a chart variation.",
        )
    if b["layout"] == "steps":
        need(len(c["groups"]) == 2, "Steps need two measured actions.")
    if b["layout"] == "poster":
        need(
            max(len(g["phrase"]) for g in c["groups"]) <= 48,
            "Choose shorter phrases before using poster type.",
        )
    if b["layout"] == "image":
        need(len(c["groups"]) == 1, "Use a single caption with a photo.")
    if c.get("host_space"):
        need(b["layout"] == "page", "Use the page layout to reserve presenter space.")
    retained = {}
    if c.get("plate") and b["layout"] in ("image", "clipping", "steps", "poster"):
        key = c["plate"]
        path = (src / key).resolve()
        need(path.parent == src and digest(path) == c["plate_sha256"], "Reattach the authorized photo.")
        retained[key] = path
        if b["layout"] != c.get("brand", {}).get("layout"):
            for key in ("plate_treatment", "photo_title"):
                c.pop(key, None)
    else:
        for key in ("plate", "plate_sha256", "photo_credit", "plate_treatment", "photo_title"):
            c.pop(key, None)
    if c.get("masthead") and b["layout"] == "page" and c.get("brand", {}).get("name") == b["name"]:
        m = c["masthead"]
        path = (src / m["image"]).resolve()
        need(path.parent == src and digest(path) == m["image_sha256"], "Changed masthead crop.")
        retained[m["image"]] = path
    else:
        c.pop("masthead", None)
    if b["layout"] != "compare":
        c.pop("comparison", None)
    if opts.label is not None:
        need(len(opts.label) <= 84, "Shorten the label.")
        c["label"] = opts.label
    if b["layout"] != "page":
        c["mode"] = "panel"
    c.update(
        brand=b,
        background="brand",
        sweep=b["sweep"],
        move_duration=b["move_duration"],
        ink=b["highlight"],
        edge=b["accent"],
        font=b["credit_face"],
    )
    c["editor"].update(style_source="restyle", profile=Path(opts.brand).name)
    validate(c)
    opts.folder.mkdir(parents=True)
    shutil.copyfile(pic, opts.folder / c["image"])
    for key, path in retained.items():
        shutil.copyfile(path, opts.folder / key)
    write_json(opts.folder / "shot.json", c)
    print(opts.folder / "shot.json")
