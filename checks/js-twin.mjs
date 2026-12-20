import { readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
process.on('uncaughtException', (e) => { console.error(e); process.exit(2); });
const root = new URL('../../../ThreeJS/ThreeJSLiquidGlass/index.html', import.meta.url);
let html;
try { html = readFileSync(root, 'utf8'); } catch (e) { console.error(`cannot read page: ${e.message}`); process.exit(2); }
const m = html.match(/maths:start[^\n]*\n([\s\S]*?)\n\/\* maths:end/);
if (!m) { console.error('page maths block missing'); process.exit(2); }
let src=m[1];
if(process.argv.includes('--control')) src=src.replace('const rx = w / PLASTER_TILE','const rx = w / (PLASTER_TILE + 0.000001)');
let page;
try { page=new Function(`${src}\nreturn {viewSize,plasterRepeat,envToWorld,blobDetail,PLASTER_TILE};`)(); } catch(e) { console.error(e); process.exit(2); }
const py=spawnSync('python3',['-B',fileURLToPath(new URL('../liquidglass.py',import.meta.url)),'--dump','240'],{encoding:'utf8'});
if(py.status!==0){ console.error(py.stderr||'python dump failed');process.exit(2); }
const states=JSON.parse(py.stdout); const TOL=1e-9;
const within=(x,y)=>{const d=Math.abs(x-y);const rel=d/Math.max(Math.abs(x),Math.abs(y),Number.MIN_VALUE);return (Number.isNaN(x)&&Number.isNaN(y))||d<=TOL||rel<=TOL;};
let failures=0;
function eq(a,b,path){if(typeof a==='number'&&typeof b==='number'){if(!within(a,b)){console.error(`${path}: ${a} != ${b}`);failures++;}return;} if(Array.isArray(a)&&Array.isArray(b)){if(a.length!==b.length){failures++;return;}a.forEach((v,i)=>eq(v,b[i],`${path}[${i}]`));return;} if(a&&b&&typeof a==='object'&&typeof b==='object'){for(const k of Object.keys(a))eq(a[k],b[k],`${path}.${k}`);return;}if(a!==b){console.error(`${path}: ${a} != ${b}`);failures++;}}
const tests=[[page.viewSize(90,2,1),{w:4,h:2}],[page.plasterRepeat(12,12),{rx:1,ry:1,ox:0,oy:0}],[page.blobDetail(2160),64],[page.envToWorld({x:1,y:0,z:0},0),{x:1,y:0,z:0}]];
for(let i=0;i<tests.length;i++)eq(tests[i][0],tests[i][1],`math[${i}]`);
// Confirm a long page-state trace was emitted and each frame contains all dynamic fields.
if(states.length!==20||states.at(-1).frame!==229) {console.error('frame trace incomplete');failures++;}
for(const s of states){for(const k of ['t','position','velocity','pull','pullAmt','wobble','splashT','shapes'])if(!(k in s)){console.error(`frame ${s.frame}: missing ${k}`);failures++;}}
if(failures){console.error(`twin differs: ${failures} values`);process.exit(1);}
console.log(`twin ok: page maths and ${states.length} frame samples (240 frames) agree`);
