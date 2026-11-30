'use strict';
let elementIndex=0, elementSlide=null;
const freeItems=()=>slide().elements||(slide().elements=[]);
const shapeNames={photo:'Фотография',rect:'Прямоугольник',ellipse:'Эллипс',triangle:'Треугольник',diamond:'Ромб',hexagon:'Шестиугольник',chevron:'Шеврон',rightArrow:'Стрелка',pentagon:'Пятиугольник',roundRect:'Скруглённый прямоугольник'};
const effectOpacity=o=>clamp(o.opacity??100,0,100,100);
function alphaColor(c,opacity){return `rgba(${[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)).join(',')},${opacity/100})`}
function blendedColor(c,bg,opacity){return '#'+[1,3,5].map(i=>Math.round((parseInt(c.slice(i,i+2),16)*opacity+parseInt(bg.slice(i,i+2),16)*(100-opacity))/100).toString(16).padStart(2,'0')).join('')}
const shadowSpec={soft:{type:'outer',color:'000000',blur:4,offset:2,angle:90,opacity:.22},strong:{type:'outer',color:'000000',blur:8,offset:4,angle:90,opacity:.40}};
function renderFree(el,s,i,thumbnail=false){for(const [j,o] of (s.elements||[]).entries()){
 if(o.hidden)continue;
 const text=o.kind==='text', basic=['rect','ellipse'].includes(o.kind), color=alphaColor(o.color,effectOpacity(o)), e=E('div','freeobj '+o.kind,text?o.text:'');
 Object.assign(e.style,{left:o.x+'%',top:o.y+'%',width:o.w+'%',height:o.h+'%',color,fontSize:(o.font/9.6)+'cqw',fontWeight:o.bold?'700':'400',background:basic?color:'transparent'});
 if(text){Object.assign(e.style,{fontFamily:o.fontFace||'',lineHeight:(o.lineSpacing??115)/100,letterSpacing:((o.letterSpacing??0)/9.6)+'cqw',alignItems:({top:'flex-start',bottom:'flex-end'})[o.verticalAlign]||'center',fontStyle:o.italic?'italic':'normal',textDecoration:o.underline?'underline':'none',textAlign:o.align||'left',justifyContent:({center:'center',right:'flex-end'})[o.align]||'flex-start'});}
 let ink=e;if(o.kind==='photo'){const img=configureThumbnailImage(E('img','freephoto'),thumbnail);img.src=o.image;img.alt=o.alt||'Иллюстрация';img.draggable=false;img.style.opacity=effectOpacity(o)/100;e.append(img)}else if(!text&&!basic){ink=E('span','shape-ink '+o.kind);ink.style.background=color;e.append(ink)}
 const shadow=shadowSpec[o.shadow];if(shadow&&!text&&o.kind!=='photo'){const css=`0 ${shadow.offset/7.2}cqw ${shadow.blur/7.2}cqw rgba(0,0,0,${shadow.opacity})`;if(basic)e.style.boxShadow=css;else e.style.filter=`drop-shadow(${css})`;}
 el.append(e);if(i===selected&&s===slide()){e.dataset.element=String(j);}}}
