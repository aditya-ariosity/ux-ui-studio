#!/usr/bin/env node
// Journey runner: executes the main user journeys in a real browser, step by step, at each width,
// and reports exactly which steps passed, failed or could not run. An action that changes nothing a
// user can perceive is reported as inert. A journey is never reported as passing unless every step ran.
//
//   node journey.mjs --spec journeys.json [--url http://... | --file page.html] [--widths 360,1440] [--out dir]
//                    [--concurrency 4] [--failed]
//
// Journeys run up to four at a time on local previews, each in its own browser context, and one at a time on
// remote sites. A journey that fails while others were running is run again alone with longer waits, and that result
// is the one reported; if it fails at the same step, the same failure at other widths is not run a third time. Browser contexts don't share storage, but they do share a server: if journeys change the same
// server data, mark them "serial": true or pass --concurrency 1.
// --failed reruns only what did not pass in the last report in --out, plus any journey whose steps changed. It
// can never report "pass": when everything it ran is fixed the status is "rerun_passed" (exit 5), and a full run
// is still needed.
//
// Spec: { "url"?: "...", "widths"?: [360, 1440], "journeys": [ { "name": "...", "critical"?: true,
//          "keyboard"?: false, "serial"?: false, "widths"?: [...], "steps": [ ... ] } ] }
// Steps (one key each):
//   { "do": "click", "target": T }          { "do": "fill", "target": T, "value": "..." }
//   { "do": "select", "target": T, "value": "..." }   { "do": "check" | "uncheck", "target": T }
//   { "do": "press", "key": "Escape" }      { "do": "reload" }   { "do": "goto", "url": "..." }   { "do": "wait", "ms": 300 }
//   { "expect": "changed" }                 (the previous action changed what the user sees)
//   { "expect": "in_view", "target": T }    (at least half of it is on screen without scrolling)
//   { "expect": "visible" | "hidden", "target": T }   { "expect": "text" | "no_text", "text": "..." }
//   { "expect": "count", "target": T, "min"?: n, "max"?: n }   { "expect": "url", "contains": "..." }
//   { "expect": "focus", "target": T }      { "expect": "value", "target": T, "value": "..." }
//   { "expect": "no_undisclosed_side_effects" }
// Short form: a step can also be one line of text, which needs no roles and is the easiest to write:
//   "click Save"   "click Reassign @ CR-24826" (the one in that row or card)   "fill Guest name = Mei"   "select Table = 4"
//   "check Vegan"  "uncheck Vegan"  "press Escape"  "reload"  "goto /page"  "wait 300"
//   "see 3 guests"  "not see Mei"  "in view Guest name"  "changed"  "focus Save"  "value Guest name = Mei"  "url #done"  "honest"
//   It finds what a person would: an exact name first, then a partial one; buttons, links, tabs and choices before plain text.
// Actions wait up to 2.5 s for their target and expectations up to 2.5 s to come true, so asynchronous pages need
// no extra waits; add "settle": ms to an action, or a wait step, only for something slower.
// Target T: { "role": "button", "name": "Save" } | { "label": "Email" } | { "text": "CR-24826" } |
//           { "placeholder": "Search" } | { "testid": "x" } | { "css": ".row" }; add "nth": 0 to pick a match,
//           "within": T to scope it, "exact": true for exact names.
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { availableParallelism, cpus } from 'node:os';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { pageSnapshot, diffSnapshots, settle, sideEffectClaims, LOCAL_TARGET } from './page-checks.mjs';

const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args[i + 1]; };
const out = resolve(option('--out', 'studio-journeys'));
await mkdir(out, { recursive: true });
const report = { schema_version: '1.1', status: 'not_run', executed: false, captured_at: new Date().toISOString(), journeys: [],
  limitations: ['Only the journeys in the spec were exercised; other paths are untested.',
    'A passing step proves the observable outcome the spec asked for, not that the outcome is correct for the business.'] };

