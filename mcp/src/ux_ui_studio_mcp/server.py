"""MCP server for the UX/UI Studio skill.

It exposes the skill's workflow (SKILL.md and its references) as a prompt, resources and a
guide tool, and wraps the skill's own scripts as tools. The scripts stay the single source
of truth: the server runs them as subprocesses and returns their JSON unchanged.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import Field

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

# ---------------------------------------------------------------------------
# Locating the skill folder
# ---------------------------------------------------------------------------


def find_skill_dir() -> Path:
    """Return the ux-ui-studio skill folder.

    Order: $UX_UI_STUDIO_SKILL_DIR, the copy bundled in the installed package, then the
    sibling folder of a repository checkout (mcp/ next to ux-ui-studio/).
    """
    here = Path(__file__).resolve().parent
    candidates = []
    if os.environ.get("UX_UI_STUDIO_SKILL_DIR"):
        candidates.append(Path(os.environ["UX_UI_STUDIO_SKILL_DIR"]).expanduser())
    candidates += [here / "skill", here.parents[2] / "ux-ui-studio"]
    for candidate in candidates:
        if (candidate / "SKILL.md").is_file() and (candidate / "scripts" / "studio.py").is_file():
            return candidate.resolve()
    tried = ", ".join(str(c) for c in candidates)
    raise RuntimeError(f"UX/UI Studio skill folder not found (tried: {tried}). Set UX_UI_STUDIO_SKILL_DIR.")


SKILL = find_skill_dir()
STUDIO_PY = SKILL / "scripts" / "studio.py"
INSPECT_MJS = SKILL / "scripts" / "inspect.mjs"
JOURNEY_MJS = SKILL / "scripts" / "journey.mjs"
VERIFY_MJS = SKILL / "scripts" / "verify.mjs"


def skill_version() -> str:
    match = re.search(r'^\s*version:\s*"?([^"\n]+)"?', (SKILL / "SKILL.md").read_text(encoding="utf-8"), re.M)
    return match.group(1).strip() if match else "unknown"


VERSION = skill_version()

# Choices mirror scripts/studio.py's argparse definitions.
Artifact = Literal[
    "dashboard", "ai-workspace", "expert-tool", "public-site", "content-site", "commerce", "transaction",
    "mobile-app", "marketing", "portfolio", "brand-assets", "presentation", "existing-interface", "product-interface",
]
Stack = Literal[
    "react", "nextjs", "vue", "svelte", "astro", "swiftui", "react-native", "flutter", "nuxtjs", "nuxt-ui",
    "html-tailwind", "shadcn", "jetpack-compose", "threejs", "angular", "laravel", "javafx", "wpf", "winui",
    "avalonia", "uno", "uwp",
]
Domain = Literal[
    "style", "color", "chart", "landing", "product", "ux", "typography", "icons", "gsap", "react", "web", "google-fonts",
]
Dial = Annotated[int, Field(ge=1, le=10)]

REFERENCES = {
    "full-process": "The eight-stage process for existing projects, repair, review, specification and thorough builds.",
    "intent-and-journeys": "Classifying the artifact, journeys and scope (stage 1).",
    "visual-production": "Resolving the visual system: composition, type, colour, spacing, motion (stage 2).",
    "catalogs": "Catalogue domains, search tips and toolkit paths (stage 3).",
    "product-patterns": "Screens and states for each product type (stage 4).",
    "implementation": "Building in the detected stack at the requested fidelity (stage 5).",
    "assets-and-charts": "Sourcing images, icons, data and charts (stage 6).",
    "brand-and-content": "Brands, logos, banners, presentations, portfolios and handoff (stage 6).",
    "verification": "Rendered inspection and correction (stage 7).",
    "evaluation-and-parity": "Evidence needed before claiming quality or superiority (stage 8).",
}
GuideName = Literal[
    "skill", "full-process", "intent-and-journeys", "visual-production", "catalogs", "product-patterns", "implementation",
    "assets-and-charts", "brand-and-content", "verification", "evaluation-and-parity", "context-example",
]

MCP_PREFACE = """\
## Using UX/UI Studio through MCP

