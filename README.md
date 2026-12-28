# UX/UI Studio

**An AI agent skill that takes interfaces from rough prompts to working, browser-tested experiences.**

[![PyPI](https://img.shields.io/pypi/v/ux-ui-studio-mcp?label=PyPI)](https://pypi.org/project/ux-ui-studio-mcp/) [![MCP Registry](https://img.shields.io/badge/MCP%20Registry-io.github.aditya--ariosity%2Fux--ui--studio-blue)](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.aditya-ariosity/ux-ui-studio) [![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

![Four interfaces UX/UI Studio built from one plain prompt each: a pottery studio landing page, a dentist booking form, a 500-user admin page and a premium bookbinding site](docs/images/real-outputs.png)

<sub>Unedited outputs from the [12-request benchmark](docs/benchmark/README.md). Each came from a single loose prompt, with no design brief and no follow-ups.</sub>

## Try it in a minute

**Any MCP client** (Cursor, VS Code, Claude Desktop, Windsurf…):

```bash
uvx ux-ui-studio-mcp
```

**Claude Code** (as a skill):

```bash
git clone https://github.com/aditya-ariosity/ux-ui-studio.git
cp -r ux-ui-studio/ux-ui-studio ~/.claude/skills/
```

Then ask for something the way you normally would: *"build me a dashboard for a small courier company to see which deliveries are late and do something about it."* The agent plans the journey, builds every screen and state, then renders the result in a real browser and fixes what it finds before calling it done. Other hosts and per-client config are covered in [Install](#install).

**What the benchmark showed.** On 12 everyday requests against UI UX Pro Max, a blind judge preferred Studio's visual craft on 10 and rated working experience a 6–6 tie. Studio's outputs had 1 low-contrast form field against 22. Its runs also took about twice as long. It is one run per request, so read it as evidence, not a ranking: [prompts, criteria, screenshots and raw data](docs/benchmark/README.md).

---

## What it is

UX/UI Studio is a skill for Claude Code, Claude apps, ChatGPT, Codex and other agents that read `SKILL.md`, and an [MCP server](mcp/README.md) for every other MCP client. Give it an idea, a screenshot, a URL, a brief or an existing codebase. It works out the journey, settles a visual system, builds the screens and states, and then checks the result in a real browser before it calls the work done.

It covers dashboards, AI products, expert tools, public and content sites, commerce and transaction flows, mobile apps, marketing pages, portfolios, brand assets, presentations and repairs to existing interfaces. It has no companion design skill to install.

> Version **0.3.0** · [Changelog](ux-ui-studio/CHANGELOG.md) · MIT licence (bundled third-party data keeps its own licence; see [Licences](#licences))

## Why it exists

Agents often stop at an intermediate step and call it done: a design brief, a token file, an attractive first screen, a successful compile, a ticked checklist. Studio treats all of those as intermediate when the user asked for a working experience. Its rules:

- **Finish the journey.** Build the main path end to end, with empty, loading, error, success and edge states.
- **Never report an unmeasured pass.** If a check couldn't run (no browser, no axe-core, a state hook that did nothing), it is reported as *not executed* or *blocked*, never as passed.
- **Fit the artifact.** A working dashboard is not its own sales page, and a public institution is not a startup funnel. Existing branding and decisions override catalogue suggestions.
- **Don't demand a perfect prompt.** Studio infers reversible design choices and ordinary interactions. It asks only when a missing decision would change the product or authorise a consequential external action.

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

![The inspector measuring a page at 360, 768 and 1440 px, flagging two low-contrast labels, and re-running clean after the agent's fix](docs/images/inspection.png)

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

## Install

The skill is the `ux-ui-studio/` folder. Install the whole folder, not just `SKILL.md`: the scripts find their files by path relative to it.

**Claude Code**

```bash
git clone https://github.com/aditya-ariosity/ux-ui-studio.git
# all projects
cp -r ux-ui-studio/ux-ui-studio ~/.claude/skills/
# or one project
cp -r ux-ui-studio/ux-ui-studio .claude/skills/
```

**Claude apps (claude.ai / desktop):** download `ux-ui-studio-v0.3.0.zip` from [Releases](https://github.com/aditya-ariosity/ux-ui-studio/releases) and upload it as a custom skill in Claude's skills settings.

**Codex and other agents:** put the folder in the agent's skills directory, as its documentation describes. `agents/openai.yaml` supplies the display name, description and icon for OpenAI-based hosts.

**Any MCP client (Cursor, VS Code, Claude Desktop, Windsurf…):** run it as an MCP server instead. The server ships the same workflow, references and tools:

```bash
uvx ux-ui-studio-mcp
```

It's on [PyPI](https://pypi.org/project/ux-ui-studio-mcp/) and in the official MCP Registry as `io.github.aditya-ariosity/ux-ui-studio`. Per-client config is in [mcp/README.md](mcp/README.md).

Once installed, ask for what you want ("build a dashboard for…", "fix this checkout", "review this page") and the agent loads the skill when the request matches. In Claude Code you can also call it by name.

## Requirements

| Feature | Needs |
|---|---|
| Planner, catalogue search, scaffold, chart specs | Python 3.10+ (standard library only) |
| Rendered inspection | Node.js 18+, Playwright and an installed browser |
| Automated accessibility rules | `axe-core` (optional; reported as `not_available` when missing) |
| Toolkit image generators | Optional: `google-genai` and a Gemini API key |

Nothing is installed automatically. A missing tool is reported as a blocked check, never as a pass.

## Quick start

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

There are 34 tests, including negative controls for the inspector and a licence-compliance check. The inspector tests are skipped when no Playwright browser is available.

## Trial results: UX/UI Studio v0.2.1 vs UI UX Pro Max

The full evidence (every prompt, the judge's rubric, per-request results, screenshots of every output and the raw data) is on the [benchmark page](docs/benchmark/README.md).

In December 2026 we ran both skills on the same 12 everyday requests and compared the results. The requests were deliberately loose, like a real user would type them:

- "build me a dashboard for a small courier company to see which deliveries are late and do something about it"
- "booking form for a dentist"
- "customers keep abandoning this checkout, fix it"
- "someone said our site isn't accessible, can you sort it"
- "make this look premium"

**How it was run**
- **Same setup for both:** same model (Claude Opus 5.5, medium effort), same limits, one run per request per skill.
- **Isolation:** each run had its own fresh, isolated Linux sandbox, and the order was locked and randomised.
- **Scoring:** every result was scored by an automated harness (Playwright, axe-core, layout and contrast checks, scripted user flows) and by a blind model judge that never saw which skill made what.
- **Claim checks:** every claim each agent made about its own testing was checked against the recorded commands and their output.

These figures are after a harness fix. The first scoring pass missed two kinds of server-backed apps and tested the wrong page for the Arabic request, which hurt both skills. Every run was rescored, and the affected requests were judged again.

**Blind judging** (per request, counted only when the judge picked the same side in both screen orders)

| | UI UX Pro Max | UX/UI Studio |
|---|---|---|
| Better visual craft | 2 | **10** |
| Better working experience | 6 | 6 |

**Automated checks** (11 renderable results each; neither skill produced a page for the chart request)

| | UI UX Pro Max | UX/UI Studio |
|---|---|---|
| Form fields below 3:1 contrast | 22 | **1** |
| Serious axe accessibility issues | 4 | **1** |
| Pages overflowing sideways at 360 px | 1 | **0** |
| Console errors | 0 | 0 |
| Scripted interaction tests passed | 57/71 (80%) | 47/61 (77%) |

**What each agent said about its own work**

| | UI UX Pro Max | UX/UI Studio |
|---|---|---|
| Claims that it checked or tested something | 7 | 26 |
| Claims found false or partly false | 0 | 0 |
| Checks run in a real browser (total) | 14 | 79 |
| Skill actually used (of 12 requests) | 5 | 10 |

- **How the agents checked:** with UI UX Pro Max the agent usually checked once. It often used a simulated browser (jsdom) or only confirmed that the code parsed, then asked the user to look. With Studio the agent built the states and checked them in a real browser.
- **Cost:** Studio's thoroughness costs time. Its median run took 4.0 minutes against 2.1, and it used about twice the tokens.
- **Overstated checks:** in 5 of Studio's 26 testing claims, the check ran but the agent described it as more thorough than it was. For example, it said a page was checked "by hand" when it was scripted.

**Read these numbers with care.**
- **One run per request:** small gaps here are noise. Two Studio builds with identical instructions differed by 10 low-contrast fields in the same trial, so a 3-point gap in interaction tests means nothing either way.
- **Visual craft:** the 10–2 preference passes a sign test (p ≈ 0.04), but it is one of several comparisons, with no correction for that.
- **Working experience:** a tie.
- **The judge:** a model looking at screenshots and scripted walkthroughs, not people using the pages.

**Since the trial (v0.2.2):** Studio's one serious accessibility issue was low-contrast gold numerals on the "make this look premium" page. axe-core wasn't installed in that session, so contrast went unchecked. v0.2.2 added a contrast check of its own to the inspector, which runs even without axe. In 3 fresh runs of the same request, the agent caught its own low-contrast text in 2 runs and fixed it, and axe found 0 contrast issues in all 3 final pages.

## Known limits

- The planner classifies requests by vocabulary, so phrasing it doesn't recognise falls back to a lower-confidence guess.
- Rendered inspection has been verified on Chromium only.
- The toolkit's image generators are optional and use Gemini only.
- Catalogue entries are useful starting choices, not evidence that a style works better for a given industry. Product requirements override them.

## Licences

- **UX/UI Studio:** the workflow (`SKILL.md`), references, planner, inspector, scaffold and tests are original work, [MIT](LICENSE), © 2026 Aditya Sharma.
- **Bundled third-party data:** the catalogue data and search modules in `assets/catalog/`, and the resources in `assets/toolkit/`, are third-party files from [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) (Next Level Builder, MIT). They are included with their licence (`ux-ui-studio/assets/catalog/LICENSE`) and original author metadata, as that licence requires. One toolkit folder, `ui-styling/`, ships an Apache-2.0 licence file.
- **Fonts:** SIL Open Font License 1.1, with each family's licence beside its files. Only families without a Reserved Font Name are subset.
- **Other material:** libraries, fonts, imagery and services that the skill *recommends* keep their own licences and terms.

Per-file licence details are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
