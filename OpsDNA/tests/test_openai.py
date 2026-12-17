import json
import unittest
from integrations import Reviewer,Problem,DEFAULT_MODEL
from review import demo

HIT=demo()['removed']['hit']

def response(value):
    return {'status':'completed','output':[{'role':'assistant','type':'message','content':[
        {'type':'output_text','text':json.dumps(value)}]}]}

def exercise(*responses):
    replies=iter(responses)
    return Reviewer({'OPENAI_API_KEY':'test'},lambda *args:next(replies)).explain(HIT,'removed','Example lesson')

class OpenAITests(unittest.TestCase):
    def test_request(self):
        calls=[]
        def fake(service,path,data,secret):
            calls.append(data)
            self.assertEqual((service,path),('OpenAI','responses'))
            self.assertEqual(data['model'],DEFAULT_MODEL)
            self.assertTrue(data['text']['format']['strict'])
            self.assertFalse(data['store'])
            self.assertNotIn(secret,json.dumps(data))
            return response({'review':'Replaying an order could duplicate the charge.'} if len(calls)==1 else {'supported':True})
        reviewer=Reviewer({'OPENAI_API_KEY':'never-include-this-in-data'},fake)
        reviewer.explain(HIT,'removed','Synthetic input')
        self.assertEqual(len(calls),2)
        self.assertNotIn('Synthetic input',json.dumps(calls[1]))
    def test_key_missing(self):
        with self.assertRaises(Problem): Reviewer({})
    def test_model_override(self):
        self.assertEqual(Reviewer({'OPENAI_API_KEY':'test','OPENAI_MODEL':'gpt-5-mini'}).model,'gpt-5-mini')
    def test_refusal(self):
        with self.assertRaises(Problem):
            exercise({'status':'completed','output':[{'type':'message','role':'assistant','content':[{'type':'refusal'}]}]})
    def test_incomplete(self):
        with self.assertRaises(Problem): exercise({'status':'incomplete','output':[]})
    def test_bad_json(self):
        r=response({})
        r['output'][0]['content'][0]['text']='{}x'
        with self.assertRaises(Problem): exercise(r)
    def test_fabricated_reference(self):
        with self.assertRaises(Problem): exercise(response({'review':'As proven in issue #999.'}))
    def test_link(self):
        with self.assertRaises(Problem): exercise(response({'review':'Read https://example.invalid for advice.'}))
    def test_extra_fields(self):
        with self.assertRaises(Problem): exercise(response({'review':'Replay a request.','other':True}))
    def test_unverified(self):
        with self.assertRaises(Problem): exercise(response({'review':'Replay a request.'}),response({'supported':'yes'}))

class PaymentTests(unittest.TestCase):
    def test_charge_count(self):
        from simulate import count,CASES,FIXED
        self.assertEqual(count(FIXED),1)
        self.assertEqual(count(CASES['removed']),2)
        self.assertEqual(count(CASES['moved']),1)
        self.assertEqual(count(CASES['narrowed']),0)
        self.assertEqual(count(CASES['narrowed'],True),1)
        self.assertEqual(count(CASES['unsafe']),2)
    def test_negative_feedback_cannot_hide_uncovered_risk(self):
        from engine import Store,review
        db=Store(':memory:')
        d=demo()
        review(db,d['narrowed'],'capture')
        self.assertFalse(review(db,d['narrowed'],'false_alarm')['comment'])
        self.assertTrue(review(db,d['unsafe'])['comment'])
        self.assertTrue(review(db,d['unsafe'],'false_alarm')['comment'])
        db.db.close()
