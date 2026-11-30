"""Hosted transport: strict configuration, origin isolation and no secret leakage."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class HostedEndpointTest(unittest.TestCase):
    def test_browser_transport(self):
        script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('hostedai.js','utf8');
const page = {protocol:'https:',origin:'https://strelkov23.github.io'};
function instance(config,location=page){
 const calls=[],window={PRESENTATION_HOSTED_CONFIG:config};
 const fetch=async(url,options)=>{
  calls.push({url,options});
  return {ok:true,json:async()=>url.endsWith('/status')?{ready:true}:{
    slides:[{heading:'Тема',body:''},{heading:'Результаты',body:'Тезис'}]
  }};
 };
 vm.runInNewContext(source,{window,location,fetch,AbortController,setTimeout,clearTimeout,console});
 return {api:window.PresentationHostedAI,calls};
}
(async()=>{
 for(const bad of ['http://ai.example.org','https://ai.example.org/path',
  'https://a.example.org?x=1','https://user@a.example.org',
  'https://a.example.org:443','https://a..org','https://a.example.org/',
  'https://127.0.0.1','https://a.example.org\n','https://a.-example.org']){
  const t=instance({enabled:true,apiOrigin:bad});
  assert.equal(t.api.enabled,false,bad);
  await assert.rejects(t.api.status());
  assert.equal(t.calls.length,0);
 }
 assert.equal(instance({enabled:false,apiOrigin:'https://ai.example.org'}).api.enabled,false);
 assert.equal(instance({enabled:true},{protocol:'http:',origin:'http://example.org'}).api.enabled,false);
 for(const origin of [undefined,page.origin,'https://ai.example.org']){
  const t=instance({enabled:true,apiOrigin:origin});
  assert.equal(t.api.enabled,true);
  const external=origin==='https://ai.example.org';
  await t.api.generate({topic:'Тема',count:2,material:'Материал',privateToken:'SECRET',history:['PRIVATE']});
  assert.equal(t.calls.length,2);
  for(const [i,c] of t.calls.entries()){
   assert.equal(c.url,(external?origin:'')+'/api/public/'+(i?'generate':'status'));
   assert.equal(c.options.credentials,external?'omit':'same-origin');
   assert.equal(c.options.mode,external?'cors':'same-origin');
   assert.equal(c.options.redirect,'error');
   assert.equal(c.options.referrerPolicy,'no-referrer');
   assert.equal(c.options.cache,'no-store');
   assert.equal(c.options.headers.Authorization,undefined);
  }
  assert.equal(JSON.parse(t.calls[1].options.body).material,'Материал');
  assert.equal(JSON.parse(t.calls[1].options.body).privateToken,undefined);
  assert.equal(JSON.parse(t.calls[1].options.body).history,undefined);
 }
 const t=instance({enabled:true,apiOrigin:'https://ai.example.org',editorPilot:true});
 const token='editor-test-token-12345678901234567890';
 assert.equal(t.api.requiresAccess,true);
 assert.equal(t.api.hasAccess(),false);
 await assert.rejects(t.api.status(),/ключ доступа/);
 assert.equal(t.calls.length,0);
 assert.equal(t.api.setAccess('short'),false);
 assert.equal(t.api.setAccess(token),true);
 assert.equal(t.api.hasAccess(),true);
 const pending=t.api.status();
 assert.equal(t.api.setAccess(''),false);
 await pending;
 assert.equal(t.calls[0].options.headers.Authorization,'Bearer '+token);
 await t.api.generate({topic:'Тема',count:2});
 assert.equal(t.calls[1].options.headers.Authorization,'Bearer '+token);
 assert(!t.calls[1].options.body.includes(token));
 assert.equal(t.api.setAccess(''),true);
 assert.equal(t.api.hasAccess(),false);
 await assert.rejects(t.api.status());
 assert.equal(t.calls.length,2);
 const same=instance({enabled:true,editorPilot:true});
 assert.equal(same.api.requiresAccess,false);
 assert.equal(same.api.setAccess(token),false);
})().catch(error=>{console.error(error);process.exitCode=1});
"""
        run=subprocess.run(['node','-e',script],cwd=ROOT,capture_output=True,text=True,timeout=30)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)

    def test_builder_contract(self):
        import sys
        sys.path.insert(0,str(ROOT/'deployment'))
        from build_public import checked_api_origin
        self.assertEqual(checked_api_origin('https://ai.example.org'),'https://ai.example.org')
        for bad in ('http://ai.example.org','https://ai.example.org/',
                    'https://ai.example.org/path','https://127.0.0.1',
                    'https://user@ai.example.org','https://ai.example.org:443'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                checked_api_origin(bad)

if __name__=='__main__':
    unittest.main()
