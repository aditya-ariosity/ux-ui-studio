#!/usr/bin/env python3
"""Local production planner and catalog access. No network or model API needed."""

from __future__ import annotations

import argparse
import colorsys
import csv
import functools
import os
import hashlib
import json
import math
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "assets/catalog"
sys.path.insert(0, str(CATALOG / "scripts"))
from core import AVAILABLE_STACKS, CSV_CONFIG, search, search_stack  # noqa: E402
from design_system import DesignSystemGenerator  # noqa: E402
sys.path.insert(0, str(ROOT / "scripts"))
from journeys import journey_tests  # noqa: E402

RECIPES = {
    "dashboard": {
        "terms": ["dashboard", "dashbord", "analytics", "kpi", "kpis", "telemetry", "fleet", "operations console", "reporting view", "monitoring", "metrics", "trading terminal", "admin dashboard", "data table", "reports", "observability", "control room", "data visualization", "data viz", "visualization", "charts"],
        "regions": ["Scope and freshness", "Exceptions and primary comparison", "Contributors and trends", "Records and actions", "Selected-record detail"],
        "journey": ["Set scope", "Notice exception", "Compare", "Select record", "Inspect evidence", "Act", "Confirm", "Return with scope retained"],
        "style": "data-dense-dashboard", "density": 8,
        "components": ["filter toolbar", "comparison chart", "sortable table", "detail panel", "status feedback"],
        "states": ["loading", "empty", "no results", "partial", "stale", "error", "success"],
    },
    "ai-workspace": {
        "terms": ["copilot", "ai assistant", "chatbot", "llm", "ai agent", "ai search", "ai writing", "prompt", "agentic", "ai chat", "assistant"],
        "regions": ["Task and active scope", "Input and sources", "Proposal and evidence", "Preview or diff", "Review controls", "History and recovery"],
        "journey": ["Set task", "Supply context", "Generate", "Inspect sources and changes", "Edit or reject", "Approve bounded action", "Verify result", "Undo or recover"],
        "style": "minimalism-and-swiss-style", "density": 6,
        "components": ["context controls", "composer", "source citations", "diff preview", "approval controls", "execution log"],
        "states": ["idle", "generating", "partial", "uncertain", "denied", "failed", "success", "undone"],
    },
    "expert-tool": {
        "terms": ["editor", "canvas", "ide", "inspector", "direct manipulation", "design tool", "plugin ui", "figma plugin", "whiteboard", "builder", "node editor", "video editor", "spreadsheet", "code editor"],
        "regions": ["Tool navigation", "Objects and layers", "Primary canvas", "Selection inspector", "History/status"],
        "journey": ["Open object", "Select", "Inspect", "Modify", "Preview", "Undo/redo", "Save/export"],
        "style": "minimalism-and-swiss-style", "density": 9,
        "components": ["tool rail", "tree", "canvas", "properties panel", "history controls"],
        "states": ["empty", "selected", "editing", "dirty", "saving", "error", "saved"],
    },
    "public-site": {
        "terms": ["government", "institution", "institutional", "authority", "museum", "public service", "publications", "nonprofit", "non-profit", "ngo", "university", "library", "council", "municipal", "ministry", "foundation", "investor relations", "annual report", "charity"],
        "regions": ["Identity and accessible navigation", "Institutional purpose", "Audience pathways", "Services or mandate", "Publications and governance", "Search/contact"],
        "journey": ["Orient", "Choose information need", "Find authoritative detail", "Inspect document/source", "Download or contact", "Return"],
        "style": "minimalism-and-swiss-style", "density": 4,
        "components": ["global navigation", "search", "audience links", "document listing", "detail page", "contact"],
        "states": ["default", "searching", "no results", "unavailable document", "error"],
    },
    "content-site": {
        "terms": ["blog", "news", "news site", "magazine", "editorial", "documentation", "docs site", "docs", "knowledge base", "help center", "help centre", "wiki", "articles", "publication", "podcast site", "recipe site"],
        "regions": ["Identity and navigation", "Featured or latest content", "Browse by topic", "Article or document reading view", "Related content and next step", "Search/subscribe"],
        "journey": ["Arrive", "Scan", "Search or browse", "Read", "Navigate within content", "Find related", "Subscribe, share, or return"],
        "style": "minimalism-and-swiss-style", "density": 4,
        "components": ["site navigation", "search", "article list", "reading view", "table of contents", "related links"],
        "states": ["default", "searching", "no results", "loading", "missing article", "error"],
    },
    "commerce": {
        "terms": ["shop", "ecommerce", "e-commerce", "online store", "product detail", "product page", "cart", "checkout", "merchandise", "storefront", "marketplace", "catalog"],
        "regions": ["Browse and search", "Product media and details", "Options and availability", "Cart and totals", "Checkout", "Order confirmation"],
        "journey": ["Browse", "Inspect product", "Choose options", "Add to cart", "Review totals", "Submit", "Confirm/recover"],
        "style": "minimalism-and-swiss-style", "density": 4,
        "components": ["search/filter", "product media", "variant selector", "cart", "checkout form", "confirmation"],
        "states": ["loading", "empty cart", "unavailable", "validation error", "processing", "failed", "success"],
    },
    "transaction": {
        "terms": ["booking", "appointment", "registration", "sign up", "signup", "sign-up", "application form", "payment", "reservation", "wizard", "multi-step form", "sign up flow", "login", "log in", "onboarding flow", "renewal", "form"],
        "regions": ["Task orientation", "Inputs and choices", "Review", "Submission status", "Confirmation and next action"],
        "journey": ["Start", "Enter", "Validate", "Review", "Submit once", "Confirm", "Edit or retry"],
        "style": "minimalism-and-swiss-style", "density": 5,
        "components": ["form fields", "progress", "review summary", "error summary", "submission status"],
        "states": ["default", "invalid", "loading", "interrupted", "error", "success"],
    },
    "mobile-app": {
        "terms": ["mobile", "mobile app", "iphone", "ipad", "watchos", "ios", "ios app", "android", "android app", "itinerary", "wayfinding", "tourist app", "chat app", "delivery app", "fitness app", "app screens", "watch app", "onboarding screens"],
        "regions": ["Current task", "Primary content", "Contextual action", "Task detail", "Navigation and saved state"],
        "journey": ["Open", "Orient", "Discover", "Select", "Act", "Receive feedback", "Edit/save", "Return"],
        "style": "minimalism-and-swiss-style", "density": 5,
        "components": ["app navigation", "content list", "detail", "primary action", "feedback", "saved items"],
        "states": ["loading", "empty", "offline", "permission denied", "error", "success"],
    },
    "marketing": {
        "terms": ["landing page", "marketing", "campaign", "sales page", "promote", "lead generation", "homepage", "home page", "waitlist", "pricing page", "newsletter", "email template", "website", "launch page", "microsite"],
        "regions": ["Identity and literal offer", "Relevant subject imagery", "Value and proof", "Details and objections", "Conversion and contact"],
        "journey": ["Understand offer", "Inspect evidence", "Compare", "Choose action", "Submit or contact", "Confirm"],
        "style": "minimalism-and-swiss-style", "density": 3,
        "components": ["navigation", "hero", "evidence sections", "detail", "conversion form"],
        "states": ["default", "menu open", "invalid", "submitting", "error", "success"],
    },
    "portfolio": {
        "terms": ["portfolio", "case study", "case-study", "design story", "personal site", "resume site"],
        "regions": ["Identity and role", "Selected work", "Problem and actual contribution", "Decisions and evidence", "Outcomes and contact"],
        "journey": ["Understand role", "Select project", "Inspect contribution and proof", "Assess fit", "Contact"],
        "style": "minimalism-and-swiss-style", "density": 4,
        "components": ["project index", "project detail", "evidence figures", "outcome summary", "contact"],
        "states": ["default", "project open", "restricted evidence", "image failure"],
    },
    "brand-assets": {
        "terms": ["logo", "brand identity", "banner", "social graphic", "corporate identity", "icon set", "brand guidelines", "social post", "poster", "flyer"],
        "regions": ["Brand context", "Visual direction", "Asset variants", "Usage rules", "Exports and provenance"],
        "journey": ["Establish identity", "Create direction", "Produce variants", "Inspect actual output", "Export"],
        "style": "minimalism-and-swiss-style", "density": 3,
        "components": ["brand tokens", "asset composition", "variant gallery", "usage specification"],
        "states": ["draft", "review", "approved", "export failure"],
    },
    "presentation": {
        "terms": ["presentation", "slides", "slide deck", "pitch deck", "powerpoint", "keynote deck"],
        "regions": ["Audience and decision", "Narrative", "Evidence", "Implications", "Ask and next step"],
        "journey": ["Orient", "Follow argument", "Inspect evidence", "Decide", "Act"],
        "style": "minimalism-and-swiss-style", "density": 3,
        "components": ["slide master", "content layouts", "data charts", "navigation", "export"],
        "states": ["presenting", "overview", "reduced motion", "export"],
    },
    "existing-interface": {
        "terms": ["fix", "repair", "polish", "improve", "make it look", "clean this", "clean up", "redesign my", "restyle", "prettier", "modernize", "refresh my", "my website", "my app", "existing"],
        "regions": ["Preserve existing information architecture", "Correct demonstrated failures", "Complete affected states"],
        "journey": ["Reproduce", "Inspect current journey", "Correct", "Exercise affected path", "Check neighboring states"],
        "style": "preserve-existing", "density": 5,
        "components": ["reuse existing components"], "states": ["existing states", "reported failure", "recovery"],
    },
    "product-interface": {
        "terms": ["app", "workspace", "crm", "erp", "cms", "manage", "tool", "platform", "interface", "product", "admin panel", "admin", "back office", "backoffice", "settings", "kanban", "portal", "saas", "inbox", "scheduler", "calendar"],
        "regions": ["Navigation and scope", "Primary task workspace", "Records or content", "Details and actions", "Feedback/history"],
        "journey": ["Orient", "Choose object/task", "Inspect", "Create or edit", "Validate", "Save", "Return"],
        "style": "minimalism-and-swiss-style", "density": 6,
        "components": ["navigation", "toolbar", "record list", "detail/form", "feedback"],
        "states": ["loading", "empty", "no results", "editing", "invalid", "saving", "error", "success"],
    },
}


