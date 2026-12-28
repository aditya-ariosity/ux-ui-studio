# UX/UI Studio

**An AI agent skill that takes interfaces from rough prompts to working, browser-tested experiences.**

[![PyPI](https://img.shields.io/pypi/v/ux-ui-studio-mcp?label=PyPI)](https://pypi.org/project/ux-ui-studio-mcp/) [![MCP Registry](https://img.shields.io/badge/MCP%20Registry-io.github.aditya--ariosity%2Fux--ui--studio-blue)](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.aditya-ariosity/ux-ui-studio) [![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

UX/UI Studio is an open-source agent skill and MCP server for designing, building, repairing and reviewing interfaces. It helps the agent plan the user journey, choose a visual system, build the requested screens and states, and inspect what actually renders.

**A polished first screen isn't the finish line.** When verification is available, Studio asks the agent to check the result in a real browser, fix what it finds and report what was and wasn't measured.

[Install](#install) · [Try it](#try-it) · [How it works](#how-it-works) · [Benchmark](docs/benchmark/README.md) · [MCP setup](mcp/README.md) · [Technical reference](docs/technical-reference.md)

![Four interfaces UX/UI Studio built from one plain prompt each: a pottery studio landing page, a dentist booking form, a 500-user admin page and a premium bookbinding site](docs/images/real-outputs.png)

<sub>Four selected outputs from the [12-request benchmark](docs/benchmark/README.md), chosen to show range. They are not a random sample. Each came from a single loose prompt with no follow-ups and is shown unedited. Every output from both skills, the weaker ones included, is on the benchmark page.</sub>

## What makes it different

| Instead of stopping at… | Studio guides the agent to… |
|---|---|
| A pretty screen | Complete the main journey and the relevant empty, loading, error and success states. |
| A generic design | Resolve context-specific tokens, typography, density and product patterns. |
| A passing compile | Inspect the actual rendering for overflow, off-screen controls, fonts, contrast and console errors. |
| An unchecked "done" | Report blocked or skipped checks explicitly and re-inspect after corrections. |

The skill provides the workflow and tools; your agent produces the interface. Results depend on the agent, the tools available, the project and the inspection setup. Automated inspection is **not** a WCAG conformance assessment.

## Install

Choose **one** route. The native skill and the MCP server share the same workflow.

| You're using | Start here |
|---|---|
| Claude Code | [Native skill](#claude-code) |
| Claude apps with custom skills | [Download the skill ZIP](https://github.com/aditya-ariosity/ux-ui-studio/releases/download/v0.3.0/ux-ui-studio-v0.3.0.zip) and upload it in Skills settings |
| Codex or other skill-compatible agents | Copy the whole `ux-ui-studio/` folder into your agent's skills directory, or use [MCP](#mcp-clients) |
| Cursor, VS Code, Claude Desktop, Windsurf, other MCP clients | [MCP setup](#mcp-clients) |

### Claude Code

```bash
git clone https://github.com/aditya-ariosity/ux-ui-studio.git
mkdir -p ~/.claude/skills
cp -r ux-ui-studio/ux-ui-studio ~/.claude/skills/
```

For one project only, copy it to that project's `.claude/skills/` instead. Copy the whole folder: the scripts find their files relative to it.

### MCP clients

`uvx ux-ui-studio-mcp` starts the server. On its own it does nothing visible: it is a **stdio MCP server**, and your client launches it. Install [uv](https://docs.astral.sh/uv/), then add the server to your client's MCP configuration. For example, in a client that uses an `mcpServers` JSON block:

```json
{
  "mcpServers": {
    "ux-ui-studio": { "command": "uvx", "args": ["ux-ui-studio-mcp"] }
  }
}
```

The exact file and format differ per client. [mcp/README.md](mcp/README.md#install) has the configuration for Claude Code, Cursor, VS Code, Claude Desktop, Windsurf and Codex. Restart or reconnect the client and check that it lists tools such as `studio_read_guide` and `studio_plan`.

The package is on [PyPI](https://pypi.org/project/ux-ui-studio-mcp/) and in the official MCP Registry as `io.github.aditya-ariosity/ux-ui-studio`. It needs Python 3.11+, which uv manages for you.

### Enable browser inspection (both routes)

Rendered inspection needs Node.js 18+, Playwright and Chromium. In the project being built (or a scratch project):

```bash
npm install --save-dev playwright axe-core
npx playwright install chromium
```

axe-core is optional: the built-in text-contrast check runs without it. Missing tools are reported as blocked or not available, never as a pass. More detail is in the [MCP inspection setup](mcp/README.md#setting-up-rendered-inspection).

## Try it

Ask for what you want, the way you normally would:

> build me a dashboard for a small courier company to see which deliveries are late and do something about it

Studio has the agent plan the journey, build every screen and state, then render the result in a real browser and fix what it finds before calling it done. Already have an interface? Try "review this checkout, reproduce the problems and fix the most important ones".

**Browse the bundled examples** (sample data, not live services): the [dispatch dashboard](ux-ui-studio/assets/examples/dispatch/index.html) and the [support interface](ux-ui-studio/assets/examples/support/index.html). To run the dispatch example locally from the repository root:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory ux-ui-studio/assets/examples/dispatch
```

Then open [localhost:8000](http://localhost:8000). These are worked examples, not a promise of what a given model will generate.

## How it works

**Interpret → Plan → Retrieve guidance → Complete the journey → Build → Assets and charts → Inspect and correct → Deliver**

[`SKILL.md`](ux-ui-studio/SKILL.md) defines the eight stages. It works in four modes:
- **Build:** complete interfaces, with interaction and state coverage.
- **Repair:** an existing UI, using evidence and narrowly scoped fixes.
- **Review:** a rendered experience, with severity and acceptance criteria.
- **Specify or explore:** designs, when an implementation isn't requested.

The MCP server exposes the same workflow and references, plus tools for planning, catalogue search, chart specs, scaffolding and rendered inspection.

![The inspector measuring a page at 360, 768 and 1440 px, flagging two low-contrast labels, and re-running clean after the agent's fix](docs/images/inspection.png)

It covers dashboards, AI products, expert tools, public and content sites, commerce, mobile apps, marketing pages, portfolios, brand assets and presentations. The bundled catalogues cover 22 stacks. The planner and inspector are aids to the agent, not full development or testing frameworks.

Catalogues, CLI commands, requirements, tests and known limits: [technical reference](docs/technical-reference.md) · MCP tools: [mcp/README.md](mcp/README.md#what-it-exposes)

## Benchmark

In a December 2026 trial, Studio v0.2.1 and UI UX Pro Max each handled the same 12 loose prompts in isolated sandboxes, scored by an automated browser harness and a blind model judge.

| | UX/UI Studio | UI UX Pro Max |
|---|---|---|
| Blind judge: better visual craft | **10** of 12 | 2 |
| Blind judge: better working experience | 6 | 6 |
| Form fields below 3:1 contrast | **1** | 22 |
| Text failing axe colour contrast | **4 elements** | 32 elements |
| Scripted interaction tests failed (of 80) | 14 | 14 |
| Checks the agent ran in a real browser | **79** | 14 |
| Median run time | 4.0 min | **2.1 min** |

Studio led on visual craft, accessibility and self-verification. Working experience and interaction-test failures were level. It costs about twice the time and tokens. It is one run per prompt, judged by a model rather than people, on v0.2.1. The [benchmark page](docs/benchmark/README.md) has everything needed to check it: the exact prompts and starter files, pinned versions of both skills, the environment, the judge's rubric, per-request results, a screenshot of every output, the raw data, and the script error that affected one of Studio's results.

## Feedback and contributions

Try it on a real design or repair request. If it helps, a star is welcome. If it misses, [open an issue](https://github.com/aditya-ariosity/ux-ui-studio/issues/new) with the host, skill or package version, the exact prompt (with private data removed), what you expected, what happened, and any screenshots or inspection output.

## Licences

- **UX/UI Studio:** the workflow (`SKILL.md`), references, planner, inspector, scaffold and tests are original work, [MIT](LICENSE), © 2026 Aditya Sharma.
- **Bundled third-party data:** the catalogue data and search modules in `assets/catalog/`, and the resources in `assets/toolkit/`, are third-party files from [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) (Next Level Builder, MIT). They are included with their licence (`ux-ui-studio/assets/catalog/LICENSE`) and original author metadata, as that licence requires. One toolkit folder, `ui-styling/`, ships an Apache-2.0 licence file.
- **Fonts:** SIL Open Font License 1.1, with each family's licence beside its files. Only families without a Reserved Font Name are subset.
- **Other material:** libraries, fonts, imagery and services that the skill *recommends* keep their own licences and terms.

Per-file licence details are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

> Version **0.3.0** · [Changelog](ux-ui-studio/CHANGELOG.md) · [Releases](https://github.com/aditya-ariosity/ux-ui-studio/releases)
