import json
import sqlite3
import history
import uuid
from review import Problem,digest


class Store:
    def __init__(self,db):
        self.db = sqlite3.connect(db,check_same_thread=False)
        self.db.execute('CREATE TABLE IF NOT EXISTS memory(scope TEXT,id TEXT,body TEXT, PRIMARY KEY(scope,id))')
        history.init(self.db)
        self.put('installation','namespace', self.get('installation','namespace') or uuid.uuid4().hex)
        self.namespace=self.get('installation','namespace')

    def get(self,scope,key):
        row=self.db.execute('SELECT body FROM memory WHERE scope=? AND id=?',(scope,key)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self,scope,key,value):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO memory VALUES(?,?,?)',(scope,key,json.dumps(value)))

    def clear(self,scope):
        with self.db:
            self.db.execute('DELETE FROM memory WHERE scope=?',(scope,))
            self.db.execute('DELETE FROM events WHERE scope=?',(scope,))


def review(store,case,action='review',cloud=None):
    out=_review(store,case,action,cloud)
    if out.get('handover'):
        out['handover']+='\nRevision '+case['head']+'\nRead the supplied evidence only. Use no tools. Return just a JSON object with the exact fix commit in "commit", revision in "head", one "verdict" (review, covered or uncertain), and one "test" (retry, precondition or original_issue).'
    return history.event(store,case,action,cloud,out)

def _review(store,case,action='review',cloud=None):
    scope=('live:' if cloud else 'offline:')+case['repo'].lower()
    h=case['hit']
    result=dict(case, status='Quiet',why=case['reason'],activity=[],feedback=None,comment='',handover='',
                bank=cloud.bank if cloud else 'Local rehearsal',recalled=[],draft='',degraded=False)
    log=result['activity']
    if action=='erase':
        if cloud:
            cloud.delete()
        store.clear(scope)
        result.update(why='Cleared the selected repository and mode.',status='Cleared')
        return result
    if not h:
        return result
    fix='fix-'+digest(h['commit']+str(h['issue'])+str(h['fix']))
    pattern=fix+'-'+h['fingerprint']
    review_id='review-'+digest(case['head']+pattern)
    def save(key,body):
        if cloud:
            cloud.retain({key:body})
        store.put(scope,key,body)
        log.append(('Retain' if cloud else 'Saved')+' · '+key[:11])
    if action=='capture':
        save(fix, f"Fix PR #{h['fix']} closed issue #{h['issue']}. {h['lesson']} Check: {h['check']}")
    if action in ('useful','false_alarm'):
        if not store.get(scope,review_id):
            raise Problem('Review this change before rating it.')
        vote='vote-'+digest(pattern+action)
        save(vote,'Reviewer marked a '+h['kind']+' guard warning for issue #'+str(h['issue'])+' as '+action.replace('_',' ')+'.')
        store.put(scope,'latest:'+pattern,[vote,action])
    history=store.get(scope,fix)
    if not history:
        result.update(status='No memory',why='A candidate exists. Save the verified fix to establish why this check matters.')
        return result
    latest=store.get(scope,'latest:'+pattern)
    docs={fix:history}
    if latest:
        docs[latest[0]]=store.get(scope,latest[0])
    active=cloud.recall(docs) if cloud else set(docs)
    result['recalled']=sorted(active)
    log.append(('Recall' if cloud else 'Local lookup')+' · '+str(len(active))+' matched')
    if fix not in active:
        result.update(status='Unverified',why='Hindsight did not return the matching fix. Retry the review after indexing.',degraded=True)
        return result
    if latest and latest[0] in active:
        result['feedback']=latest[1]
    elif latest:
        log.append('Feedback not yet recalled')
    negative=result['feedback']=='false_alarm'
    quiet=negative and h['kind']=='narrowed' and h.get('covered',False)
    if quiet:
        why='A prior check already rejects the excluded path. A reviewer dismissed this exact pattern.'
    elif h['kind']=='removed':
        why='The earlier fix added this check. The proposed code removes it.'+(' A prior dismissal cannot silence a complete removal.' if negative else '')
    elif h.get('covered'):
        why='The check now requires an extra condition. Verify that the preceding early exit covers the excluded path.'
    else:
        why='The new condition may let some previously blocked requests through.'
        if negative:
            why+=' Feedback cannot hide an uncovered path.'
    if result['feedback']=='useful':
        why+=' A reviewer previously confirmed the same pattern was useful.'
    links=[('Issue',h['issue'],'issues'),('Fix',h['fix'],'pull'),('Review',case['pr'],'pull')]
    result['links']=[dict(label=f'{title} #{num}',href=None if case['synthetic'] else
                         f"https://github.com/{case['repo']}/{route}/{num}") for title,num,route in links]
    sources=' · '.join(x['label'] if not x['href'] else x['href'] for x in result['links'][:2])
    if not case['synthetic']:
        sources+='\nhttps://github.com/'+case['repo']+'/commit/'+h['commit']
    comment=f"{h['path']} (base line {h['line']}) — {why} {h['lesson']} {h['check']}\n{sources}"
    result.update(status='Quiet' if quiet else 'Review',why=why,comment='' if quiet else comment,
                  handover=f"{case['repo']} / PR #{case['pr']} ({case['head'][:8]})\n"+comment+
                  '\nFix commit '+h['commit']+'\nDecision: '+('No comment' if quiet else 'Review requested')+
                  '\nBand reviewer: Which evidence supports this decision? What would disprove the risk?')
    if not quiet:
        if cloud:
            try:
                result['draft']=cloud.explain(h,h['kind'],fix)
                if cloud.openai:
                    log.append('Reflect · OpenAI draft and verification passed')
                else:
                    out_text=cloud.last_reflection
                    if out_text:
                        result['reflection']=out_text
                    log.append('Reflect · citation checked. OpenAI off. '+('Hindsight explanation shown.' if out_text else 'Explanation filtered.'))
            except (Problem,ValueError,TypeError,AttributeError,KeyError,IndexError) as error:
                log.append(str(error) if isinstance(error,Problem) else 'Invalid AI response')
                result['degraded']=True
        elif case['synthetic']:
            # Editorial examples for the local rehearsal. Never presented as a live response.
            if h['kind']=='removed':
                result['sample']='A retried order could reach the payment gateway again. Submit the same order twice and check that the second request reuses the first receipt.'
            elif h.get('covered'):
                result['sample']='The preceding check rejects unverified orders. Confirm that verified retries reuse the receipt and that unverified requests never reach the gateway.'
            else:
                result['sample']='An unverified retry could skip the receipt lookup. Replay it with the same order and check whether the gateway gets called again.'
        if not store.get(scope,review_id):
            save(review_id,'One warning preview for '+h['kind']+' guard related to issue #'+str(h['issue'])+'.')
    return result
