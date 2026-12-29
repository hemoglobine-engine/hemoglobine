// Run with Node 18+, Blood 0.0.26 and wasm-ld. Pass a Snake WASM file to stage the entire site.
import {execFileSync} from 'node:child_process';
import {copyFileSync, cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {headline} from './headline.mjs';

const web = fileURLToPath(new URL('.',import.meta.url));
const root = join(web,'../../../..');
const tmp = mkdtempSync(join(tmpdir(),'hemoglobine-wasm-'));
const text = path => readFileSync(path,'utf8');
// A closing script tag in the game document must not terminate the parent script.
const scriptString = file => JSON.stringify(text(join(root,'web',file))).replaceAll('<','\\u003c');
try {
  // Isolate the browser target from the native Metal link flags.
  copyFileSync(join(web,'package.blood'),join(tmp,'package.blood'));
  for (const file of ['render.blood','lettering.blood']) {
    copyFileSync(join(web, file === 'lettering.blood' ? '..' : '.', file),join(tmp,file));
  }
  execFileSync(process.env.BLOOD || 'blood', [
    'build','brand','--target','wasm32-unknown-unknown','--emit','cdylib','--opt','s','-o','logo.wasm'
  ], {cwd:tmp,stdio:'inherit'});
  const bytes = readFileSync(join(tmp,'logo.wasm'));
  const mod = new WebAssembly.Module(bytes);
  if (WebAssembly.Module.imports(mod).length) throw Error('Expected a standalone module');
  const html = text(join(web,'page.html'))
    .replace('__HEADLINE__', () => headline(['write games','in blood'], text(join(web,'../lettering.blood')), text(join(web,'letters.txt'))))
    .replace('__FLOW__', () => text(join(web,'flow.js')).trimEnd())
    .replace('__GAME_FRAME__', () => scriptString('page.html'))
    .replace('__FIRST_PERSON__', () => scriptString('first_person.js'))
    .replace('__WASM__',bytes.toString('base64'));
  writeFileSync(join(web,'..','hemoglobine.html'),html);
  const snake = process.argv[2];
  if (snake) {
    const site = join(root,'out/site');
    const vespers = join(root,'samples/vespers');
    mkdirSync(site,{recursive:true});
    cpSync(join(web,'public'),site,{recursive:true});
    for (const file of ['PirataOne.ttf','OFL-PirataOne.txt']) {
      copyFileSync(join(vespers,'assets/fonts',file),join(site,file));
    }
    for (const [name,path] of [['snake',snake],['vespers',join(vespers,'out/web/game.wasm')]]) {
      const program = new WebAssembly.Module(readFileSync(path));
      if (WebAssembly.Module.imports(program).length) throw Error('Expected a standalone game: '+name);
      mkdirSync(join(site,name),{recursive:true});
      copyFileSync(path,join(site,name,'game.wasm'));
    }
    writeFileSync(join(site,'index.html'),html);
  }
} finally {
  rmSync(tmp,{recursive:true,force:true});
}
