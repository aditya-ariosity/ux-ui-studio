# UX/UI Studio

**Give your AI coding agent a UX workflow — from rough prompt to working, inspected interface.**

UX/UI Studio is an open-source agent skill and MCP server for designing, building, repairing and reviewing interfaces. It helps the agent plan the user journey, choose a visual system, build the requested screens and states, and inspect what actually renders.

**A polished first screen isn't the finish line.** When verification is available, Studio asks the agent to check the result in a real browser, fix findings and report what was and wasn't measured.

[Install](#install) · [Try an example](#try-it) · [How it works](#how-it-works) · [Benchmark](docs/benchmark.md) · [MCP setup](mcp/README.md)

[v0.3.0](https://github.com/aditya-ariosity/ux-ui-studio/releases/tag/v0.3.0) · [MIT licence](LICENSE) · [PyPI package](https://pypi.org/project/ux-ui-studio-mcp/) · [Changelog](ux-ui-studio/CHANGELOG.md) · [MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.aditya-ariosity/ux-ui-studio)

## What makes it different

| Instead of stopping at… | Studio guides the agent to… |
|---|---|
| A pretty screen | Complete the main journey and relevant empty, loading, error and success states. |
| A generic design | Resolve context-specific tokens, typography, density and product patterns. |
| A passing compile | Inspect actual rendering for overflow, off-screen controls, fonts, contrast and console errors. |
| An unchecked “done” | Report blocked or skipped checks explicitly and re-inspect after corrections. |

The skill provides the workflow and tools; your host agent produces the interface. Outcomes depend on the agent, available tools, project context and inspection setup. Automated inspection is **not** a WCAG conformance determination.

## Install

Choose **one** route. Native skills and the MCP server share the same workflow.

| You're using | Start here |
|---|---|
| Claude Code | [Native skill](#claude-code) |
| Claude apps with custom skills | [Download the skill ZIP](https://github.com/aditya-ariosity/ux-ui-studio/releases/download/v0.3.0/ux-ui-studio-v0.3.0.zip) and upload in Skills settings |
| Codex or other skill-compatible agents | Install the complete skill folder using your host’s skills directory instructions, or use [MCP](#mcp-clients) |
| Cursor, VS Code, Claude Desktop, Windsurf, other MCP clients | [MCP setup](#mcp-clients) |

### Claude Code

Run from a directory where you want to clone the repository, then copy the complete skill folder:

```bash
git clone https://github.com/aditya-ariosity/ux-ui-studio.git
mkdir -p ~/.claude/skills
cp -r ux-ui-studio/ux-ui-studio ~/.claude/skills/
```

Alternatively, for one project, create `.claude/skills/` in that project and copy the complete `ux-ui-studio` skill folder there. Keep its scripts, assets and references together. If updating an existing skill, review and replace the existing folder deliberately rather than nesting copies.

### MCP clients

Install [uv](https://docs.astral.sh/uv/) first. The command to configure in your client is:

```bash
uvx ux-ui-studio-mcp
```

This launches a **stdio MCP server**, not a standalone visual application. Follow the [client-specific configuration](mcp/README.md#install) (including Claude Code, Cursor, VS Code, Claude Desktop, Windsurf and Codex), restart/reconnect the client and confirm it exposes `studio_read_guide` and `studio_plan`.

For reproducibility, use the versioned [v0.3.0 release](https://github.com/aditya-ariosity/ux-ui-studio/releases/tag/v0.3.0) or pin the package version. The MCP package requires Python 3.11+; uv manages its runtime. The native planner, catalogue, scaffold and chart tools require Python 3.10+.

**Enable browser inspection:** Node.js 18+, Playwright and a Chromium browser are needed. In a disposable demo project or with permission in your project:

```bash
npm install --save-dev playwright axe-core
npx playwright install chromium
```

axe-core is optional; built-in text contrast checks still run on solid backgrounds without it. For dependency resolution and browser configuration, see [MCP inspection setup](mcp/README.md#setting-up-rendered-inspection). Missing tooling is reported as blocked or not available, not a pass.

## Try it

After installing, ask your agent:

> Use UX/UI Studio to build a dispatch dashboard for a small courier company. Let me find late deliveries, inspect a route, mark it reviewed and see the updated state. Check the experience at mobile and desktop widths, and report what was verified or blocked.

Already have an interface? Try “Use UX/UI Studio to review this checkout, reproduce the problems and fix the highest-priority issues. Show evidence before and after.”

**Browse the bundled examples** (sample data, not live services):

- [Dispatch dashboard](ux-ui-studio/assets/examples/dispatch/index.html) — routes, filtering and route details.
- [Support interface](ux-ui-studio/assets/examples/support/index.html) — another included worked example.

To see the dispatch example without installing the skill, clone the repo, run the following from its root, then visit [localhost:8000](http://localhost:8000) in your browser:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory ux-ui-studio/assets/examples/dispatch
```

Stop the server with Ctrl+C. These are existing example artifacts, not guarantees of what a particular model will generate.

## How it works

**Interpret → Plan → Retrieve guidance → Complete the journey → Build → Create assets and charts → Inspect and correct → Deliver**

The native skill's [SKILL.md](ux-ui-studio/SKILL.md) defines the eight-stage workflow. The MCP server exposes the workflow and references, plus the same tools for planning, catalogue search, chart specs, scaffolding and rendered inspection.

- **Build** complete interfaces, with interaction and state coverage.
- **Repair** an existing UI, using evidence and narrowly scoped fixes.
- **Review** a rendered experience, with severity and acceptance criteria.
- **Specify or explore** designs when an implementation isn't requested.

Supports dashboards, AI products, websites, commerce, mobile, expert tools and other interface types. The bundled catalogues cover 22 stacks; the planner and inspector are not full development or testing frameworks.

[Technical reference, CLI commands, catalogues and limitations](docs/technical-reference.md) · [MCP tools](mcp/README.md#what-it-exposes)

## Evidence, not just promises

In a small December 2026 maintainer-reported trial comparing **v0.2.1** with UI UX Pro Max over 12 prompts, a blind model judge preferred Studio's visual craft in 10 of 12 pairs. Working-experience preference was tied (6–6); scripted interaction pass rates were 77% (47/61) versus 80% (57/71). Studio took longer and used about twice the tokens.

This was one run per prompt, not a human usability study; the raw outputs and harness have not been published here. It does not establish general superiority or the performance of v0.3.0.

[Read the methodology, qualifications and evidence publication plan](docs/benchmark.md).

## Feedback and contributions

Try a real design or repair request. If Studio helps, a star is welcome; if it misses, [open an issue](https://github.com/aditya-ariosity/ux-ui-studio/issues/new) with the host, skill/package version, exact prompt (redact private data), expected and actual result, and relevant screenshots or inspection status. Reproducible feedback is more valuable than a star alone.

## Licence and credits

The workflow, references, planner, inspector, scaffold and tests are MIT-licensed original work by Aditya Sharma. Bundled catalogues and toolkit resources include third-party material from [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill); their licences and attribution remain intact. Bundled fonts retain SIL OFL 1.1 licences. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for exact terms.
