"""Behavioral regression checks; not a visual-quality benchmark."""
import csv
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import studio
from prototype import create_prototype


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_workspaces_do_not_become_sales_pages(self):
        for text in ["fleet dashboard for dispatchers", "dark finance analytics dashboard", "make a dashbord not a landing page", "operations console", "KPI reporting view"]:
            with self.subTest(text=text):
                self.assertEqual(studio.classify(text)[0], "dashboard")

    def test_explicit_marketing_is_distinct(self):
        for text in ["landing page for an analytics dashboard", "website for my CRM", "marketing website for a copilot"]:
            with self.subTest(text=text):
                self.assertEqual(studio.classify(text)[0], "marketing")

    def test_other_artifact_families(self):
        cases = {"government authority publications": "public-site", "AI assistant for support": "ai-workspace", "mobile itinerary app": "mobile-app", "checkout cart": "commerce", "appointment registration": "transaction", "logo brand identity": "brand-assets", "pitch deck slides": "presentation", "portfolio case study": "portfolio", "canvas inspector editor": "expert-tool", "help": "product-interface"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(studio.classify(text)[0], expected)

    def test_stack_detection_preserves_existing_framework(self):
        (self.project / "package.json").write_text(json.dumps({"dependencies": {"react": "19", "next": "16"}}))
        self.assertEqual(studio.detect_stack(self.project)[0], "nextjs")
        (self.project / "package.json").write_text("invalid JSON")
        self.assertEqual(studio.detect_stack(self.project)[0], "unknown")

    def test_theme_and_semantic_pairs(self):
        for theme in ["light", "dark"]:
            p = studio.plan("dashboard", self.project, theme=theme, context={"colors": {"primary": "#FFFFEE", "on_primary": "#FFFFFF"}})
            self.assertEqual(p["visual"]["theme"], theme)
            self.assertTrue(all(c["ratio"] >= c["minimum"] for c in p["visual"]["contrast_checks"] if c["minimum"]))
            self.assertEqual(p["visual"]["colors"]["primary"], "#FFFFEE")
            self.assertEqual(p["verification"]["rendered"], "not_run")

    def test_arabic_fonts_and_truthful_scaffold_language(self):
        p = studio.plan("Arabic government website", self.project, context={"locale": "ar-QA"})
        self.assertEqual(p["visual"]["script_fonts"]["arabic"], "Noto Sans Arabic")
        self.assertIn("Noto Sans Arabic", p["visual"]["font_stacks"]["body"])
        self.assertEqual(p["direction"], "rtl")
        self.assertIn("arabic", p["script_requirements"])
        studio.persist(p, self.project)
        result = create_prototype(self.project, self.project / "index.html")
        self.assertTrue(result["localization_pending"])
        self.assertIn('lang="en"', (self.project / "index.html").read_text())

    def test_context_validation(self):
        for context in [{"locale": 42}, {"fonts": []}, {"fonts": {"heading": "x; color:red"}}, {"colors": {"primary": "red"}}, {"colors": {"made_up": "#FFFFFF"}}, {"density": True}]:
            with self.subTest(context=context), self.assertRaises(ValueError):
                studio.plan("app", self.project, context=context)

    def test_master_preservation_and_explicit_revision(self):
        first = studio.plan("dashboard", self.project)
        studio.persist(first, self.project)
        master = self.project / ".ux-ui-studio/MASTER.json"
        before = master.read_bytes()
        second = studio.plan("dark copilot", self.project)
        result = studio.persist(second, self.project, page="Details")
        self.assertEqual(result["status"], "master_preserved")
        self.assertEqual(master.read_bytes(), before)
        page = json.loads(Path(result["page_files_created"][0]).read_text())
        self.assertEqual(page["overrides"], {})
        self.assertEqual(page["master"], "../MASTER.json")
        studio.persist(second, self.project, revise=True)
        self.assertEqual(json.loads(master.read_text())["visual"]["theme"], "dark")

    def test_page_names_cannot_escape_and_existing_page_is_preserved(self):
        p = studio.plan("dashboard", self.project)
        saved = studio.persist(p, self.project, page="../../outside")
        path = Path(saved["page_files_created"][0])
        self.assertEqual(path.parent, self.project / ".ux-ui-studio/pages")
        path.write_text('{"manual": true}')
        studio.persist(p, self.project, page="../../outside")
        self.assertEqual(json.loads(path.read_text()), {"manual": True})

    def test_chart_missing_is_not_zero_for_all_libraries(self):
        data = self.project / "values.json"
        data.write_text(json.dumps([{"period": "a", "value": 0}, {"period": "b", "value": None}, {"period": "c", "value": 2}]))
        for library in ["echarts", "highcharts", "chartjs", "plotly"]:
            with self.subTest(library=library):
                result = studio.chart_spec(data, "period", ["value"], library)
                self.assertEqual([r["value"] for r in result["accessible_table"]], [0, None, 2])
                self.assertFalse(result["rendered"])

    def test_chart_rejects_invalid_metrics_and_missing_fields(self):
        data = self.project / "values.json"
        for rows in [[{"x": 1, "v": True}], [{"x": 1, "v": "NaN"}], [{"x": 1, "v": "Infinity"}], [{"x": 1}], []]:
            with self.subTest(rows=rows):
                data.write_text(json.dumps(rows))
                with self.assertRaises(ValueError):
                    studio.chart_spec(data, "x", ["v"], "echarts")
        data.write_text('[{"x": "A", "v": 1}]')
        for metrics in [[], ["v", "v"], ["x"]]:
            with self.assertRaises(ValueError):
                studio.chart_spec(data, "x", metrics, "echarts")

    def test_scaffold_refuses_overwrite(self):
        studio.persist(studio.plan("dashboard", self.project), self.project)
        target = self.project / "index.html"
        target.write_text("existing user implementation")
        with self.assertRaises(ValueError):
            create_prototype(self.project, target)
        self.assertEqual(target.read_text(), "existing user implementation")

    def test_bundled_fonts_embed_with_license_and_without_network(self):
        from prototype import font_resources
        imports, css, status = font_resources({"heading": "Work Sans", "body": "Work Sans"})
        self.assertNotIn("fonts.googleapis.com", imports)
        self.assertIn("data:font/woff2;base64,", css)  # compact Latin subset, not the 190 KB TTF
        self.assertLess(len(css), 200_000)
        self.assertIn("OPEN FONT LICENSE", imports)
        self.assertIn("embedded", status["Work Sans"])

    def test_all_catalog_domains_and_stacks_are_present(self):
        self.assertEqual(len(studio.CSV_CONFIG), 12)
        self.assertEqual(len(studio.AVAILABLE_STACKS), 22)
        for name, config in studio.CSV_CONFIG.items():
            with self.subTest(domain=name):
                with (studio.CATALOG / "data" / config["file"]).open(encoding="utf-8-sig") as handle:
                    rows = list(csv.DictReader(handle))
                self.assertGreater(len(rows), 10)
                response = studio.search("accessible dashboard", name, 1)
                self.assertNotIn("error", response)
                self.assertIsInstance(response["results"], list)
                self.assertEqual(response["count"], len(response["results"]))
        for stack in studio.AVAILABLE_STACKS:
            with self.subTest(stack=stack):
                response = studio.search_stack("keyboard focus", stack, 1)
                self.assertNotIn("error", response)
                self.assertIsInstance(response["results"], list)

    def test_exact_catalog_queries_return_relevant_records(self):
        for domain, query, expected in [("icons", "magnifying-glass", "magnifying-glass"), ("product", "SaaS", "saas"), ("landing", "Hero + Features + CTA", "hero"), ("style", "minimalism", "minimalism")]:
            with self.subTest(domain=domain):
                result = studio.search(query, domain, 1)
                self.assertEqual(result["count"], 1)
                self.assertIn(expected, json.dumps(result["results"]).lower())

    def test_no_companion_skill_entrypoints(self):
        self.assertEqual(list(ROOT.rglob("SKILL.md")), [ROOT / "SKILL.md"])

    def test_generated_javascript_has_valid_syntax(self):
        studio.persist(studio.plan("dashboard", self.project), self.project)
        target = self.project / "index.html"
        create_prototype(self.project, target)
        from prototype import SCRIPT
        js = self.project / "script.js"
        js.write_text(SCRIPT)
        result = subprocess.run(["node", "--check", str(js)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_unavailable_browser_cannot_pass(self):
        target = self.project / "test.html"
        target.write_text("<!doctype html><title>Test</title>")
        out = self.project / "inspection"
        result = subprocess.run(["node", str(ROOT / "scripts/inspect.mjs"), "--file", str(target), "--out", str(out), "--executable", str(self.project / "missing-browser")], capture_output=True, text=True)
        report = json.loads((out / "report.json").read_text())
        self.assertEqual(result.returncode, 3)
        self.assertEqual(report["status"], "blocked")
        self.assertFalse(report["executed"])

    # ---- v0.2.0 regressions: general-purpose behaviour ----

    def test_classifier_handles_general_language(self):
        cases = {"not a dashboard, a CRM": "product-interface", "a portfolio website for a photographer": "portfolio",
                 "developer docs site for our API": "content-site", "a recipe blog": "content-site", "sign up flow for the dashboard": "transaction",
                 "fix the login page": "existing-interface", "habit tracker app for iphone": "mobile-app", "online store for handmade candles": "commerce"}
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(studio.classify(text)[0], expected)

    def test_classifier_reports_confidence_and_cannot_read_non_latin(self):
        detail = studio.classify_detail("\u0645\u0648\u0642\u0639 \u0625\u062e\u0628\u0627\u0631\u064a")
        self.assertEqual(detail["confidence"], "none")
        plan = studio.plan("a ministry e-services portal where citizens renew licenses", self.project)
        self.assertIn(plan["classification"]["confidence"], {"low", "medium", "high"})
        self.assertIn("runner_up", plan["classification"])

    def test_dark_theme_needs_a_word_not_a_substring(self):
        for text, dark in {"dark chocolate shop website": False, "a darkroom photo editor": False, "no dark mode please, light only": False,
                           "dark copilot": True, "dark finance analytics dashboard": True}.items():
            with self.subTest(text=text):
                self.assertEqual(studio.plan(text, self.project)["visual"]["theme"], "dark" if dark else "light")

    def test_density_is_continuous_and_reaches_the_scaffold(self):
        md = [studio.plan("dashboard", self.project, density=d)["visual"]["spacing"]["md"] for d in (1, 3, 5, 8, 10)]
        self.assertEqual(md, sorted(md, reverse=True))
        self.assertEqual(len(set(md)), 5)
        from prototype import STYLE
        self.assertGreater(STYLE.count("var(--space-"), 25)
        css = studio.token_css(studio.plan("dashboard", self.project, motion=9))
        self.assertIn("--duration-emphasis", css)
        self.assertRegex(css, r"prefers-reduced-motion: reduce\) \{ :root \{ --duration-fast: 0ms;")

    def test_control_boundaries_meet_non_text_contrast_and_brand_fills_are_kept(self):
        for theme in ["light", "dark"]:
            for request in ["dashboard", "government portal", "kids learning app"]:
                colors = studio.plan(request, self.project, theme=theme)["visual"]["colors"]
                for surface in ["card", "background"]:
                    self.assertGreaterEqual(studio.contrast(colors["control_border"], colors[surface]), 3)
                    self.assertGreaterEqual(studio.contrast(colors["ring"], colors[surface]), 3)
        p = studio.plan("dashboard", self.project, context={"colors": {"primary": "#3B82F6", "on_primary": "#FFFFFF"}})
        self.assertEqual(p["visual"]["colors"]["primary"], "#3B82F6")
        from prototype import STYLE
        self.assertIn("var(--color-control-border)", STYLE)

    def test_catalog_fonts_are_vetted_for_working_interfaces(self):
        for request in ["fleet dispatch dashboard", "hospital bed management dashboard", "crypto portfolio dashboard", "kids learning app"]:
            visual = studio.plan(request, self.project)["visual"]
            with self.subTest(request=request):
                for role in ["heading", "body"]:
                    self.assertIsNone(studio.font_unsuitable(visual["fonts"][role], role, "dashboard", 8))
        visual = studio.plan("luxury hotel landing page", self.project)["visual"]
        self.assertEqual(visual["rejected_catalog_fonts"], [])  # expressive headings stay allowed on content surfaces
        supplied = studio.plan("dashboard", self.project, context={"fonts": {"heading": "Orbitron"}})["visual"]["fonts"]
        self.assertEqual(supplied["heading"], "Orbitron")  # explicit choices are never overridden

    def test_fallback_stacks_follow_font_category(self):
        css = studio.css_stack(studio.font_stack("Lora", []))
        self.assertTrue(css.endswith("serif") and "sans-serif" not in css)
        self.assertTrue(studio.css_stack(studio.font_stack("JetBrains Mono", [])).endswith("monospace"))

    def test_scripts_are_detected_generically(self):
        jp = studio.plan("Japanese recipe app", self.project)["visual"]
        self.assertEqual(jp["script_fonts"].get("japanese"), "Noto Sans JP")
        self.assertIn("Noto Sans JP", jp["font_stacks"]["body"])
        self.assertEqual(studio.plan("app", self.project, context={"locale": "he-IL"})["direction"], "rtl")
        cyr = studio.plan("\u0421\u0430\u0439\u0442 \u0434\u043b\u044f \u043a\u043e\u0444\u0435\u0439\u043d\u0438", self.project)
        self.assertEqual(cyr["locale"], "und-Cyrl")
        self.assertEqual(studio.plan("fleet dashboard", self.project)["script_requirements"], ["latin"])

    def test_subset_fonts_are_licensed_and_respect_reserved_names(self):
        web = ROOT / "assets/fonts-web"
        for font in web.glob("*.woff2"):
            license_file = web / (font.stem.split("-")[0] + "-OFL.txt")
            with self.subTest(font=font.name):
                self.assertTrue(license_file.exists())
                # OFL: a subset is a Modified Version and may not keep a Reserved Font Name.
                self.assertNotRegex(license_file.read_text(), r'Reserved Font Name "')
        canvas = ROOT / "assets/toolkit/ui-styling/canvas-fonts"
        for family in {p.stem.split("-")[0] for p in canvas.glob("*.ttf")}:
            with self.subTest(family=family):
                self.assertTrue((canvas / f"{family}-OFL.txt").exists(), "every bundled font needs its license")

    def test_google_font_requests_use_existing_weights(self):
        self.assertEqual(studio.google_weights("Playfair Display SC"), [400, 700])
        from prototype import font_resources
        imports, _, _ = font_resources({"heading": "Playfair Display SC", "body": "Karla"})
        self.assertNotIn("Playfair%20Display%20SC:wght@400;500", imports)

    def test_created_files_follow_umask(self):
        studio.persist(studio.plan("dashboard", self.project), self.project)
        create_prototype(self.project, self.project / "index.html")
        mask = os.umask(0); os.umask(mask)
        for path in [self.project / ".ux-ui-studio/MASTER.json", self.project / ".ux-ui-studio/tokens.css", self.project / "index.html"]:
            self.assertEqual(path.stat().st_mode & 0o777, 0o666 & ~mask, path)

    def test_content_artifacts_use_a_site_layout(self):
        studio.persist(studio.plan("developer docs site for our API", self.project), self.project)
        create_prototype(self.project, self.project / "index.html")
        html = (self.project / "index.html").read_text()
        self.assertIn('class="shell site"', html)
        self.assertIn('aria-label="Site"', html)

    def test_examples_have_no_missing_or_hidden_local_references(self):
        for page in (ROOT / "assets/examples").rglob("*.html"):
            refs = re.findall(r'(?:href|src)="([^"#:]+)"', page.read_text())
            for ref in refs:
                with self.subTest(page=page.parent.name, ref=ref):
                    self.assertFalse(any(part.startswith(".") and part not in {".", ".."} for part in Path(ref).parts), "dot-paths are dropped by many zip tools")
                    self.assertTrue((page.parent / ref).exists())

    def _inspect(self, html, *extra):
        target = self.project / "probe.html"
        target.write_text(html)
        out = self.project / "probe-inspection"
        roots = []
        npm = shutil.which("npm")
        if npm:
            roots = ["--module-root", subprocess.run([npm, "root", "-g"], capture_output=True, text=True).stdout.strip()]
        subprocess.run(["node", str(ROOT / "scripts/inspect.mjs"), "--file", str(target), "--out", str(out), "--widths", "360", *roots, *extra], capture_output=True, text=True)
        report = json.loads((out / "report.json").read_text())
        if report["status"] == "blocked":
            self.skipTest("No Playwright browser available: " + report.get("blocker", "")[:120])
        return report

    def test_inspector_negative_controls_cannot_pass(self):
        page = """<!doctype html><html lang="en"><title>t</title><body style="font-family:'Definitely Missing Face',sans-serif">
        <h1>Probe</h1><div style="overflow-x:auto"><div style="width:900px;display:flex;justify-content:flex-end"><button>Hidden action</button></div></div>
        <p id="x">same</p><script>window.__studioSetState=s=>true</script></body></html>"""
        report = self._inspect(page, "--states", "default,empty")
        default, empty = report["runs"]
        self.assertEqual(report["status"], "findings")
        self.assertIn("Definitely Missing Face", default["observations"]["fonts_unavailable"])
        self.assertTrue(any(c.startswith("Hidden action") for c in default["observations"]["offscreen_controls"]))
        self.assertFalse(empty["executed"])  # a no-op state hook is not a checked state

    def test_inspector_flags_low_contrast_text_without_axe(self):
        page = """<!doctype html><html lang="en"><title>t</title><body style="background:#f5f0e6;color:#1c1a17">
        <h1>Probe</h1><p>Readable body text</p><span style="color:#b8924a;font-size:13px">01</span>
        <span style="color:#96753a;font-size:40px">Large gold</span><button disabled style="opacity:.5">Disabled</button>
        <div style="background:linear-gradient(#000,#fff)"><span style="color:#777">Over gradient</span></div></body></html>"""
        report = self._inspect(page, "--axe-path", str(self.project / "no-axe.js"))
        contrast = report["runs"][0]["observations"]["contrast"]
        self.assertTrue(report["axe"].startswith("not_available"))
        self.assertEqual(report["status"], "findings")
        self.assertEqual([x["text"] for x in contrast["low_contrast_text"]], ["01"])  # 2.55:1 small text fails; 3.77:1 at 40px passes the 3:1 large-text bar; disabled is exempt
        self.assertEqual(contrast["indeterminate_elements"], 1)  # text over a gradient is never counted as passing

    def test_inspector_accepts_embedded_fonts(self):
        from prototype import font_resources
        _, css, _ = font_resources({"body": "Work Sans"})
        report = self._inspect(f"<!doctype html><html lang=en><title>t</title><style>{css}</style><body style=\"font-family:'Work Sans'\"><h1>Probe</h1><p>Text</p></body></html>")
        self.assertEqual(report["runs"][0]["observations"]["fonts_unavailable"], [])


if __name__ == "__main__":
    unittest.main()
