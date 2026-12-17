"""Store decisions locally. Never persist raw source, provider prompts or PR text."""
import datetime
import json
from review import Problem,digest

def init(db):
    db.execute('CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,scope TEXT,at TEXT,kind TEXT,body TEXT)')
    db.execute('CREATE INDEX IF NOT EXISTS scope_events ON events(scope,id)')

def record(store,scope,kind,data):
    with store.db:
        store.db.execute('INSERT INTO events(scope,at,kind,body) VALUES(?,?,?,?)',(
            scope,datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),kind,json.dumps(data)))
        store.db.execute('DELETE FROM events WHERE scope=? AND id NOT IN (SELECT id FROM events WHERE scope=? ORDER BY id DESC LIMIT 200)',(scope,scope))

def summary(store,scope):
    rows=[dict(at=t,action=a,**json.loads(b)) for t,a,b in store.db.execute('SELECT at,kind,body FROM events WHERE scope=? ORDER BY id DESC',(scope,))]
    counts=dict(store.db.execute("SELECT substr(id,1,instr(id,'-')-1),count(*) FROM memory WHERE scope=? GROUP BY 1",(scope,)))
    return dict(eventsCount=len(rows),fixes=counts.get('fix',0),previews=counts.get('review',0),
        votes=counts.get('latest:fix',0),quiet=sum(r.get('suppressed',False) for r in rows),events=rows[:20])

def event(store,case,action,cloud,out):
    scope=('live:' if cloud else 'offline:')+case['repo'].lower()
    if action!='erase':
        record(store,scope,action,dict(pr=case['pr'],revision=case['head'][:10],status=out['status'],
              suppressed=out['status']=='Quiet' and out['feedback']=='false_alarm',
              matched=len(out['recalled']),feedback=out['feedback'],degraded=out['degraded']))
    out['history']=summary(store,scope)
    return out

def band_result(store,case,live,payload):
    h=case.get('hit')
    if not h or not isinstance(payload,dict): raise Problem('Load a reviewed change first.')
    scope=('live:' if live else 'offline:')+case['repo'].lower()
    key='fix-'+digest(h['commit']+str(h['issue'])+str(h['fix']))
    preview='review-'+digest(case['head']+key+'-'+h['fingerprint'])
    if not store.get(scope,preview):raise Problem('Review this change before importing a reply.')
    if set(payload)!={'commit','head','verdict','test'} or payload['commit']!=h['commit'] or payload['head']!=case['head']:
        raise Problem('The reply must match this fix and the reviewed revision.')
    if payload['verdict'] not in ('review','covered','uncertain') or payload['test'] not in ('retry','precondition','original_issue'):
        raise Problem('Unexpected Band verdict or test.')
    record(store,scope,'band_import',dict(pr=case['pr'],revision=case['head'][:10],status=payload['verdict'],test=payload['test']))
    return summary(store,scope)
