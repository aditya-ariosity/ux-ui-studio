#!/usr/bin/env node
// One command for both browser checks: inspect.mjs and journey.mjs run side by side and everything that needs
// attention is printed once, grouped, so it can be fixed in one pass.
//
//   node verify.mjs --serve app-folder | --url http://... | --file page.html [--spec journeys.json] [--out dir] [--failed]
//                   [--widths 360,768,1440] [--states default,empty] [--concurrency 4] [--module-root dir] [--executable path] ...
//
//   node verify.mjs --quick --serve app-folder       the standard check of a new page: no test file needed. Inspects phone and
//                                                   desktop, clicks every control, tries the forms, and makes two pictures.
//   node verify.mjs --look --serve app-folder        a few seconds: does the page open, at phone and desktop width?
// --look is for telling the user that a first draft can be opened. It checks almost nothing and can never pass.
// --serve opens a folder of static files by itself, so no preview server is needed; use --url for anything that has its own server.
// --spec defaults to .ux-ui-studio/journeys.json. --widths, --states, --dir, --color-scheme, --motion, --axe-path and
// --controls* go to the inspector; journeys use the widths in their spec. --failed reruns only the journeys that did
// not pass last time, and clicks every control again only if that found something; the rest of the inspection runs in full.
// Exit codes: 0 nothing was flagged and every check ran (axe-core is optional), 1 something to fix or not run, 2 usage, 3 blocked,
// 4 nothing executed, 5 the rerun is clean but a full run is still needed.
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { serve } from './serve.mjs';

const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args[i + 1]; };
if (['--serve', '--url', '--file'].filter(n => option(n)).length !== 1) { console.error('Provide exactly one of --serve folder, --url http(s)://... or --file path'); process.exit(2); }
const here = dirname(fileURLToPath(import.meta.url));
const out = resolve(option('--out', 'studio-verify'));
const spec = resolve(option('--spec', '.ux-ui-studio/journeys.json'));
const failedOnly = args.includes('--failed'), quick = args.includes('--quick');
if (option('--spec') && !existsSync(spec)) { console.error(`No journey spec at ${spec}`); process.exit(2); }
await mkdir(out, { recursive: true });
const site = option('--serve') ? await serve(option('--serve')).catch(e => { console.error(`Could not serve ${option('--serve')}: ${e.message}`); process.exit(2); }) : null;
if (site) args.push('--url', site.url);

const pass = names => args.flatMap((a, i) => names.includes(a) ? [a, args[i + 1]] : []);
const shared = [...pass(['--url', '--file', '--module-root', '--executable']), ...args.filter(a => a.startsWith('--browser-arg='))];
const run = async (script, folder, reportName, extra) => {
  const dir = resolve(out, folder), file = resolve(dir, reportName);
  if (!(failedOnly && folder === 'journeys')) await rm(file, { force: true });   // an old report must never stand in for a run that crashed
  const started = Date.now();
  const { code, stderr } = await new Promise(done => {
    const child = spawn(process.execPath, [resolve(here, script), '--out', dir, ...shared, ...extra], { stdio: ['ignore', 'ignore', 'pipe'], windowsHide: true });
    let stderr = ''; child.stderr.on('data', d => { stderr += d; });
    child.on('error', e => done({ code: 3, stderr: String(e.message) })); child.on('close', code => done({ code, stderr }));
  });
  const report = await readFile(file, 'utf8').then(JSON.parse).catch(() => null);
  const own = report && Date.parse(report.captured_at) >= started - 1000 ? report : null;
  return { dir, code, report: own, blocker: own?.blocker || (own ? null : stderr.trim().split('\n')[0] || 'no report was written') };
};

if (args.includes('--look')) {
  const { report: r, blocker, dir } = await run('inspect.mjs', 'look', 'report.json', ['--widths', '360,1440', '--controls', 'off', '--quick']);
  site?.close();
  const runs = r?.runs.filter(v => v.executed) || [], problems = new Set();
  for (const v of runs) {
    for (const e of v.console_errors) problems.add(`Script error: ${String(e).split('\n')[0].slice(0, 200)}`);
    for (const f of v.failed_requests) problems.add(`Missing: ${f.resource}`);
    if (v.observations.page_overflow) problems.add(`Wider than the screen at ${v.width}px (${v.observations.document_width}px)`);
    if (!v.observations.contrast.measured_elements && !v.observations.contrast.indeterminate_elements) problems.add(`Nothing readable shows at ${v.width}px`);
  }
  console.log([!runs.length ? `BLOCKED: ${blocker || 'the page did not open'}` : problems.size ? 'DRAFT HAS PROBLEMS: fix these before showing it.' : 'DRAFT OPENS at 360px and 1440px without script errors. Nothing else is checked yet: clicks, wording, contrast and the main task still need the full run.',
    ...[...problems].map((x, i) => `${i + 1}. ${x}`), ...runs.map(v => resolve(dir, v.screenshot))].join('\n'));
  process.exit(!runs.length ? 3 : problems.size ? 1 : 5);
}

