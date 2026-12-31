# Changelog

## 0.5.0 — unreleased

Focus: less waiting for the same result.

- For a new page, site or small app, `SKILL.md` is now one short page (7.4 KB instead of 17 KB): decide in a few lines, write the page once, check once, fix once. No planning step and no tests to write. Everything else (existing projects, repair, review, specification, thorough builds) follows `references/full-process.md`.
- New `verify.mjs --quick --serve <folder>`: one command that needs no test file. It inspects four widths, clicks the controls, and tries the forms with the new `probe.mjs`: sent empty, typed into key by key, sent filled in, reloaded. It reports errors that are away from their field, missing messages, fields that lose keys and entries that are gone after a reload.
- New `sheet.mjs`: the phone page as readable screens side by side, and the top of the desktop page, instead of one tall picture shrunk until nothing can be judged.
- The inspector names the element behind a page that is too wide, with the likely cause. It also reports text a person cannot read whole: cut off by its box, running out of it, or lying on other text. Text that can be scrolled into view or is meant for screen readers is left out.
- A logo or "back to top" link that has nothing to do at the top of the page is no longer reported as dead. A link to `#` with any other name still is.
- The form trial takes another day when the page says the chosen one is closed, and chooses again what depends on it.
- Lists put what is due soonest first, whatever its status, or say how they are ordered.
- The control audit counts opening a file chooser and printing as effects. Controls inside a sideways scroller are listed to check by eye, not to fix.
- Journey steps can be written as short lines, such as `click Save`, `click Move @ Kofi`, `fill Guest name = Mei` and `see 3 guests`. The object form still works.
- `journey.mjs` works styled radio buttons through their labels, and reaches the later choices of a radio group from the keyboard.
- Fewer and shorter check rounds:
  - `verify.mjs --serve <folder>` opens static files by itself, so there is no preview server to start.
  - `inspect.mjs` checks the widths side by side on local previews. If a small preview server drops a connection, that width is checked again alone, so it is not reported as a missing file.
  - A failing step gives up sooner the first time and is then run again alone with the full waits. The same failure at a second width is not run a third time.
  - A `--failed` round clicks every control again only if that found something last time. The full run always does.
- `fill` steps type one key at a time, as a person does. A field that loses its cursor or is replaced while someone types now fails, with what was typed and what the field holds. Entering the text in one go had hidden this.
- `verify.mjs --look` checks in a few seconds that a first draft opens, so the user can see it early, marked as unchecked. It never passes.
- Short test steps look inside an open dialog first, as a person would. `click Still owe` presses the filter called "Still owe 5", not a total labelled "Still owe". When `see` misses a name that only screen readers get, the report says which step to use instead.
- An unknown colour name in `--context` is answered with the list of names that work.
- "Clear samples" removes only the samples, never what the person added.
- Numbers people type are refused at the field, never forced: `-50` must not become 50. Money is counted in whole cents.
- On a phone, the result sits directly under the input that changes it, before lists, notices and extras.
- `studio.py plan --context` also accepts JSON on the command line.
- MCP server: `studio_verify` gains `quick`, `folder_path` and `look`; new `full-process` guide.
- Why: in the 0.4.1 trial, rounds with failing steps took 48 to 84 seconds and clean ones about 20.

## 0.4.1 — unreleased

- Tools open on the work itself. On a first visit, a maker, editor or composer opens on a ready blank document; a list or dashboard opens with labelled samples or with its add form beside the empty list. A message and a button alone no longer count.
- `journey.mjs`: new `in_view` expectation. It passes only if the target is on screen without scrolling, at each width.
- The planner adds a "First visit opens on the task" journey and rule for dashboards, AI workspaces, expert tools, mobile apps and product interfaces.
- Faster checks, same coverage:
  - New `scripts/verify.mjs` runs the inspector and the journeys side by side and prints one short list of what to fix, what did not run and which screenshots to open.
  - `journey.mjs` runs up to four journeys at a time on local previews. A failure is confirmed alone before it is reported. On two sample apps the same steps took about a quarter to a third of the time, with identical results.
  - `--failed` reruns only what did not pass. It reports `rerun_passed`, never `pass`: a full run is still needed before delivery.
  - Steps wait up to 2.5 seconds for the page to respond, so slow rendering and simulated requests are no longer reported as failures.
  - `SKILL.md`: check in rounds and fix everything found in one pass, instead of one problem at a time.
- `inspect.mjs`: pressing a toggle that is already on is no longer reported as a control that does nothing.
- `inspect.mjs`: a "skip to content" link that shows when it gets keyboard focus is no longer reported as off screen, covered or too small. One that stays hidden on focus is now reported. In a comparison of 0.4.1 drafts, this false alarm cost extra check rounds on two of four pages.
- Checks name the file behind a "Failed to load resource" error, and the browser's own request for `/favicon.ico` is no longer reported unless the page links to it.
- `journey.mjs`: when an expected text is missing, the report names the closest line on the page. The step still fails.
- MCP server: new `studio_verify` tool; `studio_journey` gains `only_failed` and `concurrency`.
- Why (speed): in the 0.4.0 trial, about half of the build time was spent waiting for browser checks.
- Why (first screen): in the 0.4.0 trial, an invoice maker opened on "No invoices yet" and a button. Judges preferred the plainer page that showed its editor straight away.

## 0.4.0 — unreleased

Focus: interfaces whose main task works, proven in a browser.

- New `scripts/journey.mjs`: runs the main user journeys step by step, by mouse or keyboard, at each width. Every step passes, fails or is not run. An unedited placeholder, a missing browser or a journey with no expectations is never a pass.
- `inspect.mjs` clicks every visible control once in an isolated page and reports the ones that do nothing, are covered, or lead to a broken link; destructive dialogs with no way out; and claims that a message was sent, a payment taken or a booking made when the page doesn't say it is a demo. It runs on local previews by default; on remote sites it needs `--controls on` and skips controls that pay, delete, send or submit.
- The planner returns `journey_tests` for all 14 artifact types: starting journeys plus behaviours that must hold. `--save` writes them to `.ux-ui-studio/journeys.json` and never overwrites your edits.
- `SKILL.md` and references: journeys are written before building and must pass before delivery. New guidance on fake actions, assistants without a model, ambiguous "Next" buttons and missing values.
- MCP server: new `studio_journey` tool; `studio_inspect` gains `audit_controls`.
- Why: the inspector measured the page but never used it, so nothing proved that the main task worked.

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
