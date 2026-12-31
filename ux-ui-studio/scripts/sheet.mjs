#!/usr/bin/env node
// Turns the tall screenshots of inspect.mjs into two readable pictures: the phone page as screens side by side, and the
// top of the desktop page with the rest beside it. A tall page shown whole is shrunk until nothing can be judged.
//   node sheet.mjs --out <inspection-dir> [--module-root dir] [--executable path]
import { createRequire } from 'node:module';
import { existsSync } from 'node:fs';
import { readFile, readdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';

const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(name); return i < 0 ? fallback : args[i + 1]; };
const out = resolve(option('--out', '.')), sheets = [];
const shots = (existsSync(out) ? await readdir(out) : []).filter(f => /^\d+-default\.png$/.test(f)).sort((a, b) => parseInt(a) - parseInt(b)).filter((f, i, all) => i === 0 || i === all.length - 1);
try {
  const require = createRequire(import.meta.url);
  const roots = [process.cwd(), ...args.flatMap((a, i) => a === '--module-root' ? [args[i + 1]] : []), process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES].filter(Boolean);
  const { chromium } = (() => { try { return require('playwright'); } catch { return require(require.resolve('playwright', { paths: roots })); } })();
  const launch = { args: args.filter(a => a.startsWith('--browser-arg=')).map(a => a.slice(14)) };
  if (option('--executable')) launch.executablePath = option('--executable');
  const browser = await chromium.launch(launch);
  try {
    for (const shot of shots) {
      const png = await readFile(resolve(out, shot)), width = png.readUInt32BE(16), height = png.readUInt32BE(20), phone = width < 600;
      const step = phone ? 860 : 1100, columns = Math.min(phone ? 6 : 3, Math.ceil(height / step)), scale = phone ? 0.7 : 0.54, gap = 8;
      const page = await browser.newPage({ viewport: { width: Math.ceil(columns * (width * scale + gap)), height: Math.ceil(step * scale) } });
      const cell = i => `<div style="flex:none;width:${width * scale}px;height:${step * scale}px;background:url(data:image/png;base64,${png.toString('base64')}) 0 ${-i * step * scale}px/${width * scale}px auto no-repeat"></div>`;
      await page.setContent(`<body style="margin:0;display:flex;gap:${gap}px;background:#888">${Array.from({ length: columns }, (_, i) => cell(i)).join('')}`);
      const name = `sheet-${width}.png`; await page.screenshot({ path: resolve(out, name) }); await page.close();
      sheets.push(name);
    }
  } finally { await browser.close(); }
} catch (error) { console.error(String(error.message || error).split('\n')[0]); process.exitCode = 3; }
await writeFile(resolve(out, 'sheets.json'), JSON.stringify({ captured_at: new Date().toISOString(), sheets }));
