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
 const modern=structuredClone(page);
 modern.imageinfo[0].thumburl='https://thumb.wikimedia.org/wikipedia/commons/thumb/8/85/Example.jpg/960px-Example.jpg';
 assert.equal(api.imageMetadata(modern,'Example.jpg').url,modern.imageinfo[0].thumburl);
 assert.equal(api.trustedMediaUrl(modern.imageinfo[0].thumburl+'?example=1'),modern.imageinfo[0].thumburl);
 for(const url of [
  'https://thumb.wikimedia.org.evil.example/wikipedia/commons/thumb/a/ab/Example.jpg/800px-Example.jpg',
  'https://thumb.wikimedia.org/wikipedia/en/thumb/a/ab/Example.jpg/800px-Example.jpg',
  'https://thumb.wikimedia.org/wikipedia/commons/Example.jpg',
  'https://upload.wikimedia.org:8443/wikipedia/commons/Example.jpg',
  'https://name@upload.wikimedia.org/wikipedia/commons/Example.jpg',
  'https://upload.wikimedia.org/wikipedia/commons/Example.svg',
  'https://upload.wikimedia.org/wikipedia/commons/Example.jpg#fragment'
 ])assert.equal(api.trustedMediaUrl(url),null,url);
 const modernDownload=await api.downloadIllustration(api.imageMetadata(modern,'Example.jpg'),async(url,options)=>{
  assert.equal(url,modern.imageinfo[0].thumburl);
  assert.equal(options.redirect,'error');
  return new Response(new Uint8Array([255,216,255]),{headers:{'content-type':'image/jpeg'}});
 });
 assert.equal(modernDownload.size,3);
 const old=structuredClone(page);old.imageinfo[0].extmetadata.LicenseShortName.value='CC BY-SA 2.5';old.imageinfo[0].extmetadata.LicenseUrl.value='http://creativecommons.org/licenses/by-sa/2.5';
 assert.equal(api.imageMetadata(old,'Example.jpg').license,'CC BY-SA 2.5');
 old.imageinfo[0].extmetadata.Restrictions={value:'None'};
 assert.ok(api.imageMetadata(old,'Example.jpg'));
 assert.equal(api.canonicalLicense('Public domain','','False').license,'Public domain');
 assert.equal(api.canonicalLicense('Public domain','','True'),null);
 assert.equal(api.canonicalLicense('Public domain','https://commons.wikimedia.org/wiki/Help:Public_domain','False').license,'Public domain');
 assert.equal(api.canonicalLicense('CC BY-SA 4.0','https://creativecommons.org/licenses/by/4.0/'),null);
 assert.equal(api.canonicalLicense('CC BY-NC 4.0','https://creativecommons.org/licenses/by-nc/4.0/'),null);
 assert.equal(api.canonicalLicense('CC BY-SA 4.0','https://creativecommons.org.evil.example/licenses/by-sa/4.0/'),null);
 const rejected=[];api.imageMetadata(null,'Example.jpg',d=>rejected.push(d));
 assert.equal(rejected[0].reason,'missing-page');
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
