"""Read-only GitHub snapshots. Never import, execute, or check out PR code."""
import base64
import difflib
import re
from urllib.parse import quote
from integrations import request
from review import changes,guards,Problem

LINK=re.compile(r'https://github\.com/([A-Za-z0-9-]+/[a-zA-Z0-9_][a-zA-Z0-9_.-]*)/pull/([1-9][0-9]{0,8})(?:/files)?/?')
def sha(value):
    if not isinstance(value,str) or not re.fullmatch('[a-f0-9]{40}',value):
        raise Problem('Invalid GitHub commit ID.')
    return value

def redact(text):
    text=re.sub(r'(?i)(?:hsk_|gsk_|gh[pousr]_|github_pat_|sk-|AKIA)[a-z0-9_.-]{8,}','[redacted]',text)
    text=re.sub(r'(?im)^.*(?:password|secret|token|api[_-]?key|authorization|PRIVATE KEY).*$','[sensitive line hidden]',text)
    return text

def public_pr(url,send=request):
    m=LINK.fullmatch(url.strip()) if isinstance(url,str) else None
    if not m: raise Problem('Use a public pull request URL such as https://github.com/pallets/flask/pull/6013')
    repo,num=m.groups()
    if repo.lower()=='demo/checkout': raise Problem('This name is reserved for the local fixture.')
    calls=0
    def get(route):
        nonlocal calls
        calls+=1
        if calls>44: raise Problem('Review request limit reached. Try a smaller diff or use the local Git option.')
        return send('GitHub',repo+route)
    info=get('')
    if info.get('private') is not False or info['full_name'].lower()!=repo.lower():
        raise Problem('Only public repositories with a matching canonical name are allowed.')
    pr='/pulls/'+num
    snapshot=get(pr)
    start=sha(snapshot['base']['sha'])
    head=sha(snapshot['head']['sha'])
    if snapshot['changed_files']>100: raise Problem('This review supports at most 100 changed files.')
    files=get(pr+'/files?per_page=100')
    if len(files)!=snapshot['changed_files']: raise Problem('Incomplete file listing. Reload the PR.')
    py=[f for f in files if f['filename'].endswith('.py') and f['status']=='modified']
    if not 1<=len(py)<=6: raise Problem('Choose a PR with one to six modified Python files.')
    base=sha(get('/compare/'+start+'...'+head+'?per_page=1')['merge_base_commit']['sha'])
    cache={}
    def source(path,rev):
        if (path,rev) not in cache:
            data=get('/contents/'+quote(path,safe='/')+'?ref='+sha(rev))
            if data.get('type')!='file' or data.get('encoding')!='base64' or data['size']>200000:
                raise Problem('Unsupported file or file above 200 KB.')
            try: cache[path,rev]=base64.b64decode(data['content']).decode('utf-8')
            except (ValueError,UnicodeError): raise Problem('Expected UTF-8 Python files.') from None
        return cache[path,rev]

    def evidence(path,item):
        # Follow first-parent snapshots backwards until the exact guard disappears.
        # Reject merges, partial history, ambiguous rewrites and unproven issue closures.
        history=get('/commits?sha='+base+'&path='+quote(path,safe='/')+'&per_page=10')
        def has(code):
            return any((c,a)==item['original'] for _,_,c,a in guards(code).get(item['function'],[]))
        for entry in history:
            if len(entry['parents'])!=1: return None
            commit=sha(entry['sha'])
            if not has(source(path,commit)):return None
            if has(source(path,sha(entry['parents'][0]['sha']))):continue
            fixes=set(re.findall(r'(?im)^\s*(?:fix(?:es|ed)?|close[sd]?|resolve[sd]?)\s+#([1-9][0-9]*)\s*$',entry['commit']['message']))
            if len(fixes)!=1:return None
            issue=fixes.pop()
            links=get('/commits/'+commit+'/pulls')
            prlinks=[x for x in links if x.get('merged_at') and x.get('merge_commit_sha')==commit and x['base']['repo']['id']==info['id']]
            if len(prlinks)!=1:return None
            record=get('/issues/'+issue)
            if record.get('state')!='closed' or 'pull_request' in record:return None
            if not any(e.get('event')=='closed' and e.get('commit_id')==commit for e in get('/issues/'+issue+'/events?per_page=100')):
                return None
            return dict(commit=commit,issue=int(issue),fix=int(prlinks[0]['number']),
                lesson='The earlier fix added this early exit. Check the linked issue for the original symptom.',
                check='Replay the issue with the proposed change. Confirm that the original failure still has a regression test.')
        return None

    results=[]
    for f in py:
        path=f['filename']
        if not re.fullmatch(r'[a-zA-Z0-9_./-]+\.py',path) or path.startswith('/') or '..' in path:
            raise Problem('Unsupported repository path.')
        before,after=source(path,base),source(path,head)
        diff=redact(''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),n=2)))
        candidates=changes(before,after)
        hit=None
        for item in sorted(candidates,key=lambda x:x['kind']!='removed')[:5]:
            proof=evidence(path,item)
            if proof:
                item.pop('original')
                hit=dict(item,path=path,**proof)
                break
        results.append(dict(path=path,hit=hit,diff=diff[:12000],candidates=len(candidates)))
    final=get(pr)
    if final['head']['sha']!=head or final['base']['sha']!=start:raise Problem('The PR changed. Reload before reviewing.')
    focus=min(results,key=lambda x:(not x['hit'],(x['hit'] or {}).get('kind')!='removed',-x['candidates']))
    return dict(focus,synthetic=False,repo=info['full_name'],pr=int(num),head=head,
                scanned=[x['path'] for x in results],base=base,requests=calls,
                reason='' if focus['hit'] else 'No supported change with a verified fixing commit, PR and issue. Other changes still need human review.')

if __name__=='__main__':
    import json,sys
    try:
        result=public_pr(sys.argv[1] if len(sys.argv)>1 else 'https://github.com/pallets/flask/pull/6013')
        print(json.dumps({key:value for key,value in result.items() if key!='diff'},indent=2))
    except Problem as e:
        raise SystemExit(str(e))
