# Technical reference

[Back to UX/UI Studio](../README.md)

## How it works

`SKILL.md` takes the agent through eight stages:

1. **Interpret the request.** Restate it as `User | Job | Artifact | Scope | Main journey | Screens | Data/content | Existing system | Stack | Constraints | Done`. Classify the artifact and pick a mode:
   - **Build:** working screens, interactions, bindings and checked states.
   - **Repair:** reproduce, correct narrowly, re-check the affected journey.
   - **Review:** evidence, severity, causes and acceptance conditions.
   - **Specify:** an actionable specification.
   - **Explore:** alternatives, or one chosen direction when a finished build was requested.
2. **Resolve the production contract.** Set the stack, fidelity, tokens, content and the definition of done.
3. **Retrieve construction guidance.** Search the local catalogues and the stack-specific guidance.
4. **Complete the journey.** Cover every screen and state the main path needs.
5. **Build at the requested fidelity.**
6. **Create assets, charts and content.** Charts keep missing data as gaps and zero as zero. Copy is real, not lorem ipsum.
7. **Inspect and correct.** Render it, measure it, fix what fails, then re-inspect.
8. **Deliver.** Report what was built, what was checked, and what wasn't.

## What's inside

```
ux-ui-studio/
├── SKILL.md              # entry point the agent reads
├── README.md             # install notes for the skill folder itself
├── CHANGELOG.md
├── agents/openai.yaml    # display metadata for OpenAI-based hosts
├── references/           # loaded on demand by SKILL.md
│   ├── intent-and-journeys.md   ├── product-patterns.md
│   ├── visual-production.md     ├── brand-and-content.md
│   ├── assets-and-charts.md     ├── implementation.md
│   ├── verification.md          ├── evaluation-and-parity.md
│   └── catalogs.md
├── scripts/
│   ├── studio.py         # planner, catalogue search, chart specs (Python stdlib only)
│   ├── prototype.py      # token-driven scaffold
│   ├── inspect.mjs       # rendered inspection with Playwright: layout, fonts, contrast (+ axe-core when available)
│   └── tests/            # 34 tests
└── assets/
    ├── catalog/          # searchable design catalogues (data + search modules)
    ├── fonts-web/        # Latin WOFF2 subsets of bundled OFL families
    ├── toolkit/          # brand, tokens, UI styling, banners, slides, design-system resources
    ├── examples/         # worked examples (dispatch, support)
    ├── templates/        # context.example.json
    └── icon.svg
```

### Local catalogues

| Domain | Contents |
|---|---|
| `style` | 79 searchable visual styles (50 active, 29 supplemental) |
| `product` | 192 product profiles with reasoning profiles |
| `color` | 192 role-based palettes |
| `typography` | 74 font pairings with import and configuration examples |
| `google-fonts` | 1,934 families with scripts, weights, axes and licences |
| `chart` | 25 chart-type recipes: trade-offs, interaction, fallbacks, library suggestions |
| `landing` | 34 marketing composition patterns |
| `ux` | 119 UX guideline records |
| `icons` | 105 contextual icon records |
| `gsap` | 17 motion snippets |
| `react` / `web` | 44 performance patterns / 32 app-interface patterns |
| `--stack` | 1,271 records across 22 platforms and frameworks |

Stacks: React, Next.js, Vue, Nuxt, Nuxt UI, Svelte, Astro, Angular, Laravel, HTML + Tailwind, shadcn/ui, React Native, Flutter, SwiftUI, Jetpack Compose, Three.js, JavaFX, WPF, WinUI, Avalonia, Uno Platform and UWP.

### Tools

**Planner (`scripts/studio.py plan`):**
- **Classification:** classifies the request into one of 14 artifact recipes and reports `confidence` and a `runner_up`. It handles negation ("not a dashboard, a CRM"). Non-Latin requests return `confidence: none` rather than a guess.
- **Tokens:** produces contrast-checked tokens. Colours are adjusted without changing their hue, and supplied brand colours are never altered.
- **Fonts:** chooses fonts suited to the interface, with fallback stacks for 12 writing systems.
- **Dials:** density, variance and motion each run from 1 to 10. `visual.dial_effects` states what each dial changed.

**Inspector (`scripts/inspect.mjs`):** renders the page at each width and state in a fresh page and reports:
- horizontal overflow and controls left off-screen;
- fonts that never loaded, measured from the rendering rather than read from the CSS;
- console and network errors;
- text contrast against solid backgrounds, on every run, even without axe-core (text over images or gradients is reported as indeterminate);
- axe-core results, when axe-core can be found.

Missing tooling, skipped states and no-op state hooks are reported as such. It exits with code 4 when nothing was executed.

**Scaffold (`scripts/prototype.py`):** generates a starting structure driven by the tokens. It includes record tables that adapt to their container and embeds compact WOFF2 font subsets.

**Chart specs (`studio.py chart-spec`):** produces ECharts, Highcharts, Chart.js or Plotly specs from a data file. Each spec comes with an accessible table and a list of things to settle before release.

## Requirements (native skill)

| Feature | Needs |
|---|---|
| Planner, catalogue search, scaffold, chart specs | Python 3.10+ (standard library only) |
| Rendered inspection | Node.js 18+, Playwright and an installed browser |
| Automated accessibility rules | `axe-core` (optional; reported as `not_available` when missing) |
| Toolkit image generators | Optional: `google-genai` and a Gemini API key |

Nothing is installed automatically. A missing tool is reported as a blocked check, never as a pass.

## CLI quick start (run from repository root)

```bash
S=ux-ui-studio

# What's in the catalogues
python3 $S/scripts/studio.py catalog

# Plan a build: artifact type, journey, tokens, fonts, checks
python3 $S/scripts/studio.py plan \
  --request "dashboard for a small courier company to see late deliveries and act on them" \
  --project-root ./my-app

# Search one catalogue, or a stack's guidance
python3 $S/scripts/studio.py search "fintech dashboard" --domain color
python3 $S/scripts/studio.py search "form validation" --stack react

# Chart spec from a CSV
python3 $S/scripts/studio.py chart-spec --data sales.csv --x month --y revenue --library echarts

# Inspect a rendered page at three widths
node $S/scripts/inspect.mjs --url http://localhost:5173 --widths 360,768,1440 --out ./inspection
```

The agent normally runs these itself while following `SKILL.md`. You don't need to run them by hand.

## Tests

```bash
python3 -m unittest discover -s ux-ui-studio/scripts/tests
```

The v0.3.0 documentation reports 34 skill tests, including negative controls for the inspector and a licence-compliance check. The inspector tests are skipped when no Playwright browser is available.

## Known limits

- The planner classifies requests by vocabulary, so phrasing it doesn't recognise falls back to a lower-confidence guess.
- Rendered inspection has been verified on Chromium only.
- The toolkit's image generators are optional and use Gemini only.
- Catalogue entries are useful starting choices, not evidence that a style works better for a given industry. Product requirements override them.

For installation, see the [main README](../README.md#install) and [MCP setup](../mcp/README.md). For attribution, see [third-party notices](../THIRD_PARTY_NOTICES.md).
