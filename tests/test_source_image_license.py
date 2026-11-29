"""Only supported freely licensed article-linked Commons images may be downloaded."""
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]
script=r"""
global.window=globalThis;
require('./opensources.js');
const assert=require('node:assert/strict');
const api=PresentationOpenSources;
(async()=>{
 const page={title:'File:Example.jpg',imageinfo:[{mime:'image/jpeg',thumburl:'https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Example.jpg/960px-Example.jpg',extmetadata:{Artist:{value:'<b>Example author</b>'},LicenseShortName:{value:'CC BY-SA 4.0'},LicenseUrl:{value:'https://creativecommons.org/licenses/by-sa/4.0/'}}}]};
 const image=api.imageMetadata(page,'Example.jpg');
 assert.equal(image.author,'Example author');assert.equal(image.license,'CC BY-SA 4.0');
 assert.ok(image.fileUrl.startsWith('https://commons.wikimedia.org/wiki/'));
 for(const mutate of [
  p=>p.imageinfo[0].extmetadata.LicenseShortName.value='CC BY-NC 4.0',
  p=>p.imageinfo[0].extmetadata.LicenseUrl.value='https://example.com/',
  p=>p.imageinfo[0].extmetadata.Restrictions={value:'restricted'},
  p=>p.imageinfo[0].thumburl='https://example.com/picture.jpg',
  p=>p.imageinfo[0].mime='image/svg+xml',
  p=>p.imageinfo[0].extmetadata.Artist.value=''
 ]){const p=structuredClone(page);mutate(p);assert.equal(api.imageMetadata(p,'Example.jpg'),null)}
 assert.equal(api.imageMetadata(page,'Unrelated.jpg'),null);
 let requests=0;
 assert.equal(await api.findIllustration({imageName:''},async()=>{requests++;throw Error('unexpected')}),null);
 assert.equal(requests,0);
 const picked=await api.findIllustration({imageName:'Example.jpg'},async(url,options)=>{
  const u=new URL(url);assert.equal(u.origin,'https://commons.wikimedia.org');assert.equal(u.searchParams.get('titles'),'File:Example.jpg');assert.equal(options.credentials,'omit');
  return {ok:true,json:async()=>({query:{pages:[page]}})};
 });
 assert.equal(picked.url,image.url);
 const blob=await api.downloadIllustration(picked,async(url,options)=>{
  assert.equal(options.redirect,'error');assert.equal(options.credentials,'omit');
  return new Response(new Uint8Array([255,216,255]),{headers:{'content-type':'image/jpeg'}});
 });
 assert.equal(blob.type,'image/jpeg');assert.equal(blob.size,3);
 await assert.rejects(api.downloadIllustration(picked,async()=>new Response('no',{headers:{'content-type':'text/html'}})));
 console.log('PASS: article-bound image, license allowlist, author credit, safe download and no arbitrary URL');
})().catch(e=>{console.error(e);process.exit(1)});
"""
subprocess.run(['node','-e',script],cwd=ROOT,check=True)