const hasSpec = !quick && existsSync(spec);
// Clicking every control takes most of the time. In a --failed round it is left out if the last audit of this address was
// clean; the full run that has to follow does it again.
const last = failedOnly ? await readFile(resolve(out, 'verify.json'), 'utf8').then(JSON.parse).catch(() => null) : null;
const target = option('--url') || resolve(option('--file'));
const auditEarlier = !!last?.audit_clean && last.target === target && !option('--controls');
const [inspection, journeys, probe] = await Promise.all([
  run('inspect.mjs', 'inspection', 'report.json', (quick && !option('--widths') ? ['--widths', '360,768,1280,1440'] : []).concat(pass(['--widths', '--states', '--dir', '--color-scheme', '--motion', '--axe-path', '--controls', '--controls-max', '--controls-width'])).concat(auditEarlier ? ['--controls', 'off'] : [])),
  hasSpec ? run('journey.mjs', 'journeys', 'journeys.json', ['--spec', spec, ...pass(['--concurrency']), ...(failedOnly ? ['--failed'] : [])]) : null,
  quick && option('--url') ? run('probe.mjs', 'forms', 'probe.json', []) : null,
]);
const sheets = quick ? await run('sheet.mjs', 'inspection', 'sheets.json', []).then(s => s.report?.sheets?.map(f => resolve(inspection.dir, f)) || []) : [];
site?.close();

const fix = [], notRun = [], review = [], look = [];
const clip = (s, n = 200) => String(s ?? '').replace(/\s+/g, ' ').trim().slice(0, n);
const listed = (items, n = 6) => { const a = [...new Set(items.map(x => clip(x, 140)))]; return a.slice(0, n).join('; ') + (a.length > n ? `; and ${a.length - n} more` : ''); };

