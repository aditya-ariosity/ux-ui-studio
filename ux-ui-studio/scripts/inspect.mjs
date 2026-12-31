#!/usr/bin/env node
// Rendered-artifact inspection. Every observation measures what actually rendered;
// anything that could not be measured is reported as not executed, never as a pass.
import { createRequire } from 'node:module';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import * as os from 'node:os';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { layoutFaults, pageSnapshot, diffSnapshots, settle, sideEffectClaims, openDialogs, CONSEQUENTIAL, DESTRUCTIVE, LOCAL_TARGET } from './page-checks.mjs';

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
const controlsMode = option('--controls', 'auto');       // auto (local targets only) | on | off
const controlsMax = Math.max(1, Math.min(200, Number(option('--controls-max', 40)) || 40));
const localTarget = LOCAL_TARGET.test(target);
await mkdir(out, { recursive: true });

const report = { schema_version: '1.2', target, executed: false, status: 'not_run', captured_at: new Date().toISOString(),
  settings: { widths, states, direction: direction || 'document', color_scheme: colorScheme, motion, controls: controlsMode }, axe: 'not_run', contrast: 'not_run', runs: [],
  controls: { executed: false, reason: 'not_run' },
  limitations: ['Heuristic DOM checks and axe-core cover part of WCAG; this is not a conformance determination.',
    'Built-in text contrast measures solid backgrounds only; text over images or gradients is counted as indeterminate and needs a visual check.',
    'Visual craft requires human or independent review of the captured images.',
    'The control audit clicks each control once from a fresh page; it proves a control does something, not that it does the right thing. Critical journeys need journey.mjs.'] };