The workflow below was written for agents that run the skill's scripts. Here, call the MCP tools instead. \
Script flags map to tool arguments of the same name (`--project-root` becomes `project_root`).

| In the text | MCP tool |
|---|---|
| `studio.py plan` | `studio_plan` |
| `studio.py search` / `catalog` | `studio_search` / `studio_catalog` |
| `studio.py prototype` | `studio_scaffold` |
| `studio.py chart-spec` | `studio_chart_spec` |
| `inspect.mjs` | `studio_inspect` |
| `journey.mjs` | `studio_journey` |
| `verify.mjs` | `studio_verify` (`--failed` becomes `only_failed`; `--serve` becomes `folder_path`; `--look` becomes `look`; `--quick` becomes `quick`; pass the same `out_dir` each time) |
| a linked reference file | `studio_read_guide` (or the `studio://references/...` resource) |

Paths you pass must be absolute paths on the machine running this server. If a tool reports a check as \
blocked or not executed, say so; never report it as passed.
"""

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def skill_markdown_for_mcp() -> str:
    """SKILL.md without frontmatter, with links pointed at MCP resources and the MCP preface added."""
    text = read_text(SKILL / "SKILL.md").replace("\r\n", "\n")
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).lstrip()
    text = re.sub(r"\]\(references/([a-z-]+)\.md\)", r"](studio://references/\1.md)", text)
    text = text.replace("](assets/templates/context.example.json)", "](studio://templates/context.example.json)")
    text = re.sub(
        r"^`STUDIO` is this file's directory\. ",
        "The skill's scripts are available as MCP tools (see the table above). ",
        text,
        count=1,
        flags=re.M,
    )
    heading, _, body = text.partition("\n")
    return f"{heading}\n\n{MCP_PREFACE}\n{body}"


def guide_text(name: str) -> str:
    if name == "skill":
        return skill_markdown_for_mcp()
    if name == "context-example":
        return read_text(SKILL / "assets" / "templates" / "context.example.json")
    if name in REFERENCES:
        return read_text(SKILL / "references" / f"{name}.md")
    raise ToolError(f"Unknown guide: {name}")


# ---------------------------------------------------------------------------
# Running the skill's scripts
# ---------------------------------------------------------------------------


def absolute(path: str, label: str) -> Path:
    p = Path(path).expanduser()
    if not p.is_absolute():
        raise ToolError(f"{label} must be an absolute path, got: {path}")
    return p


def run_studio(args: list[str], timeout: int = 180) -> Any:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    try:
        done = subprocess.run(
            [sys.executable, str(STUDIO_PY), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env,
        )
    except subprocess.TimeoutExpired as error:
        raise ToolError(f"studio.py timed out after {timeout}s") from error
    if done.returncode != 0:
        raise ToolError((done.stderr or done.stdout or f"studio.py exited with {done.returncode}").strip())
    try:
        return json.loads(done.stdout)
    except json.JSONDecodeError as error:
        raise ToolError(f"studio.py returned non-JSON output: {done.stdout[:500]}") from error


INSPECT_EXIT = {
    0: "captured: every requested run executed and nothing was flagged",
    1: "findings: runs executed and at least one was flagged; fix them and inspect again",
    3: "blocked: the browser or Playwright could not run; rendering was not checked",
    4: "not executed: nothing was measured",
}

JOURNEY_EXIT = {
    0: "passed: every step of every journey ran and passed",
    1: "failures or incomplete: at least one journey failed or did not fully run",
    2: "usage error: the journey spec or target was invalid",
    3: "blocked: the browser or Playwright could not run; no journey was checked",
    4: "not executed: no journey ran",
    5: "rerun passed: what failed before now passes, but a full run is still needed",
}

VERIFY_EXIT = {
    0: "passed: every check ran and nothing was flagged; the design still needs to be judged from the screenshots",
    1: "fix or not run: something was flagged, or a check did not run",
    2: "usage error: the journey spec or target was invalid",
    3: "blocked: the browser or Playwright could not run; this is not a pass",
    4: "not executed: nothing was checked",
    5: "rerun passed: what failed before now passes, but a full run is still needed",
}


LOOK_EXIT = {
    1: "the draft has problems: fix them before showing it",
    2: "usage error: the target was invalid",
    3: "blocked: the browser or Playwright could not run; this is not a pass",
    5: "the draft opens without script errors; nothing else is checked yet",
}


def check_target(url: str | None, file_path: str | None, folder_path: str | None = None, names: str = "url or file_path") -> None:
    if sum(map(bool, (url, file_path, folder_path))) != 1:
        raise ToolError(f"Give exactly one of {names}.")
    if url and not re.match(r"^https?://", url):
        raise ToolError("url must start with http:// or https://")


def resolve_out(out_dir: str | None, kind: str) -> Path:
    return absolute(out_dir, "out_dir") if out_dir else Path(tempfile.gettempdir()) / f"ux-ui-studio-{kind}-{datetime.now():%Y%m%d-%H%M%S-%f}"


def write_spec(out_dir: str | None, kind: str, journeys: list[dict[str, Any]]) -> tuple[Path, Path]:
    out = resolve_out(out_dir, kind)
    out.mkdir(parents=True, exist_ok=True)
    spec = out / "spec.json"
    spec.write_text(json.dumps({"journeys": journeys}, indent=2), encoding="utf-8")
    return out, spec


def run_node(script: Path, args: list[str], url: str | None, file_path: str | None, kind: str, report_name: str, meanings: dict[int, str],
             out_dir: str | None, project_root: str | None, node_modules: str | None, browser_executable: str | None, folder_path: str | None = None) -> dict[str, Any]:
    """Run one of the skill's browser scripts and return its report. A script that could not run is never a pass."""
    node = shutil.which("node")
    if not node:
        return {"executed": False, "status": "blocked", "reason": "Node.js was not found on PATH, so the page was not rendered. Install Node 18+ and Playwright, or check the page with another browser tool and say this check did not run."}
    out = resolve_out(out_dir, kind)
    command = [node, str(script), "--out", str(out), *args]
    command += ["--url", url] if url else ["--serve", str(absolute(folder_path, "folder_path"))] if folder_path else ["--file", str(absolute(file_path, "file_path"))]
    modules = node_modules or os.environ.get("UX_UI_STUDIO_NODE_MODULES")
    if modules:
        command += ["--module-root", modules]
    executable = browser_executable or os.environ.get("UX_UI_STUDIO_BROWSER")
    if executable:
        command += ["--executable", executable]
    cwd = str(absolute(project_root, "project_root")) if project_root else None
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600, cwd=cwd)
    except subprocess.TimeoutExpired:
        return {"executed": False, "status": "blocked", "reason": "The browser run timed out after 600s; nothing is reported as passed."}
    report_path = out / report_name
    result: dict[str, Any] = {"exit_code": done.returncode, "meaning": meanings.get(done.returncode, "unexpected exit code"), "out_dir": str(out)}
    if report_path.is_file():
        result["report_path"] = str(report_path)
        result["report"] = json.loads(report_path.read_text(encoding="utf-8"))
    else:
        result.update(executed=False, status="blocked")
    if done.stderr.strip():
        result["stderr"] = done.stderr.strip()[-2000:]
    return result


# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

server = MCPServer(
    name="ux-ui-studio",
    title="UX/UI Studio",
    version=VERSION,
    website_url="https://github.com/aditya-ariosity/ux-ui-studio",
    instructions=(
        "UX/UI Studio designs, builds, repairs and reviews interfaces: dashboards, AI products, sites, apps, "
        "commerce flows, brands and presentations. For any such request, first call studio_read_guide with "
        "name='skill' (or use the ux_ui_studio prompt) and follow it: a new page, site or small app is written in one go and "
        "checked once with studio_verify's quick mode; for anything else it leads to the full eight-stage process. There, use studio_plan to set the "
        "production contract in an existing project, studio_search for catalogue guidance, studio_scaffold for an optional starting "
        "structure, studio_chart_spec for charts, and studio_verify to render the result, measure it and prove the main "
        "user journeys work before calling it done (studio_inspect and studio_journey run one half each). A check that did not run is reported as blocked or not executed, never as passed."
    ),
)

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


@server.tool(title="Read a Studio guide", annotations=READ_ONLY)
def studio_read_guide(
    name: Annotated[GuideName, Field(description=(
        "'skill' is the workflow; start there. The others are the references it links to: "
        + "; ".join(f"'{k}': {v}" for k, v in REFERENCES.items())
        + "; 'context-example': the JSON shape accepted by studio_plan's context argument."
    ))] = "skill",
) -> str:
    """Read UX/UI Studio's workflow or one of its reference guides."""
    return guide_text(name)