const PLACEHOLDER = /<[^<>]{2,80}>/;
const hashOf = j => createHash('sha256').update(JSON.stringify([j.steps, !!j.keyboard])).digest('hex').slice(0, 12);
// One-line steps become the objects below; anything unclear stops the run with the reason, so no step is silently skipped.
const pair = (rest, line) => { const i = rest.indexOf(' = '); if (i < 1) { if (/ =$/.test(rest)) return [rest.slice(0, -2).trim(), '']; throw Object.assign(new Error(`Step "${line}" needs "label = value"`), { usage: true }); } return [rest.slice(0, i).trim(), rest.slice(i + 3).trim()]; };
const near = (kind, rest) => { const i = rest.lastIndexOf(' @ '); return i > 0 ? { [kind]: rest.slice(0, i).trim(), near: rest.slice(i + 3).trim() } : { [kind]: rest }; };
const parseStep = step => {
  if (typeof step !== 'string') return step;
  const line = step.trim(), m = line.match(/^(click|fill|select|check|uncheck|press|goto|wait|see|not see|in view|focus|value|url)\s+(.+)$/s);
  if (!m) { if (line === 'reload') return { do: 'reload' }; if (line === 'changed') return { expect: 'changed' }; if (line === 'honest') return { expect: 'no_undisclosed_side_effects' }; throw Object.assign(new Error(`Step "${line}" is not understood; start it with click, fill, select, check, uncheck, press, goto, wait, reload, see, not see, in view, focus, value, url, changed or honest`), { usage: true }); }
  const [, verb, rest] = m;
  if (['fill', 'select'].includes(verb)) { const [label, value] = pair(rest, line); return { do: verb, target: near('field', label), value }; }
  if (['click', 'check', 'uncheck'].includes(verb)) return { do: verb, target: near(verb === 'click' ? 'control' : 'choice', rest) };
  if (verb === 'press') return { do: 'press', key: rest }; if (verb === 'goto') return { do: 'goto', url: rest }; if (verb === 'wait') return { do: 'wait', ms: parseInt(rest, 10) };
  if (verb === 'see' || verb === 'not see') return { expect: verb === 'see' ? 'text' : 'no_text', text: rest };
  if (verb === 'value') { const [label, value] = pair(rest, line); return { expect: 'value', target: near('field', label), value }; }
  if (verb === 'url') return { expect: 'url', contains: rest };
  return { expect: verb === 'focus' ? 'focus' : 'in_view', target: near('any', rest) };
};
const describe = t => !t ? 'page' : Object.entries(t).filter(([k]) => !['nth', 'within', 'exact', 'near'].includes(k)).map(([k, v]) => `${k}=${typeof v === 'object' ? describe(v) : JSON.stringify(v)}`).join(' ') + (t.near !== undefined ? ` in the block with ${JSON.stringify(t.near)}` : '');
const short = (s, n = 160) => String(s ?? '').replace(/\s+/g, ' ').trim().slice(0, n);