const opened = new Set();
try {
  const require = createRequire(import.meta.url);
  const roots = [process.cwd(), ...args.flatMap((a, i) => a === '--module-root' ? [args[i + 1]] : []), process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES].filter(Boolean);
  const load = name => { try { return require(name); } catch { return require(require.resolve(name, { paths: roots })); } };
  const { chromium } = load('playwright');
  let axeSource = null;
  if (args.includes('--quick')) report.axe = 'not_run: quick look';
  else try { axeSource = await readFile(option('--axe-path') || require.resolve('axe-core/axe.min.js', { paths: roots }), 'utf8'); }
  catch { report.axe = 'not_available: install axe-core or pass --axe-path to run automated rule checks'; }
  const prefix = '--browser-arg=';
  const launch = { args: args.filter(a => a.startsWith(prefix)).map(a => a.slice(prefix.length)) };
  if (option('--executable')) launch.executablePath = option('--executable');

  // Each width has its own browser, so on a local preview they can run side by side without sharing anything but the server.
  const inspectWidth = async width => {
    const runs = [], browser = await chromium.launch(launch);   // separate instances also suit single-process portable runtimes
    opened.add(browser);
    for (const state of states) {
      const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: motion, colorScheme });
      const page = await context.newPage();
      const errors = [], iconErrors = [], failedRequests = [];
      page.on('pageerror', e => errors.push(e.message));
      // Name the missing file. Browsers ask every site for /favicon.ico by themselves; that counts only if the page links to it.
      page.on('console', m => { if (m.type() !== 'error') return; const from = m.location()?.url || '', text = /^Failed to load resource/.test(m.text()) && from ? `${m.text()} ${from.split(/[?#]/)[0]}` : m.text();
        (/^https?:\/\/[^/]+\/favicon\.ico$/.test(from) ? iconErrors : errors).push(text); });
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
          runs.push({ width, state, executed: false, reason: applied === null ? 'No fixture hook; exercise this state through the actual UI.'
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
        // A "skip to content" link is meant to stay hidden until it has keyboard focus. Focus it and look: if it then shows
        // on screen it is correct; if it does not, a keyboard user lands on something invisible.
        const tucked = e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.right <= 1 || r.bottom <= 1 || r.left >= vw || r.width <= 2 || r.height <= 2 || /inset\((50|100)%/.test(cs.clipPath) || /^rect\((0px|1px)/.test(cs.clip) || parseFloat(cs.opacity) === 0; };
        // Jump transitions to their end, then allow up to two seconds for a script or a busy machine.
        const settled = async (e, done) => { for (const end = performance.now() + 2000; ;) { getComputedStyle(e).top; e.getAnimations().forEach(a => { try { a.finish(); } catch {} }); if (done() || performance.now() > end) return; await new Promise(go => setTimeout(go, 50)); } };
        const sideways = e => { let a = e.parentElement; while (a && a !== document.body && !(/(auto|scroll)/.test(getComputedStyle(a).overflowX) && a.scrollWidth > a.clientWidth)) a = a.parentElement; return !!a && a !== document.body; };
        const revealed = new Set(), neverShown = [];
        for (const e of controls.filter(e => e.matches('a[href^="#"]') && e.getAttribute('href').length > 1 && tucked(e) && !sideways(e))) {
          const had = document.activeElement, y = scrollY;
          e.focus({ preventScroll: true }); await settled(e, () => !tucked(e));
          if (tucked(e)) neverShown.push(name(e)); else revealed.add(e);
          e.blur(); if (had && had !== document.body) had.focus({ preventScroll: true }); scrollTo(0, y);
          await settled(e, () => tucked(e));
        }
        return {
          links_hidden_on_focus: neverShown,
          contrast: { measured_elements: measured, indeterminate_elements: indeterminate, low_contrast_text: lowContrast.slice(0, 40), low_contrast_count: lowContrast.length },
          viewport: innerWidth, document_width: document.documentElement.scrollWidth,
          page_overflow: document.documentElement.scrollWidth > vw + 1,
          offscreen_controls: controls.filter(e => { const r = e.getBoundingClientRect(); return !revealed.has(e) && (r.right > vw + 1 || r.left < -1); }).map(e => {
            let a = e.parentElement; while (a && !(/(auto|scroll)/.test(getComputedStyle(a).overflowX) && a.scrollWidth > a.clientWidth)) a = a.parentElement;
            return (name(e) || e.tagName) + (a ? ' [inside horizontal scroller: confirm the affordance and that no primary action or key status is hidden]' : ''); }).slice(0, 30),
          language: document.documentElement.lang, direction: getComputedStyle(document.documentElement).direction,
          h1_count: document.querySelectorAll('h1').length,
          unnamed_controls: controls.filter(e => !name(e)).map(e => e.outerHTML.slice(0, 220)),
          missing_image_alts: [...document.images].filter(e => !e.hasAttribute('alt')).map(e => e.src),
          broken_images: [...document.images].filter(e => e.complete && !e.naturalWidth).map(e => e.src),
          fonts_declared: Object.fromEntries(declared), fonts_unavailable: unavailable,
          font_faces: [...document.fonts].map(f => ({ family: f.family.replace(/^["']|["']$/g, ''), status: f.status, weight: f.weight })),
          small_targets: controls.filter(e => { const r = e.getBoundingClientRect(); return !revealed.has(e) && (r.width < 24 || r.height < 24); }).map(name).slice(0, 30),
        };
      });
      Object.assign(observations, await page.evaluate(layoutFaults));
      let axe = null;
      if (iconErrors.length && await page.evaluate(() => !!document.querySelector('link[rel~="icon"][href$="favicon.ico"]'))) errors.push(...iconErrors);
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
      runs.push({ width, state, executed: true, screenshot, observations, axe, console_errors: pageErrors, failed_requests: pageFailures });
      report.executed = true;
      await context.close();
    }
    await browser.close(); opened.delete(browser);
    return runs;
  };
  const inspectViews = async () => {
    const perWidth = new Array(widths.length), waiting = widths.map((width, i) => ({ width, i }));
    await Promise.all(Array.from({ length: localTarget ? Math.min(4, widths.length) : 1 }, async () => { while (waiting.length) { const { width, i } = waiting.shift(); perWidth[i] = await inspectWidth(width); } }));
    // A small preview server may refuse connections when several pages load at once. Look again alone before believing it.
    const refused = r => r.executed && [...r.console_errors, ...r.failed_requests.map(f => String(f.error))].some(e => /ERR_(CONNECTION|EMPTY_RESPONSE|SOCKET)/.test(e));
    if (localTarget && widths.length > 1) for (let i = 0; i < widths.length; i++) if (perWidth[i].some(refused)) perWidth[i] = await inspectWidth(widths[i]);
    report.runs = perWidth.flat();
  };
  // Control audit: click every visible control once, each from a fresh page, and record whether anything a user
  // can perceive happened. Inert controls, controls covered by another element, destructive dialogs with no way
  // out, and undisclosed "message sent / payment taken" claims are findings. Remote targets are audited only with
  // --controls on, and then consequential controls (pay, delete, submit...) are skipped.
  const auditControls = async () => {
  if (controlsMode !== 'off' && (localTarget || controlsMode === 'on')) {
    const cw = Number(option('--controls-width')) || Math.max(...widths);
    const browser = await chromium.launch(launch); opened.add(browser);
    // Runs in the page. With no index it lists the operable controls; with an index it returns that element.
    const controlsOf = index => {
      const visible = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && cs.pointerEvents !== 'none'; };
      const name = e => (e.getAttribute('aria-label') || [...(e.labels || [])].map(l => l.innerText).join(' ') || e.innerText || e.value || e.getAttribute('title') || '').replace(/\s+/g, ' ').trim().slice(0, 80);
      const els = [...document.querySelectorAll('button,a[href],[role=button],[role=tab],[role=menuitem],[role=switch],[role=checkbox],input[type=button],input[type=submit],input[type=checkbox],input[type=radio],summary,[onclick]')]
        .filter(e => visible(e) && !e.disabled && e.getAttribute('aria-disabled') !== 'true');
      if (index !== null) return els[index] || null;
      const tucked = e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return e.matches('a[href^="#"]') && (r.right <= 1 || r.bottom <= 1 || r.width <= 2 || r.height <= 2 || /inset\((50|100)%/.test(cs.clipPath) || /^rect\((0px|1px)/.test(cs.clip) || parseFloat(cs.opacity) === 0); };
      // A logo or "back to top" link has nothing to do while the page is at the top. Any other link to "#" is a dead one.
      const home = e => /^#?$/.test(e.getAttribute('href') ?? '-') && (/(^|[^a-z])(logo|brand|wordmark|home|top)([^a-z]|$)/i.test(`${e.getAttribute('class') || ''} ${name(e)}`) || (name(e).length > 2 && document.title.toLowerCase().includes(name(e).toLowerCase())));
      return els.map((e, i) => ({ i, tag: e.tagName.toLowerCase(), role: e.getAttribute('role') || '', name: name(e), href: e.tagName === 'A' ? e.getAttribute('href') : null, focusOnly: tucked(e), home: home(e), pressed: e.getAttribute('aria-pressed') === 'true',
        // Choosing what is already chosen is expected to do nothing.
        current: e.getAttribute('aria-selected') === 'true' || (e.hasAttribute('aria-current') && e.getAttribute('aria-current') !== 'false') || (e.type === 'radio' && e.checked) || (e.getAttribute('role') === 'radio' && e.getAttribute('aria-checked') === 'true') }));
    };
    // Every control gets its own context, so stored state from one click cannot affect the next.
    const fresh = async () => {
      const context = await browser.newContext({ viewport: { width: cw, height: 900 }, reducedMotion: 'reduce', colorScheme });
      const page = await context.newPage(); page.on('dialog', d => d.accept().catch(() => {}));
      await page.goto(target, { waitUntil: 'load', timeout: 30000 }); await page.evaluate(() => document.fonts.ready);
      return { context, page, settled: await settle(page) };
    };
    const audit = { executed: true, width: cw, audited: 0, effective: 0, inert: [], covered: [], broken_links: [], destructive_without_exit: [], undisclosed_side_effects: [], skipped: [] };
    const first = await fresh();
    const initial = await first.page.evaluate(sideEffectClaims);
    if (initial.claims.length && !initial.disclosed) audit.undisclosed_side_effects.push({ after: 'page load', ...initial });
    const list = await first.page.evaluate(controlsOf, null);
    await first.context.close();
    const origin = new URL(target).origin;
    const labelOf = c => `${c.name || '(unnamed ' + c.tag + ')'}${c.role ? ' [' + c.role + ']' : ''}`;
    const perName = new Map(), queue = [];
    let repeats = 0;
    for (const c of list) {
      const label = labelOf(c), h = (c.href || '').trim();
      if (c.current) { audit.skipped.push(`${label}: already the current choice`); continue; }
      if (c.href !== null) {
        if (/^(mailto|tel|sms):/i.test(h)) { if (/^(mailto|tel|sms):\s*$/i.test(h)) audit.inert.push(`${label}: empty ${h}`); continue; }
        let abs; try { abs = new URL(h, target); } catch { audit.broken_links.push(`${label}: invalid href "${h}"`); continue; }
        if (/^https?:/.test(abs.protocol) && abs.origin !== origin) { audit.skipped.push(`${label}: external link (not followed)`); continue; }
      }
      if (!localTarget && CONSEQUENTIAL.test(c.name)) { audit.skipped.push(`${label}: consequential on a remote site`); continue; }
      const key = `${c.tag}|${c.role}|${c.name}`, n = perName.get(key) || 0;
      if (n >= 2) { repeats++; continue; }   // identical row actions: two samples are enough
      perName.set(key, n + 1); queue.push(c);
    }
    if (repeats) audit.skipped.push(`${repeats} repeats of controls already sampled twice`);
    if (queue.length > controlsMax) audit.skipped.push(`${queue.length - controlsMax} more controls beyond --controls-max ${controlsMax}`);
    const auditOne = async c => {
      const label = labelOf(c);
      const { context, page, settled } = await fresh();
      try {
        const now = await page.evaluate(controlsOf, null);
        const match = now.find(x => x.i === c.i && x.name === c.name) || now.find(x => x.name === c.name && x.tag === c.tag);
        const el = match && (await page.evaluateHandle(controlsOf, match.i)).asElement();
        if (!el) { audit.skipped.push(`${label}: not present on a fresh load`); return; }
        let requests = 0, popup = false, download = false, badStatus = 0;
        page.on('request', r => { if (['fetch', 'xhr', 'document', 'websocket', 'eventsource'].includes(r.resourceType())) requests++; });   // late fonts/images are not an effect
        page.on('response', r => { if (r.request().isNavigationRequest() && r.status() >= 400) badStatus = r.status(); });
        page.on('requestfailed', r => { if (r.isNavigationRequest() && !/ERR_ABORTED/.test(r.failure()?.errorText || '')) badStatus = badStatus || -1; });
        page.on('download', () => { download = true; });
        page.on('filechooser', () => { download = true; });   // asking for a file is an effect
        page.on('popup', () => { popup = true; });
        await page.evaluate(() => { window.print = () => { window.__studioPrinted = true; }; });   // printing is an effect no snapshot shows
        const bare = c.href !== null && /^#?$|^javascript:/i.test((c.href || '').trim());   // these links do nothing unless a handler acts
        const strip = u => bare ? u.split('#')[0] : u;
        const before = await page.evaluate(pageSnapshot, bare), url = strip(page.url());
        audit.audited++;
        // A styled checkbox or radio is operated through its label.
        const viaLabel = await el.evaluateHandle(e => /^(checkbox|radio)$/.test(e.type || '') && e.labels && e.labels[0] || null);
        // A link that shows only on keyboard focus is operated from the keyboard.
        try { if (match.focusOnly) { await el.focus(); await page.keyboard.press('Enter'); } else await (viaLabel.asElement() || el).click({ timeout: 2500 }); }
        catch (e) {
          const m = String(e.message);
          if (/intercepts pointer events/i.test(m)) audit.covered.push(`${label}: another element covers it`);
          else audit.skipped.push(`${label}: click failed (${m.split('\n')[0].slice(0, 80)})`);
          return;
        }
        await page.waitForTimeout(120);
        const mid = await page.evaluate(pageSnapshot, bare).catch(() => null);   // brief loading feedback that ends in the same state
        await page.waitForTimeout(450);
        if (badStatus) { audit.broken_links.push(`${label}: ${c.href || page.url()} ${badStatus > 0 ? 'returned ' + badStatus : 'did not load'}`); return; }
        const after = await page.evaluate(pageSnapshot, bare).catch(() => null);
        const changed = diffSnapshots(before, after, settled.drift).length > 0 || diffSnapshots(before, mid, settled.drift).length > 0 || strip(page.url()) !== url || popup || download || requests > 0 || await page.evaluate(() => !!window.__studioPrinted).catch(() => false);
        if (!changed && c.pressed) audit.skipped.push(`${label}: already the current choice`);
        else if (!changed && c.home) audit.skipped.push(`${label}: already at the top of the page`);
        else if (!changed) audit.inert.push(label); else audit.effective++;
        for (const d of await page.evaluate(openDialogs).catch(() => [])) if (DESTRUCTIVE.test(d.text) && !d.has_exit) audit.destructive_without_exit.push(`${label} opens "${d.text.replace(/\s+/g, ' ').slice(0, 80)}" with no Cancel/Close (controls: ${d.controls.join(', ')})`);
        const side = await page.evaluate(sideEffectClaims).catch(() => ({ claims: [] }));
        const fresh_claims = side.claims.filter(x => !initial.claims.includes(x));
        if (fresh_claims.length && !side.disclosed) audit.undisclosed_side_effects.push({ after: label, ...side, claims: fresh_claims });
      } catch (e) { audit.skipped.push(`${label}: ${String(e.message).split('\n')[0].slice(0, 100)}`); }
      finally { await context.close(); }
    };
    const work = queue.slice(0, controlsMax);
    await Promise.all(Array.from({ length: Math.min(5, work.length) }, async () => { while (work.length) await auditOne(work.shift()); }));
    // Controls are clicked in parallel; report them in page order.
    const place = x => { const i = queue.findIndex(c => (x.after || x).startsWith(labelOf(c))); return i < 0 ? Infinity : i; };
    for (const k of ['inert', 'covered', 'broken_links', 'destructive_without_exit']) audit[k].sort((a, b) => (place(a) - place(b)) || 0);
    if (!localTarget) audit.note = 'Remote target: side-effect claims may be true for a live service; verify before reporting.';
    report.controls = audit;
    await browser.close(); opened.delete(browser);
  } else report.controls = { executed: false, reason: controlsMode === 'off' ? 'disabled with --controls off' : 'remote target: pass --controls on to audit (consequential controls are skipped)' };
  };
  // Both use their own browsers. Side by side only on a local preview and a computer with cores to spare.
  if (localTarget && (os.availableParallelism?.() ?? os.cpus().length) >= 8) await Promise.all([inspectViews(), auditControls()]);
  else { await inspectViews(); await auditControls(); }
  const ctl = report.controls;
  const controlFindings = ctl.executed && (ctl.inert.length || ctl.covered.length || ctl.broken_links.length || ctl.destructive_without_exit.length || (localTarget && ctl.undisclosed_side_effects.length));
  const flagged = r => r.executed && (r.observations.page_overflow || r.observations.offscreen_controls.length || r.observations.links_hidden_on_focus.length || r.observations.unnamed_controls.length
    || r.observations.cut_text.length || r.observations.text_outside_box.length || r.observations.overlapping_text.length
    || r.observations.broken_images.length || r.observations.fonts_unavailable.length || r.observations.contrast.low_contrast_count || r.console_errors.length || r.failed_requests.length || r.axe?.violations.length);
  const skipped = report.runs.filter(r => !r.executed).length;
  report.summary = { executed_runs: report.runs.length - skipped, skipped_runs: skipped, runs_with_findings: report.runs.filter(flagged).length,
    controls_audited: ctl.executed ? ctl.audited : 0, inert_controls: ctl.executed ? ctl.inert.length : 0, covered_controls: ctl.executed ? ctl.covered.length : 0, broken_links: ctl.executed ? ctl.broken_links.length : 0,
    destructive_without_exit: ctl.executed ? ctl.destructive_without_exit.length : 0, undisclosed_side_effects: ctl.executed ? ctl.undisclosed_side_effects.length : 0 };
  report.status = !report.executed ? 'not_run' : (report.runs.some(flagged) || controlFindings) ? 'findings' : skipped ? 'partial_requires_review' : 'captured_requires_review';
} catch (error) {
  report.status = 'blocked';
  report.blocker = String(error.message || error);
} finally {
  for (const b of opened) await b.close().catch(() => {});
  await writeFile(resolve(out, 'report.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ report: resolve(out, 'report.json'), executed: report.executed, status: report.status, summary: report.summary }));
}
process.exitCode = report.status === 'blocked' ? 3 : report.status === 'findings' ? 1 : report.status === 'not_run' ? 4 : 0;
