# UX/UI Studio

An agent skill for designing, building, repairing, and reviewing interfaces: it turns rough requests into a working, inspected artifact. `SKILL.md` is the entry point; agents read it, not this file.

## Install

The skill is the `ux-ui-studio/` folder containing `SKILL.md`. Keep the folder intact; scripts resolve paths relative to it.

- **Claude Code:** copy the folder to `~/.claude/skills/ux-ui-studio/` (all projects) or `.claude/skills/ux-ui-studio/` (one project).
- **Claude apps:** upload the release zip as a custom skill from Claude's skills settings.
- **Other agents:** place the folder in the agent's skills directory as its documentation describes. `agents/openai.yaml` provides display metadata for OpenAI-based hosts.

## Requirements

| Feature | Needs |
| --- | --- |
| Planner, catalog search, scaffold, chart specs | Python 3.10+ (standard library only) |
| Rendered inspection | Node.js 18+, Playwright, and an installed browser |
| Automated accessibility rules | `axe-core` (optional; otherwise reported as `not_available`) |
| Toolkit image generators | Optional; `google-genai` and a Gemini API key |

Nothing is installed automatically. Missing tools are reported as blocked checks, never as passes.

## Quick check

```bash
python3 ux-ui-studio/scripts/studio.py catalog
python3 -m unittest discover -s ux-ui-studio/scripts/tests
```

Inspector tests skip when no Playwright browser is available.

## Licenses

UX/UI Studio orchestration: see repository terms. Bundled catalog data and toolkit resources: MIT, from Next Level Builder's UI UX Pro Max (`assets/catalog/LICENSE`, `references/catalogs-and-attribution.md`). Fonts: SIL Open Font License 1.1, with each family's license beside its files.