// Avoid rebuilding the object picker on selection or geometry-only edits.
function syncElementPicker(sel,items,index){
 const labels=items.map((o,j)=>`${j+1}. ${o.kind==='text'?(o.text.slice(0,32)||'Текст'):(shapeNames[o.kind]||o.kind)}`);
 if(sel.options.length!==labels.length){
  sel.replaceChildren(...labels.map((label,j)=>{const opt=E('option','',label);opt.value=String(j);return opt}));
 }else for(let j=0;j<labels.length;j++)if(sel.options[j].textContent!==labels[j])sel.options[j].textContent=labels[j];
 const value=String(index);if(sel.value!==value)sel.value=value;
}
function syncFree(){const panel=$('freePanel');panel.hidden=slide().layout!=='free';if(panel.hidden)return;if(elementSlide!==slide()){elementSlide=slide();elementIndex=0}const items=freeItems();elementIndex=Math.min(elementIndex,items.length-1);if(elementIndex<0&&items.length)elementIndex=0;const sel=$('elementSelect');syncElementPicker(sel,items,elementIndex);const o=items[elementIndex];$('elementFields').hidden=!o;$('elementDelete').disabled=$('elementFront').disabled=!o;if(o){$('elementW').min=$('elementH').min=String(elementMinSize(o.kind));for(const [key,id] of Object.entries({text:'elementText',x:'elementX',y:'elementY',w:'elementW',h:'elementH',font:'elementFont',color:'elementColor'}))$(id).value=o[key];$('elementBold').checked=o.bold;syncEffects(o);$('elementText').disabled=$('elementFont').disabled=$('elementBold').disabled=o.kind!=='text'}for(const node of $('stage').querySelectorAll('[data-element]'))node.classList.toggle('active',Number(node.dataset.element)===elementIndex)}
// Find a place for a new text block without moving existing objects.
// Shapes remain intentional backgrounds; existing text and photos are obstacles.
function textInsertionPlacement(items,w,h){
 const obstacles=items.filter(o=>!o.hidden&&(o.opacity??100)>0&&['text','photo'].includes(o.kind)&&[o.x,o.y,o.w,o.h].every(Number.isFinite));
 const gap=2,maxX=100-w,maxY=100-h;
 const xs=[Math.min(10,maxX),Math.min(5,maxX),maxX,0,...obstacles.flatMap(o=>[o.x-w-gap,o.x+o.w+gap])];
 const ys=[Math.min(15,maxY),Math.min(5,maxY),maxY,0,...obstacles.flatMap(o=>[o.y-h-gap,o.y+o.h+gap])];
 const overlap=(x,y,o)=>Math.max(0,Math.min(x+w,o.x+o.w)-Math.max(x,o.x))*Math.max(0,Math.min(y+h,o.y+o.h)-Math.max(y,o.y));
 let best=null,score=Infinity,overlapArea=Infinity;
 for(const x of xs)for(const y of ys){
  if(x<0||y<0||x>maxX||y>maxY)continue;
  const area=obstacles.reduce((n,o)=>n+overlap(x,y,o),0);
  const distance=(x-10)**2+(y-15)**2;
  if(area<overlapArea-.001||(Math.abs(area-overlapArea)<=.001&&distance<score)){best={x,y};overlapArea=area;score=distance}
 }
 return {...(best||{x:0,y:0}),overlap:overlapArea>.01};
}
window.textInsertionPlacement=textInsertionPlacement;
function addElement(kind,preset={}){
 if(slide().layout!=='free'){notice('Сначала успешно преобразуйте слайд в свободный холст.');return}
 const items=freeItems();
 if(items.length>=40){notice('Максимум 40 элементов на слайде');return}
 const t=themeOf(slide()),candidate=validElements([{kind,text:kind==='text'?'Новый текст':'',x:10,y:15,w:40,h:15,font:24,color:kind==='text'?t.fg:t.ac,bold:false,...preset}])[0];
 let crowded=false;
 if(kind==='text'&&!Object.hasOwn(preset,'x')&&!Object.hasOwn(preset,'y')){
  const place=textInsertionPlacement(items,candidate.w,candidate.h);
  candidate.x=place.x;candidate.y=place.y;crowded=place.overlap;
  // If the original box cannot fit, try narrower readable text fields.
  if(crowded){
   for(const scale of [.8,.65,.5]){
    const w=Math.max(18,candidate.w*scale),h=candidate.h;
    const next=textInsertionPlacement(items,w,h);
    if(!next.overlap){candidate.x=next.x;candidate.y=next.y;candidate.w=w;crowded=false;break}
   }
  }
 }
 items.push(candidate);elementIndex=items.length-1;changed();
 if(crowded)notice('Свободного места недостаточно. Переместите новый текстовый блок, чтобы избежать наложения.');
}
for(const [id,kind] of [['addText','text'],['addRect','rect'],['addEllipse','ellipse']])$(id).onclick=()=>addElement(kind);
$('elementSelect').onchange=()=>{elementIndex=Number($('elementSelect').value);syncFree()};$('elementDelete').onclick=()=>{freeItems().splice(elementIndex,1);changed()};$('elementFront').onclick=()=>{const items=freeItems();items.push(...items.splice(elementIndex,1));elementIndex=items.length-1;changed()};
for(const [key,id] of Object.entries({text:'elementText',x:'elementX',y:'elementY',w:'elementW',h:'elementH',font:'elementFont',color:'elementColor',bold:'elementBold'}))$(id).onchange=()=>{const items=freeItems(),item=items[elementIndex];if(!item)return;
 if(key==='text'&&window.revisionTarget&&window.revisedSlide){
  const target=window.revisionTarget(slide(),null,elementIndex),value=$(id).value,next=target&&window.revisedSlide(slide(),target,value);
  if(next){Object.assign(slide(),next);changed();return}
  if(!target||target.mapping?.kind!=='independent'||value.trim()){syncFree();notice('Текст не изменён: поле защищено или нарушены ограничения исходного содержания.');return}
 }
 items[elementIndex]=validElements([{...item,[key]:key==='bold'?$(id).checked:$(id).value}])[0];changed()};