def normalized(value):
    value = str(value).casefold()
    return re.sub(r"\s+", " ", value.replace("dashbord", "dashboard").replace("web site", "website"))


NEGATION = re.compile(r"\b(?:not|no|without|instead of|rather than|(?:do not|don't|dont) (?:want|need))\s+(?:a |an |the |any |another )?((?:[\w-]+ ){0,2}[\w-]+)")
SPECIFIC = ("portfolio", "content-site", "commerce", "public-site", "transaction", "ai-workspace", "expert-tool", "presentation", "brand-assets")


def _term_score(text, term):
    return (3 if " " in term else 2) if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text) else 0


def classify_detail(request):
    """Lexical artifact proposal with runner-up and confidence. Not a semantic oracle."""
    raw = normalized(request)
    if raw and not re.search(r"[a-z]", raw):
        return {"artifact": "product-interface", "confidence": "none", "runner_up": None, "scores": {},
                "reasons": ["request contains no Latin-script words; the lexical planner cannot interpret it", "agent must classify the artifact and pass --artifact"]}
    negated = [m.group(1) for m in NEGATION.finditer(raw)]
    text = NEGATION.sub(" ", raw)
    scores = {name: sum(_term_score(text, t) for t in row["terms"]) for name, row in RECIPES.items()}
    if "dashboard" in text:
        scores["dashboard"] += 4
    if any(t in text for t in ["copilot", "ai assistant", "chatbot", "ai agent"]):
        scores["ai-workspace"] += 4
    if re.search(r"\b(?:landing page|marketing (?:site|website)|sales page)\b", text):
        scores["marketing"] += 10
    elif re.search(r"\bwebsite\b", text) and not any(scores[k] >= 2 for k in SPECIFIC):
        scores["marketing"] += 2
    if re.search(r"\b(?:flow|form|wizard|steps?)\b", text) and scores["transaction"]:
        scores["transaction"] += 3
    if re.search(r"\b(?:my|our|the|this|existing) (?:[\w-]+ ){0,2}(?:website|site|app|page|screen|dashboard|ui|form|flow)\b", text) and re.search(r"\b(?:fix|improve|polish|redesign|restyle|prettier|faster|clean|modernize|refresh)\b", text):
        scores["existing-interface"] += 6
    # Ties favour the more specific surface over generic marketing/product defaults.
    ranked = sorted(scores, key=lambda k: (-scores[k], 0 if k in SPECIFIC else 1, list(RECIPES).index(k)))
    top, second = ranked[0], ranked[1]
    reasons = ["lexical proposal; validate against project evidence"]
    if negated:
        reasons.append("ignored negated terms: " + ", ".join(negated))
    if not scores[top]:
        return {"artifact": "product-interface", "confidence": "none", "runner_up": None, "scores": {},
                "reasons": reasons + ["unspecified artifact; proposed task-oriented prototype"]}
    gap = scores[top] - scores[second]
    confidence = "high" if gap >= 4 else "medium" if gap >= 2 else "low"
    reasons.append(f"matched:{top}")
    if confidence == "low":
        reasons.append(f"close alternative:{second}; the request may span both surfaces")
    return {"artifact": top, "confidence": confidence, "runner_up": second if scores[second] else None,
            "scores": {k: v for k, v in scores.items() if v}, "reasons": reasons}


