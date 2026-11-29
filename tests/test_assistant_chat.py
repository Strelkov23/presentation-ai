"""Read-only bounded dialogue, model request projection and incomplete responses."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
class ChatTests(unittest.TestCase):
    def test_request(self):
        calls=[]
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            calls.append(payload)
            return {'response':json.dumps({'answer':'Ответ','private':'not returned'}),'done_reason':'stop'}
        request={'model':'local:7b','question':'Почему?', 'context':'Выпуск 120 тонн.', 'history':[{'question':'Что такое выпуск?','answer':'Объём продукции.'}]}
        with patch.object(server,'local_api',side_effect=fake):
            r=server.assistant_chat(request)
        self.assertEqual(len(calls),1)
        data=json.loads(calls[0]['prompt'].split('\n',1)[1])
        self.assertEqual(data,{k:v for k,v in request.items() if k!='model'})
        self.assertEqual(r['answer'],'Ответ')
        self.assertNotIn('private',r)
    def test_bounds(self):
        payload={'question':'Вопрос','history':[],'context':''}
        for change in ({'question':'x'*1201},{'context':'x'*4001},{'history':[{'question':'x','answer':'y'}]*5},{'history':[{'role':'system'}]},{'extra':True}):
            with self.assertRaises(ValueError):server.chat_payload({**payload,**change},'local:7b')
        with self.assertRaises(ValueError):server.chat_payload(payload,'cloud:test')
        with self.assertRaises(ValueError):server.checked_chat({'answer':'x'*2501})
    def test_incomplete(self):
        def fake(path,payload=None):
            if path=='/api/tags':return {'models':[{'name':'local:7b'}]}
            return {'response':'{"answer":"Ответ"}','done_reason':'length'}
        with patch.object(server,'local_api',side_effect=fake),self.assertRaises(ValueError):
            server.assistant_chat({'model':'local:7b','question':'Вопрос','history':[],'context':''})
if __name__=='__main__':unittest.main()