$('stage').addEventListener('pointerdown',e=>{const node=e.target.closest('[data-element]');if(!node||slide().layout!=='free'||e.button!==0)return;e.preventDefault();elementIndex=Number(node.dataset.element);syncFree();const target=slide(),item=freeItems()[elementIndex],r=node.parentElement.getBoundingClientRect(),startX=e.clientX,startY=e.clientY,x=item.x,y=item.y;node.setPointerCapture(e.pointerId);const move=ev=>{item.x=Math.round(clamp(x+(ev.clientX-startX)/r.width*100,0,100-item.w,x)*10)/10;item.y=Math.round(clamp(y+(ev.clientY-startY)/r.height*100,0,100-item.h,y)*10)/10;node.style.left=item.x+'%';node.style.top=item.y+'%';$('elementX').value=item.x;$('elementY').value=item.y};const end=()=>{node.removeEventListener('pointermove',move);node.removeEventListener('pointerup',end);node.removeEventListener('pointercancel',end);if(slide()===target&&(item.x!==x||item.y!==y))changed()};node.addEventListener('pointermove',move);node.addEventListener('pointerup',end);node.addEventListener('pointercancel',end)});
function exportFree(p,ppt,s,t,warn=()=>{},pictureSizes=new Map()){
 for(const o of s.elements||[]){
  if(o.hidden)continue;
  const geo={x:o.x*13.333333/100,y:o.y*7.5/100,w:o.w*13.333333/100,h:o.h*7.5/100},transparency=100-effectOpacity(o);
  if(o.kind==='text'){
   const font=o.fontFace||t.font;
   let actual=o.font;
   if(transparency<100&&o.text.trim()){
    const fitted=exportTextFit(o.text,geo.w,geo.h,o.font,font,o.bold,o);
    // Write the measured size into the actual native text run. Relying on
    // viewer-specific automatic shrinking produces inconsistent results.
    actual=Math.min(o.font,fitted.size);
    if(!fitted.fits)warn('Свободный текстовый объект может не поместиться даже при 8 pt.');
    const role=o.y>=87?'footer':o.y<15&&o.font>=20?'heading':o.y<15?'label':'body';
    const warning=exportFontWarning(o.text,actual,o.font,role);
    if(warning)warn(warning);
    else if(actual<o.font)warn('Размер шрифта свободного объекта при экспорте: '+o.font+' → '+actual+' pt.');
   }
   p.addText(o.text,{...geo,fontFace:font,fontSize:actual,color:col(o.color),transparency,bold:o.bold,italic:!!o.italic,underline:o.underline?{style:'sng'}:false,align:o.align||'left',margin:0,fit:'shrink',valign:o.verticalAlign||'mid',lineSpacingMultiple:(o.lineSpacing??115)/100,charSpacing:o.letterSpacing??0});
  }else if(o.kind==='photo'){
   p.addImage({data:o.image,...imageFit(o.image,geo.x,geo.y,geo.w,geo.h,pictureSizes),transparency,altText:o.alt||'Иллюстрация'});
  }else{
   p.addShape(ppt.ShapeType[o.kind]||ppt.ShapeType.rect,{...geo,fill:{color:col(o.color),transparency},line:{color:col(o.color),transparency:100},...(shadowSpec[o.shadow]?{shadow:{...shadowSpec[o.shadow]}}:{})});
  }
 }
}
function syncEffects(o){$('elementOpacity').value=effectOpacity(o);$('elementOpacityValue').textContent=effectOpacity(o)+'%';$('elementItalic').checked=!!o.italic;$('elementUnderline').checked=!!o.underline;$('elementAlign').value=o.align||'left';$('elementFontFace').value=o.fontFace||'';$('elementLineSpacing').value=o.lineSpacing??115;$('elementLetterSpacing').value=o.letterSpacing??0;$('elementVerticalAlign').value=o.verticalAlign||'mid';$('elementShadow').value=o.shadow||'none';$('textEffects').hidden=o.kind!=='text';$('shapeEffects').hidden=o.kind==='text'||o.kind==='photo';$('photoEffects').hidden=o.kind!=='photo';$('photoAlt').value=o.alt||'';$('elementColor').disabled=o.kind==='photo';}
for(const [key,id] of Object.entries({opacity:'elementOpacity',italic:'elementItalic',underline:'elementUnderline',align:'elementAlign',fontFace:'elementFontFace',lineSpacing:'elementLineSpacing',letterSpacing:'elementLetterSpacing',verticalAlign:'elementVerticalAlign',shadow:'elementShadow'}))$(id).onchange=()=>{const a=freeItems(),o=a[elementIndex];if(!o)return;const field=$(id);a[elementIndex]=validElements([{...o,[key]:field.type==='checkbox'?field.checked:field.value}])[0];changed()};
$('elementOpacity').oninput=()=>{$('elementOpacityValue').textContent=$('elementOpacity').value+'%'};
$('resetEffects').onclick=()=>{const a=freeItems(),o=a[elementIndex];if(!o)return;a[elementIndex]=validElements([{...o,opacity:100,italic:false,underline:false,align:'left',fontFace:'',lineSpacing:115,letterSpacing:0,verticalAlign:'mid',shadow:'none'}])[0];changed()};
function recommend(s){
 if(s.layout==='free'||s.layout==='title'||s.layout==='quote')return s.layout;
 if(s.image)return 'image';
 return recommendedStructuredLayout(s,{requireSource:false})||'body';
}
$('autoLayout').onclick=()=>{const s=slide(),next=recommend(s);if(next===s.layout){notice('Текущий макет уже подходит по структуре данных');return}if(!confirm('Применить макет: '+[...$('layout').options].find(o=>o.value===next).text+'? Текст не будет изменён.'))return;s.layout=next;delete s.cover;changed()};
// Estimate text contrast only on known solid backgrounds; photos and partial overlaps are uncertain.
function freeTextBackground(s,o,t){let bg=t.bg;for(const other of s.elements||[]){if(other===o)break;if(other.hidden||other.kind==='text'||effectOpacity(other)===0)continue;const overlap=other.x<o.x+o.w&&o.x<other.x+other.w&&other.y<o.y+o.h&&o.y<other.y+other.h;if(!overlap)continue;const covers=['rect','roundRect'].includes(other.kind)&&other.x<=o.x&&other.y<=o.y&&other.x+other.w>=o.x+o.w&&other.y+other.h>=o.y+o.h;if(covers){const opacity=effectOpacity(other);bg=opacity===100?other.color:bg?blendedColor(other.color,bg,opacity):null}else bg=null}return bg}
function inspect(s){const t=themeOf(s),r=[];if(s.layout==='free'){if(!s.elements?.some(o=>!o.hidden))r.push('Пустой холст');for(const o of s.elements||[])if(!o.hidden&&o.kind==='text'&&o.text.trim()){const start=t.gradient==='horizontal'?o.x/100:o.y/100,end=t.gradient==='horizontal'?(o.x+o.w)/100:(o.y+o.h)/100;const bgs=gradientColors(t,start,end).map(bg=>freeTextBackground(s,o,{...t,bg})).filter(Boolean);if(bgs.some(bg=>contrast(bg,blendedColor(o.color,bg,effectOpacity(o)))<4.5))r.push('Низкий контраст текста свободного элемента (известный фон)')}return [...new Set(r)]}if(!s.heading.trim())r.push('Нет заголовка');if(s.heading.length>95)r.push('Длинный заголовок');if(themeContrast(t,t.fg)<4.5)r.push('Низкий контраст текста');if(s.layout==='body'&&(lines(s.body).length>8||s.body.length>440))r.push('Перегруженный текст');if(s.layout==='chart'){if(!chartData(s.body).length||chartData(s.body).length!==lines(s.body).length)r.push('Некорректные данные диаграммы');if(!s.source.trim())r.push('Не указан источник диаграммы')}if(s.layout==='image'&&!s.image)r.push('Нет изображения');if(s.layout==='image'&&s.image&&!s.imageAlt)r.push('Нет описания изображения');if(s.layout==='comparison'&&comparisonData(s.body).length!==2)r.push('Нужны две колонки');if(['process','metrics'].includes(s.layout)&&pairs(s.body).length>4)r.push('Больше четырёх карточек');return r}
$('audit').onclick=()=>{const panel=$('auditResults');panel.replaceChildren();let total=0;for(const [i,s] of project.slides.entries()){const problems=inspect(s);if(!problems.length)continue;total+=problems.length;const row=E('div','auditrow');row.append(E('strong','',`Слайд ${i+1}: ${s.heading}`));for(const p of problems)row.append(E('div','muted',p));const btn=E('button','','Перейти к слайду');btn.onclick=()=>{selected=i;refresh();$('auditDialog').hidden=true};row.append(btn);panel.append(row)}panel.prepend(E('p','',total?`Замечаний: ${total}`:'Структурных замечаний не найдено. Факты не проверялись.'));$('auditDialog').hidden=false};$('auditClose').onclick=()=>$('auditDialog').hidden=true;
// Convert without silently truncating the 1500-character body to a 500-character object.
function freeTextChunks(value,limit=500){
 limit=Math.max(2,Math.min(500,Math.floor(Number(limit)||500)));
 const parts=[];let rest=String(value||'');
 while(rest.length>limit){
  let end=limit;const cut=rest.lastIndexOf('\n',limit-1);
  if(cut>=limit/2)end=cut+1;
  else{const space=rest.lastIndexOf(' ',limit-1);if(space>=limit/2)end=space+1}
  if(/[\uD800-\uDBFF]$/.test(rest.slice(0,end)))end--;
  parts.push(rest.slice(0,end));rest=rest.slice(end);
 }
 if(rest)parts.push(rest);
 return parts;
}
function convertToFreeSlide(source,t){
 if(source.layout==='free')return null;
 const elements=[],fg=t.fg,ac=themeContrast(t,t.ac)>=4.5?t.ac:fg;
 let valid=true;
 function text(value,x,y,w,h,preferred,min,bold=false,color=fg){
  if(!value)return;
  if(value.length>500){valid=false;return}
  const fit=exportTextFit(value,w*13.333333/100,h*7.5/100,preferred,t.font,bold);
  if(!fit.fits||fit.size<min){valid=false;return}
  elements.push({kind:'text',text:value,x,y,w,h,font:fit.size,bold,color,verticalAlign:'mid'});
 }
 const picture=source.layout==='image'&&!!source.image, right=source.imageSide==='right';
 const x=picture?(right?6:54):6,w=picture?40:88;
 text(source.kicker,6,3,88,7,14,10,false,ac);
 text(source.heading,6,11,88,21,34,20,true);
 elements.push({kind:'rect',x:6,y:33,w:14,h:0.6,color:ac});
 if(picture)elements.push({kind:'photo',image:source.image,alt:source.imageAlt||'',x:right?51:6,y:38,w:43,h:48});
 const parts=freeTextChunks(source.body),total=parts.reduce((n,v)=>n+Math.max(1,v.length),0);
 let y=37;
 for(const part of parts){
  const h=parts.length===1?49:5+(49-5*parts.length)*Math.max(1,part.length)/total;
  if(h<5){valid=false;break}
  text(part,x,y,w,h,24,16);y+=h;
 }
 text(source.source,6,91,88,7,12,10);
 if(!valid||elements.length>40)return null;
 const normalized=validElements(elements);
 if(normalized.length!==elements.length||elements.some((e,i)=>e.kind==='text'&&e.text!==normalized[i].text||e.kind==='photo'&&(e.image!==normalized[i].image||e.alt!==normalized[i].alt)))return null;
 const next={...source,layout:'free',elements:normalized};
 if(source.layout==='title')next.cover=true;else delete next.cover;
 return next;
}
window.freeTextChunks=freeTextChunks;
window.convertToFreeSlide=convertToFreeSlide;
const oldLayout=$('layout').onchange;
$('layout').onchange=()=>{
 const s=slide(),next=$('layout').value;if(next===s.layout)return;
 const restore=()=>{$('layout').value=s.layout};
 if(next==='free'){
  const candidate=convertToFreeSlide(s,themeOf(s));
  if(!candidate){restore();notice('Не удалось разместить весь текст на свободном холсте читаемым шрифтом. Сократите текст или разделите слайд.');return}
  if(s.layout==='chart'&&!confirm('Свободный холст сохранит все исходные строки диаграммы как редактируемый текст, а не как диаграмму. Продолжить?')){restore();return}
  if(s.elements?.length){
   if(project.slides.length>=100||!confirm('У слайда уже есть сохранённые объекты. Создать новый свободный слайд рядом, не заменяя исходный?')){restore();return}
   project.slides.splice(selected+1,0,candidate);selected++;elementSlide=null;changed();return;
  }
  Object.assign(s,candidate);elementSlide=null;changed();return;
 }
 if(s.layout==='free'&&s.elements?.length){
  if(project.slides.length>=100){restore();notice('Лимит 100 слайдов: свободный оригинал защищён. Освободите место для копии.');return}
  if(!confirm('Создать рядом слайд в выбранном макете на основе исходных полей? Свободный оригинал и все его объекты останутся без изменений.')){restore();return}
  const clone={...s,layout:next,elements:[]};delete clone.cover;
  // Recover a unique photograph only for the image layout; never guess among several.
  if(next==='image'&&!clone.image){const photos=s.elements.filter(o=>o.kind==='photo'&&!o.hidden&&(o.opacity??100)>0);if(photos.length===1){clone.image=photos[0].image;clone.imageAlt=photos[0].alt}}
  project.slides.splice(selected+1,0,clone);selected++;changed();return;
 }
 oldLayout();syncFree();
};
refresh();historyButtons();
