# Implement the Experience

## Detect and reuse

Inspect dependencies, routes, CSS entry points, token sources, primitives, and tests. Use the existing framework and product component library. Catalog stack guidance covers React, Next.js, Vue, Svelte, Astro, Nuxt, Nuxt UI, Angular, Laravel, HTML/Tailwind, shadcn, SwiftUI, React Native, Flutter, Jetpack Compose, Three.js, JavaFX, WPF, WinUI, UWP, Avalonia, and Uno. Verify current versions from official documentation; catalog dates do not prove compatibility.

For a fresh web prototype with no chosen stack, plain HTML/CSS/JS can complete the task. Label that choice. Do not impose a framework because a catalog happens to contain it.

## Construction checklist

- Implement the actual routes/screens, main action, detail/edit, feedback, and recovery.
- Use semantic buttons, links, labels, tables, landmarks, and status. Reuse proven primitives for modal focus, comboboxes, calendars, drag/drop, and complex navigation.
- Share tokens and component anatomy. Use flexible grid tracks, min/max bounds, wrapping, intrinsic sizing, and logical properties. Keep overlays within the viewport and preserve visible focus.
- Use realistic fixtures for long labels, missing data, large values, translated content, narrow screens, loading, error, and stale state.
- Check numbers where they are typed, in lists as well as in forms. Refuse a negative, unclear or out-of-range value with a short message at the field; never strip characters to force one, or `-50` is saved as 50 and `5,5` as 55. Add and subtract money in whole cents, so a bill paid in parts ends at exactly 0.
- Reserve media dimensions. Load fonts deliberately. Avoid layout shift and expensive motion. Use the relevant performance catalog and measure rather than asserting budgets passed.
- Make actions change meaningful state, shown in the record that changed as well as in any confirmation. A toast over unchanged data is a fake action. Offer undo for reversible actions; for destructive ones name what will be lost and offer Cancel. Remove a control rather than ship it inert. Show missing values as words ("Never", "Not set"), not blanks or null. Do not hide a section the user asked for behind an unlabelled tab. Retain input on error; allow cancellation/retry where needed; persist only appropriate demo state and protect existing project data.

## Internal component and token toolkit

`assets/toolkit/ui-styling/references/` includes component, theming, responsive, accessibility, and utility examples. Its `scripts/` provides optional shadcn and Tailwind setup helpers. Inspect before running and follow the existing project; package installation requires the normal host authorization rules.

`assets/toolkit/design-system/scripts/generate-tokens.cjs` converts the adjacent starter token JSON to CSS/Tailwind. `validate-tokens.cjs` and `html-token-validator.py` offer heuristic token checks. Use them when that token structure fits the product. Never create a second system beside an established one.

The bundled catalogue and toolkit modules are reference/tool implementations, not independent skill dependencies. Resolve paths from this skill. The root workflow controls intent, permissions, source truth, and verification whenever older bundled wording conflicts.

## Completion versus scaffold

Working examples are in `assets/examples/dispatch/index.html` and `assets/examples/support/index.html`. The dispatch example includes filters, route details, focus return, and review/undo; support includes selected diffs, preview, apply, undo/redo, and recovery. Their recorded browser checks are in `assets/validation/`. Inspect behavior for implementation patterns; do not reuse their names, palette, or composition as a universal template. These are labeled local prototypes with fictional data and no live services.

`prototype` is an optional functional starting point with local sample state. Replace illustrative copy, adapt the layout, add missing screen-specific behavior, source actual assets/charts, and perform rendered review. The command deliberately reports `functional_scaffold`, not completed. It must not be the agent's stopping point for a full-build request.

When the chosen family is in the bundled font collection with its license, the scaffold embeds the actual font files and license text. Other families retain explicit external loading requirements in the result. A family name in a contract is not proof it loaded; verify the export, replace a failed request with an appropriate licensed local source, and re-check layout metrics.
