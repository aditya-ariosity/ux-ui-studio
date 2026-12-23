# Resolve the Visual System

1. Inspect existing tokens, assets, typography, layout, and brand rules. Preserve valid constraints. Extract rather than approximate an exact reference.
2. Choose a task-appropriate composition: one dominant region, supporting information, and a deliberate reading/action sequence. A working tool opens to the working tool.
3. Resolve colors, type roles, font loading, spacing, surfaces, boundaries, icons, image treatment, and motion. Save and use the same values across pages.
4. Spend distinctiveness on one product-relevant element. Keep competing treatments quiet. Compare the result against the chosen direction, not against adjectives.

Write one concrete construction sentence before implementation: "The dominant region is __; supporting information sits __; typography uses __; the distinctive product element is __; narrow layouts preserve __." Bind it to actual code. Choose from catalog candidates by subject, reading task, technical cost, and identity. An unsuitable high-ranked candidate should be rejected with a better construction choice. The planner's minimal default is a fallback, not a universal design direction.

## Typography

Choose fonts for script coverage, optical character, density, and platform. Use the typography and google-fonts catalogs; verify actual loading. Define title, section, body, label, metadata, and numeric roles. Use tabular numerals in comparable data. Check adjacent role contrast, line height, long content, fallback metrics, and translation expansion. Do not shrink everything to conceal overflow.

For non-Latin, bilingual, and right-to-left work, the planner adds a per-script font to `visual.font_stacks` and proposes `direction`; an inferred `und-<Script>` locale means the script was observed but the language was not confirmed. Verify glyph coverage and shaping, line height for the script, reading order, mixed-direction identifiers (numbers, codes, URLs), logical CSS properties, numeral/date formatting, and mirrored navigation and icons. Inspect with `--dir rtl` when relevant. A font name in a stack is not verification. The generic scaffold remains English until localized; never label untranslated content as a finished localized interface.

## Color and surfaces

Use semantic foreground/background pairs. Keep text, control, focus, status, and chart-series roles distinct. Measure actual compositions including alpha, images, gradients, overlays, and state treatments. Static token contrast does not establish rendered accessibility. Do not force brand colors into every data series.

Use borders/elevation for actual structure. Avoid nested decorative cards and arbitrary surface fragmentation. Density reflects expertise and frequency, not a universal spacious style. Preserve precise comparison and identity in expert tools.

## Positive construction moves

| Weak treatment | Constructive alternative |
| --- | --- |
| Equal emphasis everywhere | One clear primary region; subordinate metadata and rare actions |
| Repeated feature cards | Group by the user's decision; combine narrative, comparison, or records where appropriate |
| Generic premium styling | Specific typography, actual product imagery, controlled whitespace, consistent details |
| Decorative empty space in tools | Useful records, comparison, context, and direct manipulation |
| Random animation | One causal transition or orientation cue with interruptible state and reduced-motion path |
| Recolored template | Change composition and information relationships when a new direction is requested |

## Persistence

`.ux-ui-studio/MASTER.json` is a proposed visual/product contract, not a replacement for an existing brand source. `tokens.css` binds values. `pages/<slug>.json` records scoped journeys and explicit exceptions. Read the existing master first. Never silently regenerate it because the next page has different keywords. Reconcile intentional changes with the authorized scope.
