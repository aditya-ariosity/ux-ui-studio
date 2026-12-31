# Verification and Visual Correction

## Verify the actual artifact

Run syntax/build checks appropriate to the implementation. Open it in an available browser or native preview. A source file, screenshot from another project, or successful compile is not a render check.

Inspect narrow, medium, and wide content-relevant sizes plus text zoom, long content, and RTL when relevant. Exercise the main journey and recovery. Check real image/font loading, page overflow, cut-off panels, overlay focus, sticky content, names/roles/states, data correctness, and console/network failures.

Use the bundled `inspect.mjs` when Playwright and a browser already exist. It loads a fresh page for every width and state and records captures plus measured observations: `fonts_unavailable` (a declared family that renders identically to two fallbacks), `offscreen_controls` (annotated when inside a horizontal scroller, because a hidden row action or status is still a defect), page overflow, unnamed controls, images, console/network failures, and `contrast`: every visible text element measured against the first opaque background behind it (alpha and opacity composited), flagged below 4.5:1, or 3:1 for large text, with disabled controls exempt. Text over images, gradients, filters or blend modes is counted in `indeterminate_elements`, not passed; check those visually. This contrast check runs even when axe-core is unavailable. axe-core runs when resolvable from the project, `--module-root` (repeatable), or `--axe-path`; its own stylesheet re-fetches are recorded as side effects, not page failures. Otherwise `axe` reads `not_available`.

`--states default,empty,error,long` exercises the optional prototype fixture hooks; real apps need their own scenario interactions. A missing hook, a hook that declines the state, or a hook that produces no observable change is an unexecuted state, not a pass. Use `--dir rtl`, `--color-scheme dark`, `--motion no-preference`, and `--widths` to cover mirroring, theme, motion, and content-relevant sizes.

Use `--executable <browser-path>` for an existing compatible runtime and `--module-root <node_modules-directory>` when Playwright is installed outside the project. Repeat `--browser-arg=<flag>` only for launch flags required by that known runtime. The runner isolates viewport runs in separate browser instances. A test-only portable browser may be placed in the project when the environment permits ordinary dependency setup; do not modify system packages or promise that every host has a browser.

If dependencies are unavailable, use a host browser/preview or relevant audit tool. If rendering remains blocked, state that limitation and complete available code/data checks. Never download/install an OS dependency silently or fabricate screenshots, axe findings, task completion, or conformance.

## Show a first draft early

`verify.mjs --look` opens the page at phone and desktop width and reports script errors, missing files, an empty page or sideways overflow. It takes a few seconds, exits 5 at best, and proves nothing else. Use it once, to tell the user that a first draft can be opened while the real checks run. Say that it is unchecked.

## Prove the journeys

`verify.mjs` runs both scripts below at once and prints one short list. `--serve <folder>` opens a folder of static files on this computer only, with no preview server to start; use the single scripts only to look closer at one thing. Its details are in `verify.json`, `inspection/report.json` and `journeys/journeys.json` in the output folder.

`inspect.mjs` audits single controls; `journey.mjs` proves paths. A control that opens a picker passes the audit even if choosing from the picker changes nothing, so every critical action needs a journey that ends by checking the record it was meant to change.

A spec is `{"journeys": [{"name", "critical", "keyboard", "widths", "steps"}]}`. Write steps as short lines:

| Line | Meaning |
|---|---|
| `click Save`, `click Move @ Kofi` | Button, link, tab, menu item or choice by its name; `@` picks the one in the row or card with that text |
| `fill Guest name = Mei`, `select Table = 4`, `check Vegan`, `uncheck Vegan` | Fields by label, typed key by key; `fill Notes =` empties one |
| `press Escape`, `reload`, `goto /page`, `wait 300` | |
| `see 3 guests`, `not see Mei`, `in view Guest name` | Text anywhere on the page; `in view` means on screen without scrolling |
| `value Guest name = Mei`, `focus Save`, `url #done` | |
| `changed`, `honest` | The last action changed something visible; nothing claims to be sent, paid or booked without saying it is a demo |

An exact name wins over a partial one. When a line cannot say it, use an object instead. Actions: `click`, `fill`, `select`, `check`, `uncheck`, `press`, `reload`, `goto`, `wait`. Expectations: `changed`, `visible`, `in_view`, `hidden`, `text`, `no_text`, `count`, `url`, `focus`, `value`, `no_undisclosed_side_effects`. Targets use `role`+`name`, `label`, `text`, `placeholder`, `testid` or `css`, with optional `within`, `nth` and `exact`. A control the runner cannot find by its name is usually one assistive technology cannot find either.

For a tool, start with a journey whose only step is `in_view` on the main field, record or canvas: it proves that a first-time visitor sees the work without clicking or scrolling, at each width. `visible` also passes for something below the fold; `in_view` does not.

Journeys run up to four at a time on a local preview, each in its own browser context; one that fails is run again alone, with longer waits, before it is reported. The same failure at another width is not run a third time. Contexts share a server: if journeys change the same server data, mark them `"serial": true` or pass `--concurrency 1`. Remote sites are always run one at a time unless you say otherwise. Actions and expectations wait up to 2.5 seconds for the page, so add a `wait` only for something slower.

`--failed` carries over journeys that passed with exactly the same steps and reruns the rest. It clicks every control again only if that found something last time. It cannot report a pass, because a fix can break something that worked: finish with one full run.

Cover at least the main task to its end, one failure or empty path, and undo, back or cancel. Do not weaken an expectation to get a pass. Read `inert_actions`, `undisclosed_side_effects` and `console_errors` as well as the step results, and look at the final screenshots.

The control audit covers what is visible on first load. Controls inside panels, dialogs or later steps need a journey. Remote sites are audited only with `--controls on`, which skips controls that pay, delete, send or submit; use `--controls off` to disable it.

## Judge craft independently

Check the rendered composition's focal hierarchy, alignment, grouping, typography, spacing rhythm, density, component anatomy, asset relevance, chart clarity, and purposeful motion. Compare against the resolved visual direction. Avoid using the agent's explanation as evidence of polish.

Record `View/state | Evidence | Consequence | Cause | Correction | Re-check`. Fix high-impact failures first, then correct consistency and finish. Use actual changes and captures, not a pass declaration that mirrors the checklist.

## Accessibility and interaction

Test keyboard order, focus, overlay return, names, errors/status, touch/gesture alternatives, reduced motion, contrast, reflow, and scaling as relevant. Automated rules cover only part of accessibility. Keep confirmed failures, risks, and untested criteria separate.

## Independent review

For complex tasks, a fresh reviewer should receive the artifact and user brief without the expected diagnosis. Use it when the host supports delegation. Resolve concrete findings and preserve disagreements. A self-review is useful but not independent evidence of user comprehension.
