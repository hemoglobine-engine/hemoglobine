// A single-file local build, using the very same engine program as out/web.
import {readFileSync, writeFileSync} from 'node:fs'
import {gzipSync} from 'node:zlib'
const out = new URL('./out/', import.meta.url)
const html = readFileSync(new URL('web/index.html', out), 'utf8')
const wasm = readFileSync(new URL('web/game.wasm', out))
const mod = new WebAssembly.Module(wasm)
if (WebAssembly.Module.imports(mod).length) throw Error('Expected a standalone Blood program')
const zip = data => gzipSync(data, {level: 9})
const program = zip(wasm)
const load = "fetch('game.wasm')"
if (!html.includes(load)) throw Error('Cannot find the web loader')
const embedded = html.replace(load, `new Response(new Blob([Uint8Array.from(atob('${program.toString('base64')}'), c => c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('gzip')), {headers:{'Content-Type':'application/wasm'}})`)
writeFileSync(new URL('Vespers.html', out), embedded)
console.log('WASM', wasm.length, 'bytes, gzip', program.length, 'bytes')
console.log('Web page and game with gzip', zip(html).length + program.length, 'bytes')
console.log('Standalone Vespers.html', Buffer.byteLength(embedded), 'bytes')
