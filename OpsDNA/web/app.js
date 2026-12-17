'use strict';
const $=id=>document.getElementById(id);
const put=(id,s)=>{$(id).textContent=s};
const token=location.hash.slice(1)||sessionStorage.getItem('desk');
if(token)sessionStorage.setItem('desk',token);
history.replaceState(null,'','/');
let live=false,active='removed',ready=false,current=null,busy=false,snapshot='';
function note(message){$('notice').hidden=!message;put('notice',message)}
async function call(action,confirm='',which=active){
  const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Session':token||''},
    body:JSON.stringify({action,case:which,live,confirm,snapshot})});
  const data=await r.json();
  if(!r.ok)throw Error(data.error||'Review unavailable');
  return data;
}
function historyPanel(h){
  if(!h||!$('timeline'))return;
  for(const k of ['fixes','previews','votes'])put(k,h[k]);
  put('learned',h.quiet+' of the last '+h.eventsCount+' recorded events stayed quiet after feedback.');
  $('events').replaceChildren();
  for(const event of h.events){
    const line=document.createElement('div');
    line.textContent='#'+event.pr+' / '+event.action.replaceAll('_',' ')+' / '+event.status+(event.test?' / '+event.test:'')+(event.degraded?' (incomplete)':'');
    const time=document.createElement('small');time.textContent=new Date(event.at).toLocaleString();
    line.append(time);$('events').append(line);
  }
}
function render(r){
  if(active==='public')snapshot=r.repo+'#'+r.pr+'@'+r.head;
  historyPanel(r.history);
  current=r;
  $('simulation').hidden=!r.replay;
  if(r.replay){
    for(const key of ['original','verified','unverified'])put(key,r.replay[key]);
    put('outcome', r.replay.unverified===2?'An unverified retry reaches the gateway twice.':
      r.replay.unverified===0?'Unverified orders stop before the gateway. Verified retries reuse the receipt.':
      'The retried order reuses the existing receipt.');
  }
  put('repo',r.repo.toUpperCase());
  put('pr','PULL REQUEST #'+r.pr+'  /  '+r.head.slice(0,7));
  put('kind',r.synthetic?'Synthetic history':'GitHub snapshot');
  put('name',r.path);
  put('source',live?'Hindsight':'Local');
  $('diff').replaceChildren();
  for(const line of r.diff.split('\n').slice(2)){
    const el=document.createElement('span');
    el.textContent=line;el.className=({'-':'minus','+':'plus','@':'meta'})[line[0]]||'';
    $('diff').append(el);
  }
  put('before',r.hit?'An early exit changed. Its purpose is unknown.':'No verified reason to flag this change.');
  put('decision',r.status);$('decision').className=r.status==='Review'?'warn':'';
  put('why',r.why);
  $('preview').hidden=!r.comment;$('suppressed').hidden=!(r.status==='Quiet'&&r.feedback==='false_alarm');
  put('comment',r.comment);put('feedback',r.feedback?'Last vote · '+r.feedback.replace('_',' '):'');
  $('ai').hidden=!(r.draft||r.sample||r.reflection);
  put('ai',r.draft?'OpenAI review · '+r.draft:r.reflection?'Hindsight explanation · '+r.reflection:r.sample?'Sample explanation · '+r.sample:'');
  put('lessonTitle',!r.hit?'No linked finding':r.links?'Recalled fix':'Candidate fix');
  put('lesson',r.hit?r.hit.lesson:'The review needs both a supported change and a verified issue-to-fix link.');
  $('trail').replaceChildren();
  if(r.hit){
    const hub='https://github.com/'+r.repo;
    const items=r.links||[{label:'Issue #'+r.hit.issue,href:r.synthetic?null:hub+'/issues/'+r.hit.issue},{label:'Fix #'+r.hit.fix,href:r.synthetic?null:hub+'/pull/'+r.hit.fix}];
    for(const item of [...items,{label:'Commit '+r.hit.commit.slice(0,10),href:r.synthetic?null:hub+'/commit/'+r.hit.commit}]){
      const el=document.createElement(item.href?'a':'div');el.textContent=item.label;
      if(item.href){el.href=item.href;el.target='_blank';el.rel='noopener noreferrer'}
      $('trail').append(el);
    }
  }
  $('capture').hidden=!r.hit||!!r.links;
  $('verify').hidden=$('capture').hidden;
  put('bank',r.bank);
  put('activity',[...r.activity,...r.recalled].join('\n')||'No matching memory used.');
  put('check',r.handover?r.hit.check:'Save a linked fix to prepare a review brief for Band AI Desktop.');
  put('foot',(r.synthetic?'Synthetic case':'Public repository')+' · No GitHub writes');
  if(r.degraded){$('details').open=true;note('Live check incomplete. See memory activity for details.')}
}
async function run(action='review',confirmation=''){
  if(busy)return;
  busy=true;current=null;
  if($('diagnostics'))$('diagnostics').hidden=true;
  const buttons=[...document.querySelectorAll('button')];
  buttons.forEach(b=>b.disabled=true);
  document.querySelectorAll('[data-case]').forEach(b=>b.classList.toggle('active',b.dataset.case===active));
  put('mode',live?'Cloud mode':'Local rehearsal');
  put('toggle',live?'Go offline':'Connect cloud');
  document.querySelector('.grid').hidden=true;
  document.querySelector('.grid').style.display='none';
  note(live?'Checking Hindsight and review evidence…':'Reading Git history…');
  try{
    const r=await call(action,confirmation);
    note('');render(r);
    document.querySelector('.grid').hidden=false;document.querySelector('.grid').style.display='';
  }catch(e){note(e.message)}
  finally{
    buttons.forEach(b=>b.disabled=false);
    $('handoff').disabled=!current?.handover;$('clear').disabled=!current;
    busy=false;
  }
}
document.querySelectorAll('[data-case]').forEach(b=>b.onclick=()=>{active=b.dataset.case;run()});
$('toggle').onclick=async()=>{
  if(!live){
    let setup;
    try{setup=await call('init')}catch(e){note(e.message);return}
    if(!setup.ready){note('Set HINDSIGHT_API_KEY in .env and reconnect. OpenAI is optional.');return}
    const services=setup.openai?'Hindsight Cloud and OpenAI':'Hindsight Cloud only (OpenAI off)';
    if(!confirm('Use '+services+'? Reviews can consume credits and store fix summaries, reference numbers and feedback. No raw source is sent.'))return;
  }
  live=!live;run();
};
$('run').onclick=()=>run();
$('capture').onclick=()=>run('capture');
$('yes').onclick=$('undo').onclick=()=>run('useful');
$('no').onclick=()=>run('false_alarm');
$('clear').onclick=()=>{
  if(!current||busy)return;
  const repo=current.repo;
  if(prompt('Permanently delete '+(live?'the dedicated Hindsight bank and local live history':'local rehearsal history')+'? Type '+repo+' to confirm.')===repo)run('erase',repo);
};
$('handoff').onclick=()=>{if($('reply')){$('reply').value='';put('bandstatus','')};$('text').value=current.handover;put('copy','Copy brief');$('brief').showModal()};
$('close').onclick=()=>$('brief').close();
$('copy').onclick=async()=>{try{await navigator.clipboard.writeText($('text').value);put('copy','Copied')}catch{$('text').select();put('copy','Press ⌘C or Ctrl+C')}};
async function initializeDesk(){
  // No actions are safe until this tab has an authenticated session.
  document.querySelectorAll('button').forEach(b=>b.disabled=true);
  const grid=document.querySelector('.grid');
  grid.hidden=true;grid.style.display='none';
  try{
    const data=await call('init');
    if($('github')&&data.release!==2)throw Error('The previous server is still running. Restart OpsDNA to use the new review desk.');
    ready=data.ready;$('public').hidden=!data.public;
    active=data.public?'public':'removed';
    await run();
  }catch(e){
    note(e.message+' If this tab has no session, use the private link printed in Terminal. Keep that link private.');
  }
}
initializeDesk();