@server.tool(
    title="Plan a build",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False),
)
def studio_plan(
    request: Annotated[str, Field(description="The user's request in their own words, e.g. 'booking form for a dentist'.")],
    project_root: Annotated[str, Field(description="Absolute path of the user's project folder. It is read to detect the stack.")],
    artifact: Annotated[Artifact | None, Field(description="Override the planner's classification when evidence is better than its heuristics (always at confidence 'none').")] = None,
    stack: Annotated[Stack | Literal["unknown"] | None, Field(description="Override the detected stack.")] = None,
    theme: Literal["light", "dark"] | None = None,
    density: Annotated[Dial | None, Field(description="1-10. Sets the spacing scale and body size.")] = None,
    variance: Annotated[Dial, Field(description="1-10. Only biases the catalogue style candidate.")] = 5,
    motion: Annotated[Dial, Field(description="1-10. Sets duration tokens; always zero under reduced motion.")] = 3,
    context: Annotated[dict[str, Any] | None, Field(description="Structured overrides (brand colours, fonts, locales...). See studio_read_guide('context-example').")] = None,
    save: Annotated[bool, Field(description="Write .ux-ui-studio/MASTER.json and tokens.css into project_root. An existing master is kept unless revise is true.")] = False,
    page: Annotated[str | None, Field(description="With save: write a page-level override instead of the master.")] = None,
    revise: Annotated[bool, Field(description="With save: replace the existing master. Only within an authorised redesign.")] = False,
) -> Any:
    """Resolve the production contract: artifact type, journey, stack, contrast-checked tokens, fonts and checks.

    The result is a starting proposal: inspect its classification.confidence and correct it with artifact, stack,
    theme or context. Without save it writes nothing.
    """
    root = absolute(project_root, "project_root")
    args = ["plan", "--request", request, "--project-root", str(root), "--variance", str(variance), "--motion", str(motion)]
    for flag, value in (("--artifact", artifact), ("--stack", stack), ("--theme", theme), ("--page", page)):
        if value:
            args += [flag, value]
    if density is not None:
        args += ["--density", str(density)]
    if save:
        args.append("--save")
    if revise:
        args.append("--revise")
    if context is None:
        return run_studio(args)
    with tempfile.TemporaryDirectory(prefix="ux-ui-studio-") as tmp:
        context_file = Path(tmp) / "context.json"
        context_file.write_text(json.dumps(context), encoding="utf-8")
        return run_studio(args + ["--context", str(context_file)])


@server.tool(title="Search the design catalogues", annotations=READ_ONLY)
def studio_search(
    query: Annotated[str, Field(description="What you need, e.g. 'editorial serif readable' or 'error summary validation'.")],
    domain: Annotated[Domain | None, Field(description="Catalogue to search. Omit to let the planner pick.")] = None,
    stack: Annotated[Stack | None, Field(description="Search a stack's implementation guidance instead of a catalogue.")] = None,
    limit: Annotated[int, Field(ge=1, le=20)] = 3,
) -> Any:
    """Search Studio's local catalogues (styles, palettes, type pairings, Google Fonts, UX rules, charts, icons...)
    or a stack's guidance. Rows are starting choices, not evidence; verify them against the brief."""
    args = ["search", query, "--limit", str(limit)]
    if stack:
        args += ["--stack", stack]
    elif domain:
        args += ["--domain", domain]
    return run_studio(args)


@server.tool(title="List the catalogues", annotations=READ_ONLY)
def studio_catalog() -> Any:
    """List every catalogue domain with its row count, and the supported stacks."""
    return run_studio(["catalog"])


