/* Run the shipped dashboard script against the actual Python request handler.
   The transport, DOM, clipboard, prompts, and remote services are simulated. */
'use strict';
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const path=require('node:path');
const child=spawn('python3',['-u',path.join(__dirname,'desk_transport.py')],{stdio:['pipe','pipe','inherit']});
const lines=createInterface({input:child.stdout})[Symbol.asyncIterator]();
const next=async()=>{const line=await lines.next();assert.equal(line.done,false,'Python handler stopped');return JSON.parse(line.value)};
const config={};
const session={};
let pending=0,requests=0,calls=[],clipboard='',confirmValue=true,promptValue=null;
const origin='http://127.0.0.1:4521';
async function http(url,opts={}){
  const body=opts.body||'';
  const headers={Host:'127.0.0.1:4521',Origin:origin,'Content-Length':Buffer.byteLength(body),...opts.headers};
  const request=[(opts.method||'GET')+' '+url+' HTTP/1.1',...Object.entries(headers).map(([k,v])=>k+': '+v),'',body].join('\r\n');
  requests++;
  child.stdin.write(JSON.stringify({request,...config})+'\n');
  const res=await next();calls=res.calls;
  return res;
}
async function fetch(url,opts){
  pending++;
  try{
    const r=await http(url,opts);
    return {ok:r.status===200,json:async()=>JSON.parse(r.body)};
  }finally{pending--}
}
async function settle(){
  for(let i=0;i<500;i++){
    await new Promise(resolve=>setTimeout(resolve,3));
    if(pending===0)return;
  }
  throw Error('Dashboard request did not settle');
}
function dom(html,script,hash){
  const el=()=>({style:{},dataset:{},classList:{toggle(k,v){this[k]=v}},children:[],textContent:'',disabled:false,
    append(n){this.children.push(n)},replaceChildren(){this.children=[]},showModal(){this.open=true},close(){this.open=false}});
  const fields={},cases={},grid=el(),buttons=[];
  for(const [tag] of html.matchAll(/<[a-z0-9]+\b[^>]*>/gi)){
    const id=tag.match(/\bid="([^"]+)"/)?.[1],name=tag.match(/\bdata-case="([^"]+)"/)?.[1];
    const item=el();
    item.hidden=/\bhidden\b/.test(tag);
    item.disabled=/\bdisabled\b/.test(tag);
    if(id)fields[id]=item;
    if(name){item.dataset.case=name;cases[name]=item}
    if(tag.startsWith('<button'))buttons.push(item);
  }
  const document={getElementById:id=>fields[id],querySelectorAll:s=>s==='[data-case]'?Object.values(cases):buttons,
    querySelector:s=>s==='.grid'?grid:null,createElement:el};
  const location={hash};
  require('node:vm').runInNewContext(script,{document,location,history:{replaceState(){location.hash=''}},
    sessionStorage:{getItem:k=>session[k],setItem:(k,v)=>session[k]=v},fetch,
    navigator:{clipboard:{writeText:async t=>{clipboard=t}}},confirm:()=>confirmValue,prompt:()=>promptValue});
  return {fields,cases,grid,location};
}
(async()=>{
  const {token}=await next();
  const page=await http('/'),js=await http('/app.js'),css=await http('/style.css');
  for(const r of [page,js,css]){
    assert.equal(r.status,200);assert.match(r.head,/Cache-Control: no-store/i);assert.ok(!r.body.includes(token));
  }
  assert.match(page.body,/src="\/app.js"/);assert.match(css.head,/text\/css/);assert.match(js.head,/text\/javascript/);
  const load=async hash=>{const w=dom(page.body,js.body,hash);await settle();return w};
  let w=await load('');
  assert.match(w.fields.notice.textContent,/private link/);
  assert.ok(w.grid.hidden,'Missing sessions must hide the placeholder review');
  assert.equal(w.fields.clear.disabled,true);
  w=await load('#'+token);
  const click=async name=>{
    const b=w.fields[name]||w.cases[name];
    assert.ok(b&&!b.disabled&&!b.hidden,'Button unavailable: '+name);
    await b.onclick();await settle();
  };
  const decision=d=>{assert.equal(w.grid.hidden,false,w.fields.notice.textContent);assert.equal(w.fields.decision.textContent,d)};
  assert.equal(w.fields.unverified.textContent,2);
  assert.equal(w.fields.original.textContent,1);
  decision('No memory');assert.equal(w.location.hash,'');assert.equal(session.desk,token);
  console.log('PASS  Assets, private session, and initial dashboard');
  await click('diagnose');assert.equal(w.fields.testStatus.textContent,'Local checks incomplete');
  await click('capture');decision('Review');assert.match(w.fields.comment.textContent,/Issue #41.*Fix #52/);
  assert.equal(w.fields.preview.hidden,false);assert.equal(w.fields.trail.children.length,4);
  await click('diagnose');assert.equal(w.fields.testStatus.textContent,'Local checks passed');
  await click('handoff');assert.equal(w.fields.brief.open,true);await click('copy');await click('close');
  assert.match(clipboard,/Fix commit [a-f0-9]{40}/);assert.match(clipboard,/Band reviewer/);
  assert.ok(!clipboard.includes(token));assert.equal(w.fields.brief.open,false);
  await click('handoff');
  const response={commit:clipboard.match(/Fix commit (\w+)/)[1],head:clipboard.match(/Revision (\w+)/)[1],verdict:'review',test:'retry'};
  w.fields.reply.value=JSON.stringify({...response,head:'bad'});
  await click('import');assert.match(w.fields.bandstatus.textContent,/must match/);
  w.fields.reply.value=JSON.stringify(response);
  await click('import');assert.match(w.fields.bandstatus.textContent,/Saved/);
  assert.match(w.fields.events.children[0].textContent,/band import/);
  await click('close');
  console.log('PASS  Evidence, one preview, handover, and clipboard');
  await click('narrowed');decision('Review');await click('no');decision('Quiet');assert.equal(w.fields.preview.hidden,true);
  w=await load('');decision('Review');await click('narrowed');decision('Quiet');
  await click('undo');decision('Review');await click('unsafe');await click('no');decision('Review');
  await click('removed');await click('no');decision('Review');
  for(const name of ['moved','unknown']){
    await click(name);decision('Quiet');assert.equal(w.fields.handoff.disabled,true);assert.equal(w.fields.preview.hidden,true);
  }
  console.log('PASS  Feedback, reload, undo, uncovered path, removal, moved and missing evidence');
  await click('removed');config.ready=false;await click('toggle');assert.match(w.fields.notice.textContent,/HINDSIGHT_API_KEY/);
  config.ready=true;confirmValue=false;await click('toggle');assert.equal(w.fields.mode.textContent,'Local rehearsal');
  confirmValue=true;await click('toggle');decision('No memory');await click('capture');decision('Review');
  assert.match(w.fields.activity.textContent,/Reflect/);assert.match(w.fields.ai.textContent,/Hindsight explanation/);
  await click('narrowed');await click('no');decision('Quiet');await click('removed');decision('Review');
  await click('diagnose');
  assert.equal(w.fields.testStatus.textContent,'Cloud checks passed');
  assert.match(w.fields.testReport.textContent,/OpenAI off/);
  assert.ok(!calls.includes('OpenAI'));
  console.log('PASS  Cloud opt-in, bank separation, memory-only mode and feedback (mock service)');
  config.outage=true;await click('run');assert.match(w.fields.notice.textContent,/Simulated connection failure/);
  assert.equal(w.grid.hidden,true);assert.equal(w.fields.clear.disabled,true);
  config.outage=false;await click('run');decision('Review');
  config.openai=true;await click('run');decision('Review');
  assert.equal(calls.filter(x=>x==='OpenAI').length,2);assert.match(w.fields.ai.textContent,/OpenAI review/);
  await click('diagnose');assert.match(w.fields.testReport.textContent,/OpenAI draft verified/);
  config.reject=true;await click('diagnose');assert.equal(w.fields.testStatus.textContent,'Cloud checks incomplete');
  await click('run');decision('Review');assert.equal(w.fields.ai.hidden,true);
  assert.match(w.fields.notice.textContent,/incomplete/);assert.equal(w.fields.details.open,true);
  console.log('PASS  Outage recovery, model verification and rejected drafts (mock services)');
  const prev=requests;
  promptValue='typo';await click('clear');assert.equal(requests,prev);
  promptValue='demo/checkout';await click('clear');decision('Cleared');
  await click('toggle');decision('Review');await click('clear');decision('Cleared');await click('run');decision('No memory');
  console.log('PASS  Deletion confirmation and scope in temporary database');
  w.fields.prurl.value='https://github.com/checkout/shop/pull/81';
  await click('loadpr');decision('No memory');await click('capture');decision('Review');
  assert.match(w.fields.comment.textContent,/github\.com\/checkout\/shop/);
  assert.equal(w.fields.simulation.hidden,true);
  assert.equal(w.fields.fixes.textContent,1);
  assert.equal(w.fields.votes.textContent,0);
  await click('yes');assert.equal(w.fields.votes.textContent,1);
  w.fields.prurl.value='https://invalid.example/pull/81';
  await click('loadpr');assert.match(w.fields.notice.textContent,/Import failed/);decision('Review');
  console.log('PASS  Band reply checks, timeline, public PR import and failed reload (fixtures)');
  console.log('Completed '+requests+' in-memory HTTP requests.');
})().catch(err=>{console.error(err);process.exitCode=1}).finally(()=>child.stdin.end());