// Exercise the server in the current authenticated tab without submitting a vote,
// capturing a fix or deleting a bank. Review can save a deduplicated preview.
if($('diagnose'))$('diagnose').onclick=async()=>{
  if(busy)return;
  if(live&&!confirm('Run three synthetic reviews in cloud mode? One may use provider credits and save a preview. No votes, deletions or GitHub posts.'))return;
  const buttons=[...document.querySelectorAll('button')];
  const states=buttons.map(b=>b.disabled);
  busy=true;buttons.forEach(b=>b.disabled=true);
  const report=[];
  const mode=live?'Cloud':'Local';
  const line=text=>{report.push(text);put('testReport',report.join('\n'))};
  const check=(value,why)=>{if(!value)throw Error(why)};
  $('diagnostics').hidden=false;
  put('testStatus',mode+' checks running…');
  put('testReport','');
  try{
    const info=await call('init');
    check(!live||info.ready,'Hindsight configuration unavailable.');
    line('Session accepted.');
    for(const name of ['moved','unknown']){
      const r=await call('review','',name);
      check(r.synthetic&&r.status==='Quiet'&&!r.comment&&!r.degraded,'Unexpected result for '+name+'.');
      line((name==='moved'?'Moved guard':'Missing evidence')+' stayed quiet.');
    }
    const r=await call('review','','removed');
    if(r.status==='No memory'){
      line('Select Removed check, verify the candidate fix and save it before running the full check.');
      put('testStatus',mode+' checks incomplete');
      return;
    }
    check(r.synthetic&&r.status==='Review'&&r.comment.includes('Issue #41')&&r.comment.includes('Fix #52'),'Expected an evidence-backed preview for the removed guard.');
    check(r.handover&&r.handover.includes(r.hit.commit),'Missing handover evidence.');
    line('Removal flagged. Issue #41, fix #52 and the introducing commit are linked.');
    if(live){
      check(r.recalled.some(id=>id.startsWith('fix-')),'Hindsight did not return a matching fix.');
      check(!r.degraded&&r.activity.some(row=>row.startsWith('Reflect ·')), 'Reflection or drafting did not complete. Review Memory activity.');
      check(!info.openai||r.draft,'OpenAI verification unavailable.');
      line('Hindsight recall and reflection passed. '+(info.openai?'OpenAI draft verified.':'OpenAI off.'));
    }else line('Local mode only. Use Connect cloud to check Hindsight.');
    put('testStatus',mode+' checks passed');
  }catch(e){
    put('testStatus',mode+' checks incomplete');line(e.message);
  }finally{
    buttons.forEach((b,i)=>b.disabled=states[i]);
    busy=false;
  }
};

