#!/usr/bin/env node
// Rendered-artifact inspection. Every observation measures what actually rendered;
// anything that could not be measured is reported as not executed, never as a pass.
import { createRequire } from 'node:module';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args[i + 1]; };
const out = resolve(option('--out', 'studio-inspection'));
const target = option('--url') || (option('--file') ? pathToFileURL(resolve(option('--file'))).href : null);
if (!target || !/^(https?:|file:)/.test(target)) { console.error('Provide --url http(s)://... or --file path'); process.exit(2); }
const widths = option('--widths', '360,768,1440').split(',').map(Number).filter(n => n >= 200 && n <= 4000);
const states = option('--states', 'default').split(',').map(s => s.trim()).filter(Boolean);
const direction = option('--dir', null);                 // force ltr|rtl to test mirroring
const colorScheme = option('--color-scheme', 'light');   // light|dark
const motion = option('--motion', 'reduce');             // reduce|no-preference
await mkdir(out, { recursive: true });

const report = { schema_version: '1.1', target, executed: false, status: 'not_run', captured_at: new Date().toISOString(),
  settings: { widths, states, direction: direction || 'document', color_scheme: colorScheme, motion }, axe: 'not_run', runs: [],
  limitations: ['Heuristic DOM checks and axe-core cover part of WCAG; this is not a conformance determination.',
    'Visual craft requires human or independent review of the captured images.',
    'Critical journeys require product-specific interaction tests.'] };

