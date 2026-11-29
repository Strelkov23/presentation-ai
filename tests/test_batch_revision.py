import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

class BatchRevisionTest(unittest.TestCase):
    def setUp(self):
        self.body={'instruction':'Уточни','targets':[{'id':2,'original':'Рост +5%.','limit':100},{'id':4,'original':'Выпуск 7 тонн.','limit':100}]}
        self.request=server.batch_revision_payload(self.body,'local:7b')
        self.rows=[{'id':4,'text':'Объём выпуска 7 тонн.'},{'id':2,'text':'Увеличение +5%.'}]
    def test_one_call_and_order(self):
        with patch.object(server,'models',return_value=['local:7b']),patch.object(server,'local_api',return_value={'response':json.dumps({'revisions':self.rows}),'done':True}) as call:
            result=server.revise_batch(self.request)
        self.assertEqual(call.call_count,1)
        self.assertEqual([r['id'] for r in result['revisions']],[2,4])
    def test_invalid_results(self):
        for rows in [self.rows[:1],[self.rows[0],self.rows[0]],[{'id':99,'text':'x'},self.rows[1]],[self.rows[0],{'id':2,'text':'Уменьшение -5%.'}]]:
            with self.subTest(rows=rows),self.assertRaises(ValueError):
                server.checked_batch_revision({'revisions':rows},self.request)
    def test_payload(self):
        for bad in [{**self.body,'model':'client'},{**self.body,'targets':self.body['targets']*3},{**self.body,'targets':[self.body['targets'][0]]*2}]:
            with self.assertRaises(ValueError):server.batch_revision_payload(bad,'local:7b')
if __name__=='__main__':unittest.main()
