"""OpsDNA local single-operator desk and reproducible command-line checks."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import secrets
import webbrowser
from engine import Store,review
from public_review import public_pr,redact
from history import band_result
from review import demo,Problem
from integrations import Cloud,credentials,github,Reviewer

ROOT=Path(__file__).resolve().parent

def setup(store,cases,port):
    origin='http://127.0.0.1:'+str(port)
    token=secrets.token_urlsafe(32)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass
        def reply(self,status,obj,kind='application/json'):
            data=(json.dumps(obj) if kind=='application/json' else obj).encode()
            self.send_response(status)
            self.send_header('Content-Type',kind+'; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            if self.headers.get('Host')!=origin[7:]:
                return self.reply(403,{})
            routes={'/':('index.html','text/html'),'/style.css':('style.css','text/css'),'/app.js':('app.js','text/javascript')}
            if self.path not in routes:
                return self.reply(404,{})
            file,kind=routes[self.path]
            self.reply(200,(ROOT/'web'/file).read_text(),kind)
        def do_POST(self):
            if (self.path!='/api' or self.headers.get('Host')!=origin[7:] or self.headers.get('Origin')!=origin
                or self.headers.get('Content-Type')!='application/json'
                or not secrets.compare_digest(self.headers.get('X-Session',''),token)):
                return self.reply(403,{'error':'Open the private link printed by the launcher.'})
            try:
                length=int(self.headers['Content-Length'])
                if not 0<length<2048:
                    return self.reply(400,{})
                data=json.loads(self.rfile.read(length))
                keys=credentials()
                ready=bool(keys.get('HINDSIGHT_API_KEY'))
                if data['action']=='init':
                    return self.reply(200,dict(release=2,ready=ready,openai=bool(keys.get('OPENAI_API_KEY')),public='public' in cases))
                if data['action']=='load_pr':
                    candidate=public_pr(data.get('url',''))
                    cases['public']=candidate
                    return self.reply(200,dict(repo=candidate['repo'],pr=candidate['pr'],head=candidate['head'],scanned=candidate['scanned']))
                if data['action']=='band':
                    case=cases[data['case']]
                    if data['case']=='public' and data.get('snapshot')!=case['repo']+'#'+str(case['pr'])+'@'+case['head']:
                        raise Problem('PR changed. Reload and inspect before importing a reply.')
                    summary=band_result(store,case,data.get('live') is True,data['reply'])
                    return self.reply(200,dict(history=summary))
                if data['action'] not in ('review','capture','false_alarm','useful','erase'):
                    raise Problem('Unknown action.')
                case=cases[data['case']]
                if data['case']=='public' and data['action']!='review' and data.get('snapshot')!=case['repo']+'#'+str(case['pr'])+'@'+case['head']:
                    raise Problem('PR changed in another tab. Reload and inspect before continuing.')
                if data['action']=='erase' and data.get('confirm')!=case['repo']:
                    raise Problem('Repository name does not match.')
                cloud=Cloud(keys,store.namespace,case['repo']) if data['live'] is True else None
                out=review(store,case,data['action'],cloud)
                self.reply(200,out)
            except Problem as e:
                self.reply(400,{'error':str(e)})
            except Exception:
                self.reply(400,{'error':'Unexpected input or service response. Review incomplete.'})
    return Handler,origin+'/#'+token


def main():
    os.umask(0o077)
    p=argparse.ArgumentParser()
    p.add_argument('--port',type=int,default=4521)
    p.add_argument('--open',action='store_true')
    checks=p.add_mutually_exclusive_group()
    checks.add_argument('--verify-live',action='store_true')
    checks.add_argument('--verify-openai',action='store_true')
    checks.add_argument('--verify-hindsight',action='store_true')
    p.add_argument('--pr-url',help='Open a public GitHub pull request directly')
    p.add_argument('--github',nargs=3,metavar=('OWNER/REPO','PR','CLONE'))
    args=p.parse_args()
    cases=demo()
    (ROOT/'.data').mkdir(exist_ok=True)
    store=Store(ROOT/'.data'/'memory.sqlite')
    if args.verify_openai:
        reviewer=Reviewer(credentials())
        print('Testing OpenAI with synthetic evidence only. Model:',reviewer.model)
        hit=cases['removed']['hit']
        print(reviewer.explain(hit,'removed',hit['lesson']))
        print('OpenAI draft and verification passed. Hindsight was not used.')
        return
    if args.verify_live or args.verify_hindsight:
        keys=credentials()
        if args.verify_hindsight:
            keys.pop('OPENAI_API_KEY',None)
        elif not keys.get('OPENAI_API_KEY'):
            raise Problem('Full test requires OPENAI_API_KEY. Use --verify-hindsight for memory only.')
        # Use a distinct synthetic repository so the smoke test never overwrites demo feedback.
        import uuid
        repo='smoke/'+uuid.uuid4().hex[:10]
        cloud=Cloud(keys,store.namespace,repo)
        print('Hindsight + OpenAI' if cloud.openai else 'Hindsight only. No OpenAI calls.')
        print('Synthetic smoke bank:',cloud.bank,flush=True)
        for name,action,status in [('narrowed','review','No memory'),('narrowed','capture','Review'),
                ('narrowed','false_alarm','Quiet'),('removed','review','Review')]:
            result=review(store,dict(cases[name],repo=repo),action,cloud)
            print(name,action,result['status'],result['activity'],flush=True)
            if result['status']!=status or result['degraded']:
                raise Problem('Live check incomplete. Inspect the activity before retrying.')
        print('Hindsight memory replay passed. This synthetic bank remains available for inspection.')
        if cloud.openai:
            print('OpenAI drafting and verification passed.')
        return
    if args.pr_url:
        cases['public']=public_pr(args.pr_url)
    if args.github:
        repo,num,clone=args.github
        cases['public']=github(repo,int(num),clone)
        cases['public']['diff']=redact(cases['public']['diff'])
    handler,url=setup(store,cases,args.port)
    with HTTPServer(('127.0.0.1',args.port),handler) as server:
        print('Open privately on this Mac (do not share the session link):',url,flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__=='__main__':
    try:
        main()
    except Problem as error:
        raise SystemExit(str(error))
