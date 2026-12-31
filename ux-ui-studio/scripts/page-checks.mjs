// Shared browser-side checks for inspect.mjs and journey.mjs. Each function runs inside the page
// (page.evaluate) and returns plain data; nothing here passes a check it could not measure.

// A per-element snapshot of what a user can perceive or operate: visible text of each text-bearing element
// (keyed by its DOM path), form values, ARIA/open state, dialogs, the URL and scroll position. Focus is
// deliberately excluded (clicking any button focuses it). Compare two snapshots with diffSnapshots(); pass the
// keys that change on their own (clocks, tickers) as `ignore`, measured over an idle interval.
export function pageSnapshot(ignoreHash = false) {
  const snap = { url: ignoreHash ? location.href.split('#')[0] : location.href, scroll: `${Math.round(scrollX)},${Math.round(scrollY)}` };
  const path = el => { const p = []; for (let e = el; e && e !== document.body; e = e.parentElement) { const i = e.parentElement ? [...e.parentElement.children].indexOf(e) : 0; p.push(e.tagName.toLowerCase() + i); } return p.reverse().join('>'); };
  const shown = e => { const r = e.getBoundingClientRect(); if (!(r.width > 0 && r.height > 0)) return false; const cs = getComputedStyle(e); return cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) !== 0; };
  let n = 0;
  const walker = document.createTreeWalker(document.body || document.documentElement, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  for (let t = walker.nextNode(); t && n < 6000; t = walker.nextNode()) {
    const el = t.parentElement; if (!el || seen.has(el) || !t.textContent.trim() || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(el.tagName)) continue;
    seen.add(el); n++;
    snap['t:' + path(el)] = shown(el) ? [...el.childNodes].filter(c => c.nodeType === 3).map(c => c.textContent.trim()).join(' ') : '';
  }
  for (const el of document.querySelectorAll('input,select,textarea')) snap['v:' + path(el)] = (el.type === 'checkbox' || el.type === 'radio' ? String(el.checked) : el.value) + (shown(el) ? '' : ' (hidden)');
  for (const el of document.querySelectorAll('[aria-expanded],[aria-pressed],[aria-checked],[aria-selected],[aria-current],details,dialog,[role=dialog],[role=alertdialog],[role=tabpanel],[role=menu],[role=listbox],img,svg,canvas'))
    snap['a:' + path(el)] = [el.getAttribute('aria-expanded'), el.getAttribute('aria-pressed'), el.getAttribute('aria-checked'), el.getAttribute('aria-selected'), el.getAttribute('aria-current'), el.hasAttribute('open'), shown(el)].join(',');
  return snap;
}

export function diffSnapshots(a, b, ignore = new Set()) {
  if (!a || !b) return ['(page replaced)'];
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  return [...keys].filter(k => !ignore.has(k) && a[k] !== b[k]);
}

// Text that tells the user something happened outside the page (a message sent, a payment taken, a
// booking placed). In a local prototype that is untrue unless the page says it is a demo.
export function sideEffectClaims() {
  const text = document.body ? document.body.innerText : '';
  const claim = /\b(we(?:'ve| have)? (?:sent|emailed|texted|notified|charged|booked|messaged)|(?:has|have) been (?:sent|emailed|texted|notified|charged)|was (?:sent|emailed|texted)|(?:is|are) on (?:its|their) way|(?:sms|text|email|message|reminder|invite|invitation|receipt|confirmation)s? (?:sent|has been sent|is on its way|will be sent)|sent (?:you|to) (?:an? )?(?:email|text|sms|message|confirmation|receipt)|we(?:'ll| will) (?:email|text|send|call|notify) you|payment (?:received|processed|successful|complete|taken)|card (?:was |has been )?charged|refund (?:issued|processed)|order (?:has been |was )?placed)\b/gi;
  const disclosure = /\b(demo|prototype|simulat\w*|sample data|preview only|mock\w*|not (?:actually )?sent|nothing (?:is|was|will be) sent|no (?:real )?(?:email|message|sms|payment|charge)s? (?:is|was|will be|are) (?:sent|taken|made)|example only|for illustration)\b/i;
  const found = [...new Set((text.match(claim) || []).map(s => s.trim()))];
  if (!found.length) return { claims: [], disclosed: false };
  const lines = text.split(/\n+/).filter(l => found.some(f => l.toLowerCase().includes(f.toLowerCase()))).map(l => l.trim().slice(0, 140));
  return { claims: found.slice(0, 10), context: [...new Set(lines)].slice(0, 6), disclosed: disclosure.test(text) };
}

