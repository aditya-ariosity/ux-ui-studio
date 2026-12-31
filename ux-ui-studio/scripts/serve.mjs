// A small static server for local previews: this computer only, files of one folder only, never cached.
// Simple preview servers often accept few connections at once and refuse the rest, which looks like missing files.
import { createServer } from 'node:http';
import { createHash } from 'node:crypto';
import { createReadStream, realpathSync, statSync } from 'node:fs';
import { extname, join, resolve, sep } from 'node:path';

const TYPES = { html: 'text/html; charset=utf-8', htm: 'text/html; charset=utf-8', css: 'text/css; charset=utf-8', js: 'text/javascript; charset=utf-8', mjs: 'text/javascript; charset=utf-8', json: 'application/json; charset=utf-8', webmanifest: 'application/manifest+json',
  svg: 'image/svg+xml', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', webp: 'image/webp', avif: 'image/avif', ico: 'image/x-icon', woff2: 'font/woff2', woff: 'font/woff', ttf: 'font/ttf', otf: 'font/otf',
  txt: 'text/plain; charset=utf-8', csv: 'text/csv; charset=utf-8', xml: 'application/xml', pdf: 'application/pdf', mp4: 'video/mp4', webm: 'video/webm', mp3: 'audio/mpeg', wasm: 'application/wasm' };

export async function serve(folder) {
  const root = realpathSync(resolve(folder));
  if (!statSync(root).isDirectory()) throw new Error(`${folder} is not a folder`);
  const server = createServer((req, res) => {
    const refuse = code => { res.writeHead(code, { 'content-type': 'text/plain' }); res.end(String(code)); };
    if (!['GET', 'HEAD'].includes(req.method)) return refuse(405);
    try {
      const url = new URL(req.url, 'http://localhost'); let file = resolve(join(root, decodeURIComponent(url.pathname)));
      if (file !== root && !file.startsWith(root + sep)) return refuse(404);
      let info = statSync(file);
      if (info.isDirectory()) { if (!url.pathname.endsWith('/')) { res.writeHead(301, { location: `${url.pathname}/${url.search}` }); return res.end(); } file = join(file, 'index.html'); info = statSync(file); }
      file = realpathSync(file); if (!file.startsWith(root + sep)) return refuse(404);   // a link may not lead out of the folder
      res.writeHead(200, { 'content-type': TYPES[extname(file).slice(1).toLowerCase()] || 'application/octet-stream', 'content-length': info.size, 'cache-control': 'no-store' });
      if (req.method === 'HEAD') return res.end();
      createReadStream(file).on('error', () => res.destroy()).pipe(res);
    } catch { refuse(404); }
  });
  // The same folder gets the same port, so reruns see the same address; take the next one when it is in use.
  const first = 20000 + parseInt(createHash('sha256').update(root).digest('hex').slice(0, 6), 16) % 20000;
  for (let port = first; ; port++) {
    const free = await new Promise((ok, no) => { server.once('error', e => ['EADDRINUSE', 'EACCES'].includes(e.code) && port < first + 50 ? ok(false) : no(e)); server.listen(port, '127.0.0.1', 511, () => ok(true)); });
    if (free) return { url: `http://127.0.0.1:${port}/`, close: () => { server.closeAllConnections?.(); server.close(); } };
    server.removeAllListeners('error');
  }
}
