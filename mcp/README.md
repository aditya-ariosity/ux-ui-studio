# UX/UI Studio MCP server

<!-- mcp-name: io.github.aditya-ariosity/ux-ui-studio -->

The [UX/UI Studio](https://github.com/aditya-ariosity/ux-ui-studio) skill as an MCP server, for clients that don't load `SKILL.md` skills, such as Cursor, VS Code, Claude Desktop, Windsurf or a custom agent.

It gives the client the same workflow, the reference guides and the skill's own tools. The tools call the skill's scripts unchanged, so the server and the skill always behave the same way. The skill folder ships inside the package; nothing else needs installing for the core tools.

## What it exposes

**Tools**

| Tool | What it does | Writes files? |
|---|---|---|
| `studio_read_guide` | Returns the workflow (`skill`) or one of its reference guides. Agents should start here. | No |
| `studio_plan` | Resolves the production contract: artifact type, journey, stack, contrast-checked tokens, fonts and checks. | Only with `save: true` (`.ux-ui-studio/` in the project) |
| `studio_search` | Searches the local catalogues (styles, palettes, type pairings, 1,934 Google Fonts, UX rules, charts, icons, motion) or a stack's guidance. | No |
| `studio_catalog` | Lists the catalogues and supported stacks. | No |
| `studio_chart_spec` | Builds ECharts, Highcharts, Chart.js or Plotly options from a CSV or JSON file, with an accessible table. | No |
| `studio_scaffold` | Generates a token-driven HTML starting point from a saved plan. It never overwrites a file. | Yes, one new file |
| `studio_verify` | The usual final check: runs the two tools below side by side and returns one list of what to fix, what did not run and which screenshots to open. `only_failed` reruns just the journeys that did not pass, `folder_path` serves a folder of static files, `quick` checks a new page without any journeys, and `look` only checks that a first draft opens. | Reports and screenshots in a temp or chosen folder |
| `studio_inspect` | Renders a URL or file in a real browser at each width and state, and measures overflow, off-screen controls, fonts, text contrast and console errors, plus axe-core when available. On local previews it also clicks each control and reports the ones that do nothing. | Report and screenshots in a temp or chosen folder |
| `studio_journey` | Runs the main user journeys step by step in a real browser and reports each step as passed, failed or not run. | Report and screenshots in a temp or chosen folder |

**Prompt:** `ux_ui_studio` (`request`, optional `mode`: build, repair, review, specify or explore) loads the workflow with your request attached.

**Resources:** `studio://skill`, `studio://references/<name>.md` (9 guides) and `studio://templates/context.example.json`.

The workflow text is the skill's own `SKILL.md`. The server adds a short table mapping each script command to its tool.

## Requirements

- [uv](https://docs.astral.sh/uv/) (it fetches Python 3.11+ and the `mcp` package itself)
- For `studio_verify`, `studio_inspect` and `studio_journey` only: Node.js 18+ and Playwright with a browser. axe-core is optional.

Without Node or Playwright, all three return `blocked`. They never return a pass.

## Install

Every client runs the same command. The package is on [PyPI](https://pypi.org/project/ux-ui-studio-mcp/) and listed in the [official MCP Registry](https://registry.modelcontextprotocol.io/v0/servers?search=io.github.aditya-ariosity/ux-ui-studio) as `io.github.aditya-ariosity/ux-ui-studio`. The first start takes a few seconds while uv downloads dependencies; after that it starts instantly.

```
uvx ux-ui-studio-mcp
```

To run the latest commit from GitHub instead: `uvx --from "git+https://github.com/aditya-ariosity/ux-ui-studio#subdirectory=mcp" ux-ui-studio-mcp`.

**Claude Code**

```bash
claude mcp add ux-ui-studio -- uvx ux-ui-studio-mcp
```

Claude Code also loads the skill directly (see the main README). Use one or the other, not both.

**Claude Desktop, Cursor, Windsurf** (`claude_desktop_config.json`, `.cursor/mcp.json` or `mcp_config.json`)

```json
{
  "mcpServers": {
    "ux-ui-studio": {
      "command": "uvx",
      "args": ["ux-ui-studio-mcp"]
    }
  }
}
```

**VS Code** (`.vscode/mcp.json`)

```json
{
  "servers": {
    "ux-ui-studio": {
      "type": "stdio",
      "command": "uvx",
      "args": ["ux-ui-studio-mcp"]
    }
  }
}
```

**Codex** (`~/.codex/config.toml`)

```toml
[mcp_servers.ux-ui-studio]
command = "uvx"
args = ["ux-ui-studio-mcp"]
```

**From a local checkout:** replace `uvx ux-ui-studio-mcp` with `uv run --directory /path/to/ux-ui-studio/mcp ux-ui-studio-mcp`.

## Using it

Ask for what you want ("build a booking form for a dentist", "fix this checkout", "review this page"). The server's instructions tell the agent to read the workflow first, or you can pick the `ux_ui_studio` prompt.

Paths passed to the tools must be absolute paths on the machine running the server. `studio_plan` reads `project_root` to detect the stack and writes nothing unless `save` is true.

### Setting up rendered inspection

Install Playwright where the inspector can find it. Either use the project you're building:

```bash
npm install --save-dev playwright axe-core
npx playwright install chromium
```

and pass that folder as `project_root` to `studio_inspect`. Or point the server at any `node_modules` folder and browser through environment variables:

| Variable | Purpose |
|---|---|
| `UX_UI_STUDIO_NODE_MODULES` | A `node_modules` folder holding `playwright` (and optionally `axe-core`) |
| `UX_UI_STUDIO_BROWSER` | A browser binary for Playwright, e.g. an installed Chrome or Edge |
| `UX_UI_STUDIO_SKILL_DIR` | Use a different copy of the skill folder (for skill development) |

In JSON configs, set these in an `"env": { ... }` block next to `"args"`.

## Tests

```bash
cd mcp
uv run python -m unittest discover -s tests -v
```

There are 15 end-to-end tests. Each starts the server over stdio and drives it with the MCP client. The real-browser test runs only when `UX_UI_STUDIO_NODE_MODULES` is set.

## Licence

MIT, © 2026 Aditya Sharma, as for the rest of the repository. The bundled skill folder keeps its third-party notices. See [THIRD_PARTY_NOTICES.md](https://github.com/aditya-ariosity/ux-ui-studio/blob/main/THIRD_PARTY_NOTICES.md).
