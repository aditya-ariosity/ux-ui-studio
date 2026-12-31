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

    @staticmethod
    def _browser_args():
        args = []
        if os.environ.get("UX_UI_STUDIO_NODE_MODULES"):
            args += ["--module-root", os.environ["UX_UI_STUDIO_NODE_MODULES"]]
        if os.environ.get("UX_UI_STUDIO_BROWSER"):
            args += ["--executable", os.environ["UX_UI_STUDIO_BROWSER"]]
        return args

    def _inspect(self, html, *extra):
        target = self.project / "probe.html"
        target.write_text(html)
        out = self.project / "probe-inspection"
        roots = []
        npm = shutil.which("npm")
        if npm:
            roots = ["--module-root", subprocess.run([npm, "root", "-g"], capture_output=True, text=True).stdout.strip()]
        roots += self._browser_args()
        subprocess.run(["node", str(ROOT / "scripts/inspect.mjs"), "--file", str(target), "--out", str(out), "--widths", "360", *roots, *extra], capture_output=True, text=True)
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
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

    CONTROLS_PAGE = """<!doctype html><html lang="en"><title>t</title><body><h1>Probe</h1><p id="clock"></p><p id="o">Kwame</p>
        <button onclick="o.textContent='Mei'">Reassign</button><button>Dead button</button><a href="#">Dead link</a>
        <a href="missing.html">Broken link</a><button onclick="d.showModal()">Delete account</button>
        <dialog id="d"><p>Delete your account?</p><button>Delete</button></dialog>
        <button onclick="o.textContent='We\\'ve sent you a text'">Notify</button>
        <script>setInterval(()=>clock.textContent=Date.now(),90)</script></body></html>"""

    def test_control_audit_finds_dead_and_dishonest_controls(self):
        controls = self._inspect(self.CONTROLS_PAGE)["controls"]
        self.assertEqual(sorted(controls["inert"]), ["Dead button", "Dead link"])  # the ticking clock is not an effect
        self.assertEqual(len(controls["broken_links"]), 1)
        self.assertEqual(len(controls["destructive_without_exit"]), 1)
        self.assertEqual([x["after"] for x in controls["undisclosed_side_effects"]], ["Notify"])

    def test_control_audit_accepts_a_disclosed_demo_and_can_be_disabled(self):
        page = self.CONTROLS_PAGE.replace("<h1>Probe</h1>", "<h1>Probe</h1><p>Demo: nothing is sent.</p>")
        self.assertEqual(self._inspect(page)["controls"]["undisclosed_side_effects"], [])
        self.assertFalse(self._inspect(page, "--controls", "off")["controls"]["executed"])

    def test_missing_files_are_named_and_the_automatic_favicon_request_is_not_an_error(self):
        import functools, http.server, threading
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args): pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(self.project)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        npm = shutil.which("npm")
        roots = ["--module-root", subprocess.run([npm, "root", "-g"], capture_output=True, text=True).stdout.strip()] if npm else []
        for name, head, expected in (("clean", "", []), ("script", '<script src="gone.js"></script>', ["gone.js"]), ("icon", '<link rel="icon" href="/favicon.ico">', ["favicon.ico"])):
            with self.subTest(name):
                (self.project / f"{name}.html").write_text(f'<!doctype html><html lang="en"><title>t</title>{head}<h1>Probe</h1></html>', encoding="utf-8")
                out = self.project / f"{name}-out"
                subprocess.run(["node", str(ROOT / "scripts/inspect.mjs"), "--url", f"http://127.0.0.1:{server.server_port}/{name}.html", "--out", str(out), "--widths", "360", *roots, *self._browser_args()], capture_output=True, text=True)
                report = json.loads((out / "report.json").read_text(encoding="utf-8"))
                if report["status"] == "blocked":
                    self.skipTest("No Playwright browser available: " + report.get("blocker", "")[:120])
                errors = report["runs"][0]["console_errors"]
                if name == "icon" and not errors:
                    continue   # some headless builds never request icons
                self.assertEqual([e.rsplit("/", 1)[-1] for e in errors], expected)

    def test_a_server_that_drops_a_connection_once_causes_no_finding(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from threading import Lock, Thread
        seen, lock = {}, Lock()

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                with lock:
                    seen[self.path] = seen.get(self.path, 0) + 1
                    drop = self.path == "/app.js" and seen[self.path] <= 2 or self.path == "/gone.js"
                if drop:
                    self.close_connection = True
                    self.connection.close()
                    return
                body = b"document.title = 'ok'" if self.path == "/app.js" else PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/javascript" if self.path.endswith(".js") else "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        for script, wanted in (("app.js", 0), ("gone.js", 2)):
            PAGE = f"<!doctype html><html lang='en'><title>t</title><h1>Probe</h1><link rel='icon' href='data:,'><script src='/{script}'></script></html>"
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            Thread(target=server.serve_forever, daemon=True).start()
            out = self.project / script
            with self.subTest(script):
                subprocess.run(["node", str(ROOT / "scripts/inspect.mjs"), "--url", f"http://127.0.0.1:{server.server_port}/", "--out", str(out), "--widths", "360,1440", "--controls", "off", *self._browser_args()], capture_output=True, text=True)
                report = json.loads((out / "report.json").read_text(encoding="utf-8"))
                if report["status"] == "blocked":
                    self.skipTest("No Playwright browser available: " + report.get("blocker", "")[:120])
                self.assertEqual(sum(bool(r["failed_requests"]) for r in report["runs"]), wanted, report["runs"])   # a file that is really unreachable is still reported
            server.shutdown()
            server.server_close()

    SKIP_STYLES = {
        "moved off screen": ".s{position:absolute;left:-999px;top:8px}.s:focus{left:8px}",
        "moved above, with a transition": ".s{position:absolute;top:-80px;left:8px;transition:top .2s}.s:focus{top:8px}",
        "clipped": ".s{position:absolute;left:8px;top:8px;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}.s:focus{clip-path:none;width:auto;height:auto}",
    }

    def test_a_skip_link_that_shows_on_focus_is_not_a_problem(self):
        page = """<!doctype html><html lang="en"><title>t</title><style>%s</style><body><a class="s" href="#m">Skip to content</a>
        <header style="position:relative;z-index:5;background:#fff;height:60px">Brand</header><main id="m" tabindex="-1"><h1>Probe</h1></main></body></html>"""
        for how, css in self.SKIP_STYLES.items():
            with self.subTest(how):
                report = self._inspect(page % css)
                seen = report["runs"][0]["observations"]
                self.assertEqual((seen["offscreen_controls"], seen["links_hidden_on_focus"], seen["small_targets"]), ([], [], []))
                controls = report["controls"]
                self.assertEqual((controls["covered"], controls["inert"], controls["skipped"], controls["effective"]), ([], [], [], 1))
                self.assertEqual(report["status"], "captured_requires_review")

    def test_a_skip_link_that_never_shows_and_other_hidden_controls_are_still_found(self):
        report = self._inspect("""<!doctype html><html lang="en"><title>t</title><style>.s,.b{position:absolute;left:-999px;top:8px}</style><body>
        <a class="s" href="#m">Skip to content</a><button class="b">Lost action</button><main id="m"><h1>Probe</h1></main></body></html>""")
        seen = report["runs"][0]["observations"]
        self.assertEqual(seen["links_hidden_on_focus"], ["Skip to content"])
        self.assertIn("Lost action", seen["offscreen_controls"])
        self.assertEqual(report["status"], "findings")

    def test_fill_types_like_a_person_and_reports_a_field_that_loses_keys(self):
        page = """<!doctype html><html lang="en"><title>t</title><body><main><div id="r"></div><label>Code <input id="c" maxlength="3"></label><label>Phone <input id="p"></label><script>
          let n = 5; const draw = () => { r.innerHTML = `<label>Count <input id="n" type="number" value="${n}"></label><p>Now ${n}</p>`; };
          r.addEventListener('input', e => { n = +e.target.value; draw(); document.getElementById('n').focus(); }); draw();
          p.addEventListener('input', () => { p.value = p.value.replace(/\\D/g, '').replace(/(\\d{3})(?=\\d)/g, '$1 '); });
        </script></main></body></html>"""
        report, code = self._journeys(page, [{"name": "scrambled", "steps": ["fill Count = 30"]}, {"name": "meant to shorten", "steps": ["fill Code = abcdef", "value Code = abc"]}, {"name": "mask", "steps": ["fill Phone = 555010", "value Phone = 555 010"]}])
        got = {j["name"]: j for j in report["journeys"]}
        self.assertEqual([got[n]["status"] for n in ["meant to shorten", "mask"]], ["pass", "pass"], got)
        self.assertEqual(got["scrambled"]["status"], "fail")
        self.assertIn("key by key", json.dumps(got["scrambled"]))

    def test_plan_reads_context_from_a_file_or_the_command_line(self):
        path = self.project / "context.json"
        path.write_text('{"locale": "ar"}')
        for context in ['{"locale": "ar"}', str(path)]:
            with self.subTest(context):
                done = subprocess.run([sys.executable, str(ROOT / "scripts/studio.py"), "plan", "--request", "clinic site", "--project-root", str(self.project), "--context", context], capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn('"rtl"', done.stdout)

    def test_a_missing_text_names_the_closest_line(self):
        page = "<!doctype html><title>t</title><h1>Request</h1><p>Saturday 15 June</p>"
        report, _ = self._journeys(page, [{"name": "near", "steps": [{"expect": "text", "text": "Saturday, 15 June"}]}, {"name": "far", "steps": [{"expect": "text", "text": "Payment received today"}]}])
        near, far = (j["steps"][0] for j in report["journeys"])
        self.assertEqual((near["status"], far["status"]), ("fail", "fail"))   # the hint never turns a failure into a pass
        self.assertIn('the closest text is "Saturday 15 June"', near["why"])
        self.assertNotIn("closest", far["why"])

    def _journeys(self, html, journeys, *extra):
        target = self.project / "probe.html"
        target.write_text(html, encoding="utf-8")
        spec = self.project / "journeys.json"
        spec.write_text(json.dumps({"journeys": journeys}), encoding="utf-8")
        out = self.project / "journeys"
        npm = shutil.which("npm")
        roots = ["--module-root", subprocess.run([npm, "root", "-g"], capture_output=True, text=True).stdout.strip()] if npm else []
        done = subprocess.run(["node", str(ROOT / "scripts/journey.mjs"), "--spec", str(spec), "--file", str(target), "--out", str(out), *([] if any("widths" in j for j in journeys) else ["--widths", "360"]), *extra, *roots, *self._browser_args()], capture_output=True, text=True)
        report = json.loads((out / "journeys.json").read_text(encoding="utf-8"))
        if report["status"] == "blocked":
            self.skipTest("No Playwright browser available: " + report.get("blocker", "")[:120])
        return report, done.returncode

    def test_journeys_pass_only_on_the_expected_outcome(self):
        def go(button, *expect, **options):
            return {"name": button, **options, "steps": [{"do": "click", "target": {"role": "button", "name": button}}, *expect]}
        mei = {"expect": "text", "text": "Mei"}
        report, code = self._journeys(self.CONTROLS_PAGE, [go("Reassign", mei), go("Reassign", mei, keyboard=True), go("Dead button", {"expect": "changed"}),
            go("Missing", mei), go("<main action>", mei), go("Notify", {"expect": "no_undisclosed_side_effects"}), go("Reassign")])
        self.assertEqual([j["status"] for j in report["journeys"]], ["pass", "pass", "fail", "fail", "not_run", "fail", "no_expectations"])
        self.assertEqual(code, 1)
        report, code = self._journeys(self.CONTROLS_PAGE, [go("Reassign", mei)])
        self.assertEqual((report["status"], code), ("pass", 0))

    def test_in_view_needs_the_task_on_the_first_screen(self):
        first = {"name": "First screen", "steps": [{"expect": "in_view", "target": {"label": "Client"}}]}
        page = '<!doctype html><html lang="en"><title>t</title><body><h1>Invoices</h1>{}</body></html>'
        field = '<label>Client <input></label>'
        for name, body, expected in (
                ("ready to use", field, "pass"),
                ("below the fold", '<div style="height:2000px"></div>' + field, "fail"),
                ("off to the side", '<div style="margin-left:900px">' + field + "</div>", "fail"),
                ("empty state only", "<p>No invoices yet</p><button>Create your first invoice</button>", "fail")):
            with self.subTest(name):
                report, _ = self._journeys(page.format(body), [first])
                self.assertEqual(report["journeys"][0]["status"], expected)

    @staticmethod
    def _press(button, text="Mei", **options):
        return {"name": button, **options, "steps": [{"do": "click", "target": {"role": "button", "name": button}}, {"expect": "text", "text": text}]}

    def test_parallel_journeys_match_one_at_a_time_and_keep_their_order(self):
        spec = [self._press("Reassign"), self._press("Dead button"), self._press("Missing"), self._press("Notify", "sent you"), self._press("Reassign", serial=True)]
        def outcome(*extra):
            report, code = self._journeys(self.CONTROLS_PAGE, spec, *extra)
            return report["concurrency"], code, [(j["name"], j["status"], [(s["status"], s.get("why")) for s in j["steps"]]) for j in report["journeys"]]
        one, four = outcome("--concurrency", "1"), outcome("--concurrency", "4")
        self.assertEqual((one[0], four[0]), (1, 4))
        self.assertEqual(one[1:], four[1:])
        self.assertEqual([status for _, status, _ in four[2]], ["pass", "fail", "fail", "pass", "pass"])

    def test_steps_wait_for_an_asynchronous_page(self):
        page = """<!doctype html><html lang="en"><title>t</title><body><h1>Probe</h1><p id="o">Kwame</p>
            <script>setTimeout(()=>{const b=document.createElement('button');b.textContent='Reassign';b.onclick=()=>setTimeout(()=>{o.textContent='Mei'},1200);document.body.append(b)},700)</script></body></html>"""
        self.assertEqual(self._journeys(page, [self._press("Reassign")])[0]["status"], "pass")

    def test_failed_only_rerun_never_reports_a_full_pass(self):
        broken, fixed = self.CONTROLS_PAGE, self.CONTROLS_PAGE.replace("<button>Dead button", "<button onclick=\"o.textContent='Mei'\">Dead button")
        spec = [self._press("Reassign"), self._press("Dead button")]
        self._journeys(broken, spec)
        report, code = self._journeys(broken, spec, "--failed")
        self.assertEqual(([j["status"] for j in report["journeys"]], code), (["passed_earlier", "fail"], 1))
        report, code = self._journeys(fixed, spec, "--failed")
        self.assertEqual(([j["status"] for j in report["journeys"]], report["status"], code), (["passed_earlier", "pass"], "rerun_passed", 5))
        self.assertFalse(report["summary"]["critical_all_pass"])
        spec[0]["steps"][1]["text"] = "Ama"   # an edited journey is not carried over
        report, _ = self._journeys(fixed, spec, "--failed")
        self.assertEqual([j["status"] for j in report["journeys"]], ["fail", "passed_earlier"])
        spec[0]["steps"][1]["text"] = "Mei"
        report, code = self._journeys(fixed, spec)
        self.assertEqual((report["status"], code), ("pass", 0))

    PLAIN_PAGE = """<!doctype html><html lang="en"><title>t</title><style>.r input{position:absolute;opacity:0}.r label{padding:8px;display:inline-block}</style><body><h1>Guests</h1><p>Save your seats</p>
    <a href="#x">Save as template</a><button onclick="o.textContent='Saved '+n.value">Save</button><label>Guest name <input id="n"></label><label>Table <select id="t" onchange="o.textContent='Table '+t.value"><option>One</option><option>Two</option></select></label>
    <ul><li>Mei <button onclick="o.textContent='Moved Mei'">Move</button></li><li>Kofi <button onclick="o.textContent='Moved Kofi'">Move</button></li></ul>
    <fieldset class="r"><legend>Meal</legend>%s</fieldset><label><input type="checkbox" id="v" onchange="o.textContent='Vegan '+v.checked"> Vegan</label><p id="o" role="status">Nothing yet</p></body></html>""" % "".join(
        f"<input type='radio' name='m' id='m{x}' onchange=\"o.textContent='Meal {x}'\"><label for='m{x}'>{x}</label>" for x in ("Fish", "Beef", "Soup"))

    def test_plain_steps_find_what_a_person_would(self):
        plain = lambda name, *steps, **more: {"name": name, "steps": list(steps), **more}
        report, code = self._journeys(self.PLAIN_PAGE, [
            plain("exact name before partial", "fill Guest name = Mei Lin", "click Save", "changed", "see Saved Mei Lin", "value Guest name = Mei Lin", "honest"),
            plain("the right row", "click Move @ Kofi", "see Moved Kofi", "not see Moved Mei"),
            plain("styled radio, checkbox and select", "click Soup", "see Meal Soup", "check Vegan", "see Vegan true", "uncheck Vegan", "see Vegan false", "select Table = Two", "see Table Two", "in view Guest name", "fill Guest name =", "value Guest name ="),
            plain("radio by keyboard", "click Soup", "see Meal Soup", keyboard=True),
            plain("wrong outcome still fails", "click Move @ Kofi", "see Moved Mei"),
            plain("no such row", "click Move @ Ada", "changed"),
            plain("placeholder", "click <main action>", "changed")])
        self.assertEqual([j["status"] for j in report["journeys"]], ["pass"] * 4 + ["fail", "fail", "not_run"], [j["steps"] for j in report["journeys"]])
        self.assertEqual(code, 1)
        report, code = self._journeys(self.PLAIN_PAGE, [plain("typo", "clik Save")])
        self.assertEqual((report["status"], code), ("usage_error", 2))
        self.assertIn("clik Save", report["blocker"])

    def test_plain_clicks_skip_plain_words_and_typing_follows_a_redraw(self):
        page = '''<!doctype html><html lang="en"><title>t</title><style>.k{cursor:pointer}</style><body><main><dl><dt>Still owe</dt><dd>5</dd></dl><label><input type="radio" name="f" onchange="o.textContent='Only owing'"> Still owe 5</label>
            <div class="k" onclick="o.textContent='Card opened'"><b>Open card</b></div><button aria-label="Untick Mabel" onclick="o.textContent='Unticked'">x</button><p id="o">Nothing</p><div id="r"></div><script>
            const s = { title: 'Old', serves: '4' }; const draw = () => { r.innerHTML = `<label>Title <input id="title" value="${s.title}"></label><label>Serves <input id="serves" value="${s.serves}"></label>`; }; draw();
            r.addEventListener('change', e => { s[e.target.id] = e.target.value; const next = document.activeElement.id; draw(); document.getElementById(next)?.focus(); });</script></main></body></html>'''
        report, _ = self._journeys(page, [{"name": "filter", "steps": ["click Still owe", "see Only owing"]}, {"name": "card", "steps": ["click Open card", "see Card opened"]},
            {"name": "next field", "steps": ["fill Title = Pad thai", "fill Serves = 2", "value Serves = 2", "value Title = Pad thai"]}, {"name": "hidden name", "steps": ["see Untick Mabel"]}])
        got = {j["name"]: j for j in report["journeys"]}
        self.assertEqual([got[n]["status"] for n in ["filter", "card", "next field", "hidden name"]], ["pass", "pass", "pass", "fail"], got)
        self.assertIn("in view Untick Mabel", json.dumps(got["hidden name"]))

    def test_plain_steps_use_the_open_dialog_first(self):
        page = '''<!doctype html><html lang="en"><title>t</title><body><main><label>Reorder at <input id="outside"></label><button onclick="d.showModal()">Edit flour</button><button onclick="o.textContent='Wrong save'">Save</button><p id="o"></p></main>
            <dialog id="d"><label>Reorder at <input id="inside"></label><button onclick="o.textContent = 'Saved ' + inside.value; d.close()">Save</button></dialog></body></html>'''
        report, code = self._journeys(page, [{"name": "edit", "steps": ["click Edit flour", "fill Reorder at = 40", "click Save", "see Saved 40", "fill Reorder at = 7", "click Save", "see Wrong save"]}])
        self.assertEqual((report["journeys"][0]["status"], code), ("pass", 0), report["journeys"][0]["steps"])

    def test_verify_serves_a_folder_and_nothing_else(self):
        site = self.project / "site"
        (site / "sub").mkdir(parents=True)
        (self.project / "secret.txt").write_text("secret")
        (site / "app.js").write_text("document.querySelector('#o').textContent = 'Loaded by script'")
        (site / "sub/index.html").write_text("<!doctype html><html lang='en'><title>s</title><h1>Second page</h1></html>")
        (site / "index.html").write_text("<!doctype html><html lang='en'><title>t</title><body><main><h1>Home</h1><p id='o'></p><a href='sub/'>Next</a></main><script src='app.js'></script></body></html>")
        probe = "import('" + (ROOT / "scripts/serve.mjs").as_uri() + "').then(async m => { const s = await m.serve(process.argv[1]), http = await import('node:http'); const get = path => new Promise(go => http.get({ host: '127.0.0.1', port: new URL(s.url).port, path }, r => { let t = ''; r.on('data', d => t += d); r.on('end', () => go(r.statusCode + ' ' + t.slice(0, 40))); })); console.log(JSON.stringify([await get('/app.js'), await get('/../secret.txt'), await get('/%2e%2e%2fsecret.txt'), await get('/..%5csecret.txt'), await get('/none'), await get('/sub')])); s.close(); })"
        ok, *outside = json.loads(subprocess.run(["node", "-e", probe, str(site)], capture_output=True, text=True).stdout)
        self.assertTrue(ok.startswith("200 document"))
        self.assertEqual([x.split()[0] for x in outside], ["404", "404", "404", "404", "301"])
        self._journeys("<!doctype html><title>t</title><h1>Mei</h1>", [{"name": "probe", "steps": ["see Mei"]}])   # skips when no browser is available
        spec = self.project / "spec.json"
        spec.write_text(json.dumps({"journeys": [{"name": "next", "steps": ["see Loaded by script", "click Next", "see Second page"]}]}))
        done = subprocess.run(["node", str(ROOT / "scripts/verify.mjs"), "--serve", str(site), "--spec", str(spec), "--out", str(self.project / "v"), "--widths", "360,768,1440", *self._browser_args()], capture_output=True, text=True, encoding="utf-8")
        self.assertIn("Journeys: 2 passed", done.stdout, done.stderr)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_a_look_never_passes_and_names_what_breaks(self):
        self._journeys("<!doctype html><title>t</title><h1>Mei</h1>", [{"name": "probe", "steps": ["see Mei"]}])   # skips when no browser is available
        for name, body, code, words in [("good", "<h1>Home</h1>", 5, "DRAFT OPENS"), ("broken", "<h1>Home</h1><script>boom()</script><script src='gone.js'></script>", 1, "boom"), ("blank", "<div></div>", 1, "Nothing readable")]:
            with self.subTest(name):
                site = self.project / name
                site.mkdir()
                (site / "index.html").write_text(f"<!doctype html><html lang='en'><title>t</title><body>{body}</body></html>")
                done = subprocess.run(["node", str(ROOT / "scripts/verify.mjs"), "--look", "--serve", str(site), "--out", str(self.project / ("v" + name)), *self._browser_args()], capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(done.returncode, code, done.stdout + done.stderr)
                self.assertIn(words, done.stdout)
                if name == "broken":
                    self.assertIn("gone.js", done.stdout)

    QUICK_PAGE = """<!doctype html><html lang="en"><meta name="viewport" content="width=device-width"><title>Guests</title>
<style>body{font:16px/1.5 Arial;margin:16px}[hidden]{display:none}button,input{min-height:44px;font:inherit}.far{margin-top:400px}</style>
<h1>Guests</h1><button onclick="print()">Print</button><ul id="list"></ul>
<form id="f" novalidate><p><label for="n">Name</label> <input id="n" name="n" aria-describedby="hint n-err"> <span id="hint">First and last</span></p><p id="n-err" class="FAR" hidden></p>
<p><label for="m">Email</label> <input id="m" type="email"></p><button>Add guest</button></form>
<script>const list=document.getElementById('list'),f=document.getElementById('f'),n=document.getElementById('n'),e=document.getElementById('n-err');let all=JSON.parse(localStorage.getItem('g')||'[]');
const show=()=>{list.replaceChildren(...all.map(x=>Object.assign(document.createElement('li'),{textContent:x})))};show();localStorage.setItem('seen','1');EXTRA
f.addEventListener('submit',v=>{v.preventDefault();if(!n.value.trim()){REFUSE;return}n.removeAttribute('aria-invalid');e.hidden=true;all.push(n.value);SAVE;f.reset();show()});</script></html>"""

    def _quick(self, name, **parts):
        self._journeys("<!doctype html><title>t</title><h1>Mei</h1>", [{"name": "probe", "steps": ["see Mei"]}])   # skips when no browser is available
        html = self.QUICK_PAGE
        for key, value in {"FAR": "", "EXTRA": "", "REFUSE": "n.setAttribute('aria-invalid','true');e.textContent='Enter the name';e.hidden=false;n.focus()", "SAVE": "localStorage.setItem('g',JSON.stringify(all))", **parts}.items():
            html = html.replace(key, value)
        site, out = self.project / name, self.project / ("q" + name)
        site.mkdir()
        (site / "index.html").write_text(html, encoding="utf-8")
        done = subprocess.run(["node", str(ROOT / "scripts/verify.mjs"), "--quick", "--serve", str(site), "--out", str(out), *self._browser_args()], capture_output=True, text=True, encoding="utf-8")
        return done, out

    def test_the_quick_check_passes_a_sound_page_and_needs_no_tests(self):
        done, out = self._quick("sound")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("kept after reload", done.stdout)
        for width in (360, 1440):
            self.assertTrue((out / "inspection" / f"sheet-{width}.png").exists())
            self.assertIn(f"sheet-{width}.png", done.stdout)

    def test_the_quick_check_finds_what_goes_wrong_in_a_form(self):
        for name, parts, words in [
            ("far", {"FAR": "far"}, "is not beside its field"),
            ("silent", {"REFUSE": ""}, "shows no message"),
            ("lost", {"SAVE": ""}, "gone after a reload"),
            ("keys", {"EXTRA": "n.addEventListener('input',()=>{n.value=n.value.slice(0,3)});"}, 'Typing "Zed Quill"'),
        ]:
            with self.subTest(name):
                done, _ = self._quick(name, **parts)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn(words, done.stdout)

    def test_the_check_names_what_makes_a_page_too_wide(self):
        report = self._inspect("""<!doctype html><html lang="en"><title>t</title><style>.cols{display:grid;grid-template-columns:1fr}.long{white-space:nowrap}.pick{position:absolute;left:900px}</style><body><h1>Probe</h1>
        <div class="cols"><section class="list"><p class="long">A line that never wraps and so holds its column open far beyond the edge of a small phone</p></section></div><label>Morning <input class="pick" type="radio"></label></body></html>""")
        because = " | ".join(report["runs"][0]["observations"]["too_wide_because"])
        self.assertIn("section.list does not shrink inside div.cols", because)
        self.assertRegex(because, r"input\.pick is position:absolute")

    def test_text_that_cannot_be_read_whole_is_found(self):
        report = self._inspect("""<!doctype html><html lang="en"><title>t</title><style>.n{width:70px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.b{width:60px;border:1px solid;white-space:nowrap}.o{position:absolute;top:200px;left:20px}</style><body><h1>Probe</h1>
        <p class="n">Mariam Haddad, Tuesday</p><p class="b">14:00 to 22:00 daily</p><p class="o">First label</p><p class="o two">Second label</p></body></html>""")
        seen = report["runs"][0]["observations"]
        self.assertEqual([len(seen[k]) for k in ("cut_text", "text_outside_box", "overlapping_text")], [1, 1, 1], seen)
        self.assertIn("Mariam Haddad", seen["cut_text"][0])
        self.assertEqual(report["status"], "findings")

    def test_text_a_person_can_reach_is_not_called_cut(self):
        report = self._inspect("""<!doctype html><html lang="en"><title>t</title><style>.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}.far{position:absolute;left:-9999px}.row{display:flex;overflow-x:auto;gap:8px}.row span{flex:none;width:200px}
        header{position:sticky;top:0;background:#fff}</style><body><header>Shop</header><h1>Probe</h1><div class="row"><span>One long label</span><span>Two long label</span><span>Three long label</span></div>
        <label class="vh" for="q">Search members by name</label><span class="far">Answers for question 1</span><input id="q"><details><summary>Dogs?</summary><p>Yes, on a lead.</p></details><p>After the details</p></body></html>""")
        seen = report["runs"][0]["observations"]
        self.assertEqual([seen[k] for k in ("cut_text", "text_outside_box", "overlapping_text", "too_wide_because")], [[], [], [], []])

    def test_a_logo_link_at_the_top_is_not_a_dead_control(self):
        page = '<!doctype html><html lang="en"><title>Ashby Green Fair</title><body><header><a href="#">Ashby Green Fair</a><a class="logo" href="#">AG</a><a href="#">Tickets</a></header><h1>Fair</h1></body></html>'
        self.assertEqual(self._inspect(page)["controls"]["inert"], ["Tickets"])

    def test_the_form_trial_takes_another_day_when_one_is_closed(self):
        # Closed on the day the trial picks first; the time slots depend on the day and must be chosen again.
        closed = "const c=new Date();c.setDate(c.getDate()+10);const p=x=>String(x).padStart(2,'0');const shut=`${c.getFullYear()}-${p(c.getMonth()+1)}-${p(c.getDate())}`;"
        page = """<!doctype html><html lang="en"><head><title>Repairs</title></head><body><h1>Repairs</h1><form id="f" novalidate><label for="n">Name</label><input id="n" aria-describedby="ne"><p id="ne" hidden></p>
        <label for="d">Day</label><input id="d" type="date" aria-describedby="de"><p id="de" hidden></p><button>Book</button></form><p id="said"></p><script>CLOSED
        const bad=(i,m)=>{const e=document.getElementById(i.id+'e');i.setAttribute('aria-invalid',!!m);e.textContent=m;e.hidden=!m;return !!m};
        f.onsubmit=e=>{e.preventDefault();const x=bad(n,n.value?'':'Enter a name'),y=bad(d,!d.value?'Choose a day':d.value===shut?'Closed that day':'');if(x||y)return;said.textContent='Example only, nothing was sent: '+n.value+' on '+d.value;f.hidden=true}</script></body></html>""".replace("CLOSED", closed)
        site = self.project / "closed"
        site.mkdir()
        (site / "index.html").write_text(page, encoding="utf-8")
        done = subprocess.run(["node", str(ROOT / "scripts/verify.mjs"), "--quick", "--serve", str(site), "--out", str(self.project / "qc"), *self._browser_args()], capture_output=True, text=True, encoding="utf-8")
        self.assertIn("filled: accepted", done.stdout, done.stdout + done.stderr)

    def test_the_short_instructions_stay_short_and_lead_to_the_full_process(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertLess(len(text), 7500)
        for name in ("SKILL.md", "references/full-process.md"):
            page = ROOT / name
            for link in re.findall(r"\]\(([^)#:]+)\)", page.read_text(encoding="utf-8")):
                self.assertTrue((page.parent / link).exists(), f"{name}: {link}")

    def test_the_same_failure_at_two_widths_is_confirmed_once(self):
        report, code = self._journeys("<!doctype html><title>t</title><h1>Mei</h1>", [{"name": "wrong", "widths": [360, 1440], "steps": ["see Kofi"]}])
        self.assertEqual(([j["status"] for j in report["journeys"]], code), (["fail", "fail"], 1))
        self.assertEqual([bool(j.get("confirmed_alone")) for j in report["journeys"]], [True, False])
        self.assertIn("360px", report["journeys"][1]["note"])
        slow = "<!doctype html><title>t</title><h1>Mei</h1><script>setTimeout(() => { document.body.append('Kofi') }, 2000)</script>"
        report, code = self._journeys(slow, [{"name": "slow", "widths": [360, 1440], "steps": ["see Kofi"]}])
        self.assertEqual(([j["status"] for j in report["journeys"]], code), (["pass", "pass"], 0))   # giving up sooner never decides the result

    def _verify(self, html, journeys, *extra):
        self._journeys("<!doctype html><title>t</title><h1>Mei</h1>", [{"name": "probe", "steps": [{"expect": "text", "text": "Mei"}]}])   # skips when no browser is available
        target, spec, out = self.project / "probe.html", self.project / "verify-spec.json", self.project / "verify"
        target.write_text(html, encoding="utf-8")
        spec.write_text(json.dumps({"journeys": journeys}), encoding="utf-8")
        npm = shutil.which("npm")
        roots = ["--module-root", subprocess.run([npm, "root", "-g"], capture_output=True, text=True).stdout.strip()] if npm else []
        done = subprocess.run(["node", str(ROOT / "scripts/verify.mjs"), "--spec", str(spec), "--file", str(target), "--out", str(out), "--widths", "360", *extra, *roots, *self._browser_args()], capture_output=True, text=True, encoding="utf-8")
        return json.loads((out / "verify.json").read_text(encoding="utf-8")), done

    def test_verify_lists_every_problem_once_and_needs_a_full_run(self):
        spec = [self._press("Reassign"), self._press("Dead button")]
        report, done = self._verify(self.CONTROLS_PAGE, spec)
        self.assertEqual((report["status"], done.returncode), ("fix_needed", 1))
        for problem in ("Controls that do nothing: Dead button; Dead link", "Broken links", "no way out", "without saying it is a demo", 'Journey "Dead button'):
            self.assertEqual(sum(problem in item for item in report["fix"]), 1, problem)
            self.assertIn(problem, done.stdout)
        clean = """<!doctype html><html lang="en"><title>t</title><body><h1>Probe</h1><p id="o">Kwame</p><button {}>Reassign</button></body></html>"""
        spec = [self._press("Reassign")]
        self._verify(clean.format(""), spec)
        fixed = clean.format("onclick=\"o.textContent='Mei'\"")
        report, done = self._verify(fixed, spec, "--failed")
        self.assertEqual((report["status"], done.returncode), ("pass", 0))   # everything was rerun, controls included, so this was a full run
        report, done = self._verify(fixed, spec, "--failed")
        self.assertEqual((report["status"], done.returncode), ("rerun_passed", 5))
        self.assertIn("Controls were not clicked again", done.stdout)
        report, done = self._verify(fixed, spec)
        self.assertEqual((report["status"], done.returncode, report["fix"]), ("pass", 0, []))

    def test_a_round_without_the_control_audit_never_passes(self):
        page = "<!doctype html><html lang='en'><title>t</title><body><h1>Probe</h1><p id='o'>Kwame</p><button onclick=\"o.textContent='Mei'\">Reassign</button>{}</body></html>"
        spec, fixed, broken = [self._press("Reassign")], page.format(""), page.format("<button>Dead</button>")
        self._verify(fixed, spec)
        renamed = [{**spec[0], "steps": [*spec[0]["steps"], "see Mei"]}]
        report, done = self._verify(fixed, renamed, "--failed")
        self.assertEqual((report["journeys"]["passed"], report["status"], done.returncode), (2, "rerun_passed", 5))   # a skipped audit is never a pass
        report, done = self._verify(broken, renamed)
        self.assertEqual(report["status"], "fix_needed")
        report, done = self._verify(broken, renamed, "--failed")
        self.assertTrue(any("do nothing: Dead" in x for x in report["fix"]))   # a finding is looked at again in every round

    def test_verify_cannot_pass_without_a_browser_or_journeys(self):
        page = self.project / "probe.html"
        page.write_text("<!doctype html><html lang=en><title>t</title><h1>Probe</h1></html>", encoding="utf-8")
        spec = self.project / "journeys.json"
        spec.write_text(json.dumps({"journeys": [self._press("Reassign")]}), encoding="utf-8")
        out = self.project / "verify"
        base = ["node", str(ROOT / "scripts/verify.mjs"), "--file", str(page), "--out", str(out)]
        done = subprocess.run([*base, "--spec", str(spec), "--executable", str(self.project / "missing-browser")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.returncode, 3)
        self.assertEqual(json.loads((out / "verify.json").read_text(encoding="utf-8"))["status"], "blocked")
        self.assertEqual(subprocess.run([*base, "--spec", str(self.project / "none.json")], capture_output=True).returncode, 2)

    def test_tools_are_asked_to_open_on_the_task(self):
        for request, opens in (("invoice maker for freelancers", True), ("dashboard for late deliveries", True), ("landing page for a bakery", False)):
            with self.subTest(request):
                tests = studio.plan(request, self.project)["journey_tests"]
                self.assertEqual(any("first visit" in rule for rule in tests["must_hold"]), opens)
                self.assertEqual(any(j["name"] == "First visit opens on the task" for j in tests["journeys"]), opens)

    def test_every_recipe_has_journeys_that_cannot_pass_unedited(self):
        from journeys import JOURNEYS
        self.assertEqual(set(JOURNEYS), set(studio.RECIPES))
        for artifact, items in JOURNEYS.items():
            for item in items:
                with self.subTest(artifact=artifact, journey=item["name"]):
                    self.assertTrue(any(re.match(r"see |in view |value |changed$", step) for step in item["steps"]))
                    if artifact != "presentation":
                        self.assertRegex(json.dumps(item["steps"]), r"<[^<>]{2,80}>")

    def test_saved_plan_writes_journeys_once(self):
        contract = studio.plan("dashboard for late deliveries", self.project)
        self.assertTrue(contract["journey_tests"]["must_hold"])
        studio.persist(contract, self.project)
        path = self.project / ".ux-ui-studio" / "journeys.json"
        path.write_text('{"journeys": []}')
        studio.persist(contract, self.project, revise=True)
        self.assertEqual(json.loads(path.read_text()), {"journeys": []})  # edited journeys are never overwritten


if __name__ == "__main__":
    unittest.main()