def classify(request):
    detail = classify_detail(request)
    return detail["artifact"], detail["reasons"]


DARK_FALSE_FRIENDS = r"dark (?:chocolate|roast|beer|matter|web|souls|horse|side|knight|age|ages|skin|hair|wood|room)"


def wants_dark(text):
    text = re.sub(DARK_FALSE_FRIENDS, " ", text)
    text = NEGATION.sub(" ", text)
    if re.search(r"\blight (?:mode|theme) only\b|\blight only\b", text):
        return False
    return bool(re.search(r"\bdark\b", text))


def detect_stack(project):
    package = project / "package.json"
    if package.exists():
        try:
            value = json.loads(package.read_text())
            deps = {**value.get("dependencies", {}), **value.get("devDependencies", {})}
        except (ValueError, OSError, TypeError):
            return "unknown", "package.json could not be read; inspect manually"
        for dependency, stack in [("next", "nextjs"), ("react-native", "react-native"), ("nuxt", "nuxtjs"), ("@angular/core", "angular"), ("astro", "astro"), ("svelte", "svelte"), ("vue", "vue"), ("react", "react")]:
            if dependency in deps:
                return stack, f"package.json:{dependency}"
    for marker, stack in [("pubspec.yaml", "flutter"), ("composer.json", "laravel"), ("Package.swift", "swiftui")]:
        if (project / marker).exists():
            return stack, marker
    if list(project.glob("*.xcodeproj")):
        return "swiftui", "Xcode project; inspect UIKit/SwiftUI before implementation"
    if list(project.glob("*.csproj")):
        return "unknown", "C# project; inspect actual desktop framework"
    return "html-tailwind", "no stack detected; standalone HTML prototype proposal, no Tailwind dependency implied"


