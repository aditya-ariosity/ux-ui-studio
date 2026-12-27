# Changelog

## 0.3.0 — 2026-12-27

- New MCP server, `ux-ui-studio-mcp`, in the repository's `mcp/` folder, for MCP clients that don't load `SKILL.md` skills (Cursor, VS Code, Claude Desktop, Windsurf and others).
  - Tools: `studio_read_guide`, `studio_plan`, `studio_search`, `studio_catalog`, `studio_chart_spec`, `studio_scaffold` and `studio_inspect`. They run this folder's scripts unchanged, so the server and the skill behave the same way.
  - Prompt `ux_ui_studio`, plus resources for the workflow, the 9 references and the context template.
  - The package bundles this skill folder. Install with `uvx --from "git+https://github.com/aditya-ariosity/ux-ui-studio#subdirectory=mcp" ux-ui-studio-mcp`.
  - 15 end-to-end tests over stdio, including a real-browser render.
- The skill's workflow, references and scripts are unchanged from 0.2.2; only the version number moved.

## 0.2.2 — 2026-12-24

- `inspect.mjs` now measures text contrast itself on every run, with or without axe-core. Each visible text element is checked against the solid background behind it (alpha and opacity composited): below 4.5:1, or 3:1 for large text, it is a finding in `contrast.low_contrast_text`. Disabled controls are exempt. Text over images, gradients, filters or blend modes is counted as indeterminate, never as passing.
- `SKILL.md`: fix every low-contrast item before delivery. Light metallic or pastel accents used for small text usually need a darker text shade.
- New test: low-contrast text is caught without axe, large text uses the 3:1 bar, disabled controls are skipped, and gradient backgrounds are indeterminate.
- Why: in a trial run, the agent shipped gold `#b8924a` numerals on cream (2.55:1) because axe-core wasn't installed, so contrast went unchecked.

## 0.2.1 — 2026-12-23

Documentation only; no behaviour change.

- Clarified licensing: the workflow, references, planner, inspector, scaffold and tests are UX/UI Studio's own; the catalogue data and toolkit resources are bundled third-party files (MIT, UI UX Pro Max).
- Renamed `references/catalogs-and-attribution.md` to `references/catalogs.md`.
- `assets/manifest.json`: `upstream` became `third_party`.

## 0.2.0 — 2026-10-18

General-purpose hardening. Focus: tools that never report an unmeasured pass, sensible interpretation of any prompt, dials that change output, and a package that works after a plain unzip.

### Inspector (`scripts/inspect.mjs`)
- Font availability is measured from rendering (`fonts_unavailable`), not read from declared CSS. v0.1.0 reported `loaded` for fonts that never loaded.
- A missing, declining, or no-op state hook is reported as not executed. v0.1.0 counted unchanged screenshots as checked states.
- New `offscreen_controls` finds actions outside the viewport, including inside horizontal scrollers.
- Fresh page per width and state, so states no longer leak into each other.
- axe-core runs when resolvable (`--module-root`, repeatable, or `--axe-path`); its own stylesheet re-fetches are recorded as side effects, not page failures.
- New options: `--widths`, `--dir`, `--color-scheme`, `--motion`. New exit code 4 when nothing executed. Status `partial_requires_review` when some states were skipped.

### Planner (`scripts/studio.py`)
- Classifier: general product vocabulary, negation anywhere ("not a dashboard, a CRM"), ties favour specific surfaces, and every result carries `confidence` and `runner_up`. Non-Latin requests return `confidence: none` instead of a guess. Held-out set: 18/30 → 29/30.
- New `content-site` recipe for blogs, documentation, and help centers.
- Dark theme requires the word "dark" (no more "dark chocolate" or "darkroom" themes); negation respected.
- Density is continuous; motion sets duration tokens (zero under reduced motion); `visual.dial_effects` states what each dial changed.
- Contrast: hue-preserving adjustment; filled controls deepen their fill instead of getting black labels; supplied brand fills are never altered. New `control_border` (3:1, WCAG 1.4.11) and `primary_text` (4.5:1, for brand colour used as text) roles.
- Fonts: display, handwriting, and monospace faces are rejected for working interfaces, with reasons in `visual.rejected_catalog_fonts`; explicit fonts are never overridden. Category-correct fallback stacks. Per-script fonts for 12 scripts in `visual.font_stacks`; inferred locales use `und-<Script>`. Google Fonts requests use only weights that exist (an invalid weight failed the whole request).
- Created files follow the user's umask (v0.1.0 wrote 0600).

### Scaffold (`scripts/prototype.py`)
- Consumes spacing, radius, motion, scrim, and control-border tokens.
- Record tables stack by container width, so row actions stay visible beside a sidebar and on phones.
- Site header layout for content artifacts; dedicated content-site body with working search and no-result state.
- Embedded fonts use bundled Latin WOFF2 subsets: about 665 KB → 180 KB per scaffold.

### Package
- Dispatch example tokens moved out of a dot-folder that zip tools drop; the example rendered in a default serif with no tokens in v0.1.0. Its phone layout now keeps route status and actions visible.
- Added missing OFL license files for IBM Plex Serif and Instrument Serif.
- Toolkit token validator accepts Studio token sources (18 false errors → clean pass).
- 33 tests (from 18), including inspector negative controls and a license-compliance test.

### Known limits
- Lexical planner; one Chromium engine verified; no matched comparison against UI UX Pro Max.
- Toolkit image generators remain Gemini-only and optional.
