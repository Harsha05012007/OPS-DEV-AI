import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from engine import Store, review
from integrations import Cloud,github
from review import Problem, demo,changes, FIXED, START
from app import setup

CASES=demo()
class Simulated:
    def __init__(self):
        self.calls=[]
        self.docs={}
        self.ids=None
        self.reject=False
    def __call__(self,service,path,payload=None,key=None,method=None):
        self.calls.append((service,path,payload))
        if service=='OpenAI':
            draft=payload['text']['format']['schema']['properties']
            text={'review':'A retry may charge twice. Check the gateway call count.'} if 'review' in draft else {'supported':not self.reject}
            return {'status':'completed','output':[{'type':'reasoning'},{'type':'message','role':'assistant','content':[{'type':'output_text','text':json.dumps(text)}]}]}
        if method=='DELETE':
            self.docs.clear()
            return {'success':True}
        if path.endswith('/memories'):
            self.docs.update({d['document_id']:d for d in payload['items']})
            return {'success':True,'items_count':len(payload['items'])}
        if path.endswith('/recall'):
            return {'results':[{'document_id':k} for k in (self.docs if self.ids is None else self.ids)]}
        if path.endswith('/reflect'):
            return {'text':'Replay issue #41 before merging.'}
        raise AssertionError(path)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.db=Store(':memory:')
        self.case=CASES['removed']
        self.fake=Simulated()
        self.cloud=Cloud({'HINDSIGHT_API_KEY':'test','OPENAI_API_KEY':'test'},self.db.namespace,self.case['repo'],self.fake)
    def tearDown(self):
        self.db.db.close()
    def test_git_stable(self):
        self.assertEqual(self.case['hit']['commit'],demo()['removed']['hit']['commit'])
    def test_removed(self):
        self.assertEqual(self.case['hit']['kind'],'removed')
    def test_narrowed(self):
        self.assertEqual(CASES['narrowed']['hit']['kind'],'narrowed')
    def test_move(self):
        self.assertIsNone(CASES['moved']['hit'])
    def test_unlinked(self):
        self.assertFalse(review(self.db,CASES['unknown'],'capture')['comment'])
    def test_irrelevant_change(self):
        self.assertEqual(changes(FIXED,FIXED+'\n# hi'),[])
    def test_ambiguous(self):
        self.assertEqual(changes(FIXED,FIXED.replace('in paid:', 'in paid or verified:')),[])
    def test_bad_code(self):
        with self.assertRaises(Problem): changes(START,'def broken(')
    def test_no_memory(self):
        self.assertFalse(review(self.db,self.case)['comment'])
    def test_cannot_vote_blind(self):
        with self.assertRaises(Problem): review(self.db,self.case,'useful')
    def test_citation(self):
        self.assertIn('Fix #52',review(self.db,self.case,'capture')['comment'])
    def test_policy(self):
        n=CASES['narrowed']
        self.assertTrue(review(self.db,n,'capture')['comment'])
        self.assertFalse(review(self.db,n,'false_alarm')['comment'])
        self.assertFalse(review(self.db,n)['comment'])
        self.assertTrue(review(self.db,self.case)['comment'])
        self.assertTrue(review(self.db,n,'useful')['comment'])
    def test_protect_removal(self):
        review(self.db,self.case,'capture')
        self.assertTrue(review(self.db,self.case,'false_alarm')['comment'])
    def test_isolation(self):
        review(self.db,self.case,'capture')
        self.assertFalse(review(self.db,dict(self.case,repo='other/repo'))['comment'])
    def test_erase(self):
        review(self.db,self.case,'capture')
        review(self.db,self.case,'erase')
        self.assertFalse(review(self.db,self.case)['comment'])
    def test_restart(self):
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/'db'
            db=Store(file)
            review(db,CASES['narrowed'],'capture')
            review(db,CASES['narrowed'],'false_alarm')
            db.db.close()
            db=Store(file)
            self.assertEqual(review(db,CASES['narrowed'])['feedback'],'false_alarm')
            db.db.close()
    def test_no_live_fallback(self):
        review(self.db,self.case,'capture')
        self.assertEqual(review(self.db,self.case,cloud=self.cloud)['status'],'No memory')
    def test_memory_required(self):
        self.fake.ids=['unmatched']
        self.assertEqual(review(self.db,self.case,'capture',self.cloud)['status'],'Unverified')
    def test_held_feedback(self):
        n=CASES['narrowed']
        ids=review(self.db,n,'capture',self.cloud)['recalled']
        self.fake.ids=ids
        self.assertEqual(review(self.db,n,'false_alarm',self.cloud)['status'],'Review')
        self.fake.ids=None
        self.assertEqual(review(self.db,n,'review',self.cloud)['status'],'Quiet')
    def test_cloud_payload(self):
        result=review(self.db,self.case,'capture',self.cloud)
        self.assertTrue(result['draft'])
        self.assertEqual(sum(a[0]=='OpenAI' for a in self.fake.calls),2)
        self.assertNotIn('order_id',json.dumps(self.fake.calls))
        self.assertNotIn('payment.py',json.dumps(self.fake.calls))
    def test_memory_without_openai(self):
        cloud=Cloud({'HINDSIGHT_API_KEY':'test'},self.db.namespace,self.case['repo'],self.fake)
        r=review(self.db,CASES['narrowed'],'capture',cloud)
        self.assertTrue(r['comment'])
        self.assertFalse(r['draft'] or r['degraded'])
        self.assertTrue(any(path.endswith('/reflect') for _,path,_ in self.fake.calls))
        self.assertEqual(review(self.db,CASES['narrowed'],'false_alarm',cloud)['status'],'Quiet')
        self.assertEqual(review(self.db,self.case,'review',cloud)['status'],'Review')
        self.assertTrue(all(service=='Hindsight' for service,_,_ in self.fake.calls))
    def test_cloud_requires_hindsight(self):
        with self.assertRaises(Problem):
            Cloud({'OPENAI_API_KEY':'test'},self.db.namespace,self.case['repo'],self.fake)
    def test_dns_error_has_no_secrets(self):
        import socket, urllib.error
        from integrations import request
        with patch('integrations.urllib.request.build_opener') as mock:
            mock.return_value.open.side_effect=urllib.error.URLError(socket.gaierror('private-data'))
            with self.assertRaisesRegex(Problem,'DNS lookup failed') as err:
                request('Hindsight','',key='private-data')
            self.assertNotIn('private-data',str(err.exception))
    def test_rejected_draft(self):
        self.fake.reject=True
        result=review(self.db,self.case,'capture',self.cloud)
        self.assertTrue(result['degraded'])
        self.assertFalse(result['draft'])
        self.assertTrue(result['comment'])
    def test_provider_down(self):
        with patch.object(self.cloud,'retain',side_effect=Problem('unavailable')):
            with self.assertRaises(Problem): review(self.db,self.case,'capture',self.cloud)
        self.assertEqual(review(self.db,self.case,cloud=self.cloud)['status'],'No memory')
    def test_cloud_delete(self):
        review(self.db,self.case,'capture',self.cloud)
        review(self.db,self.case,'erase',self.cloud)
        self.assertFalse(self.fake.docs)
    def test_no_duplicate_preview_stored(self):
        review(self.db,self.case,'capture',self.cloud)
        review(self.db,self.case,cloud=self.cloud)
        self.assertEqual(len([p for _,p,_ in self.fake.calls if p.endswith('/memories')]),2)
    def test_untrusted_slug(self):
        with self.assertRaises(Problem): github('../a',1,'.')
    def test_github(self):
        fix='b'*40
        def api(service,path):
            return {'team/shop':dict(private=False,id=1,full_name='team/shop'),
            'team/shop/pulls/3':dict(changed_files=1,base=dict(sha=fix),head=dict(sha='c'*40)),
            'team/shop/pulls/3/files':[dict(filename='pay.py',status='modified')],
            'team/shop/commits/'+fix+'/pulls':[dict(merged_at='today',merge_commit_sha=fix,base=dict(repo=dict(id=1)),number=2)],
            'team/shop/issues/1':dict(state='closed'),
            'team/shop/issues/1/events':[dict(event='closed',commit_id=fix)]}[path]
        with patch('integrations.git',side_effect=[fix,'Fixes #1']),patch('integrations.analyze',side_effect=lambda *a:dict(hit=a[-1](fix))):
            result=github('team/shop',3,'.',api)
            self.assertEqual(result['hit']['issue'],1)
            self.assertEqual(result['hit']['fix'],2)

