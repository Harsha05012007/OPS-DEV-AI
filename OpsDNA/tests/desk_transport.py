"""Pipe raw HTTP through the app's handler with a fresh store and synthetic service data."""
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
from test_delivery import github_fixture
from public_review import public_pr
from test_review import CASES,Simulated
from integrations import Cloud
from engine import Store
from review import Problem


class MemorySocket:
    def __init__(self,request):
        self.request=request
        self.response=io.BytesIO()

    def makefile(self,*args):
        return io.BytesIO(self.request)

    def sendall(self,data):
        self.response.write(data)


def main():
    store=Store(':memory:')
    handler,local_url=app.setup(store,CASES,4521)
    sim=Simulated()
    def send(service,path,payload=None,key=None,method=None):
        if config.get('outage'):
            raise Problem('Simulated connection failure.')
        return sim(service,path,payload,key,method)
    def keys():
        return {'HINDSIGHT_API_KEY':'fixture-hs' if config.get('ready',True) else '',
                'OPENAI_API_KEY':'fixture-oa' if config.get('openai') else ''}
    def respond(result):
        print(json.dumps(result),flush=True)
    respond({'token':local_url.split('#')[1]})
    with patch.object(app,'public_pr',lambda url:public_pr(url,github_fixture)),patch.object(app,'credentials',keys),patch.object(app,'Cloud',lambda *args:Cloud(*args,send=send)):
        for line in sys.stdin:
            config=json.loads(line)
            sim.reject=config.get('reject',False)
            sock=MemorySocket(config['request'].encode())
            handler(sock,('127.0.0.1',33000),None)
            head,body=sock.response.getvalue().split(b'\r\n\r\n',1)
            assert b'fixture-hs' not in body and b'fixture-oa' not in body
            respond(dict(status=int(head.split()[1]),head=head.decode(),body=body.decode(),
                         calls=[name for name,_,_ in sim.calls]))
    store.db.close()


if __name__=='__main__':
    main()