function saveLocal(name,body,type){
  const file=URL.createObjectURL(new Blob([body],{type}));
  const link=document.createElement('a');link.href=file;link.download=name;link.click();
  setTimeout(()=>URL.revokeObjectURL(file),3000);
}
async function extra(action,payload){
  const reply=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Session':token||''},
    body:JSON.stringify({action,case:active,live,snapshot,...payload})});
  const out=await reply.json();
  if(!reply.ok)throw Error(out.error||'The operation did not complete.');
  return out;
}
if($('github')){
  $('example').onclick=()=>{$('prurl').value='https://github.com/pallets/flask/pull/6013';$('prurl').focus()};
  $('loadpr').onclick=async()=>{
    if(busy)return;
    busy=true;const buttons=[...document.querySelectorAll('button')],states=buttons.map(b=>b.disabled);
    buttons.forEach(b=>b.disabled=true);
    note('Reading public GitHub history. This can take a minute.');
    let result;
    try{result=await extra('load_pr',{url:$('prurl').value.trim()})}
    catch(e){note('Import failed. '+e.message+' The previous review is unchanged.')}
    finally{buttons.forEach((b,i)=>b.disabled=states[i]);busy=false}
    if(!result)return;
    active='public';$('public').hidden=false;
    put('public',result.repo+' #'+result.pr);
    $('loadinfo').hidden=false;
    put('loadinfo','GitHub snapshot '+result.head.slice(0,8)+' / '+result.scanned.length+' Python file(s) inspected. Refresh with Inspect PR.');
    await run();
  };
  $('export').onclick=()=>saveLocal('opsdna-history.json',JSON.stringify({repo:current.repo,mode:live?'cloud':'local',...current.history},null,2),'application/json');
  $('packet').onclick=()=>saveLocal('opsdna-review.txt',current.handover,'text/plain');
  $('import').onclick=async()=>{
    $('import').disabled=true;
    try{
      const reply=JSON.parse($('reply').value.trim().replace(/^\x60{3}(?:json)?\s*/i,'').replace(/\s*\x60{3}$/,''));
      const result=await extra('band',{reply});
      current.history=result.history;historyPanel(result.history);
      put('bandstatus','Saved as an unverified reviewer suggestion. Your vote still controls feedback.');
    }catch(e){put('bandstatus',e instanceof SyntaxError?'Paste the JSON object from the reviewer.':e.message)}
    finally{$('import').disabled=false}
  };
}