class RequestTests(unittest.TestCase):
    def setUp(self):
        self.db=Store(':memory:')
        self.handler,url=setup(self.db,CASES,4521)
        self.token=url.split('#')[1]
    def tearDown(self):
        self.db.db.close()
    def req(self,token=None,host='127.0.0.1:4521',origin='http://127.0.0.1:4521',action='review'):
        body=json.dumps(dict(case='removed',live=False,action=action))
        raw=(f'POST /api HTTP/1.0\r\nHost: {host}\r\nOrigin: {origin}\r\nX-Session: {token or self.token}\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n'+body).encode()
        output=io.BytesIO()
        class Socket:
            def makefile(self,*args): return io.BytesIO(raw)
            def sendall(self,b): output.write(b)
        self.handler(Socket(),('127.0.0.1',9999),None)
        return output.getvalue()
    def test_valid(self): self.assertIn(b'200 OK',self.req(action='capture'))
    def test_wrong_token(self): self.assertIn(b'403',self.req(token='wrong'))
    def test_origin(self): self.assertIn(b'403',self.req(origin='https://other.example'))
    def test_host(self): self.assertIn(b'403',self.req(host='other.example'))
    def test_confirm_delete(self): self.assertIn(b'400',self.req(action='erase'))

if __name__=='__main__':
    unittest.main()
