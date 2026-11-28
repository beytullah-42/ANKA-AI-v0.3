import io
import json
import unittest
from unittest.mock import patch
from anka.model import ANKA_SYSTEM_PROMPT, visible_answer, answer, ModelUnavailable

class TestThinkingFix(unittest.TestCase):
    def test_tagged_block(self):
        self.assertEqual(visible_answer('<think>private</think>Selam! Ben ANKA.'),'Selam! Ben ANKA.')
    def test_incomplete_tag(self):
        self.assertEqual(visible_answer('<think>private'), '')
    def test_dangling_think_close_stripped(self):
        self.assertEqual(visible_answer('English thinking step...\n</think>\n\nSelam! Ben ANKA.'), 'Selam! Ben ANKA.')
    def test_untagged_english_analysis(self):
        self.assertEqual(visible_answer('Okay, the user said "selam". I need to respond.\n\nSelam! Ben ANKA.'), '')
    def test_normal_answer(self):
        self.assertEqual(visible_answer('Selam! Ben ANKA, kişisel yapay zekâ asistanınım.'),'Selam! Ben ANKA, kişisel yapay zekâ asistanınım.')
    def test_api_request_has_no_think(self):
        captured={}
        class Response:
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self): return json.dumps({'message':{'content':'Selam! Ben ANKA.','thinking':'secret'}}).encode()
        def fake_open(req,timeout):
            captured.update(json.loads(req.data.decode()))
            return Response()
        with patch('anka.model.urlopen',side_effect=fake_open):
            self.assertEqual(answer([{'role':'user','content':'Selam'}]),'Selam! Ben ANKA.')
        self.assertFalse(captured['think'])
        self.assertTrue(captured['messages'][-1]['content'].endswith('/no_think'))
    def test_anka_identity_overrides_client_system_prompt(self):
        captured={}
        class Response:
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self): return json.dumps({'message':{'content':"Ben ANKA'yım."}}).encode()
        def fake_open(req,timeout):
            captured.update(json.loads(req.data.decode()))
            return Response()
        history=[
            {'role':'system','content':'You are PyGPT, your AI assistant.'},
            {'role':'user','content':'Sen kimsin?'},
        ]
        with patch('anka.model.urlopen',side_effect=fake_open):
            answer(history)
        systems=[m['content'] for m in captured['messages'] if m['role']=='system']
        self.assertIn('You are PyGPT',systems[0])
        self.assertEqual(systems[-1],ANKA_SYSTEM_PROMPT)
        self.assertIn('PyGPT yalnızca arayüzdür',systems[-1])
        self.assertEqual(captured['messages'][-1]['role'],'user')
    def test_leak_is_rejected(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self): return json.dumps({'message':{'content':'Okay, the user asked me to introduce myself.\nSelam!'}}).encode()
        with patch('anka.model.urlopen',return_value=Response()):
            with self.assertRaises(ModelUnavailable): answer([{'role':'user','content':'Selam'}])
if __name__=='__main__':unittest.main()