let browser;
try {
  const require = createRequire(import.meta.url);
  const roots = [process.cwd(), ...args.flatMap((a, i) => a === '--module-root' ? [args[i + 1]] : []), process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES].filter(Boolean);
  const load = name => { try { return require(name); } catch { return require(require.resolve(name, { paths: roots })); } };
  const { chromium } = load('playwright');
  let axeSource = null;
  try { axeSource = await readFile(option('--axe-path') || require.resolve('axe-core/axe.min.js', { paths: roots }), 'utf8'); }
  catch { report.axe = 'not_available: install axe-core or pass --axe-path to run automated rule checks'; }
  const prefix = '--browser-arg=';
  const launch = { args: args.filter(a => a.startsWith(prefix)).map(a => a.slice(prefix.length)) };
  if (option('--executable')) launch.executablePath = option('--executable');

  for (const width of widths) {
    browser = await chromium.launch(launch);   // separate instances also suit single-process portable runtimes
    for (const state of states) {
      const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: motion, colorScheme });
      const page = await context.newPage();
      const errors = [], failedRequests = [];
      page.on('pageerror', e => errors.push(e.message));
      page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
      page.on('requestfailed', r => { let u; try { u = new URL(r.url()); } catch { u = { origin: '', pathname: r.url() }; }
        failedRequests.push({ resource: u.origin + u.pathname, error: r.failure()?.errorText }); });
      await page.goto(target, { waitUntil: 'load', timeout: 30000 });   // fresh page per state: no carry-over
      if (direction) await page.evaluate(d => { document.documentElement.dir = d; }, direction);
      await page.evaluate(() => document.fonts.ready);

      const signature = () => page.evaluate(() => {
        const t = document.body.innerText + '|' + [...document.querySelectorAll('[hidden],[aria-hidden=true]')].length;
        let h = 0; for (let i = 0; i < t.length; i++) h = (h * 31 + t.charCodeAt(i)) | 0; return h;
      });
      if (state !== 'default') {
        const before = await signature();
        const applied = await page.evaluate(s => typeof window.__studioSetState === 'function' ? window.__studioSetState(s) !== false : null, state);
        const changed = applied ? (await signature()) !== before : false;
        if (!applied || !changed) {
          report.runs.push({ width, state, executed: false, reason: applied === null ? 'No fixture hook; exercise this state through the actual UI.'
            : !applied ? 'Fixture hook does not support this state on this page.' : 'State hook ran but produced no observable change; not counted as checked.' });
          await context.close(); continue;
        }
      }

      const observations = await page.evaluate(async () => {
        const visible = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
        const name = e => e.getAttribute('aria-label') || (e.getAttribute('aria-labelledby') || '').split(/\s+/).map(id => document.getElementById(id)?.textContent || '').join(' ').trim()
          || [...(e.labels || [])].map(l => l.textContent).join(' ').trim() || e.textContent?.trim() || e.getAttribute('alt') || e.getAttribute('title') || '';
        const controls = [...document.querySelectorAll('button,input:not([type=hidden]),select,textarea,a[href],[role=button],[tabindex]:not([tabindex="-1"])')].filter(visible);
        // Font availability by measurement: a family that renders identically to two different fallbacks is not available.
        const generic = new Set(['serif', 'sans-serif', 'monospace', 'system-ui', 'cursive', 'fantasy', 'ui-monospace', 'ui-sans-serif', 'ui-serif', '-apple-system', 'emoji', 'math']);
        const declared = new Map();
        for (const el of [document.body, ...document.querySelectorAll('h1,h2,h3,button,input,th,td,p,label')].filter(visible).slice(0, 200)) {
          const first = getComputedStyle(el).fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '');
          if (first && !generic.has(first.toLowerCase())) declared.set(first, (declared.get(first) || 0) + 1);
        }
        // Ask the browser to load each declared face first; an unloaded-but-available face must not be reported missing.
        await Promise.all([...declared.keys()].map(f => document.fonts.load(`16px "${f}"`).catch(() => null)));
        const ctx = document.createElement('canvas').getContext('2d'); const sample = 'mmmmmmmmmmlliI1@WQ0OgjÅ';
        const width = f => { ctx.font = `72px ${f}`; return ctx.measureText(sample).width; };
        const unavailable = [...declared.keys()].filter(f => width(`"${f}", monospace`) === width('monospace') && width(`"${f}", serif`) === width('serif'));
        const vw = document.documentElement.clientWidth;
        return {
          viewport: innerWidth, document_width: document.documentElement.scrollWidth,
          page_overflow: document.documentElement.scrollWidth > vw + 1,
          offscreen_controls: controls.filter(e => { const r = e.getBoundingClientRect(); return r.right > vw + 1 || r.left < -1; }).map(e => {
            let a = e.parentElement; while (a && !(/(auto|scroll)/.test(getComputedStyle(a).overflowX) && a.scrollWidth > a.clientWidth)) a = a.parentElement;
            return (name(e) || e.tagName) + (a ? ' [inside horizontal scroller: confirm the affordance and that no primary action or key status is hidden]' : ''); }).slice(0, 30),
          language: document.documentElement.lang, direction: getComputedStyle(document.documentElement).direction,
          h1_count: document.querySelectorAll('h1').length,
          unnamed_controls: controls.filter(e => !name(e)).map(e => e.outerHTML.slice(0, 220)),
          missing_image_alts: [...document.images].filter(e => !e.hasAttribute('alt')).map(e => e.src),
          broken_images: [...document.images].filter(e => e.complete && !e.naturalWidth).map(e => e.src),
          fonts_declared: Object.fromEntries(declared), fonts_unavailable: unavailable,
          font_faces: [...document.fonts].map(f => ({ family: f.family.replace(/^["']|["']$/g, ''), status: f.status, weight: f.weight })),
          small_targets: controls.filter(e => { const r = e.getBoundingClientRect(); return r.width < 24 || r.height < 24; }).map(name).slice(0, 30),
        };
      });
      let axe = null;
      const pageFailures = [...failedRequests], pageErrors = [...errors];   // axe may re-fetch stylesheets; keep its side effects out of page findings
      if (axeSource) {
        await page.addScriptTag({ content: axeSource });
        axe = await page.evaluate(async () => {
          const r = await window.axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] } });
          return { violations: r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help })), incomplete: r.incomplete.length, passes: r.passes.length };
        });
        report.axe = 'executed';
        axe.request_side_effects = failedRequests.slice(pageFailures.length);
        axe.console_side_effects = errors.slice(pageErrors.length);
      }
      const screenshot = `${width}-${state.replace(/[^a-z0-9_-]/gi, '-')}${direction ? '-' + direction : ''}${colorScheme === 'dark' ? '-dark' : ''}.png`;
      await page.screenshot({ path: resolve(out, screenshot), fullPage: true });
      report.runs.push({ width, state, executed: true, screenshot, observations, axe, console_errors: pageErrors, failed_requests: pageFailures });
      report.executed = true;
      await context.close();
    }
    await browser.close(); browser = null;
  }
  const flagged = r => r.executed && (r.observations.page_overflow || r.observations.offscreen_controls.length || r.observations.unnamed_controls.length
    || r.observations.broken_images.length || r.observations.fonts_unavailable.length || r.console_errors.length || r.failed_requests.length || r.axe?.violations.length);
  const skipped = report.runs.filter(r => !r.executed).length;
  report.summary = { executed_runs: report.runs.length - skipped, skipped_runs: skipped, runs_with_findings: report.runs.filter(flagged).length };
  report.status = !report.executed ? 'not_run' : report.runs.some(flagged) ? 'findings' : skipped ? 'partial_requires_review' : 'captured_requires_review';
} catch (error) {
  report.status = 'blocked';
  report.blocker = String(error.message || error);
} finally {
  await browser?.close();
  await writeFile(resolve(out, 'report.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ report: resolve(out, 'report.json'), executed: report.executed, status: report.status, summary: report.summary }));
}
process.exitCode = report.status === 'blocked' ? 3 : report.status === 'findings' ? 1 : report.status === 'not_run' ? 4 : 0;