@server.tool(title="Make a chart spec", annotations=READ_ONLY)
def studio_chart_spec(
    data_path: Annotated[str, Field(description="Absolute path of a CSV or JSON data file.")],
    x: Annotated[str, Field(description="Column for the x axis.")],
    y: Annotated[list[str], Field(min_length=1, description="One or more value columns.")],
    library: Literal["echarts", "highcharts", "chartjs", "plotly"] = "echarts",
    source: Annotated[str | None, Field(description="Where the data came from, recorded in the spec.")] = None,
) -> Any:
    """Build chart options for a library from supplied tabular data, with an accessible table and the decisions
    still needed before release. It keeps missing values as gaps and zero as zero. It does not render the chart."""
    args = ["chart-spec", "--data", str(absolute(data_path, "data_path")), "--x", x, "--y", *y, "--library", library]
    if source:
        args += ["--source", source]
    return run_studio(args)


@server.tool(
    title="Scaffold a prototype",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False),
)
def studio_scaffold(
    project_root: Annotated[str, Field(description="Absolute project path. It must already hold a saved plan (studio_plan with save=true).")],
    output_path: Annotated[str, Field(description="Absolute path of the new HTML file. An existing file is never overwritten.")],
) -> Any:
    """Generate a functional, token-driven HTML starting point for the saved plan. Customise it to the brief;
    it is not the finished build."""
    root = absolute(project_root, "project_root")
    if not (root / ".ux-ui-studio" / "MASTER.json").is_file():
        raise ToolError("No saved plan in project_root. Call studio_plan with save=true first.")
    return run_studio(["prototype", "--project-root", str(root), "--output", str(absolute(output_path, "output_path"))])


@server.tool(
    title="Inspect a rendered page",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=True),
)
def studio_inspect(
    url: Annotated[str | None, Field(description="http(s) URL of the running preview. Give url or file_path.")] = None,
    file_path: Annotated[str | None, Field(description="Absolute path of a local HTML file.")] = None,
    widths: Annotated[list[Annotated[int, Field(ge=200, le=4000)]], Field(min_length=1)] = [360, 768, 1440],
    states: Annotated[list[str], Field(min_length=1, description="States to render via window.__studioSetState, e.g. ['default', 'empty', 'error'].")] = ["default"],
    direction: Annotated[Literal["ltr", "rtl"] | None, Field(description="Force a text direction to test mirroring.")] = None,
    color_scheme: Literal["light", "dark"] = "light",
    motion: Literal["reduce", "no-preference"] = "reduce",
    audit_controls: Annotated[Literal["auto", "on", "off"], Field(description="Click each visible control once and report the ones that do nothing. auto: local previews only. On remote sites, controls that pay, delete, send or submit are skipped.")] = "auto",
    out_dir: Annotated[str | None, Field(description="Absolute folder for report.json and screenshots. Defaults to a new temp folder.")] = None,
    project_root: Annotated[str | None, Field(description="Absolute project path; its node_modules is searched for playwright and axe-core.")] = None,
    node_modules: Annotated[str | None, Field(description="Extra node_modules folder holding playwright / axe-core. Defaults to $UX_UI_STUDIO_NODE_MODULES.")] = None,
    browser_executable: Annotated[str | None, Field(description="Browser binary for Playwright. Defaults to $UX_UI_STUDIO_BROWSER.")] = None,
) -> Any:
    """Render the page in a real browser at each width and state, and measure it: sideways overflow, off-screen
    controls, fonts that never loaded, text contrast (always, even without axe-core), console and network errors,
    controls that do nothing, broken links, messages or payments claimed without a demo label,
    and axe-core rules when available. Needs Node 18+ and Playwright. Anything that could not run is reported as
    blocked or not executed."""
    check_target(url, file_path)
    args = ["--widths", ",".join(map(str, widths)), "--states", ",".join(states), "--color-scheme", color_scheme,
            "--motion", motion, "--controls", audit_controls]
    if direction:
        args += ["--dir", direction]
    return run_node(INSPECT_MJS, args, url, file_path, "inspection", "report.json", INSPECT_EXIT, out_dir, project_root, node_modules, browser_executable)


