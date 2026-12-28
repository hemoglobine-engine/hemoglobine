#!/usr/bin/env node
// Builds a game for the browser and packs it as a folder that any web server can serve.
//   tools/web.mjs samples/snake                      # writes samples/snake/out/web
//   tools/web.mjs samples/snake --out ../site/snake  # writes another folder
//   tools/web.mjs samples/snake --serve [PORT]       # packs it and shows it at http://localhost:8080
// It needs Node 18+, Blood 0.0.22 ($BLOOD, or blood on the PATH) and wasm-ld (brew install lld).
// `web.json` in the folder of the game holds the name, the title, the description and the files that the game reads.
// The folder `web` of the game is the package that joins the game with the page. Its name is the name of the game with `_web`.
import {execFileSync} from 'node:child_process';
import {cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {basename, dirname, extname, isAbsolute, join, relative, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';

const HOST = fileURLToPath(new URL('../modules/foundation/web/host/', import.meta.url));
const MARK = 'game.json';
const TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.json': 'application/json', '.wasm': 'application/wasm', '.wgsl': 'text/plain; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml'};
const fail = message => { console.error(`web.mjs: error: ${message}`); process.exit(1); };
const escapeHtml = text => text.replace(/[&<>"]/g, sign => `&#${sign.charCodeAt(0)};`);

const [folder, ...rest] = process.argv.slice(2);
if (!folder || folder.startsWith('--')) fail('name the folder of the game, for example tools/web.mjs samples/snake');
const game = resolve(folder);
const valueOf = name => { const at = rest.indexOf(name); return at < 0 ? undefined : rest[at + 1]; };
for (const [i, word] of rest.entries()) if (!['--out', '--serve'].includes(word) && !['--out', '--serve'].includes(rest[i - 1])) fail(`unknown option ${word}`);
if (rest.includes('--out') && !valueOf('--out')) fail('--out needs a folder');
for (const path of ['web.json', 'web/package.blood']) if (!existsSync(join(game, path))) fail(`${folder} has no ${path}`);
const config = JSON.parse(readFileSync(join(game, 'web.json'), 'utf8'));
for (const key of ['name', 'title', 'description']) if (typeof config[key] !== 'string') fail(`web.json has no "${key}"`);
const out = resolve(valueOf('--out') ?? join(game, 'out/web'));
// The old package is removed before a new one is written, so refuse a folder that holds anything else.
if (existsSync(out) && readdirSync(out).length && !existsSync(join(out, MARK))) fail(`${out} holds other files. Name an empty folder`);

function listFiles(path) {
  const full = join(game, path);
  if (isAbsolute(path) || relative(game, full).startsWith('..')) fail(`${path} is not a path inside ${folder}`);
  if (!existsSync(full)) fail(`web.json names ${path}, but it is not there`);
  if (!statSync(full).isDirectory()) return [path];
  return readdirSync(full).filter(name => !name.startsWith('.')).sort().flatMap(name => listFiles(`${path}/${name}`));
}

const files = (config.files ?? []).flatMap(listFiles);
const scratch = mkdtempSync(join(tmpdir(), 'hemoglobine-web-'));
let program;
try {
  const target = join(scratch, 'game.wasm');
  execFileSync(process.env.BLOOD || 'blood', ['build', `${config.name}_web`, '--target', 'wasm32-unknown-unknown', '--emit', 'cdylib', '--opt', '3', '-o', target], {cwd: join(game, 'web'), stdio: ['ignore', 'inherit', 'inherit']});
  program = readFileSync(target);
} catch (error) {
  fail(error.status === undefined ? error.message : 'Blood did not build the game');
} finally {
  rmSync(scratch, {recursive: true, force: true});
}

// A module that calls macOS links here, but the browser could not start it. Name the call now.
const host = readFileSync(join(HOST, 'hemoglobine.js'), 'utf8');
const answered = new Set(host.match(/\bweb_\w+(?=:)/g));
const module = new WebAssembly.Module(program);
const missing = WebAssembly.Module.imports(module).map(({name}) => name).filter(name => !answered.has(name));
if (missing.length) fail(`the game reaches calls that a browser does not have: ${missing.join(', ')}. Use the modules without a window, and web in place of platform`);
const exported = new Set(WebAssembly.Module.exports(module).map(({name}) => name));
for (const name of ['start_game', 'draw_frame', 'memory']) if (!exported.has(name)) fail(`the game does not export ${name}. See docs/guide/web.md`);

rmSync(out, {recursive: true, force: true});
mkdirSync(out, {recursive: true});
writeFileSync(join(out, 'game.wasm'), program);
writeFileSync(join(out, 'hemoglobine.js'), host);
writeFileSync(join(out, MARK), `${JSON.stringify({name: config.name, title: config.title, program: 'game.wasm', files}, null, 2)}\n`);
for (const path of files) {
  mkdirSync(dirname(join(out, path)), {recursive: true});
  cpSync(join(game, path), join(out, path));
}
const words = {
  title: escapeHtml(config.title), description: escapeHtml(config.description), label: escapeHtml(config.label ?? config.title), background: escapeHtml(config.background ?? '#000000'),
  head: (config.head ?? []).join('\n  '),
};
writeFileSync(join(out, 'index.html'), readFileSync(join(HOST, 'page.html'), 'utf8').replace(/\{\{(\w+)\}\}/g, (_, name) => words[name]));
const size = [...['game.wasm', 'hemoglobine.js', 'index.html', MARK], ...files].reduce((sum, path) => sum + statSync(join(out, path)).size, 0);
console.log(`ok: ${relative(process.cwd(), out) || basename(out)}, ${Math.ceil(size / 1024)} KB, wasm ${Math.ceil(program.length / 1024)} KB, ${files.length} files`);

if (rest.includes('--serve')) {
  const port = Number(valueOf('--serve') ?? 8080);
  createServer((request, answer) => {
    const path = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    const file = join(out, path.endsWith('/') ? `${path}index.html` : path);
    if (relative(out, file).startsWith('..') || !existsSync(file) || statSync(file).isDirectory()) { answer.writeHead(404).end(); return; }
    answer.writeHead(200, {'content-type': TYPES[extname(file)] ?? 'application/octet-stream', 'cache-control': 'no-store'}).end(readFileSync(file));
  }).listen(port, '127.0.0.1', () => console.log(`http://localhost:${port}`));
}
