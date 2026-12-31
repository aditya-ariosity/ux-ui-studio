#!/usr/bin/env node
// Tries the forms of a page as a person would, without a test written for it: send it empty, type into every field
// key by key, send it filled in, reload. Local previews only. Reports what went wrong and what it could not try.
//   node probe.mjs --url http://127.0.0.1:... [--out dir] [--width 390] [--forms 4] [--module-root dir] [--executable path]
import { createRequire } from 'node:module';
import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { LOCAL_TARGET } from './page-checks.mjs';

const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args[i + 1]; };
const target = option('--url'), out = resolve(option('--out', 'studio-probe')), max = Number(option('--forms', 4)) || 4;
if (!target || !LOCAL_TARGET.test(target)) { console.error('Provide --url of a local preview: this script submits forms'); process.exit(2); }
await mkdir(out, { recursive: true });
const report = { schema_version: '1.0', target, captured_at: new Date().toISOString(), executed: false, status: 'not_run', forms: [], problems: [], notes: [] };

// Runs in the page. kind 'form' gives the k-th form on screen; with i, its i-th field; 'send' gives its submit button.
const pick = ({ k, i, kind, is }) => {
  const seen = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 1 && r.height > 1 && c.visibility !== 'hidden' && c.display !== 'none'; };
  const forms = [...document.querySelectorAll('form')].filter(f => [...f.elements].some(e => seen(e) && e.matches('input,textarea,select')));
  const top = forms.filter(f => f.closest('dialog[open],[role=dialog],[aria-modal=true]')), f = (top.length ? top : forms)[k];
  if (kind === 'count') return (top.length ? top : forms).length;
  if (!f) return null;
  if (kind === 'form') return f;
  const fields = [...f.elements].filter(e => e.matches('input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=reset]):not([type=file]):not([type=range]):not([type=color]),textarea,select') && !e.disabled && !e.readOnly && (seen(e) || (/^(radio|checkbox)$/.test(e.type) && e.labels?.[0] && seen(e.labels[0]))));
  const label = e => (e.getAttribute('aria-label') || [...(e.labels || [])].map(l => l.innerText).join(' ') || e.placeholder || e.name || e.id || '').replace(/\s+/g, ' ').trim().slice(0, 60);
  const nth = (e, n) => fields.slice(0, n).filter(x => x.type === e.type && x.name === e.name && label(x) === label(e)).length;
  if (kind === 'fields') return fields.map((e, n) => ({ n, dom: e.type, nth: nth(e, n), type: e.tagName === 'SELECT' ? 'select' : e.tagName === 'TEXTAREA' ? 'textarea' : e.type, label: label(e), required: e.required || e.getAttribute('aria-required') === 'true', value: e.value, checked: !!e.checked, name: e.name,
    min: e.min || '', max: e.max || '', mode: e.inputMode || '', list: e.getAttribute('role') === 'combobox' || !!e.getAttribute('list'), options: e.tagName === 'SELECT' ? [...e.options].filter(o => !o.disabled && o.value !== '').map(o => o.value) : null }));
  // Choosing one thing may add or remove fields: find the field again by what it is, not by its place.
  if (kind === 'field') { const same = fields.filter(e => e.type === is.dom && e.name === is.name && label(e) === is.label); return same[is.nth] || null; }
  const buttons = [...f.querySelectorAll('button,input[type=submit]')].concat([...document.querySelectorAll('button[form],input[form]')].filter(b => b.form === f)).filter(b => seen(b) && !b.disabled);
  return buttons.find(b => b.type === 'submit') || null;
};
// What the page says is wrong, and whether each message is where the eye is: beside or just under or above its field.
const errors = (earlier = {}) => {
  const seen = e => { if (!e) return false; const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 1 && r.height > 1 && c.visibility !== 'hidden' && c.display !== 'none'; };
  const invalid = [...document.querySelectorAll('[aria-invalid=true]')].filter(seen);
  const label = e => (e.getAttribute('aria-label') || [...(e.labels || [])].map(l => l.innerText).join(' ') || e.name || e.id || '').replace(/\s+/g, ' ').trim().slice(0, 60);
  const away = [], silent = [];
  for (const e of invalid) {
    const ids = `${e.getAttribute('aria-errormessage') || ''} ${e.getAttribute('aria-describedby') || ''}`.trim().split(/\s+/).filter(Boolean);
    const said = ids.map(id => document.getElementById(id)).filter(m => seen(m) && m.innerText.trim() && earlier[m.id] !== m.innerText.trim());   // a hint that was already there is not the message
    if (!said.length) { silent.push(label(e)); continue; }
    const f = (/^(radio|checkbox)$/.test(e.type) && e.closest('fieldset,[role=group],[role=radiogroup]') || e).getBoundingClientRect();   // a set of choices has one message for all
    if (!said.some(m => { const r = m.getBoundingClientRect(); const inside = r.top >= f.top && r.bottom <= f.bottom, gap = inside ? 0 : Math.max(r.top - f.bottom, f.top - r.bottom, 0), across = Math.min(r.right, f.right) - Math.max(r.left, f.left); return gap < 90 && (across > 0 || (f.width < 60 && across > -60)); })) away.push(label(e));
  }
  const alerts = [...document.querySelectorAll('[role=alert],[aria-live=assertive]')].filter(seen).map(a => a.innerText.trim()).filter(Boolean);
  const native = [...document.querySelectorAll('form')].some(f => !f.noValidate && seen(f) && f.querySelector(':invalid'));
  return { invalid: invalid.map(label), away, silent, alerts, native };
};
const day = n => { const d = new Date(); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const NAME = 'Zed Quill';
function valueFor(f, used) {
  const l = `${f.label} ${f.name}`.toLowerCase();
  if (f.type === 'email' || /e-?mail/.test(l)) return 'zed.quill@example.com';
  if (f.type === 'tel' || /phone|mobile/.test(l)) return '5551234567';
  if (f.type === 'date') { const d = day(/(depart|check.?out|until|end|return|leav|\bto\b)/.test(l) ? 13 : 10); return f.max && d > f.max ? f.max : f.min && d < f.min ? f.min : d; }
  if (f.type === 'time') return '10:30';
  if (f.type === 'datetime-local') return `${day(10)}T10:30`;
  if (f.type === 'month') return day(10).slice(0, 7);
  if (f.type === 'number' || /^(numeric|decimal)$/.test(f.mode)) { const lo = f.min === '' ? 1 : Number(f.min), hi = f.max === '' ? Infinity : Number(f.max); return String(Math.max(lo, Math.min(hi, 12))); }
  if (f.type === 'url') return 'https://example.com';
  if (f.type === 'textarea') return 'Please ring after five';
  if (!used.name) { used.name = true; return NAME; }
  return 'Blue gate';
}
const plain = s => String(s).toLowerCase().replace(/[^\p{L}\p{N}]/gu, '');

let browser;
try {
  const require = createRequire(import.meta.url);
  const roots = [process.cwd(), ...args.flatMap((a, i) => a === '--module-root' ? [args[i + 1]] : []), process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES].filter(Boolean);
  const load = name => { try { return require(name); } catch { return require(require.resolve(name, { paths: roots })); } };
  const { chromium } = load('playwright');
  const launch = { args: args.filter(a => a.startsWith('--browser-arg=')).map(a => a.slice(14)) };
  if (option('--executable')) launch.executablePath = option('--executable');
  browser = await chromium.launch(launch);
  const open = async opener => {
    const context = await browser.newContext({ viewport: { width: Number(option('--width', 390)) || 390, height: 844 }, reducedMotion: 'reduce' });
    const page = await context.newPage(); page.setDefaultTimeout(2500); page.on('dialog', d => d.accept().catch(() => {}));
    await page.goto(target, { waitUntil: 'domcontentloaded', timeout: 20000 }); await page.waitForTimeout(500);
    if (opener) { const b = (await page.evaluateHandle(t => [...document.querySelectorAll('button,a[href^="#"],[role=button]')].find(e => e.getBoundingClientRect().width > 1 && !e.closest('form') && e.innerText.replace(/\s+/g, ' ').trim() === t) || null, opener.text)).asElement(); if (!b) return { context, page }; await b.click(); await page.waitForTimeout(350); }
    return { context, page };
  };
  const at = async (page, k, f, kind = 'field') => (await page.evaluateHandle(pick, { k, kind, is: f && { dom: f.dom, name: f.name, label: f.label, nth: f.nth } })).asElement();
  const hints = page => page.evaluate(() => Object.fromEntries([...document.querySelectorAll('[id]')].filter(e => e.childElementCount < 4 && e.innerText?.trim() && e.getBoundingClientRect().width > 1).map(e => [e.id, e.innerText.trim()])));
  const place = page => page.evaluate(() => `${Math.round(scrollY / 20)} ${document.activeElement?.id || document.activeElement?.name || ''} ${location.hash}`);
  const text = page => page.evaluate(() => document.body.innerText + ' ' + [...document.querySelectorAll('input,textarea')].map(e => e.value).join(' '));

  // Forms on the first screen, then those behind an "Add", "Book" or similar button.
  const first = await open(null);
  const direct = await first.page.evaluate(pick, { kind: 'count' });
  const openers = await first.page.evaluate(() => {
    const seen = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 1 && r.height > 1 && c.visibility !== 'hidden'; };
    const said = [...document.querySelectorAll('button,a[href^="#"],[role=button]')].filter(e => seen(e) && !e.closest('form')).map(e => e.innerText.replace(/\s+/g, ' ').trim());
    return [...new Set(said)].filter(t => t.length < 50 && /^\W*(add|new|book|ask|request|enquire|reserve|log|record|register|sign up|contact|create|join)\b/i.test(t));
  });
  await first.context.close();
  const tries = Array.from({ length: Math.min(direct, 3) }, (_, k) => ({ k, opener: null })).concat(openers.map(t => ({ k: 0, opener: { text: t } }))), done = new Set();

  const attempt = async ({ k, opener }) => {
    const { context, page } = await open(opener);
    try {
      const fields = await page.evaluate(pick, { k, kind: 'fields' });
      if (!fields?.length || !await at(page, k, null, 'send')) return;
      const key = fields.map(f => f.type + f.label).join('|'); if (done.has(key)) return; done.add(key);
      if (done.size > max) return;
      const where = opener ? `"${opener.text}"` : `the form with "${fields[0].label || fields[0].type}"`;
      const typed = fields.filter(f => !['select', 'radio', 'checkbox'].includes(f.type)), entry = { form: where, fields: fields.length, steps: [] };
      report.forms.push(entry); report.executed = true;
      const say = (list, message) => { if (!report[list].includes(message)) report[list].push(message); };
      const send = async () => { const b = await at(page, k, null, 'send'); if (!b) return false; await b.click({ timeout: 2500 }).catch(() => b.evaluate(e => e.click())); await page.waitForTimeout(400); return true; };

      // 1. Empty. A form that arrives filled in is cleared first, text fields only.
      if (typed.length && fields.some(f => f.required || (typed.includes(f) && !f.value))) {
        for (const f of typed) { const e = await at(page, k, f); if (e && await e.inputValue().catch(() => '')) await e.fill('').catch(() => {}); }
        const before = await text(page), stood = await place(page), known = await hints(page); await send();
        const e = await page.evaluate(errors, known), still = await at(page, k, null, 'form');
        if (e.away.length) say('problems', `In ${where}, the error for ${e.away.map(x => `"${x}"`).join(', ')} is not beside its field at 390px`);
        if (e.silent.length && !e.alerts.length) say('problems', `In ${where}, ${e.silent.map(x => `"${x}"`).join(', ')} is marked wrong but no message says why`);
        if (!e.invalid.length && !e.alerts.length && !e.native && await text(page) === before && await place(page) === stood) say('problems', `Sending ${where} empty shows no message at all`);
        entry.steps.push(`empty: ${e.invalid.length || e.alerts.length || e.native ? 'refused' : 'accepted'}`);
        // The same messages on a wide screen, where fields stand side by side.
        if (still && e.invalid.length) { await page.setViewportSize({ width: 1280, height: 900 }); await page.waitForTimeout(150); const w = await page.evaluate(errors, known); if (w.away.length) say('problems', `In ${where}, the error for ${w.away.map(x => `"${x}"`).join(', ')} is not beside its field at 1280px`); await page.setViewportSize({ width: 390, height: 844 }); }
        if (!still) { await context.close(); return void await filled(k, opener, where, entry, say); }
      }
      await fill(page, k, where, entry, say, send);
    } finally { await context.close().catch(() => {}); }
  };
  const filled = async (k, opener, where, entry, say) => {
    const { context, page } = await open(opener);
    try { await fill(page, k, where, entry, say, async () => { const b = await at(page, k, null, 'send'); if (b) await b.click({ timeout: 2500 }).catch(() => b.evaluate(e => e.click())); await page.waitForTimeout(400); return !!b; }); }
    finally { await context.close(); }
  };
  async function fill(page, k, where, entry, say, send) {
    const used = {}, groups = new Set(), fields = await page.evaluate(pick, { k, kind: 'fields' }) || [];
    // 2. Type like a person and look at what the field kept.
    for (const f of fields) {
      const e = await at(page, k, f); if (!e) continue;
      if (f.type === 'select') { if (f.options.length) await e.selectOption(f.options[Math.min(1, f.options.length - 1)]).catch(() => {}); continue; }
      if (f.type === 'radio' || f.type === 'checkbox') {
        const go = f.type === 'radio' ? !groups.has(f.name) && !fields.some(x => x.type === 'radio' && x.name === f.name && x.checked) : f.required && !f.checked;
        groups.add(f.name); if (go) await e.evaluate(x => (x.labels?.[0] || x).click()); continue;
      }
      const v = valueFor(f, used);
      if (/^(date|time|datetime-local|month)$/.test(f.type)) { await e.fill(v).catch(() => {}); continue; }
      await e.click().catch(() => e.focus()); await page.keyboard.press('ControlOrMeta+a'); await page.keyboard.type(v, { delay: 8 });
      const now = await at(page, k, f), kept = now ? await now.inputValue().catch(() => '') : null;
      if (kept === '') say('notes', `"${f.label}" in ${where} is empty after typing: right only if the page used the text elsewhere`);
      else if (kept !== null && !plain(kept).includes(plain(v)) && !(f.type === 'number' && Number(kept) === Number(v))) say('problems', `Typing "${v}" into "${f.label}" in ${where} leaves "${kept}"`);
      if (f.list) await page.keyboard.press('Tab').catch(() => {});   // closes the suggestions; Escape would close a dialog
    }
    // 3. Send it, then see whether what was typed is still known, now and after a reload.
    const known = await hints(page);
    if (!await send()) { say('notes', `${where} was closed or changed before it could be sent`); entry.steps.push('filled: not sent'); return; }
    let e = await page.evaluate(errors, known);
    // The page may refuse a choice it did not mark as required, or a day it is closed: choose, or take the next day, and send again.
    for (let n = 1; n < 8 && e.invalid.length; n++) {
      const chosen = await page.evaluate(() => {
        const names = new Set();
        for (const x of document.querySelectorAll('[aria-invalid=true]')) {
          const c = /^(radio|checkbox)$/.test(x.type) ? x : x.querySelector?.('input[type=radio],input[type=checkbox]');
          if (!c || c.disabled || names.has(c.name) || (c.type === 'radio' ? document.querySelector(`input[type=radio][name="${CSS.escape(c.name)}"]:checked`) : c.checked)) continue;
          names.add(c.name || c.id); (c.labels?.[0] || c).click();
        }
        return names.size;
      });
      const dates = await page.$$('input[type=date][aria-invalid=true]');
      if (!chosen && !dates.length) break;
      for (const d of dates) await d.fill(day(10 + n)).catch(() => {});
      await send(); e = await page.evaluate(errors, known);
    }
    if (e.away.length) say('problems', `In ${where}, the error for ${e.away.map(x => `"${x}"`).join(', ')} is not beside its field at 390px`);
    if (e.invalid.length || e.native) { say('notes', `${where} was not completed: the trial values were refused at ${[...new Set(e.invalid)].map(x => `"${x}"`).join(', ') || 'a field'}`); entry.steps.push('filled: refused'); return; }
    entry.steps.push('filled: accepted');
    if (!used.name) return;
    const kept = () => page.evaluate(n => JSON.stringify({ ...localStorage, ...sessionStorage }).includes(n), NAME);
    const shown = (await text(page)).includes(NAME), saves = await page.evaluate(() => localStorage.length > 0);
    if (!shown && !await kept()) say('problems', `After sending ${where}, nothing on the page shows what was entered ("${NAME}")`);
    if (saves) { await page.reload({ waitUntil: 'domcontentloaded' }); await page.waitForTimeout(500); if (!await kept() && !(await text(page)).includes(NAME)) say('problems', `What was entered in ${where} is gone after a reload, although the page saves other things`); else entry.steps.push('kept after reload'); }
  }
  for (const t of tries.slice(0, 8)) await attempt(t).catch(e => report.notes.push(`${t.opener?.text || 'A form'}: ${String(e.message).split('\n')[0].slice(0, 120)}`));
  if (!report.forms.length) report.notes.push('No form was found on the first screen or behind an "Add", "Book" or similar button');
  report.status = report.problems.length ? 'findings' : report.executed ? 'clean' : 'nothing_to_try';
} catch (error) { report.status = 'blocked'; report.blocker = String(error.message || error).split('\n')[0]; }
finally { await browser?.close().catch(() => {}); await writeFile(resolve(out, 'probe.json'), JSON.stringify(report, null, 2)); console.log(JSON.stringify(report)); }
process.exitCode = report.status === 'blocked' ? 3 : report.status === 'findings' ? 1 : 0;
