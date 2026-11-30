"""Image geometry, bounded decoding, native pictures and speaker notes."""
from pathlib import Path
from io import BytesIO
import base64
import subprocess
from pptx import Presentation
from playwright.sync_api import sync_playwright
from browser_harness import editor_html
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'app.js').read_text(encoding='utf-8')
code=src[src.index('function imageDimensions('):src.index('\n\n// Explicit font sizes')]
tests=r"""
const assert=require('node:assert/strict');
const png=(w,h)=>{
 const b=Buffer.from([137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82,0,0,0,0,0,0,0,0,8,2,0,0,0,0,0,0]);
 b.writeUInt32BE(w,16);b.writeUInt32BE(h,20);
 return 'data:image/png;base64,'+b.toString('base64');
};
const jpg=(marker,w,h)=>'data:image/jpeg;base64,'+Buffer.from([255,216,255,224,0,4,0,0,255,marker,0,11,8,(h>>8)&255,h&255,(w>>8)&255,w&255,1,1,17,0,255,217]).toString('base64');
const cache=new Map(),land=png(800,400),portrait=jpg(194,300,600);
assert.deepEqual(imageDimensions(land,cache),{iw:800,ih:400});
assert.deepEqual(imageFit(land,0,0,8,8,cache),{x:0,y:2,w:8,h:4});
assert.deepEqual(imageDimensions(portrait,cache),{iw:300,ih:600});
assert.deepEqual(imageFit(portrait,2,3,8,6,cache),{x:4.5,y:3,w:3,h:6});
assert.equal(cache.size,2);
assert.equal(imageDimensions(jpg(192,1024,768)).iw,1024);
for(const value of ['data:image/png;base64,AAAA','data:image/png;base64,!',png(0,100),png(200000,100),'data:image/jpeg;base64,'+Buffer.from([255,216,255,192,0,255,8,0,2,0,2,255,217]).toString('base64'),'data:image/gif;base64,AAAA']){
 assert.equal(imageDimensions(value,cache),null);
 assert.throws(()=>imageFit(value,0,0,1,1,cache),/повреждённую/);
}
console.log('PASS: image dimensions and geometry');
"""
subprocess.run(['node','-e',code+tests],cwd=ROOT,check=True)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    p=browser.new_page(viewport={'width':1440,'height':1000})
    p.set_content(editor_html())
    result=p.evaluate(r"""async()=>{
      const c=document.createElement('canvas');c.width=800;c.height=400;
      const ctx=c.getContext('2d');ctx.fillStyle='#336699';ctx.fillRect(0,0,800,400);
      const data=c.toDataURL('image/png');
      project=validate({theme:themes[0],slides:[
        {...blank(),layout:'image',heading:'Изображение',body:'Описание',image:data,imageAlt:'Исходная иллюстрация',notes:'Заметки первого слайда'},
        {...blank(),layout:'free',heading:'Свободный слайд',notes:'Заметки второго слайда',elements:[
          {kind:'photo',image:data,alt:'Повторная иллюстрация',x:10,y:15,w:40,h:60},
          {kind:'text',text:'Редактируемый тезис',x:55,y:20,w:40,h:20,font:24,color:'#000000'},
          {kind:'text',text:'Скрытый текст',x:55,y:50,w:40,h:20,hidden:true}
        ]}
      ]});selected=0;changed();
      const original=JSON.stringify(project),diagnostics=[];
      const bytes=await makePptx(diagnostics).write({outputType:'base64'});
      const unchanged=JSON.stringify(project)===original;
      let rejected=false;project.slides[0].image='data:image/png;base64,AAAA';
      try{makePptx()}catch(e){rejected=/повреждённую/.test(e.message)}
      return {bytes,unchanged,rejected};
    }""")
    assert result['unchanged'] and result['rejected'],result.keys()
    deck=Presentation(BytesIO(base64.b64decode(result['bytes'])))
    assert len(deck.slides)==2
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    for i,slide in enumerate(deck.slides):
        pictures=[shape for shape in slide.shapes if shape.shape_type==MSO_SHAPE_TYPE.PICTURE]
        assert len(pictures)==1,(i,len(pictures))
        pic=pictures[0]
        assert abs(pic.width/pic.height-2)<0.001
        assert pic.left>=0 and pic.top>=0
        assert pic.left+pic.width<=deck.slide_width and pic.top+pic.height<=deck.slide_height
        assert ('Заметки первого слайда' if i==0 else 'Заметки второго слайда') in slide.notes_slide.notes_text_frame.text
    visible=[s.text for s in deck.slides[1].shapes if s.has_text_frame]
    assert 'Редактируемый тезис' in visible and 'Скрытый текст' not in visible
    browser.close()
    print('PASS: native PPTX pictures, editable text and notes')