let browser;
try {
  const specPath = option('--spec');
  if (!specPath) throw Object.assign(new Error('Provide --spec journeys.json'), { usage: true });
  const spec = JSON.parse(await readFile(resolve(specPath), 'utf8'));
  const target = option('--url') || (option('--file') ? pathToFileURL(resolve(option('--file'))).href : null) || spec.url;
  if (!target || !/^(https?:|file:)/.test(target)) throw Object.assign(new Error('Provide --url, --file or "url" in the spec'), { usage: true });
  const widths = (option('--widths') ? option('--widths').split(',').map(Number) : spec.widths || [360, 1440]).filter(n => n >= 200 && n <= 4000);
  if (!Array.isArray(spec.journeys) || !spec.journeys.length) throw Object.assign(new Error('The spec has no journeys'), { usage: true });
  for (const j of spec.journeys) j.steps = (j.steps || []).map(parseStep);
  report.target = target; report.widths = widths;

  const require = createRequire(import.meta.url);
  const roots = [process.cwd(), ...args.flatMap((a, i) => a === '--module-root' ? [args[i + 1]] : []), process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES].filter(Boolean);
  const load = name => { try { return require(name); } catch { return require(require.resolve(name, { paths: roots })); } };
  const { chromium } = load('playwright');
  const prefix = '--browser-arg=';
  const launch = { args: args.filter(a => a.startsWith(prefix)).map(a => a.slice(prefix.length)) };
  if (option('--executable')) launch.executablePath = option('--executable');
  browser = await chromium.launch(launch);

  const locate = (page, t) => {
    let scope = t.within ? locate(page, t.within).first() : page;
    let loc;
    if (t.role) loc = scope.getByRole(t.role, t.name !== undefined ? { name: t.name, exact: !!t.exact } : {});
    else if (t.label) loc = scope.getByLabel(t.label, { exact: !!t.exact });
    else if (t.text) loc = scope.getByText(t.text, { exact: !!t.exact });
    else if (t.placeholder) loc = scope.getByPlaceholder(t.placeholder, { exact: !!t.exact });
    else if (t.testid) loc = scope.getByTestId(t.testid);
    else if (t.css) loc = scope.locator(t.css);
    else throw new Error(`target has no role, label, text, placeholder, testid or css: ${JSON.stringify(t)}`);
    return loc;
  };
  // Plain-name targets: try the most specific reading first and take the first one that is visible.
  const FIELD = 'input,select,textarea,[contenteditable=true],[role=textbox],[role=searchbox],[role=combobox],[role=spinbutton],[role=slider]';
  const readings = (page, t) => {
    const name = t.control ?? t.field ?? t.choice ?? t.any, list = [];
    const roles = names => exact => names.map(r => page.getByRole(r, { name, exact })).reduce((a, b) => a.or(b));
    const field = exact => page.getByLabel(name, { exact }).and(page.locator(FIELD));
    const choice = roles(['checkbox', 'radio', 'switch', 'option']), control = roles(['button', 'link', 'tab', 'menuitem', 'menuitemcheckbox', 'menuitemradio', 'checkbox', 'radio', 'switch', 'option', 'treeitem', 'gridcell']);
    if (t.field !== undefined) list.push(field(true), page.getByPlaceholder(name, { exact: true }), field(false), page.getByPlaceholder(name));
    else if (t.choice !== undefined) list.push(choice(true), choice(false));
    else {
      list.push(control(true)); if (t.any !== undefined) list.push(field(true));
      if (t.control !== undefined) list.push(Object.assign(page.getByText(name, { exact: true }), { mustAct: true }), control(false));   // plain words that match, such as a total's label, are not what a click means
      list.push(page.getByText(name, { exact: true })); if (t.control === undefined) list.push(control(false)); if (t.any !== undefined) list.push(field(false));
      list.push(page.locator('summary', { hasText: name }), page.getByText(name));
    }
    return list;
  };
  // "@ row": of several matches, take the one whose nearest surrounding block mentions the row's text.
  const nearest = (loc, text) => loc.evaluateAll((els, text) => {
    const want = text.toLowerCase(); let best = -1, least = Infinity;
    els.forEach((el, i) => { const r = el.getBoundingClientRect(); if (!r.width || !r.height) return; let steps = 0;
      for (let e = el.parentElement; e && e !== document.body; e = e.parentElement) { steps++; if (`${e.getAttribute('aria-label') || ''} ${e.innerText || ''}`.toLowerCase().includes(want)) { if (steps < least) { least = steps; best = i; } return; } } });
    return best;
  }, text);
  // While a modal dialog is open only its own controls can be used, so look there first.
  const openModal = async page => { const all = page.locator('dialog:modal, [aria-modal=true]'); for (let i = await all.count() - 1; i >= 0; i--) if (await all.nth(i).isVisible()) return all.nth(i); return null; };
  const byName = async (page, t) => {
    const modal = await openModal(page);
    if (modal) { const found = await byNameIn(modal, t); if (found.loc && !found.hidden) return found; }
    return byNameIn(page, t);
  };
  const byNameIn = async (page, t) => {
    let total = 0, hiddenLoc = null;
    for (const loc of readings(page, t)) {
      let n = await loc.count(); if (!n) continue;
      if (loc.mustAct) { const acts = await loc.evaluateAll(els => els.map(e => !!e.closest('a[href],button,label,summary,input,select,[role=button],[role=link],[role=tab],[role^=menuitem],[role=option],[onclick],[tabindex]') || getComputedStyle(e).cursor === 'pointer')); if (!acts.some(Boolean)) continue; if (t.near === undefined) { for (let i = 0; i < Math.min(n, 25); i++) if (acts[i] && await loc.nth(i).isVisible()) return { loc: loc.nth(i), matches: n }; continue; } }
      total += n; hiddenLoc ||= loc.first();
      if (t.near !== undefined) { const i = await nearest(loc, t.near); if (i >= 0) return { loc: loc.nth(i), matches: n }; continue; }
      for (let i = 0; i < Math.min(n, 25); i++) if (await loc.nth(i).isVisible()) return { loc: loc.nth(i), matches: n };
    }
    return hiddenLoc ? { loc: hiddenLoc, matches: total, hidden: true } : { loc: null, matches: 0 };
  };
  // A styled checkbox or radio is often covered by its label; people click the label.
  // Type like a person: select what is there, then one key at a time. A field that loses the cursor or is replaced between keys only shows it this way.
  const typeInto = async (page, loc, value, timeout, byKeyboard) => {
    const handle = await loc.evaluateHandle(e => e.control || e), field = handle.asElement();
    const typed = await field.evaluate(e => e.isContentEditable || e.tagName === 'TEXTAREA' || e.tagName === 'INPUT' && /^(text|search|email|tel|url|number|password)$/.test(e.type));
    if (!typed || !value || value.includes('\n')) return loc.fill(value, { timeout });
    await field.waitForElementState('visible', { timeout }); await field.waitForElementState('editable', { timeout });
    const before = await field.evaluate(e => 'value' in e ? e.value : e.innerText);
    // A person clicks the field (or tabs to it). Setting focus from a script skips what the page does when the previous field is left.
    await field.scrollIntoViewIfNeeded({ timeout }); if (byKeyboard || !await field.click({ timeout: 1500 }).then(() => true, () => false)) await loc.focus({ timeout });
    await page.waitForTimeout(30); if (!await loc.evaluate(e => (e.control || e) === document.activeElement)) await loc.focus({ timeout });
    await page.keyboard.press('ControlOrMeta+A'); await page.keyboard.type(value);
    const holds = async () => { const now = await loc.evaluateHandle(e => e.control || e, undefined, { timeout: 500 }).catch(() => null); return now ? now.evaluate(e => 'value' in e ? e.value : e.innerText).catch(() => null) : null; };
    const bare = s => String(s).normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''), got = await holds();
    if (got === null || bare(got) === bare(value)) return;   // gone after a successful entry, or complete (a mask may add spaces or dashes)
    // Characters that were never typed mean the page wrote its own version (1 1/2 becomes 1.5): not a lost key.
    const left = [...bare(value)]; if (got !== before && [...bare(got)].some(c => { const i = left.indexOf(c); if (i < 0) return true; left.splice(i, 1); return false; })) return;
    // The field may shorten or refuse input on purpose. It is a fault only if entering the same value in one go gives a different result.
    await loc.fill(value, { timeout }); const whole = await holds();
    if (whole !== null && bare(whole) === bare(value)) throw new Error(`typing ${JSON.stringify(value)} key by key left ${JSON.stringify(got)} in the field; entering it in one go works. The field is probably replaced or loses the cursor while someone types`);
  };
  const clickable = async loc => { const label = (await loc.evaluateHandle(e => /^(checkbox|radio)$/.test(e.type || '') && e.labels && e.labels[0] || null)).asElement(); return label && await label.isVisible() ? label : loc; };

  // Prefer a visible match; report how many matched so ambiguous targets are visible in the report.
  const resolveTarget = async (page, t) => {
    if (['control', 'field', 'choice', 'any'].some(k => t[k] !== undefined)) return byName(page, t);
    const loc = locate(page, t);
    const n = await loc.count();
    if (!n) return { loc: null, matches: 0 };
    if (Number.isInteger(t.nth)) return { loc: loc.nth(t.nth), matches: n };
    for (let i = 0; i < Math.min(n, 25); i++) if (await loc.nth(i).isVisible()) return { loc: loc.nth(i), matches: n };
    return { loc: loc.first(), matches: n, hidden: true };
  };

  // Name the line that shares most words with the expected text, so a wording difference shows without a separate look at the page.
  const words = t => new Set(String(t).toLowerCase().match(/[\p{L}\p{N}]+/gu) || []);
  const closest = (body, text) => {
    const want = words(text); let best = '', top = 0;
    for (const line of body.split('\n')) { const have = words(line); let n = 0; for (const w of want) if (have.has(w)) n++; const score = n / Math.max(want.size, 1) - have.size / 1e4; if (score > top) { top = score; best = line.trim(); } }
    return top >= 0.5 ? `; the closest text is "${short(best, 90)}"` : '';
  };
  const until = async (read, done, ms) => {
    for (const end = Date.now() + ms; ;) { const value = await read(); if (done(value) || Date.now() >= end) return value; await new Promise(go => setTimeout(go, 100)); }
  };
  // A first run in company gives up sooner, because whatever fails there is run again with the full waits.
  const runJourney = async (journey, width, brief = false) => {
    const patience = brief ? 1500 : 2500, timeout = brief ? 2500 : 4000;
    const result = { name: journey.name || 'journey', critical: journey.critical !== false, keyboard: !!journey.keyboard, width, spec_hash: hashOf(journey), status: 'not_run', steps: [] };
    const unresolved = JSON.stringify(journey.steps || []).match(PLACEHOLDER);
    if (unresolved) { result.status = 'not_run'; result.reason = `the spec still contains a placeholder (${unresolved[0]}); replace it with the real label or text`; return result; }
    const context = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: 'reduce' });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(short(e.message)));
    page.on('console', m => { const from = m.location()?.url || ''; if (m.type() === 'error' && !/^https?:\/\/[^/]+\/favicon\.ico$/.test(from)) errors.push(short(/^Failed to load resource/.test(m.text()) && from ? `${m.text()} ${from.split(/[?#]/)[0]}` : m.text())); });
    page.on('dialog', d => d.accept().catch(() => {}));
    let lastChanged = null, stop = null, k = 0, moving = null;
    try { await page.goto(target, { waitUntil: 'load', timeout: 30000 }); await page.evaluate(() => document.fonts.ready); }
    catch (e) { result.status = 'blocked'; result.reason = short(e.message); await context.close(); return result; }
    for (const step of journey.steps || []) {
      k++;
      const rec = { n: k, step: step.do ? `${step.do} ${describe(step.target)}${step.value !== undefined ? ` = ${JSON.stringify(step.value)}` : ''}${step.key ? ` ${step.key}` : ''}` : `expect ${step.expect} ${step.target ? describe(step.target) : ''}${step.text ? JSON.stringify(step.text) : ''}${step.contains ? JSON.stringify(step.contains) : ''}`.trim() };
      result.steps.push(rec);
      if (stop) { rec.status = 'not_run'; rec.why = `an earlier step ${stop}`; continue; }
      try {
        if (step.do) {
          const { before, drift } = await settle(page, false, 2500, 250, moving); moving = drift;   // parts that change on their own (clocks) are not an effect
          const urlBefore = page.url();
          if (['click', 'fill', 'select', 'check', 'uncheck'].includes(step.do)) {
            const { loc, matches, hidden } = await until(() => resolveTarget(page, step.target || {}), t => t.loc && !t.hidden, patience);
            rec.matches = matches;
            if (!loc) throw new Error(`no element matches ${describe(step.target)}`);
            if (hidden) throw new Error(`${matches} element(s) match ${describe(step.target)} but none is visible`);
            if (step.do === 'click') {
              if (journey.keyboard) {
                // Reach the control with Tab, as a keyboard user would, then activate it.
                await page.locator('body').focus().catch(() => {});
                let reached = false;
                for (let i = 0; i < 250 && !reached; i++) { await page.keyboard.press('Tab'); reached = await loc.evaluate(el => el === document.activeElement || el.contains(document.activeElement)); if (!reached && await loc.evaluate(el => el.type === 'radio' && document.activeElement?.type === 'radio' && document.activeElement.name === el.name && document.activeElement.form === el.form)) { for (let k = 0; k < 60 && !reached; k++) { await page.keyboard.press('ArrowDown'); reached = await loc.evaluate(el => el === document.activeElement); } break; } }   // Tab stops once per radio group; arrows move inside it
                if (!reached) throw new Error(`could not reach ${describe(step.target)} with the Tab key`);
                const type = await loc.evaluate(el => (el.getAttribute('type') || el.getAttribute('role') || '').toLowerCase());
                await page.keyboard.press(['checkbox', 'radio', 'switch'].includes(type) ? 'Space' : 'Enter');
              } else await (await clickable(loc)).click({ timeout });
            } else if (step.do === 'fill') await typeInto(page, loc, String(step.value ?? ''), timeout, journey.keyboard);
            else if (step.do === 'select') await loc.selectOption({ label: String(step.value) }, { timeout }).catch(() => loc.selectOption(String(step.value), { timeout }));
            else if (await loc.evaluate(el => !/^(checkbox|radio)$/.test(el.type || '')) || (await clickable(loc)) === loc) await loc.setChecked(step.do === 'check', { timeout });
            else if (await loc.isChecked() !== (step.do === 'check')) await (await clickable(loc)).click({ timeout });
          } else if (step.do === 'press') await page.keyboard.press(step.key);
          else if (step.do === 'reload') await page.reload({ waitUntil: 'load' });
          else if (step.do === 'goto') await page.goto(new URL(step.url, target).href, { waitUntil: 'load' });
          else if (step.do === 'wait') await page.waitForTimeout(Math.min(Number(step.ms) || 300, 10000));
          else throw new Error(`unknown action "${step.do}"`);
          await page.waitForTimeout(100);
          const mid = await page.evaluate(pageSnapshot).catch(() => null);
          await page.waitForLoadState('load').catch(() => {});
          await page.waitForTimeout(Number(step.settle) || 350);
          const after = await page.evaluate(pageSnapshot).catch(() => null);
          const finalChange = diffSnapshots(before, after, drift).length > 0 || page.url() !== urlBefore;
          lastChanged = finalChange || diffSnapshots(before, mid, drift).length > 0;
          if (lastChanged && !finalChange) rec.note = 'only transient feedback (e.g. a loading state); the page ended where it started';
          rec.status = 'done'; rec.changed = lastChanged;
          if (!lastChanged && ['click', 'press', 'select', 'check', 'uncheck'].includes(step.do)) rec.warning = 'inert: nothing a user can see changed after this action';
        } else {
          const e = step.expect;
          const check = async () => {
            let ok, why = '';
            if (e === 'changed') { ok = lastChanged === true; why = lastChanged === null ? 'no action before this check' : ok ? 'the page changed' : 'nothing a user can see changed after the previous action'; }
            else if (e === 'visible' || e === 'hidden') {
              const { loc, matches } = await resolveTarget(page, step.target || {});
              const vis = loc ? await loc.isVisible() : false;
              ok = e === 'visible' ? vis : !vis; why = `${matches} match(es); ${vis ? 'visible' : 'not visible'}`;
            } else if (e === 'in_view') {
              const { loc, matches } = await resolveTarget(page, step.target || {});
              const box = loc && await loc.isVisible() ? await loc.boundingBox() : null;
              const view = page.viewportSize();
              const seen = (start, size, limit) => Math.max(0, Math.min(start + size, limit) - Math.max(start, 0));
              const share = box && box.width && box.height ? Math.max(seen(box.y, box.height, view.height) / box.height, seen(box.y, box.height, view.height) / view.height) : 0;
              const wide = box && box.width ? seen(box.x, box.width, view.width) / box.width : 0;
              ok = share >= 0.5 && wide >= 0.5;
              why = !loc ? 'no match' : !box ? `${matches} match(es); not visible` : ok ? 'on screen without scrolling' : `off screen: top ${Math.round(box.y)}px, left ${Math.round(box.x)}px in a ${view.width}x${view.height} view`;
            } else if (e === 'text' || e === 'no_text') {
              const body = await page.evaluate(() => document.body.innerText);
              const has = body.toLowerCase().includes(String(step.text).toLowerCase());
              ok = e === 'text' ? has : !has; why = has ? `found "${short(step.text, 60)}"` : `"${short(step.text, 60)}" is not on the page${closest(body, step.text)}${!has && await byName(page, { control: step.text }).then(f => f.loc && !f.hidden).catch(() => false) ? `. A control is named that for screen readers only: check it with "in view ${short(step.text, 60)}"` : ''}`;
            } else if (e === 'count') {
              const n = await locate(page, step.target || {}).filter({ visible: true }).count();
              ok = n >= (step.min ?? 0) && n <= (step.max ?? Infinity); why = `${n} visible match(es)`;
            } else if (e === 'url') { ok = page.url().includes(step.contains); why = page.url(); }
            else if (e === 'focus') {
              const { loc } = await resolveTarget(page, step.target || {});
              ok = loc ? await loc.evaluate(el => el === document.activeElement || el.contains(document.activeElement)) : false;
              why = ok ? 'focused' : `focus is on ${await page.evaluate(() => { const a = document.activeElement; return a ? `${a.tagName.toLowerCase()} "${(a.getAttribute('aria-label') || a.textContent || '').trim().slice(0, 40)}"` : 'nothing'; })}`;
            } else if (e === 'value') {
              const { loc } = await resolveTarget(page, step.target || {});
              const v = loc ? await loc.inputValue().catch(() => loc.textContent()) : null;
              ok = v !== null && String(v).trim() === String(step.value); why = `value is ${JSON.stringify(short(v, 60))}`;
            } else if (e === 'no_undisclosed_side_effects') {
              const s = await page.evaluate(sideEffectClaims);
              ok = !s.claims.length || s.disclosed; why = !s.claims.length ? 'no claims of messages sent or payments taken' : s.disclosed ? `claims (${s.claims.join(', ')}) are disclosed as a demo` : `the page claims "${s.claims[0]}" without saying it is a demo`;
            } else throw new Error(`unknown expectation "${e}"`);
            return { ok, why };
          };
          // Give rendering, fonts and simulated requests time to finish before calling it a failure.
          const { ok, why } = await until(check, c => c.ok, ['changed', 'no_undisclosed_side_effects'].includes(e) ? 0 : patience);
          rec.status = ok ? 'pass' : 'fail'; rec.why = why;
          if (!ok) stop = `failed (step ${k})`;
        }
      } catch (err) {
        rec.status = 'fail'; rec.why = short(err.message, 220); stop = `failed (step ${k})`;
      }
    }
    const shot = `${(result.name).replace(/[^a-z0-9]+/gi, '-').toLowerCase().slice(0, 40)}-${width}${journey.keyboard ? '-kbd' : ''}.png`;
    await page.screenshot({ path: resolve(out, shot), fullPage: true }).catch(() => {});
    const side = await page.evaluate(sideEffectClaims).catch(() => ({ claims: [] }));
    result.screenshot = shot; result.console_errors = errors.slice(0, 10);
    if (side.claims.length && !side.disclosed) result.undisclosed_side_effects = side;
    const checks = result.steps.filter(s => s.status === 'pass' || s.status === 'fail');
    result.inert_actions = result.steps.filter(s => s.warning).map(s => s.step);
    result.status = result.steps.some(s => s.status === 'fail') ? 'fail' : result.steps.some(s => s.status === 'not_run') ? 'incomplete'
      : !checks.length ? 'no_expectations' : 'pass';
    report.executed = true;
    await context.close();
    return result;
  };

  const local = LOCAL_TARGET.test(target);
  const cores = (availableParallelism ?? (() => cpus().length))();
  const asked = Number(option('--concurrency'));
  const concurrency = Math.max(1, Math.min(8, asked || (local ? Math.min(4, cores) : 1)));
  const jobs = spec.journeys.flatMap(journey => (option('--widths') ? widths : (journey.widths || widths)).map(width => ({ journey, width })));
  const slots = new Array(jobs.length);
  if (args.includes('--failed')) {
    // Carry over only what passed before with exactly the same steps against the same target.
    const previous = await readFile(resolve(out, 'journeys.json'), 'utf8').then(JSON.parse).catch(() => null);
    const earlier = new Map((previous?.target === target ? previous.journeys : []).map(j => [`${j.name}|${j.width}|${j.spec_hash}`, j]));
    jobs.forEach(({ journey, width }, i) => {
      const old = earlier.get(`${journey.name || 'journey'}|${width}|${hashOf(journey)}`);
      if (old && ['pass', 'passed_earlier'].includes(old.status) && !old.undisclosed_side_effects) slots[i] = { ...old, status: 'passed_earlier', steps: [] };
    });
  }
  const pending = jobs.map((job, i) => ({ ...job, i })).filter(({ i }) => !slots[i]);
  const together = pending.filter(({ journey }) => !journey.serial), alone = pending.filter(({ journey }) => journey.serial);
  const shared = concurrency > 1 && together.length > 1;
  await Promise.all(Array.from({ length: Math.min(concurrency, together.length) }, async () => {
    while (together.length) { const { journey, width, i } = together.shift(); slots[i] = await runJourney(journey, width, shared && local); }
  }));
  for (const { journey, width, i } of alone) slots[i] = await runJourney(journey, width);
  const failedAt = r => r.steps.find(x => x.status === 'fail')?.n, confirmed = new Map();
  if (shared && local) for (const { journey, width, i } of pending) {
    const refused = (slots[i].console_errors || []).some(e => /ERR_(CONNECTION|EMPTY_RESPONSE|SOCKET)/.test(e));   // a small preview server turned a request away
    if (journey.serial || (!['fail', 'blocked'].includes(slots[i].status) && !refused)) continue;
    const first = slots[i], at = failedAt(first), known = confirmed.get(journey);
    // The same step already failed alone, with the full waits, at another width: that settles this one too.
    if (known && at && known.at === at && !refused) { first.note = `the same step failed again when run alone at ${known.width}px`; continue; }
    slots[i] = await runJourney(journey, width);
    slots[i].confirmed_alone = true;
    if (slots[i].status === 'pass' && first.status !== 'pass') slots[i].note = `failed once while other journeys were running (${short(first.reason || first.steps.find(s => s.status === 'fail')?.why)}), then passed alone`;
    else if (failedAt(slots[i])) confirmed.set(journey, { at: failedAt(slots[i]), width });
  }
  report.concurrency = concurrency; report.journeys = slots;
  const crit = report.journeys.filter(j => j.critical);
  report.summary = {
    journeys: report.journeys.length,
    passed: report.journeys.filter(j => j.status === 'pass').length,
    passed_earlier: report.journeys.filter(j => j.status === 'passed_earlier').length,
    failed: report.journeys.filter(j => j.status === 'fail').length,
    not_run: report.journeys.filter(j => ['not_run', 'blocked', 'incomplete', 'no_expectations'].includes(j.status)).length,
    critical_all_pass: crit.length > 0 && crit.every(j => j.status === 'pass'),
    inert_actions: report.journeys.reduce((n, j) => n + (j.inert_actions?.length || 0), 0),
    undisclosed_side_effects: report.journeys.filter(j => j.undisclosed_side_effects).length,
  };
  report.status = !report.executed ? (report.summary.passed_earlier === report.summary.journeys ? 'rerun_passed' : 'not_run') : report.summary.failed || report.summary.undisclosed_side_effects ? 'failures'
    : report.summary.not_run ? 'incomplete' : report.summary.passed_earlier ? 'rerun_passed' : 'pass';
} catch (error) {
  report.status = error.usage ? 'usage_error' : 'blocked';
  report.blocker = String(error.message || error);
} finally {
  await browser?.close();
  await writeFile(resolve(out, 'journeys.json'), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({ report: resolve(out, 'journeys.json'), status: report.status, summary: report.summary, blocker: report.blocker }));
}
process.exitCode = { pass: 0, failures: 1, incomplete: 1, usage_error: 2, blocked: 3, not_run: 4, rerun_passed: 5 }[report.status] ?? 1;