// Visible dialogs (native or ARIA) with their text and whether they offer a way out.
export function openDialogs() {
  const visible = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const name = e => (e.getAttribute('aria-label') || e.textContent || e.value || '').trim();
  return [...document.querySelectorAll('dialog[open],[role=dialog],[role=alertdialog],[aria-modal=true]')].filter(visible).map(d => {
    const controls = [...d.querySelectorAll('button,a[href],[role=button],input[type=button],input[type=submit]')].filter(visible).map(name);
    return { text: d.innerText.trim().slice(0, 200), controls: controls.slice(0, 12),
      has_exit: controls.some(c => /\b(cancel|close|keep|no|not now|go back|back|dismiss|never ?mind)\b|^\s*[×✕x]\s*$/i.test(c)) };
  });
}

export const DESTRUCTIVE = /\b(delete|remove|erase|destroy|deactivate|close (?:my |your )?account|cancel (?:my |your )?(?:subscription|booking|order|plan)|discard|revoke|wipe|reset all)\b/i;
export const CONSEQUENTIAL = /\b(delete|remove|pay|purchase|buy|checkout|place order|order now|subscribe|submit|send|confirm|book now|transfer|sign out|log ?out|unsubscribe|deactivate)\b/i;
export const LOCAL_TARGET = /^(file:|https?:\/\/(localhost|127\.\d+\.\d+\.\d+|\[::1\]|[^/]+\.localhost|[^/]+\.test)(:\d+)?(\/|$))/i;

// Node-side helper: wait until the page stops changing on its own (initial loading, entrance animation),
// up to `max` ms, then return the keys that still change over one more interval (clocks, tickers).
// With `known` (the drift seen so far on this page), one quiet interval is enough: nothing new moves on its own.
export async function settle(page, arg = false, max = 4000, step = 300, known = null) {
  let prev = await page.evaluate(pageSnapshot, arg).catch(() => null);
  for (let t = 0; t < max; t += step) {
    await page.waitForTimeout(step);
    const next = await page.evaluate(pageSnapshot, arg).catch(() => null);
    const quiet = diffSnapshots(prev, next).length === 0;
    prev = next;
    if (quiet && known) return { before: next, drift: known };
    if (quiet) break;
  }
  await page.waitForTimeout(step);
  const last = await page.evaluate(pageSnapshot, arg).catch(() => null);
  return { before: last, drift: new Set([...(known || []), ...diffSnapshots(prev, last)]) };
}

