"""End-to-end tests: start the server over stdio and drive it with the MCP client.

Run from the mcp/ folder:  uv run python -m unittest discover -s tests -v
The real-browser inspection test runs only when UX_UI_STUDIO_NODE_MODULES points at a
node_modules folder holding playwright (and, optionally, UX_UI_STUDIO_BROWSER at a browser).
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

SRC = Path(__file__).resolve().parents[1] / "src"


async def session_call(fn):
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    params = StdioServerParameters(command=sys.executable, args=["-m", "ux_ui_studio_mcp"], env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            return await fn(client)


def run(fn):
    return asyncio.run(session_call(fn))


def text_of(result):
    return "".join(getattr(part, "text", "") for part in result.content)


def call(name, args=None):
    async def go(client):
        return await client.call_tool(name, args or {})
    return run(go)


def call_json(test, name, args=None):
    result = call(name, args)
    test.assertFalse(result.is_error, text_of(result))
    return json.loads(text_of(result))


class Discovery(unittest.TestCase):
    def test_lists_tools_prompt_and_resources(self):
        async def go(client):
            return (await client.list_tools(), await client.list_prompts(), await client.list_resources(), client.initialize_result)
        tools, prompts, resources, init = run(go)
        self.assertEqual(sorted(t.name for t in tools.tools), sorted([
            "studio_read_guide", "studio_plan", "studio_search", "studio_catalog",
            "studio_chart_spec", "studio_scaffold", "studio_inspect", "studio_journey", "studio_verify"]))
        self.assertEqual([p.name for p in prompts.prompts], ["ux_ui_studio"])
        uris = {r.uri for r in resources.resources}
        self.assertIn("studio://skill", uris)
        self.assertIn("studio://references/verification.md", uris)
        self.assertIn("studio://references/full-process.md", uris)
        self.assertEqual(len(uris), 12)
        self.assertRegex(init.server_info.version, r"^\d+\.\d+\.\d+")
        self.assertIn("studio_read_guide", init.instructions)
        read_only = {t.name for t in tools.tools if t.annotations and t.annotations.read_only_hint}
        self.assertEqual(read_only, {"studio_read_guide", "studio_search", "studio_catalog", "studio_chart_spec"})


class Guides(unittest.TestCase):
    def test_skill_guide_is_adapted_for_mcp(self):
        text = text_of(call("studio_read_guide", {"name": "skill"}))
        self.assertIn("Using UX/UI Studio through MCP", text)
        self.assertIn("studio://references/full-process.md", text)
        self.assertNotIn("`STUDIO` is this file's directory", text)
        self.assertIn("## 7. Inspect and correct", text_of(call("studio_read_guide", {"name": "full-process"})))
        self.assertNotIn("](references/", text)
        self.assertTrue(text.startswith("# UX/UI Studio\n"), text[:80])

    def test_reference_resource_matches_file(self):
        async def go(client):
            return await client.read_resource("studio://references/verification.md")
        contents = run(go).contents[0].text
        skill = SRC.parents[1] / "ux-ui-studio" / "references" / "verification.md"
        self.assertEqual(contents, skill.read_text(encoding="utf-8"))

    def test_prompt_carries_request_and_mode(self):
        async def go(client):
            return await client.get_prompt("ux_ui_studio", {"request": "booking form for a dentist", "mode": "build"})
        text = run(go).messages[0].content.text
        self.assertIn("Request: booking form for a dentist", text)
        self.assertIn("Mode: build", text)
        self.assertIn("## 3. Check once", text)


class Catalogue(unittest.TestCase):
    def test_catalog_lists_domains(self):
        value = call_json(self, "studio_catalog")
        self.assertIn("google-fonts", value["domains"])
        self.assertIn("react", value["stacks"])

    def test_search_domain_and_stack(self):
        self.assertTrue(call_json(self, "studio_search", {"query": "error summary validation", "domain": "ux"}))
        self.assertTrue(call_json(self, "studio_search", {"query": "form validation", "stack": "react", "limit": 2}))

    def test_search_rejects_unknown_domain(self):
        self.assertTrue(call("studio_search", {"query": "x", "domain": "nope"}).is_error)


class PlanAndScaffold(unittest.TestCase):
    def setUp(self):
        self.project = Path(tempfile.mkdtemp(prefix="studio-mcp-"))

    def tearDown(self):
        shutil.rmtree(self.project, ignore_errors=True)

    def test_plan_without_save_writes_nothing(self):
        value = call_json(self, "studio_plan", {"request": "dashboard for a courier company to see late deliveries", "project_root": str(self.project)})
        self.assertEqual(value["artifact"], "dashboard")
        self.assertEqual(list(self.project.iterdir()), [])

    def test_plan_context_is_passed_through(self):
        value = call_json(self, "studio_plan", {"request": "landing page for a pottery studio", "project_root": str(self.project),
                                                "artifact": "marketing", "context": {"locales": ["en"]}})
        self.assertEqual(value["artifact"], "marketing")

    def test_relative_paths_are_rejected(self):
        result = call("studio_plan", {"request": "x", "project_root": "relative/path"})
        self.assertTrue(result.is_error)
        self.assertIn("absolute", text_of(result))

    def test_scaffold_needs_saved_plan_then_never_overwrites(self):
        out = self.project / "index.html"
        self.assertTrue(call("studio_scaffold", {"project_root": str(self.project), "output_path": str(out)}).is_error)
        call_json(self, "studio_plan", {"request": "dashboard for late deliveries", "project_root": str(self.project), "save": True})
        self.assertTrue((self.project / ".ux-ui-studio" / "MASTER.json").is_file())
        call_json(self, "studio_scaffold", {"project_root": str(self.project), "output_path": str(out)})
        self.assertTrue(out.is_file())
        out.write_text("mine", encoding="utf-8")
        call("studio_scaffold", {"project_root": str(self.project), "output_path": str(out)})
        self.assertEqual(out.read_text(encoding="utf-8"), "mine")


class ChartSpec(unittest.TestCase):
    def test_gaps_stay_gaps(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "sales.csv"
            data.write_text("month,revenue\nJan,10\nFeb,\nMar,0\n", encoding="utf-8")
            value = call_json(self, "studio_chart_spec", {"data_path": str(data), "x": "month", "y": ["revenue"]})
        self.assertEqual(value["library"], "echarts")
        self.assertFalse(value["rendered"])
        self.assertEqual(value["row_count"], 3)


class Inspect(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="studio-mcp-inspect-"))
        self.page = self.tmp / "page.html"
        self.page.write_text('<!doctype html><html lang="en"><title>t</title><body><h1>Hi</h1>'
                             '<p style="color:#bbb;background:#fff">faint text</p></body></html>', encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_needs_exactly_one_target(self):
        self.assertTrue(call("studio_inspect", {}).is_error)
        self.assertTrue(call("studio_inspect", {"url": "http://x", "file_path": str(self.page)}).is_error)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_missing_browser_is_blocked_not_passed(self):
        value = call_json(self, "studio_inspect", {"file_path": str(self.page), "out_dir": str(self.tmp / "out"),
                                                    "browser_executable": str(self.tmp / "missing-browser")})
        self.assertNotEqual(value["exit_code"], 0)
        self.assertIn(value.get("report", value).get("status"), {"blocked", "not_run"})

    @unittest.skipUnless(os.environ.get("UX_UI_STUDIO_NODE_MODULES") and shutil.which("node"), "set UX_UI_STUDIO_NODE_MODULES to run a real browser")
    def test_real_render_flags_low_contrast(self):
        value = call_json(self, "studio_inspect", {"file_path": str(self.page), "widths": [360], "out_dir": str(self.tmp / "out")})
        report = value["report"]
        self.assertTrue(report["executed"], value)
        contrast = report["runs"][0]["observations"]["contrast"]
        self.assertGreaterEqual(contrast["low_contrast_count"], 1)
        self.assertEqual(value["exit_code"], 1)


class Journey(Inspect):
    def setUp(self):
        super().setUp()
        self.page.write_text('<!doctype html><html lang="en"><title>t</title><body><h1>Hi</h1><p id="o">Kwame</p>'
                             '<button onclick="o.textContent=\'Mei\'">Reassign</button><button>Dead</button></body></html>', encoding="utf-8")

    def journey(self, name, expected):
        return {"name": name, "steps": [{"do": "click", "target": {"role": "button", "name": name}}, {"expect": "text", "text": expected}]}

    def test_needs_exactly_one_target(self):
        self.assertTrue(call("studio_journey", {"journeys": [self.journey("Reassign", "Mei")]}).is_error)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_missing_browser_is_blocked_not_passed(self):
        value = call_json(self, "studio_journey", {"journeys": [self.journey("Reassign", "Mei")], "file_path": str(self.page),
                                                    "out_dir": str(self.tmp / "out"), "browser_executable": str(self.tmp / "missing-browser")})
        self.assertEqual(value["exit_code"], 3)

    @unittest.skipUnless(os.environ.get("UX_UI_STUDIO_NODE_MODULES") and shutil.which("node"), "set UX_UI_STUDIO_NODE_MODULES to run a real browser")
    def test_real_render_flags_low_contrast(self):   # replaces the inherited check: here, working and dead actions
        value = call_json(self, "studio_journey", {"journeys": [self.journey("Reassign", "Mei"), self.journey("Dead", "Mei")],
                                                    "file_path": str(self.page), "widths": [360], "out_dir": str(self.tmp / "out")})
        self.assertEqual([j["status"] for j in value["report"]["journeys"]], ["pass", "fail"])
        self.assertEqual(value["exit_code"], 1)
        again = call_json(self, "studio_journey", {"journeys": [self.journey("Reassign", "Mei"), self.journey("Dead", "Mei")], "only_failed": True,
                                                    "file_path": str(self.page), "widths": [360], "out_dir": str(self.tmp / "out")})
        self.assertEqual([j["status"] for j in again["report"]["journeys"]], ["passed_earlier", "fail"])

    def test_only_failed_needs_the_earlier_folder(self):
        for tool in ("studio_journey", "studio_verify"):
            self.assertTrue(call(tool, {"journeys": [self.journey("Reassign", "Mei")], "file_path": str(self.page), "only_failed": True}).is_error)

    def test_verify_needs_one_target_and_journeys(self):
        self.assertTrue(call("studio_verify", {"file_path": str(self.page)}).is_error)
        self.assertTrue(call("studio_verify", {"file_path": str(self.page), "folder_path": str(self.tmp), "look": True}).is_error)

    @unittest.skipUnless(os.environ.get("UX_UI_STUDIO_NODE_MODULES") and shutil.which("node"), "set UX_UI_STUDIO_NODE_MODULES to run a real browser")
    def test_verify_serves_a_folder_and_looks_at_a_draft(self):
        site = self.tmp / "site"
        site.mkdir()
        (site / "index.html").write_text(self.page.read_text(encoding="utf-8"), encoding="utf-8")
        value = call_json(self, "studio_verify", {"folder_path": str(site), "look": True, "out_dir": str(self.tmp / "l")})
        self.assertEqual((value["exit_code"], len(value["report"]["runs"])), (5, 2))
        value = call_json(self, "studio_verify", {"folder_path": str(site), "quick": True, "out_dir": str(self.tmp / "q")})
        self.assertTrue(value["report"]["status"] in ("pass", "fix_needed"), value)
        self.assertTrue(all(Path(shot).name.startswith("sheet-") for shot in value["report"]["screenshots"]), value)
        value = call_json(self, "studio_verify", {"folder_path": str(site), "journeys": [{"name": "Reassign", "steps": ["click Reassign", "see Mei"]}], "widths": [360], "out_dir": str(self.tmp / "s")})
        self.assertEqual(value["report"]["journeys"]["passed"], 2)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_verify_without_a_browser_is_blocked(self):
        value = call_json(self, "studio_verify", {"journeys": [self.journey("Reassign", "Mei")], "file_path": str(self.page),
                                                   "out_dir": str(self.tmp / "v"), "browser_executable": str(self.tmp / "missing-browser")})
        self.assertEqual((value["exit_code"], value["report"]["status"]), (3, "blocked"))

    @unittest.skipUnless(os.environ.get("UX_UI_STUDIO_NODE_MODULES") and shutil.which("node"), "set UX_UI_STUDIO_NODE_MODULES to run a real browser")
    def test_verify_returns_one_list(self):
        value = call_json(self, "studio_verify", {"journeys": [self.journey("Reassign", "Mei"), self.journey("Dead", "Mei")],
                                                   "file_path": str(self.page), "widths": [360], "out_dir": str(self.tmp / "v")})
        self.assertEqual((value["exit_code"], value["report"]["status"]), (1, "fix_needed"))
        self.assertTrue(any('Journey "Dead' in item for item in value["report"]["fix"]))


if __name__ == "__main__":
    unittest.main()