FALLBACK_STACKS = {
    "Sans Serif": ["system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
    "Serif": ["Georgia", "Times New Roman", "serif"],
    "Monospace": ["ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
    "Display": ["system-ui", "sans-serif"],
    "Handwriting": ["system-ui", "sans-serif"],
}
# Display cuts that read poorly at UI text sizes even when catalogued as Sans/Serif.
DISPLAY_CUTS = re.compile(r"(?i)\b(?:display|sc|poster|decorative)\b|cormorant|playfair|orbitron|comic|baloo|lobster|pacifico|bebas|abril|righteous|audiowide|russo|bungee|monoton|cinzel|great vibes|press start")
FUNCTIONAL = {"dashboard", "expert-tool", "product-interface", "ai-workspace", "transaction", "commerce", "mobile-app", "existing-interface"}
# Readable fallback pairings; all are bundled with licenses, so scaffolds can embed them offline.
FUNCTIONAL_PAIRS = [("Instrument Sans", "Instrument Sans"), ("Work Sans", "Work Sans"), ("Outfit", "Work Sans"), ("Bricolage Grotesque", "Instrument Sans")]
CONTENT_PAIRS = [("Instrument Serif", "Instrument Sans"), ("Instrument Serif", "Work Sans"), ("Young Serif", "Instrument Sans"), ("Bricolage Grotesque", "Work Sans")]
SCRIPTS = {
    # script: (unicode range, request keywords, locale prefixes, catalog subset, preferred family, rtl)
    "arabic": (r"[\u0600-\u06ff\u0750-\u077f]", ["arabic", "persian", "farsi", "urdu"], ["ar", "fa", "ur"], "arabic", "Noto Sans Arabic", True),
    "hebrew": (r"[\u0590-\u05ff]", ["hebrew"], ["he", "iw"], "hebrew", "Noto Sans Hebrew", True),
    "cyrillic": (r"[\u0400-\u04ff]", ["russian", "ukrainian", "cyrillic", "bulgarian", "serbian"], ["ru", "uk", "bg", "sr", "kk"], "cyrillic", "Noto Sans", False),
    "greek": (r"[\u0370-\u03ff]", ["greek"], ["el"], "greek", "Noto Sans", False),
    "devanagari": (r"[\u0900-\u097f]", ["hindi", "marathi", "nepali", "devanagari"], ["hi", "mr", "ne"], "devanagari", "Noto Sans Devanagari", False),
    "bengali": (r"[\u0980-\u09ff]", ["bengali", "bangla"], ["bn"], "bengali", "Noto Sans Bengali", False),
    "tamil": (r"[\u0b80-\u0bff]", ["tamil"], ["ta"], "tamil", "Noto Sans Tamil", False),
    "thai": (r"[\u0e00-\u0e7f]", ["thai"], ["th"], "thai", "Noto Sans Thai", False),
    "japanese": (r"[\u3040-\u30ff]", ["japanese"], ["ja"], "japanese", "Noto Sans JP", False),
    "korean": (r"[\uac00-\ud7af]", ["korean"], ["ko"], "korean", "Noto Sans KR", False),
    "chinese-simplified": (r"[\u4e00-\u9fff]", ["chinese", "mandarin", "simplified chinese"], ["zh-cn", "zh-hans", "zh-sg", "zh"], "chinese-simplified", "Noto Sans SC", False),
    "chinese-traditional": (r"(?!x)x", ["traditional chinese", "cantonese"], ["zh-tw", "zh-hant", "zh-hk"], "chinese-traditional", "Noto Sans TC", False),
}


@functools.lru_cache(maxsize=1)
def font_catalog():
    with (CATALOG / "data/google-fonts.csv").open(encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    def weights(r):
        axis = re.search(r"wght:\s*(\d+)\.\.(\d+)", r["Variable Axes"])
        if axis:
            return {"range": (int(axis.group(1)), int(axis.group(2)))}
        return {"static": sorted({int(w) for w in re.findall(r"\b([1-9]00)\b", r["Styles"])})}
    return {r["Family"]: {"category": r["Category"], "subsets": {x.strip() for x in r["Subsets"].split("|") if x.strip()}, "weights": weights(r),
                          "rank": int(r["Popularity Rank"]) if r["Popularity Rank"].isdigit() else 10**6} for r in rows}


def google_weights(family, wanted=(400, 500, 600, 700)):
    """Weights Google Fonts CSS2 will accept; one invalid weight fails the whole request."""
    info = font_catalog().get(family, {}).get("weights")
    if not info:
        return [400, 700]
    if "range" in info:
        lo, hi = info["range"]
        return [w for w in wanted if lo <= w <= hi] or [lo]
    return [w for w in wanted if w in info["static"]] or info["static"][:1] or [400]


def font_category(family):
    return font_catalog().get(family, {}).get("category", "Sans Serif")


def font_unsuitable(family, role, artifact, density):
    """Return a reason when a catalog font is a poor fit for this role, else None."""
    category = font_category(family)
    functional = artifact in FUNCTIONAL
    if category == "Handwriting":
        return "handwriting face"
    if role == "body":
        if category in {"Display", "Monospace"}:
            return f"{category.lower()} face for body text"
        if DISPLAY_CUTS.search(family):
            return "display cut for body text"
        if functional and category == "Serif" and density >= 6:
            return "serif body in a dense working interface"
    if role == "heading" and functional:
        if category in {"Display", "Monospace"} or DISPLAY_CUTS.search(family):
            return f"{'display cut' if DISPLAY_CUTS.search(family) else category.lower()} heading in a working interface"
    return None


def detect_scripts(request, locales):
    found = []
    text = normalized(request)
    for script, (pattern, words, prefixes, *_rest) in SCRIPTS.items():
        if re.search(pattern, request) or any(re.search(r"\b" + re.escape(w) + r"\b", text) for w in words) \
                or any(l.lower() == p or l.lower().startswith(p + "-") for l in locales for p in prefixes):
            found.append(script)
    return found


def script_font(script, latin_families):
    subset, preferred = SCRIPTS[script][3], SCRIPTS[script][4]
    catalog = font_catalog()
    if all(subset in catalog.get(f, {}).get("subsets", set()) for f in latin_families):
        return None  # chosen Latin families already cover this script
    if preferred in catalog and subset in catalog[preferred]["subsets"]:
        return preferred
    options = sorted((v["rank"], k) for k, v in catalog.items() if subset in v["subsets"] and v["category"] == "Sans Serif")
    return options[0][1] if options else None


def font_stack(primary, script_fonts):
    stack = [primary, *[f for f in script_fonts if f and f != primary], *FALLBACK_STACKS.get(font_category(primary), FALLBACK_STACKS["Sans Serif"])]
    seen = []
    for name in stack:
        if name not in seen:
            seen.append(name)
    return seen


def css_stack(stack):
    generic = {"serif", "sans-serif", "monospace", "system-ui", "cursive", "fantasy", "ui-monospace", "-apple-system"}
    return ", ".join(n if n in generic else '"' + re.sub(r'[^\w -]', "", n) + '"' for n in stack)


def spacing_scale(density):
    """Continuous: density 1 -> 24px base, 5 -> ~16px, 10 -> 8px; ratios stay constant."""
    base = 24 - (density - 1) * (16 / 9)
    snap = lambda v: max(2, int(round(v / 2) * 2))
    return {k: snap(base * r) for k, r in zip(["xs", "sm", "md", "lg", "xl", "2xl", "3xl"], [.25, .5, 1, 1.5, 2, 3, 4])}


def motion_tokens(motion):
    """Motion 1-10 scales durations; reduced-motion always overrides to 0."""
    return {"fast": 60 + motion * 12, "standard": 120 + motion * 22, "emphasis": 180 + motion * 40}


def luminance(value):
    rgb = [int(value.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    return sum(v * w for v, w in zip(rgb, [.2126, .7152, .0722]))


def contrast(a, b):
    lo, hi = sorted([luminance(a), luminance(b)])
    return (hi + .05) / (lo + .05)


def safe_colors(values):
    result = {}
    for key, value in values.items():
        if re.fullmatch(r"#[0-9a-fA-F]{6}", str(value)):
            result[key] = value.upper()
    return result


def adjust_for_contrast(fg, bg, minimum):
    """Shift lightness while keeping hue/saturation; fall back to black/white only if needed."""
    if contrast(fg, bg) >= minimum:
        return fg
    r, g, b = (int(fg.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, sat = colorsys.rgb_to_hls(r, g, b)
    direction = -1 if luminance(bg) > .18 else 1
    for step in range(1, 101):
        candidate_l = min(1, max(0, l + direction * step / 100))
        cr, cg, cb = colorsys.hls_to_rgb(h, candidate_l, sat)
        candidate = "#{:02X}{:02X}{:02X}".format(round(cr * 255), round(cg * 255), round(cb * 255))
        if contrast(candidate, bg) >= minimum:
            return candidate
    return max(["#000000", "#FFFFFF"], key=lambda c: contrast(c, bg))


TEXT_PAIRS = [("foreground", "background"), ("card_foreground", "card"), ("muted_foreground", "muted"), ("muted_foreground", "card"),
              ("on_primary", "primary"), ("on_secondary", "secondary"), ("on_accent", "accent"), ("on_destructive", "destructive")]


def ensure_pairs(colors, locked=()):
    """Text pairs need 4.5:1; control boundaries and focus need 3:1 (WCAG 1.4.3, 1.4.11).
    Supplied brand fills (locked) are never altered; their labels are adjusted and recorded instead."""
    checks = []
    for fg, bg in TEXT_PAIRS:
        entry = {"pair": [fg, bg], "minimum": 4.5, "criterion": "1.4.3 text"}
        if fg.startswith("on_") and bg not in locked and contrast(colors[fg], colors[bg]) < 4.5 and luminance(colors[fg]) > .5:
            # Filled control with light label: deepen the fill, keep the label (closer to design intent than black text).
            fill = adjust_for_contrast(colors[bg], colors[fg], 4.5)
            if fill not in ("#000000", "#FFFFFF"):
                entry["fill_adjusted_from"] = colors[bg]
                colors[bg] = fill
        adjusted = adjust_for_contrast(colors[fg], colors[bg], 4.5)
        if adjusted != colors[fg] and fg in locked:
            entry["label_adjusted_from"] = colors[fg]
        colors[fg] = adjusted
        entry["ratio"] = round(contrast(colors[fg], colors[bg]), 3)
        checks.append(entry)
    # Brand primary used as text (links, active navigation) is a separate role from primary as a fill.
    colors["primary_text"] = colors["primary"]
    for surface in ("card", "background"):
        colors["primary_text"] = adjust_for_contrast(colors["primary_text"], colors[surface], 4.5)
    for surface in ("card", "background"):
        checks.append({"pair": ["primary_text", surface], "ratio": round(contrast(colors["primary_text"], colors[surface]), 3), "minimum": 4.5, "criterion": "1.4.3 text"})
    colors.setdefault("control_border", colors["border"])
    for surface in ("card", "background"):
        colors["control_border"] = adjust_for_contrast(colors["control_border"], colors[surface], 3)
    for surface in ("card", "background"):
        colors["ring"] = adjust_for_contrast(colors["ring"], colors[surface], 3)
    for fg in ("control_border", "ring"):
        for surface in ("card", "background"):
            checks.append({"pair": [fg, surface], "ratio": round(contrast(colors[fg], colors[surface]), 3), "minimum": 3, "criterion": "1.4.11 non-text"})
    checks.append({"pair": ["border", "background"], "ratio": round(contrast(colors["border"], colors["background"]), 3), "minimum": None,
                   "criterion": "decorative divider only; never the sole boundary of a control"})
    return checks


def default_palette(theme):
    if theme == "dark":
        return dict(background="#151719", foreground="#F5F7F8", card="#1E2124", card_foreground="#F5F7F8", muted="#292D31", muted_foreground="#B7BEC5", primary="#87D8BE", on_primary="#111B17", secondary="#353C41", on_secondary="#FFFFFF", accent="#FFC47D", on_accent="#291B08", border="#454C53", control_border="#7A848D", destructive="#FF9B9B", on_destructive="#381010", ring="#87D8BE")
    return dict(background="#F5F7F7", foreground="#172326", card="#FFFFFF", card_foreground="#172326", muted="#E8EEEE", muted_foreground="#4A6064", primary="#136A55", on_primary="#FFFFFF", secondary="#DCECE7", on_secondary="#163C30", accent="#885018", on_accent="#FFFFFF", border="#C4D1D0", control_border="#7C8D8F", destructive="#B42332", on_destructive="#FFFFFF", ring="#136A55")


def slug(value):
    name = re.sub(r"[^a-z0-9]+", "-", str(value).lower()).strip("-")
    return name[:72] or "page-" + hashlib.sha256(str(value).encode()).hexdigest()[:8]


def atomic_write(path, content, replace=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not replace:
        return False
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        handle.write(content)
        temp = Path(handle.name)
    # NamedTemporaryFile creates 0600 files; project files should follow the user's umask.
    mask = os.umask(0)
    os.umask(mask)
    os.chmod(temp, 0o666 & ~mask)
    try:
        if replace:
            temp.replace(path)
        else:
            # Hard-link creation fails atomically if another writer created the destination.
            try:
                path.hardlink_to(temp)
            except FileExistsError:
                return False
    finally:
        temp.unlink(missing_ok=True)
    return True


def token_css(contract):
    visual = contract["visual"]
    lines = [":root {"]
    lines += [f"  --color-{k.replace('_', '-')}: {v};" for k, v in visual["colors"].items()]
    for key, value in visual["spacing"].items():
        lines.append(f"  --space-{key}: {value}px;")
    for key, value in visual["type_scale"].items():
        lines.append(f"  --type-{key}: {value}px;")
    stacks = visual.get("font_stacks") or {k: font_stack(visual["fonts"][k], []) for k in ["body", "heading"]}
    for key in ["body", "heading"]:
        lines.append(f"  --font-{key}: {css_stack(stacks[key])};")
    durations = visual.get("motion_tokens") or {"fast": 120, "standard": 220, "emphasis": 320}
    lines += ["  --color-scrim: rgb(0 0 0 / " + (".64" if visual.get("theme") == "dark" else ".48") + ");", "  --radius-control: 6px;", "  --radius-panel: 8px;"]
    lines += [f"  --duration-{k}: {v}ms;" for k, v in durations.items()]
    lines += ["}", "@media (prefers-reduced-motion: reduce) { :root { " + " ".join(f"--duration-{k}: 0ms;" for k in durations) + " } }"]
    return "\n".join(lines) + "\n"


def plan(request, project, context=None, artifact=None, stack=None, theme=None, density=None, variance=5, motion=3):
    context = {} if context is None else context
    if not isinstance(context, dict):
        raise ValueError("Context must be an object")
    if not isinstance(context.get("locale", "en"), str):
        raise ValueError("Locale must be a language tag string")
    if not isinstance(context.get("fonts", {}), dict) or any(k not in {"heading", "body"} for k in context.get("fonts", {})):
        raise ValueError("Fonts must map heading or body to family names")
    if "style" in context and (not isinstance(context["style"], str) or not context["style"].strip()):
        raise ValueError("Style must describe the project's chosen visual direction")
    detail = classify_detail(request)
    inferred, reasons = detail["artifact"], detail["reasons"]
    artifact = artifact or context.get("artifact") or inferred
    if artifact not in RECIPES:
        raise ValueError(f"Unknown artifact: {artifact}")
    recipe = RECIPES[artifact]
    detected, stack_source = detect_stack(project)
    stack = stack or context.get("stack") or detected
    if stack not in AVAILABLE_STACKS and stack != "unknown":
        raise ValueError("Unsupported stack; use catalog for adapters")
    text = normalized(request)
    theme = theme or context.get("theme") or ("dark" if wants_dark(text) else "light")
    if theme not in {"light", "dark"}:
        raise ValueError("Theme must be light or dark")
    density = density if density is not None else context.get("density", recipe["density"])
    for name, value in [("density", density), ("variance", variance), ("motion", motion)]:
        if not isinstance(value, int) or isinstance(value, bool) or not 1 <= value <= 10:
            raise ValueError(f"{name} must be 1-10")
    proposal = DesignSystemGenerator().generate(request, density=density, variance=variance, motion=motion)
    colors = default_palette(theme)
    raw_colors = safe_colors(proposal.get("colors", {}))
    if not proposal.get("reasoning_default"):
        bg = raw_colors.get("background", colors["background"])
        if (luminance(bg) < .12) == (theme == "dark"):
            colors.update({k: v for k, v in raw_colors.items() if k in colors})
    override = context.get("colors", {})
    if not isinstance(override, dict) or len(safe_colors(override)) != len(override) or any(k not in colors for k in override):
        wrong = [k for k in override if k not in colors] if isinstance(override, dict) else []
        raise ValueError((f"Unknown colour role: {', '.join(map(str, wrong))}. " if wrong else "Colours must be six-digit hex values such as #6B2D3C. ") + f"Roles: {', '.join(colors)}")
    colors.update(safe_colors(override))
    checks = ensure_pairs(colors, locked=set(override))
    locale = context.get("locale")
    locales = [locale] if locale else []
    scripts = detect_scripts(request, locales)
    rtl_scripts = [x for x in scripts if SCRIPTS[x][5]]
    bilingual = "bilingual" in text or "multilingual" in text or bool(scripts and re.search(r"[a-z]{3,}", text) and "english" in text)
    written_in = [x for x in scripts if re.search(SCRIPTS[x][0], request)]
    if not locale:
        # Script is observable, language is not (Arabic script may be Arabic, Persian, or Urdu): use BCP 47 'und-<Script>'.
        iso = {"arabic": "Arab", "hebrew": "Hebr", "cyrillic": "Cyrl", "greek": "Grek", "devanagari": "Deva", "bengali": "Beng", "tamil": "Taml",
               "thai": "Thai", "japanese": "Jpan", "korean": "Kore", "chinese-simplified": "Hans", "chinese-traditional": "Hant"}
        latin_words = len(re.findall(r"[a-z]{3,}", text))
        locale = "und-" + iso[written_in[0]] if written_in and latin_words < 2 else "en"
    fonts = {"heading": proposal["typography"]["heading"], "body": proposal["typography"]["body"]}
    supplied = context.get("fonts", {})
    rejected_fonts = []
    pairs = FUNCTIONAL_PAIRS if artifact in FUNCTIONAL else CONTENT_PAIRS
    fallback = pairs[int(hashlib.sha256(request.encode()).hexdigest(), 16) % len(pairs)]
    for index, role in enumerate(["heading", "body"]):
        if role in supplied:
            continue
        reason = font_unsuitable(fonts[role], role, artifact, density)
        if reason:
            rejected_fonts.append({"role": role, "family": fonts[role], "reason": reason, "replacement": fallback[index]})
            fonts[role] = fallback[index]
    fonts.update(supplied)
    if any(not isinstance(v, str) or not re.fullmatch(r"[\w -]{1,80}", v) for v in fonts.values()):
        raise ValueError("Font names must be plain family names")
    script_fonts = {x: script_font(x, set(fonts.values())) for x in scripts}
    script_fonts = {k: v for k, v in script_fonts.items() if v}
    stacks = {role: font_stack(fonts[role], list(script_fonts.values())) for role in ["heading", "body"]}
    compact = density >= 8
    scale = spacing_scale(density)
    durations = motion_tokens(motion)
    motion_reference = proposal.get("motion_snippet") or {}
    return {
        "schema_version": "1.0", "skill": "ux-ui-studio", "request": request,
        "artifact": artifact, "interpretation_basis": reasons,
        "classification": {"proposed": inferred, "confidence": detail["confidence"], "runner_up": detail["runner_up"], "overridden": artifact != inferred},
        "stack": stack, "stack_basis": stack_source,
        "locale": locale, "bilingual": bilingual,
        "direction": "rtl" if (locale.split("-")[0] in {"ar", "he", "fa", "ur", "yi", "ps"} or locale in {"und-Arab", "und-Hebr"}) else "ltr",
        "locale_basis": "context" if context.get("locale") else "observed script; language unconfirmed" if locale.startswith("und-") else "default; confirm content language",
        "script_requirements": [*scripts, "latin"] if scripts else ["latin"],
        "composition": recipe["regions"], "journey": recipe["journey"],
        "components": recipe["components"], "required_states": recipe["states"],
        "journey_tests": journey_tests(artifact),
        "visual": {"theme": theme, "style": context.get("style", recipe["style"]), "density": density,
            "variance": variance, "motion": motion, "colors": colors,
            "fonts": fonts, "script_fonts": script_fonts, "font_stacks": stacks,
            "font_categories": {r: font_category(fonts[r]) for r in ["heading", "body"]},
            "rejected_catalog_fonts": rejected_fonts, "spacing": scale, "motion_tokens": durations,
            "motion_reference": {k: motion_reference.get(k) for k in list(motion_reference)[:6]} if motion_reference else None,
            "dial_effects": {"density": f"spacing base {scale['md']}px; body {'14' if compact else '16'}px",
                             "motion": f"durations {durations['fast']}/{durations['standard']}/{durations['emphasis']}ms; zero under reduced motion",
                             "variance": "biases catalog_style_candidate only; the agent applies or rejects it"},
            "type_scale": {"caption": 12, "label": 13, "body": 14 if compact else 16, "section": 20, "title": 28, "display": 44},
            "contrast_checks": checks,
            "principle": "Task fit and explicit identity take precedence over catalog styling."},
        "catalog_sources": proposal.get("source_identities", {}),
        "catalog_style_candidate": proposal.get("style", {}),
        "rejected_catalog_structure": proposal.get("pattern", {}) if artifact not in {"marketing", "brand-assets", "presentation"} else None,
        "assets": context.get("assets", []), "data": context.get("data", []),
        "assumptions": ["Visual values are proposed defaults until reconciled with the existing product system.", "No live data or backend integration is implied by this plan."],
        "open_decisions": context.get("open_decisions", []),
        "verification": {"rendered": "not_run", "interactions": "not_run", "data": "not_run", "status": "planned"},
    }


def persist(contract, project, page=None, revise=False):
    directory = project / ".ux-ui-studio"
    master = directory / "MASTER.json"
    existing = None
    existed_before = master.exists()
    if master.exists():
        existing = json.loads(master.read_text())
        if existing.get("schema_version") != "1.0" or "visual" not in existing:
            raise ValueError("Existing master is incompatible; inspect before migration")
    if not existing or revise:
        if not atomic_write(master, json.dumps(contract, indent=2) + "\n", replace=revise):
            existing = json.loads(master.read_text())
        else:
            atomic_write(directory / "tokens.css", token_css(contract), replace=revise)
            existing = contract
    elif not (directory / "tokens.css").exists():
        atomic_write(directory / "tokens.css", token_css(existing))
    created = []
    journeys = directory / "journeys.json"
    if not journeys.exists():
        atomic_write(journeys, json.dumps({"journeys": contract["journey_tests"]["journeys"]}, indent=2) + "\n")
    if page:
        path = directory / "pages" / (slug(page) + ".json")
        payload = {"page": page, "artifact": contract["artifact"], "journey": contract["journey"],
            "master": "../MASTER.json", "overrides": {}, "request": contract["request"],
            "verification": {"rendered": "not_run"}}
        if atomic_write(path, json.dumps(payload, indent=2) + "\n", replace=revise):
            created.append(str(path))
    return {"status": "saved" if not existed_before or revise else "master_preserved", "master": str(master), "page_files_created": created, "contract": existing}


def chart_spec(path, x, ys, library, source=None):
    if not ys or len(set(ys)) != len(ys) or x in ys:
        raise ValueError("Select distinct metric fields separate from the x field")
    if library not in {"echarts", "highcharts", "chartjs", "plotly"}:
        raise ValueError("Unsupported chart library")
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
    else:
        rows = json.loads(path.read_text())
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        raise ValueError("Supply a non-empty array of records or CSV")
    values = []
    for row in rows:
        if x not in row or any(y not in row for y in ys):
            raise ValueError("Every record must contain the x field and selected y fields")
        item = {x: row[x]}
        for y in ys:
            value = row[y]
            if value in (None, ""):
                item[y] = None
            elif isinstance(value, bool):
                raise ValueError("Booleans are not metric values")
            else:
                item[y] = float(value)
                if not math.isfinite(item[y]):
                    raise ValueError("Non-finite metric")
        values.append(item)
    labels = [r[x] for r in values]
    series = [{"name": y, "data": [r[y] for r in values]} for y in ys]
    if library == "echarts":
        options = {"tooltip": {"trigger": "axis"}, "xAxis": {"type": "category", "data": labels}, "yAxis": {"type": "value"}, "series": [{**s, "type": "line", "connectNulls": False} for s in series], "aria": {"enabled": True}}
    elif library == "highcharts":
        options = {"xAxis": {"categories": labels}, "series": [{**s, "type": "line", "connectNulls": False} for s in series], "accessibility": {"enabled": True}}
    elif library == "chartjs":
        options = {"type": "line", "data": {"labels": labels, "datasets": [{"label": s["name"], "data": s["data"], "spanGaps": False} for s in series]}}
    else:
        options = {"data": [{"x": labels, "y": s["data"], "name": s["name"], "type": "scatter", "mode": "lines+markers", "connectgaps": False} for s in series]}
    return {"library": library, "source": source or "supplied file; provenance not independently verified", "fields": [x, *ys], "row_count": len(values), "missing_rule": "null remains a gap; zero remains zero", "options": options, "accessible_table": values, "rendered": False, "required_before_release": ["metric definition", "units", "time range", "baseline", "library license", "summary and keyboard/data access", "render verification"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("plan")
    p.add_argument("--request", required=True)
    p.add_argument("--project-root", type=Path, required=True)
    p.add_argument("--context", help="JSON file, or the JSON itself")
    p.add_argument("--artifact", choices=RECIPES)
    p.add_argument("--stack", choices=[*AVAILABLE_STACKS, "unknown"])
    p.add_argument("--theme", choices=["light", "dark"])
    for name in ["density", "variance", "motion"]:
        p.add_argument("--" + name, type=int, choices=range(1, 11), default=None if name == "density" else (5 if name == "variance" else 3))
    p.add_argument("--save", action="store_true")
    p.add_argument("--revise", action="store_true")
    p.add_argument("--page")
    p = commands.add_parser("search")
    p.add_argument("query")
    p.add_argument("--domain", choices=CSV_CONFIG)
    p.add_argument("--stack", choices=AVAILABLE_STACKS)
    p.add_argument("--limit", type=int, choices=range(1, 21), default=3)
    commands.add_parser("catalog")
    p = commands.add_parser("prototype")
    p.add_argument("--project-root", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p = commands.add_parser("chart-spec")
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--x", required=True)
    p.add_argument("--y", nargs="+", required=True)
    p.add_argument("--library", choices=["echarts", "highcharts", "chartjs", "plotly"], default="echarts")
    p.add_argument("--source")
    args = parser.parse_args()
    try:
        if args.command == "plan":
            context = json.loads(args.context if args.context.lstrip().startswith("{") else Path(args.context).read_text(encoding="utf-8")) if args.context else {}
            if not isinstance(context, dict):
                raise ValueError("Context must be an object")
        if args.command == "plan":
            value = plan(args.request, args.project_root.resolve(), context, args.artifact, args.stack, args.theme, args.density, args.variance, args.motion)
            if args.save:
                value = persist(value, args.project_root.resolve(), args.page, args.revise)
        elif args.command == "search":
            value = search_stack(args.query, args.stack, args.limit) if args.stack else search(args.query, args.domain, args.limit)
        elif args.command == "catalog":
            value = {"domains": {}, "stacks": AVAILABLE_STACKS, "license": "MIT; see assets/catalog/LICENSE and references/catalogs.md"}
            for name, config in CSV_CONFIG.items():
                with (CATALOG / "data" / config["file"]).open(encoding="utf-8-sig") as handle:
                    value["domains"][name] = {"file": config["file"], "rows": len(list(csv.DictReader(handle)))}
        elif args.command == "prototype":
            from prototype import create_prototype
            value = create_prototype(args.project_root.resolve(), args.output.resolve())
        else:
            value = chart_spec(args.data, args.x, args.y, args.library, args.source)
        print(json.dumps(value, indent=2, ensure_ascii=False))
    except (ValueError, OSError, KeyError, TypeError) as error:
        parser.exit(2, f"Error: {error}\n")


if __name__ == "__main__":
    main()