// Runs in the page. Names the element behind a page that is too wide, and finds text a person cannot read whole: cut off,
// running out of its box, or lying on other text. Text that can be scrolled into view and text for screen readers is left out.
export function layoutFaults() {
  const vw = document.documentElement.clientWidth, clip = (s, n) => String(s || '').replace(/\s+/g, ' ').trim().slice(0, n);
  const own = e => { const c = clip(e.getAttribute('class'), 40); return e.tagName.toLowerCase() + (e.id ? '#' + e.id : c ? '.' + c.split(' ').join('.') : ''); };
  const label = e => { let a = e.parentElement; while (a && a !== document.body && !a.id && !a.classList.length) a = a.parentElement; return own(e) + (e.id || e.classList.length || !a || a === document.body ? '' : ` in ${own(a)}`); };
  const body = document.body, style = e => getComputedStyle(e);
  // What makes the page too wide: the flex or grid child that will not shrink, or the element that sticks out.
  const wide = new Map();
  if (document.documentElement.scrollWidth > vw + 1) {
    const held = e => { for (let a = e.parentElement; a && a !== body; a = a.parentElement) if (style(a).overflowX !== 'visible') return true; return false; };
    const over = [...body.querySelectorAll('*')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.right + scrollX > vw + 1 && !e.ownerSVGElement && style(e).position !== 'fixed' && !held(e); });
    const ends = over.filter(e => !over.some(x => x !== e && e.contains(x))).sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right);
    for (const e of ends) {
      let at = e, why = '';
      if (style(e).position === 'absolute' && (!e.offsetParent || e.offsetParent === body)) why = 'is position:absolute and none of its parents is position:relative';
      else for (let a = e; a.parentElement && a !== body; a = a.parentElement) {
        const p = a.parentElement, r = p.getBoundingClientRect();
        if (/(flex|grid)/.test(style(p).display) && a.getBoundingClientRect().right > r.left + p.clientLeft + p.clientWidth + 1) { at = a; why = `does not shrink inside ${label(p)}`; }
      }
      const key = `${label(at)} ${why}`.trim();
      if (!wide.has(key)) wide.set(key, `${key} (${label(e)} "${clip(e.innerText || e.value, 24)}" reaches ${Math.round(e.getBoundingClientRect().right + scrollX)}px)`);
      if (wide.size > 2) break;
    }
  }
  // Text a person cannot read whole: cut by its box, running out of a filled or outlined box, or lying on other text.
  const cut = new Map(), out = new Map(), lap = new Map(), texts = [], range = document.createRange(), walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
  const note = (map, key, text) => { const x = map.get(key); if (x) x.n++; else map.set(key, { n: 1, text }); };
  for (let n = walker.nextNode(), i = 0; n && i < 4000; n = walker.nextNode(), i++) {
    const e = n.parentElement;
    if (!e || !n.textContent.trim() || e.ownerSVGElement || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|OPTION|TEXTAREA)$/.test(e.tagName) || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    range.selectNodeContents(n); const t = range.getBoundingClientRect(), size = parseFloat(style(e).fontSize), said = clip(n.textContent, 40);
    if (t.width < 3 || t.right + scrollX <= 0 || t.bottom + scrollY <= 0) continue;
    let view = { left: -1e6, right: 1e6, top: -1e6, bottom: 1e6 }, fault = '', skip = false, pinned = false, boxed = false;
    for (let a = e; a && a !== body; a = a.parentElement) {
      const c = style(a), r = a.getBoundingClientRect();
      if (/^(fixed|sticky)$/.test(c.position)) pinned = true;
      if (c.display === 'inline') continue;
      const hidesX = c.overflowX !== 'visible', hidesY = c.overflowY !== 'visible';
      if (/(auto|scroll)/.test(c.overflowX + c.overflowY)) boxed = true;   // it can be scrolled into view
      if ((hidesX || hidesY) && (r.width < 4 || r.height < 4) || /inset\((50|100)%/.test(c.clipPath) || /^rect\((0px|1px)/.test(c.clip)) { skip = true; break; }   // for screen readers only
      if (!fault && !boxed) {
        const x = Math.max(t.right - (r.right - parseFloat(c.borderRightWidth)), r.left + parseFloat(c.borderLeftWidth) - t.left), y = Math.max(t.bottom - r.bottom, r.top - t.top);
        if (/(hidden|clip)/.test(c.overflowX) && x > 2 && x < t.width) { fault = 'cut'; note(cut, label(a), said); }
        else if (/(hidden|clip)/.test(c.overflowY) && y > size * .35 && y < t.height) { fault = 'cut'; note(cut, label(a), said); }
        else if (!hidesX && (parseFloat(c.borderRightWidth) > 0 || !/, 0\)$|transparent/.test(c.backgroundColor))) { boxed = true; if (x > 2 && x < t.width) { fault = 'out'; note(out, label(a), said); } }
      }
      if (hidesX) view = { ...view, left: Math.max(view.left, r.left), right: Math.min(view.right, r.right) };
      if (hidesY) view = { ...view, top: Math.max(view.top, r.top), bottom: Math.min(view.bottom, r.bottom) };
    }
    if (skip || pinned) continue;
    const rects = [...range.getClientRects()].map(r => ({ left: Math.max(r.left, view.left), right: Math.min(r.right, view.right), top: Math.max(r.top, view.top), bottom: Math.min(r.bottom, view.bottom), h: r.height })).filter(r => r.right - r.left > 3 && r.bottom - r.top > 3);
    if (rects.length) texts.push({ e, said, rects });
  }
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
    const A = texts[i], B = texts[j]; if (A.e === B.e) continue;
    if (A.rects.some(a => B.rects.some(b => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 4 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > Math.min(a.h, b.h) * .45))) note(lap, `${label(A.e)} ${label(B.e)}`, `"${A.said}" on "${B.said}"`);
  }
  const list = (map, f) => [...map].slice(0, 8).map(([k, v]) => f(k, v) + (v.n > 1 ? ` and ${v.n - 1} more` : ''));
  return {
    too_wide_because: [...wide.values()], overlapping_text: list(lap, (k, v) => v.text),
    cut_text: list(cut, (k, v) => `"${v.text}" in ${k}`), text_outside_box: list(out, (k, v) => `"${v.text}" in ${k}`),
  };
}
