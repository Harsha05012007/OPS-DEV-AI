"""Freeze outputs of the real engine so a synthetic rehearsal works without a server."""
from pathlib import Path
import json
from engine import review,Store
from review import demo
ROOT=Path(__file__).parent
def build():
    cases=demo()
    frames={}
    for name in cases:
        for status in ['empty','capture','review','useful','false_alarm']:
            db=Store(':memory:')
            if status not in ('empty','capture'):
                review(db,cases['removed'],'capture')
            if status in ('useful','false_alarm'):
                review(db,cases[name])
            frame=review(db,cases[name], 'review' if status=='empty' else status)
            frame.pop('history',None)  # Live timeline timestamps do not belong in a static replay.
            frame['bank']='Recorded offline example'
            frame['activity']=['Rehearsal · recorded engine output']
            frames[name+'/'+status]=frame
            db.db.close()
    # No PR contents can be supplied to this static export.
    js=(ROOT/'web/app.js').read_text()
    js=js.split('// Exercise the server in the current authenticated tab')[0]
    js=js[:js.index('const token=')]+js[js.index('let live='):]
    js=js[:js.index('async function call')]+"""
const frames=JSON.parse(document.getElementById('frames').textContent);
let state={saved:false};
try{state=JSON.parse(localStorage.getItem('opsdna-rehearsal-v1'))||state}catch{}
async function call(action){
  if(action==='init')return {ready:false,public:false};
  if(action==='erase')state={saved:false};
  if(action==='capture')state.saved=true;
  if(['false_alarm','useful'].includes(action))state[active]=action;
  try{localStorage.setItem('opsdna-rehearsal-v1',JSON.stringify(state))}catch{}
  const key=state.saved?(state[active]||'review'):'empty';
  return frames[active+'/'+key];
}
"""+js[js.index('function historyPanel'):]
    js=js.replace("live?'Cloud mode':'Local rehearsal'","'Offline replay'").replace("put('source',live?'Hindsight':'Local')","put('source','Recorded')").replace('Synthetic case','Recorded synthetic case')
    source=(ROOT/'web/index.html').read_text()
    for id in ['github','timeline','bandPanel']:
        at=source.index('<section id="'+id+'"')
        source=source[:at]+source[source.index('</section>',at)+10:]
    source=source.replace('<button id="diagnose" disabled>Run dashboard checks</button>','')
    source=source.replace('<button id="toggle"', '<button hidden id="toggle"').replace(
        'Compare a proposed change with the reason for the original fix.',
        'Interactive rehearsal using recorded Git results. No live APIs or GitHub posts.')
    source=source.replace('<link rel="stylesheet" href="/style.css"><script defer src="/app.js"></script>',
        '<style>'+(ROOT/'web/style.css').read_text()+'</style>')
    source=source.replace('</body>','<script id="frames" type="application/json">'+json.dumps(frames).replace('<','\\u003c')+'</script><script>'+js+'</script></body>')
    (ROOT/'OpsDNA-Rehearsal.html').write_text(source)
if __name__=='__main__':
    build()
