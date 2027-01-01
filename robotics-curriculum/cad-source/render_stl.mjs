import fs from 'node:fs';
import {createOpenSCAD} from '../../tools/openscad-wasm/node_modules/openscad-wasm/openscad.js';
const parts=fs.readFileSync(new URL('./vex_parts.scad',import.meta.url),'utf8');
let scenes=fs.readFileSync(new URL('./scenes.scad',import.meta.url),'utf8').replace('include <vex_parts.scad>','');
const out=new URL('./stl/',import.meta.url);fs.mkdirSync(out,{recursive:true});
const start=+process.argv[2]||1,end=+process.argv[3]||36;
for(let lesson=start;lesson<=end;lesson++)for(let stage=1;stage<=3;stage++){
 const code=parts+'\n'+scenes.replace('lesson=1; stage=3;',`lesson=${lesson}; stage=${stage};`);
 const scad=await createOpenSCAD({print:()=>{},printErr:()=>{}});const inst=scad.getInstance();inst.FS.writeFile('/input.scad',code);inst.callMain(['/input.scad','-o','/output.stl','--backend=Manifold']);const stl=inst.FS.readFile('/output.stl',{encoding:'utf8'});
 fs.writeFileSync(new URL(`lesson-${String(lesson).padStart(2,'0')}-stage${stage}.stl`,out),stl);
 console.log(lesson,stage,stl.length);
}
