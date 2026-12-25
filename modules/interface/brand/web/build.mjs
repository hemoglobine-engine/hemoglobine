// Run with Node 18+, Blood 0.0.22 and wasm-ld. Only hemoglobine.html is deployed.
import {execFileSync} from 'node:child_process';
import {copyFileSync, mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const web = fileURLToPath(new URL('.',import.meta.url));
const tmp = mkdtempSync(join(tmpdir(),'hemoglobine-wasm-'));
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
  const html = readFileSync(join(web,'page.html'),'utf8').replace('__WASM__',bytes.toString('base64'));
  writeFileSync(join(web,'..','hemoglobine.html'),html);
} finally {
  rmSync(tmp,{recursive:true,force:true});
}