@server.tool(
    title="Run user journeys in a browser",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False, openWorldHint=True),
)
def studio_journey(
    journeys: Annotated[list[dict[str, Any]], Field(min_length=1, description="Journeys as {name, critical?, keyboard?, widths?, steps}. Start from studio_plan's journey_tests and replace every <placeholder>. A step is a short line such as \"click Save\", \"fill Guest name = Mei\" or \"see 3 guests\"; the full list is in studio_read_guide name='verification'.")],
    url: Annotated[str | None, Field(description="http(s) URL of the running preview. Give url or file_path.")] = None,
    file_path: Annotated[str | None, Field(description="Absolute path of a local HTML file.")] = None,
    widths: Annotated[list[Annotated[int, Field(ge=200, le=4000)]], Field(min_length=1)] = [360, 1440],
    only_failed: Annotated[bool, Field(description="Rerun only the journeys that did not pass in the last report in out_dir, or whose steps changed. Never reports a pass; finish with a full run.")] = False,
    concurrency: Annotated[int | None, Field(ge=1, le=8, description="Journeys to run at a time. Default: up to 4 on local previews, 1 on remote sites. Use 1 if journeys change the same server data.")] = None,
    out_dir: Annotated[str | None, Field(description="Absolute folder for journeys.json, spec.json and screenshots. Defaults to a new temp folder.")] = None,
    project_root: Annotated[str | None, Field(description="Absolute project path; its node_modules is searched for playwright.")] = None,
    node_modules: Annotated[str | None, Field(description="Extra node_modules folder holding playwright. Defaults to $UX_UI_STUDIO_NODE_MODULES.")] = None,
    browser_executable: Annotated[str | None, Field(description="Browser binary for Playwright. Defaults to $UX_UI_STUDIO_BROWSER.")] = None,
) -> Any:
    """Click through the main user journeys in a real browser, step by step, and report which steps passed, failed or
    did not run. It performs the clicks and typing you list, so use it on previews, not on a live service with real
    data. An action that changes nothing visible is reported as inert; a journey with an unreplaced placeholder is
    not run. Needs Node 18+ and Playwright."""
    check_target(url, file_path)
    if only_failed and not out_dir:
        raise ToolError("only_failed needs the out_dir of the run it continues.")
    out, spec = write_spec(out_dir, "journeys", journeys)
    args = ["--spec", str(spec), "--widths", ",".join(map(str, widths)), *(["--failed"] if only_failed else []), *(["--concurrency", str(concurrency)] if concurrency else [])]
    return run_node(JOURNEY_MJS, args, url, file_path, "journeys", "journeys.json", JOURNEY_EXIT, str(out), project_root, node_modules, browser_executable)