if (!inspection.report || ['blocked', 'not_run'].includes(inspection.report.status)) notRun.push(`Inspection: ${clip(inspection.blocker || 'nothing was measured')}`);
if (inspection.report) {
  const r = inspection.report, seen = new Map(), wider = new Map();
  const add = (what, where) => { if (!seen.has(what)) seen.set(what, []); seen.get(what).push(where); };   // the same problem at several widths is one item
  for (const v of r.runs) {
    const at = `${v.width}px${v.state === 'default' ? '' : ' ' + v.state}`;
    if (!v.executed) { notRun.push(`State "${v.state}" at ${v.width}px: ${v.reason}`); continue; }
    look.push(resolve(inspection.dir, v.screenshot));
    const o = v.observations;
    if (o.page_overflow) {
      const because = (o.too_wide_because || []).map(x => clip(x, 160)), key = because.length ? because[0].replace(/ \(.*$/, '') : '';
      if (!wider.has(key)) wider.set(key, { because, at: [] });
      wider.get(key).at.push(`${at}: ${o.document_width}px`);
    }
    if (o.cut_text?.length) add(`Text is cut off, so give it room or let it wrap: ${listed(o.cut_text, 4)}`, at);
    if (o.text_outside_box?.length) add(`Text runs out of its box: ${listed(o.text_outside_box, 4)}`, at);
    if (o.overlapping_text?.length) add(`Text lies on other text: ${listed(o.overlapping_text, 4)}`, at);
    const beyond = o.offscreen_controls.filter(x => !/inside horizontal scroller/.test(x)), scroller = o.offscreen_controls.filter(x => /inside horizontal scroller/.test(x));
    if (beyond.length) add(`Controls off screen: ${listed(beyond)}`, at);
    if (scroller.length) review.push(`At ${at}, ${scroller.length} control(s) can be reached only by scrolling sideways: ${listed(scroller.map(x => x.split(' [inside')[0]), 3)}`);
    if (o.links_hidden_on_focus?.length) add(`Links that stay hidden when they get keyboard focus: ${listed(o.links_hidden_on_focus)}`, at);
    if (o.unnamed_controls.length) add(`Controls without a name: ${listed(o.unnamed_controls, 3)}`, at);
    if (o.broken_images.length) add(`Broken images: ${listed(o.broken_images)}`, at);
    if (o.fonts_unavailable.length) add(`Fonts that did not load: ${listed(o.fonts_unavailable)}`, at);
    if (o.contrast.low_contrast_count) add(`Low contrast (${o.contrast.low_contrast_count}): ${listed(o.contrast.low_contrast_text.map(t => `"${clip(t.text, 40)}" ${t.color} on ${t.background} is ${t.ratio}, needs ${t.required}`))}`, at);
    if (v.console_errors.length) add(`Console errors: ${listed(v.console_errors, 3)}`, at);
    if (v.failed_requests.length) add(`Failed requests: ${listed(v.failed_requests.map(f => f.resource), 3)}`, at);
    for (const a of v.axe?.violations || []) add(`axe ${a.id} (${a.impact}, ${a.nodes}): ${a.help}`, at);
    if (o.contrast.indeterminate_elements && !(quick && v !== r.runs.filter(x => x.executed).at(-1))) review.push(`${o.contrast.indeterminate_elements} text element(s) at ${at} sit on images or gradients: check their contrast by eye`);
  }
  for (const { because, at } of wider.values()) fix.push(`Page is wider than the screen [${at.join(', ')}]${because.length ? '. Cause: ' + because.join('; ') + (because.some(x => /does not shrink/.test(x)) ? '. A grid or flex child needs min-width:0, a grid column minmax(0,1fr)' : '') : ''}`);
  for (const [what, where] of seen) fix.push(`${what} [${where.join(', ')}]`);
  const c = r.controls;
  if (auditEarlier && !c.executed) review.push('Controls were not clicked again in this round: they were clean last time, and the full run repeats them');
  else if (!c.executed) notRun.push(`Control audit: ${c.reason}`);
  else {
    if (c.inert.length) fix.push(`Controls that do nothing: ${listed(c.inert, 10)}`);
    if (c.covered.length) fix.push(`Covered controls: ${listed(c.covered)}`);
    if (c.broken_links.length) fix.push(`Broken links: ${listed(c.broken_links)}`);
    if (c.destructive_without_exit.length) fix.push(`Destructive dialogs with no way out: ${listed(c.destructive_without_exit, 3)}`);
    for (const s of c.undisclosed_side_effects) fix.push(`Claims "${clip(s.claims[0], 80)}" after ${clip(s.after, 60)} without saying it is a demo`);
    const missed = c.skipped.filter(s => /beyond --controls-max|click failed|not present/.test(s));
    if (missed.length) review.push(quick ? `Not clicked: ${listed(missed)}` : `Controls the audit could not try (cover them in a journey if they matter): ${listed(missed)}`);
  }
  if (!/^executed/.test(r.axe) && !quick) notRun.push(`axe-core: ${r.axe}`);
}
if (quick) {
  if (!probe?.report || probe.report.status === 'blocked') notRun.push(`Forms: ${clip(probe?.blocker || 'use --serve or a local --url')}`);
  else { fix.push(...probe.report.problems.map(x => clip(x, 260))); review.push(...probe.report.notes.map(x => clip(x, 260)), ...probe.report.forms.map(f => `Tried ${f.form}: ${f.steps.join(', ')}`)); }
  if (sheets.length) look.splice(0, look.length, ...sheets);
}
else if (!hasSpec) notRun.push(`Journeys: no spec at ${spec}, so nothing proves that the main task works`);
else if (!journeys.report || ['blocked', 'usage_error'].includes(journeys.report.status)) notRun.push(`Journeys: ${clip(journeys.blocker)}`);
else {
  const failed = new Map(), logged = new Map(), inert = new Map(), known = new Set((inspection.report?.runs || []).flatMap(v => (v.console_errors || []).map(e => clip(e, 100))));
  const put = (map, key, at) => map.set(key, [...(map.get(key) || []), at]);
  for (const j of journeys.report.journeys) {
    const at = `${j.name} [${j.width}px${j.keyboard ? ', keyboard' : ''}]`, bad = j.steps.find(s => s.status === 'fail');
    if (j.status === 'fail') put(failed, `Journey "${j.name}" failed at step ${bad.n} (${clip(bad.step, 120)}): ${clip(bad.why)}`, { at: `${j.width}px${j.keyboard ? ', keyboard' : ''}`, shot: resolve(journeys.dir, j.screenshot) });
    else if (!['pass', 'passed_earlier'].includes(j.status)) notRun.push(`Journey "${at}": ${j.status}${j.reason ? ', ' + clip(j.reason) : ''}`);
    if (j.undisclosed_side_effects) fix.push(`Journey "${at}" ends on "${clip(j.undisclosed_side_effects.claims[0], 80)}" without saying it is a demo`);
    if (j.note) review.push(`Journey "${at}" ${j.note}`);
    // The same message in many journeys is one problem; what the inspector already listed is not repeated.
    for (const e of j.console_errors || []) if (!known.has(clip(e, 100))) put(logged, clip(e), at);
    for (const step of j.inert_actions || []) put(inert, clip(step, 120), at);
  }
  for (const [what, where] of failed) fix.push(`${what} [${where.map(w => w.at).join(', ')}]. See ${where[0].shot}`);
  for (const [error, where] of logged) fix.push(`Console error in ${where.length} journey run(s), first in "${where[0]}": ${error}`);
  for (const [step, where] of inert) review.push(`Nothing visible changed after ${step} in ${listed(where, 2)}`);
  // Start with the end of the longest journey: usually the main task.
  const done = journeys.report.journeys.filter(j => j.status === 'pass'), main = [...done].sort((a, b) => b.steps.length - a.steps.length)[0];
  if (main) look.push(...done.filter(j => j.name === main.name).map(j => resolve(journeys.dir, j.screenshot)));
  if (done.length) review.push(`The last screen of every journey is in ${journeys.dir}`);
}

const optional = notRun.every(x => x.startsWith('axe-core:'));   // the built-in checks still ran
const blocked = [inspection, journeys, probe].filter(Boolean).some(x => !x.report || x.report.status === 'blocked');
const usage = journeys?.report?.status === 'usage_error';
const nothing = !inspection.report?.executed && !journeys?.report?.executed;
const again = journeys?.report?.status === 'rerun_passed' || auditEarlier;   // a round that left something out never passes
const status = usage ? 'usage_error' : blocked ? 'blocked' : nothing ? 'not_run' : fix.length ? 'fix_needed' : !optional ? 'incomplete' : again ? 'rerun_passed' : 'pass';
const js = journeys?.report?.summary;
const c = inspection.report?.controls;
const auditClean = auditEarlier || !!(c?.executed && !c.inert.length && !c.covered.length && !c.broken_links.length && !c.destructive_without_exit.length && !c.undisclosed_side_effects.length);
const summary = { status, to_fix: fix.length, not_run: notRun.length, journeys: js ? { total: js.journeys, passed: js.passed, passed_earlier: js.passed_earlier, failed: js.failed, not_run: js.not_run } : null };
await writeFile(resolve(out, 'verify.json'), JSON.stringify({ schema_version: '1.0', captured_at: new Date().toISOString(), target, audit_clean: auditClean, ...summary, fix, not_run_details: notRun, review, screenshots: look,
  reports: { inspection: resolve(inspection.dir, 'report.json'), journeys: journeys ? resolve(journeys.dir, 'journeys.json') : null } }, null, 2));

const say = { pass: quick ? 'Nothing was flagged. Look at the pictures: these checks do not judge the design or whether the result is right.' : (notRun.length ? 'Nothing was flagged; axe-core was not available, the built-in checks ran.' : 'All checks ran and nothing was flagged.') + ' Open the screenshots before delivery: these checks do not judge the design.', fix_needed: `${fix.length} thing(s) to fix. ${quick ? 'Fix them together, then run this once more.' : 'Fix them together, then run again with --failed.'}`,
  rerun_passed: 'What failed before now passes. Run once more without --failed before delivery.', incomplete: 'Nothing was flagged, but some checks did not run.',
  blocked: 'A check could not run. This is not a pass.', usage_error: 'The journey spec is not valid.', not_run: 'Nothing was checked.' }[status];
const section = (title, items) => items.length ? [`\n${title}`, ...items.map((x, i) => `${i + 1}. ${x}`)] : [];
console.log([`${status.toUpperCase()}: ${say}`, js ? `Journeys: ${js.passed} passed, ${js.passed_earlier} passed earlier, ${js.failed} failed, ${js.not_run} not run.` : '',
  ...section('TO FIX', fix), ...section('NOT RUN', notRun), ...section('CHECK BY EYE', [...new Set(review)]), ...section('SCREENSHOTS', look), `\nFull reports: ${out}`].filter(Boolean).join('\n'));
process.exitCode = { pass: 0, fix_needed: 1, incomplete: 1, usage_error: 2, blocked: 3, not_run: 4, rerun_passed: 5 }[status];
