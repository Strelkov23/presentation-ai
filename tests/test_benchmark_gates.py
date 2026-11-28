"""Verify benchmark gates without requiring a browser or local model."""
import ast
import unittest
from pathlib import Path

root=Path(__file__).resolve().parents[1]
tree=ast.parse((root/'benchmarks'/'run_browser.py').read_text(encoding='utf-8'))
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='evaluate_status')
namespace={}
exec(compile(ast.Module(body=[node],type_ignores=[]),'run_browser.py','exec'),namespace)
evaluate=namespace['evaluate_status']

class BenchmarkGatesTest(unittest.TestCase):
    def setUp(self):
        self.content={'count_ok':True,'empty_headings':[],'missing_fragments':[],
                      'forbidden_fragments':[],'forbidden_in_notes':[]}
        self.layout={'flagged':0}
    def test_completed(self):
        result=evaluate(self.content,self.layout,[],[],{'pass':True},{'count_complete':True,'response_status':'reported_complete'})
        self.assertEqual(result['status'],'pass')
        self.assertIs(result['generation_pass'],True)
    def test_incomplete(self):
        for generation in [{'count_complete':False,'response_status':'reported_complete'},
                           {'count_complete':True,'response_status':'incomplete'}]:
            with self.subTest(generation=generation):
                result=evaluate(self.content,self.layout,[],[],{'pass':True},generation)
                self.assertEqual(result['status'],'fail')
                self.assertIs(result['generation_pass'],False)
    def test_unknown_and_offline(self):
        for generation in (None,{}, {'count_complete':True,'response_status':'unknown'}):
            with self.subTest(generation=generation):
                result=evaluate(self.content,self.layout,[],[],{'pass':True},generation)
                self.assertEqual(result['status'],'pass')
                self.assertIsNone(result['generation_pass'])
    def test_discarded_incomplete_attempt(self):
        result=evaluate(self.content,self.layout,[],[],{'pass':True},
                        {'count_complete':True,'response_status':'reported_complete','other_incomplete_stages':['Черновик']})
        self.assertEqual(result['status'],'pass')
    def test_other_gates(self):
        for content,layout,errors,blocked,export in [
            ({**self.content,'count_ok':False},self.layout,[],[],{'pass':True}),
            (self.content,{'flagged':1},[],[],{'pass':True}),
            (self.content,self.layout,['error'],[],{'pass':True}),
            (self.content,self.layout,[],['blocked'],{'pass':True}),
            (self.content,self.layout,[],[],{'pass':False})]:
            with self.subTest(content=content,layout=layout,errors=errors,blocked=blocked,export=export):
                result=evaluate(content,layout,errors,blocked,export,{'count_complete':True,'response_status':'reported_complete'})
                self.assertEqual(result['status'],'fail')

if __name__=='__main__':unittest.main()
