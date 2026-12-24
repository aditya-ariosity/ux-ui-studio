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
  settings: { widths, states, direction: direction || 'document', color_scheme: colorScheme, motion }, axe: 'not_run', contrast: 'not_run', runs: [],
  limitations: ['Heuristic DOM checks and axe-core cover part of WCAG; this is not a conformance determination.',
    'Built-in text contrast measures solid backgrounds only; text over images or gradients is counted as indeterminate and needs a visual check.',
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
        // Built-in text contrast (runs with or without axe): computed text colour against the first opaque background
        // behind it, alpha-composited. Text over images, gradients or blend effects can't be measured this way and is
        // counted as indeterminate, never as passing. Thresholds: 4.5:1, or 3:1 for large text (>=24px, or >=18.66px bold). Disabled controls are exempt.
        const rgba = s => { const m = s.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[\s,/]+/).filter(Boolean).map(Number); return [p[0], p[1], p[2], p.length > 3 ? p[3] : 1]; };
        const over = (top, base) => { const a = top[3]; return [0, 1, 2].map(i => top[i] * a + base[i] * (1 - a)).concat(1); };
        const lum = c => { const [r, g, b] = c.slice(0, 3).map(v => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
        const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05); };
        const hex = c => '#' + c.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, '0')).join('');
        const backdrop = el => {           // returns an opaque colour, or null when something unmeasurable is behind the text
          const layers = [];
          for (let a = el; a; a = a.parentElement) {
            const cs = getComputedStyle(a);
            if (cs.backgroundImage !== 'none' || (cs.mixBlendMode && cs.mixBlendMode !== 'normal') || (cs.filter && cs.filter !== 'none')) return null;
            const c = rgba(cs.backgroundColor);
            if (c && c[3] > 0) { layers.push(c); if (c[3] >= 1) break; }
          }
          let base = [255, 255, 255, 1];   // canvas default when nothing opaque is found
          for (const c of layers.reverse()) base = over(c, base);
          return base;
        };
        const lowContrast = [], seen = new Set(); let measured = 0, indeterminate = 0;
        const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
        for (let n = walker.nextNode(); n && measured + indeterminate < 4000; n = walker.nextNode()) {
          const el = n.parentElement;
          if (!el || seen.has(el) || !n.textContent.trim() || !visible(el) || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(el.tagName)) continue;
          seen.add(el);
          const cs = getComputedStyle(el);
          if (parseFloat(cs.opacity) === 0 || (cs.clip === 'rect(0px, 0px, 0px, 0px)' && cs.position === 'absolute')) continue;   // visually hidden
          if (el.closest(':disabled,[aria-disabled="true"]')) continue;   // inactive controls are exempt from WCAG 1.4.3
          const bg = backdrop(el); if (!bg) { indeterminate++; continue; }
          let fg = rgba(cs.color); if (!fg) { indeterminate++; continue; }
          let op = 1; for (let a = el; a; a = a.parentElement) op *= parseFloat(getComputedStyle(a).opacity) || 1;
          fg = over([fg[0], fg[1], fg[2], fg[3] * op], bg);
          measured++;
          const size = parseFloat(cs.fontSize), bold = Number(cs.fontWeight) >= 700;
          const need = size >= 24 || (bold && size >= 18.66) ? 3 : 4.5;
          const r = ratio(fg, bg);
          if (r < need) lowContrast.push({ text: n.textContent.trim().slice(0, 60), ratio: Math.round(r * 100) / 100, required: need, color: hex(fg), background: hex(bg), font_px: size });
        }
        const vw = document.documentElement.clientWidth;
        return {
          contrast: { measured_elements: measured, indeterminate_elements: indeterminate, low_contrast_text: lowContrast.slice(0, 40), low_contrast_count: lowContrast.length },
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
      report.contrast = 'executed (built-in; solid backgrounds only)';
      report.runs.push({ width, state, executed: true, screenshot, observations, axe, console_errors: pageErrors, failed_requests: pageFailures });
      report.executed = true;
      await context.close();
    }
    await browser.close(); browser = null;
  }
  const flagged = r => r.executed && (r.observations.page_overflow || r.observations.offscreen_controls.length || r.observations.unnamed_controls.length
    || r.observations.broken_images.length || r.observations.fonts_unavailable.length || r.observations.contrast.low_contrast_count || r.console_errors.length || r.failed_requests.length || r.axe?.violations.length);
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
