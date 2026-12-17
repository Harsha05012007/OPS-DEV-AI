import unittest,base64,json
from unittest.mock import patch
from public_review import public_pr,redact
from review import Problem,changes,START,FIXED,demo
from engine import review,Store
from history import band_result
from pathlib import Path
import tempfile

URL='https://github.com/checkout/shop/pull/81'
BASE,HEAD,PARENT='a'*40,'b'*40,'c'*40
def github_fixture(service,path):
    assert service=='GitHub'
    file='src/pay.py'
    key=path[len('checkout/shop'):]
    if key.startswith('/contents/'):
        text=FIXED if key.endswith(BASE) else START
        return dict(encoding='base64',type='file',size=len(text),content=base64.b64encode(text.encode()).decode())
    if key.startswith('/compare/'):return dict(merge_base_commit=dict(sha=BASE))
    if key.startswith('/commits?'):
        return [dict(sha=BASE,parents=[dict(sha=PARENT)],commit=dict(message='Fixes #41'))]
    return {'':dict(private=False,full_name='checkout/shop',id=123),
        '/pulls/81':dict(head=dict(sha=HEAD),base=dict(sha=BASE),changed_files=2),
        '/pulls/81/files?per_page=100':[dict(filename=file,status='modified'),dict(filename='README.md',status='modified')],
        '/commits/'+BASE+'/pulls':[dict(merged_at='today',merge_commit_sha=BASE,base=dict(repo=dict(id=123)),number=52)],
        '/issues/41':dict(state='closed'),
        '/issues/41/events?per_page=100':[dict(event='closed',commit_id=BASE)]}[key]

class PublicTests(unittest.TestCase):
    def test_real_flask_change(self):
        # Reduced equivalent of the changed return expression, pallet's Flask PR 6013.
        # https://github.com/pallets/flask/commit/dcbede0cb00df32e7f1895e19e37d5f40a75d1f6
        before='def select_jinja_autoescape(self, filename):\n    if filename is None:\n        return True\n    return filename.endswith((".html",".svg"))'
        self.assertEqual(changes(before,before.replace('filename.endswith','filename.lower().endswith')),[])
    def test_property_setter_and_overloads(self):
        code="""class View:
    @property
    def debug(self):
        return self._debug
    @debug.setter
    def debug(self,value):
        self._debug=value
    @typing.overload
    def index(self,user:str): ...
    def index(self,user):
        if not user:
            return None
        return user
"""
        self.assertEqual(changes(code,code),[])
        self.assertEqual(changes(code,code.replace("        if not user:\n            return None\n",""))[0]['kind'],'removed')
    def test_fixture_replay(self):
        cases=demo()
        self.assertEqual(cases['narrowed']['replay'],dict(original=1,verified=1,unverified=0))
        self.assertEqual(cases['unsafe']['replay']['unverified'],2)
        self.assertNotIn('replay',public_pr(URL,github_fixture))
    def test_trace(self):
        snap=public_pr(URL,github_fixture)
        self.assertEqual(snap['scanned'],['src/pay.py'])
        self.assertEqual((snap['hit']['issue'],snap['hit']['fix']),(41,52))
        self.assertEqual(snap['hit']['commit'],BASE)
    def test_wrong_history(self):
        def run(s,p):
            if '/events?' in p:return []
            return github_fixture(s,p)
        self.assertIsNone(public_pr(URL,run)['hit'])
    def test_different_base(self):
        count=0
        def run(s,p):
            nonlocal count
            result=github_fixture(s,p)
            if p.endswith('/pulls/81'):
                count+=1
                if count==2:result['base']['sha']=PARENT
            return result
        with self.assertRaises(Problem):public_pr(URL,run)
    def test_invalid_public_input(self):
        for name in ['https://example.org/checkout/shop/pull/1',URL+'?token=test',URL+'/../../files','http://127.0.0.1']:
            with self.assertRaises(Problem):public_pr(name,github_fixture)
    def test_private(self):
        with self.assertRaises(Problem):public_pr(URL,lambda *_:dict(private=True))
    def test_redaction(self):
        self.assertNotIn('example',redact('password = example'))
    def test_public_preview(self):
        db=Store(':memory:')
        case=public_pr(URL,github_fixture)
        comment=review(db,case,'capture')['comment']
        for url in ['issues/41','pull/52','commit/'+BASE]:self.assertIn('https://github.com/checkout/shop/'+url,comment)
        db.db.close()

class FeedbackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.cases=demo()
    def setUp(self):
        self.db=Store(':memory:')
        self.n=self.cases['narrowed']
        self.reply=dict(commit=self.n['hit']['commit'],head=self.n['head'],verdict='covered',test='precondition')
    def tearDown(self):self.db.db.close()
    def test_band_before_review(self):
        with self.assertRaises(Problem):band_result(self.db,self.n,False,self.reply)
    def test_band_valid_and_isolated(self):
        review(self.db,self.n,'capture')
        hist=band_result(self.db,self.n,False,self.reply)
        self.assertEqual(hist['events'][0]['action'],'band_import')
        result=review(self.db,self.n)
        self.assertEqual(result['status'],'Review')
        self.assertFalse(result['feedback'])
    def test_refuse_wrong_revision(self):
        review(self.db,self.n,'capture')
        for item in [dict(self.reply,head='changed'),dict(self.reply,commit='different'),dict(self.reply,verdict='ignore'),dict(self.reply,extra='arbitrary instructions')]:
            with self.assertRaises(Problem):band_result(self.db,self.n,False,item)
    def test_history_delete(self):
        review(self.db,self.n,'capture')
        result=review(self.db,self.n,'false_alarm')
        self.assertEqual(result['history']['quiet'],1)
        self.assertEqual(result['history']['votes'],1)
        self.assertEqual(review(self.db,self.n,'erase')['history']['events'],[])
    def test_history_respects_scope(self):
        review(self.db,self.n,'capture')
        out=review(self.db,dict(self.n,repo='test/other'))
        self.assertEqual(out['history']['fixes'],0)
        self.assertEqual(out['history']['eventsCount'],1)
    def test_history_survives_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Store(Path(folder)/'db')
            review(db,self.n,'capture');db.db.close()
            db=Store(Path(folder)/'db')
            self.assertEqual(review(db,self.n)['history']['eventsCount'],2)
            db.db.close()