@server.tool(
    title="Inspect the page and run its journeys together",
    annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False, openWorldHint=True),
)
def studio_verify(
    journeys: Annotated[list[dict[str, Any]] | None, Field(description="Journeys as {name, critical?, keyboard?, serial?, widths?, steps}, as for studio_journey. Each runs at 360 and 1440 px unless it sets widths. Required unless quick or look is true.")] = None,
    folder_path: Annotated[str | None, Field(description="Absolute path of a folder of static files with an index.html; it is served for the check. Give one of folder_path, url or file_path.")] = None,
    url: Annotated[str | None, Field(description="http(s) URL of the running preview.")] = None,
    file_path: Annotated[str | None, Field(description="Absolute path of a local HTML file.")] = None,
    widths: Annotated[list[Annotated[int, Field(ge=200, le=4000)]], Field(min_length=1, description="Widths for the inspection.")] = [360, 768, 1440],
    states: Annotated[list[str], Field(min_length=1, description="States to render via window.__studioSetState.")] = ["default"],
    only_failed: Annotated[bool, Field(description="Rerun only the journeys that did not pass in the last run in out_dir, or whose steps changed; controls are clicked again only if that found something. Never reports a pass; finish with a full run.")] = False,
    quick: Annotated[bool, Field(description="The standard check of a new page, about 20 seconds, no journeys needed: phone, tablet and desktop width, every control clicked, forms sent empty and filled in, a reload, contrast. Needs folder_path or a local url.")] = False,
    look: Annotated[bool, Field(description="Only check, in a few seconds, that a first draft opens at phone and desktop width. It never passes; run the full check afterwards.")] = False,
    concurrency: Annotated[int | None, Field(ge=1, le=8, description="Journeys to run at a time. Default: up to 4 on local previews, 1 on remote sites. Use 1 if journeys change the same server data.")] = None,
    out_dir: Annotated[str | None, Field(description="Absolute folder for verify.json, the full reports and screenshots. Defaults to a new temp folder.")] = None,
    project_root: Annotated[str | None, Field(description="Absolute project path; its node_modules is searched for playwright and axe-core.")] = None,
    node_modules: Annotated[str | None, Field(description="Extra node_modules folder holding playwright / axe-core. Defaults to $UX_UI_STUDIO_NODE_MODULES.")] = None,
    browser_executable: Annotated[str | None, Field(description="Browser binary for Playwright. Defaults to $UX_UI_STUDIO_BROWSER.")] = None,
) -> Any:
    """The usual final check: runs studio_inspect's measurements and the user journeys side by side and returns one
    short list of what to fix, what did not run, what to check by eye and which screenshots to open. Fix everything
    in one pass, rerun with only_failed, then finish with a full run. It performs the clicks and typing you list, so
    use it on previews, not on a live service with real data. Needs Node 18+ and Playwright."""
    check_target(url, file_path, folder_path, "folder_path, url or file_path")
    if look:
        return run_node(VERIFY_MJS, ["--look"], url, file_path, "verify", "look/report.json", LOOK_EXIT, out_dir, project_root, node_modules, browser_executable, folder_path)
    if quick:
        return run_node(VERIFY_MJS, ["--quick"], url, file_path, "verify", "verify.json", VERIFY_EXIT, out_dir, project_root, node_modules, browser_executable, folder_path)
    if not journeys:
        raise ToolError("Give at least one journey, or set quick to true for a new page, or look to true for a first draft.")
    if only_failed and not out_dir:
        raise ToolError("only_failed needs the out_dir of the run it continues.")
    out, spec = write_spec(out_dir, "verify", journeys)
    args = ["--spec", str(spec), "--widths", ",".join(map(str, widths)), "--states", ",".join(states), *(["--failed"] if only_failed else []), *(["--concurrency", str(concurrency)] if concurrency else [])]
    return run_node(VERIFY_MJS, args, url, file_path, "verify", "verify.json", VERIFY_EXIT, str(out), project_root, node_modules, browser_executable, folder_path)


# ---------------------------------------------------------------------------
# Resources and prompt
# ---------------------------------------------------------------------------


@server.resource("studio://skill", name="UX/UI Studio workflow", mime_type="text/markdown",
                 description="The workflow, adapted for MCP tools.")
def skill_resource() -> str:
    return skill_markdown_for_mcp()


def _register_reference(name: str, description: str) -> None:
    @server.resource(f"studio://references/{name}.md", name=name, mime_type="text/markdown", description=description)
    def _reference() -> str:
        return read_text(SKILL / "references" / f"{name}.md")


for _name, _description in REFERENCES.items():
    _register_reference(_name, _description)


@server.resource("studio://templates/context.example.json", name="context-example", mime_type="application/json",
                 description="The JSON shape accepted by studio_plan's context argument.")
def context_example_resource() -> str:
    return guide_text("context-example")


@server.prompt(title="UX/UI Studio")
def ux_ui_studio(
    request: Annotated[str, Field(description="What to design, build, fix or review, in plain words.")],
    mode: Annotated[Literal["build", "repair", "review", "specify", "explore"] | None, Field(description="Leave empty to let the workflow choose from the request.")] = None,
) -> str:
    """Run a request through UX/UI Studio's workflow."""
    task = f"Request: {request}"
    if mode:
        task += f"\nMode: {mode}"
    return f"{skill_markdown_for_mcp()}\n\n---\n\n{task}"


def main() -> None:
    server.run("stdio")


if __name__ == "__main__":
    main()
