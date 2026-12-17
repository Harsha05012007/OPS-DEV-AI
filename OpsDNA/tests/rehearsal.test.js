const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const html = fs.readFileSync(path.join(__dirname,'../OpsDNA-Rehearsal.html'),'utf8');
const code = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const values={};
function create(){
  const el=()=>({style:{},dataset:{},classList:{toggle(){}},append(){},replaceChildren(){},showModal(){this.open=true},close(){this.open=false}});
  const fields=Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],el()]));
  fields.frames.textContent=html.match(/application\/json">([\s\S]*?)<\/script>/)[1];
  const cases=Object.fromEntries([...html.matchAll(/data-case="([^"]+)"/g)].map(m=>[m[1],{...el(),dataset:{case:m[1]}}]));
  const document={getElementById:id=>fields[id],querySelectorAll:s=>s==='[data-case]'?Object.values(cases):[],querySelector:el,createElement:el};
  vm.runInNewContext(code,{document,localStorage:{getItem:k=>values[k],setItem:(k,v)=>values[k]=v},prompt:()=> 'demo/checkout'});
  return {fields,cases};
}
const tick=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
  let {fields:f,cases:c}=create();
  await tick();
  assert.equal(f.decision.textContent,'No memory');
  await f.capture.onclick();await tick();
  assert.equal(f.decision.textContent,'Review');
  f.handoff.onclick();
  assert.match(f.text.value,/Issue #41/);
  c.narrowed.onclick();await tick();
  await f.no.onclick();await tick();
  assert.equal(f.decision.textContent,'Quiet');
  ({fields:f,cases:c}=create());await tick();
  assert.equal(f.decision.textContent,'Review');
  c.narrowed.onclick();await tick();assert.equal(f.decision.textContent,'Quiet');
  await f.undo.onclick();await tick();assert.equal(f.decision.textContent,'Review');
  c.moved.onclick();await tick();assert.equal(f.decision.textContent,'Quiet');
  c.unknown.onclick();await tick();assert.equal(f.decision.textContent,'Quiet');
  f.clear.onclick();await tick();c.removed.onclick();await tick();
  assert.equal(f.decision.textContent,'No memory');
  console.log('Rehearsal interaction checks passed (simulated DOM).');
})().catch(err=>{console.error(err);process.exitCode=1});
