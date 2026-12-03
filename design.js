'use strict';
(()=>{
const familyByAudience={science:'science',business:'business',education:'education',state:'state',creative:'editorial',tech:'tech'};
const variants={calm:'Сдержанный',editorial:'Редакционный',contrast:'Контрастный'};
const copy=o=>JSON.parse(JSON.stringify(o));
function accessible(bg,fg,min=4.5){if(contrast(bg,fg)>=min)return fg;for(let i=1;i<=20;i++){const c=mix(fg,contrast(bg,'#000000')>contrast(bg,'#ffffff')?'#000000':'#ffffff',i/20);if(contrast(bg,c)>=min)return c}return contrast(bg,'#000000')>contrast(bg,'#ffffff')?'#000000':'#ffffff'}
function palette(audience,profile){const t=themes.find(t=>t.id===familyByAudience[audience])||themes[0];let bg=t.bg,fg=t.fg,ac=t.ac;if(profile==='editorial'){bg=mix('#ffffff',t.ac,.07);fg='#172033'}if(profile==='contrast'){bg='#111827';fg='#f8fafc';ac=mix(t.ac,'#ffffff',.45)}return validTheme({...t,id:'smart-'+audience+'-'+profile,name:t.name+' / '+variants[profile],bg,fg:accessible(bg,fg),ac:accessible(bg,ac),style:'classic'})}
// Do not reinterpret narrative prose or alter specialized slides. A change must preserve every input row.
function safeLayout(s){
 if(['metrics','process','comparison','chart'].includes(s.layout)&&layoutFallbackReason(s))return 'body';
 if(s.layout==='comparison'&&!comparisonData(s.body).every(([title,body])=>title.trim()&&body.trim()))return 'body';
 if(s.layout!=='body')return s.layout;
 if(s.image&&s.body.length<=250)return 'image';
 return recommendedStructuredLayout(s,{requireSource:true})||s.layout;
}
// Cache only within a synchronous finishing pass. Images are excluded because
// their decoding can change layout, and large keys would waste memory.
let measurementCache=null;
function visibleIssues(s,i){
 if(!measurementCache||s.image||s.elements?.some(o=>o.image))return measureVisibleIssues(s,i);
 const key=JSON.stringify([i,themeOf(s),s]);if(key.length>16000)return measureVisibleIssues(s,i);
 if(measurementCache.has(key))return measurementCache.get(key).slice();
 const out=measureVisibleIssues(s,i);
 if(measurementCache.size<256)measurementCache.set(key,out.slice());
 return out;
}
function inspectRenderedGeometry(art){
 const out=[],within=(r,outer)=>r.left>=outer.left-2&&r.right<=outer.right+2&&r.top>=outer.top-2&&r.bottom<=outer.bottom+2;
 const overflow=e=>e.scrollHeight>e.clientHeight+3||e.scrollWidth>e.clientWidth+3;
 const frame=art.getBoundingClientRect(),foot=art.querySelector('.foot'),footRect=foot?.getBoundingClientRect(),footTop=footRect?.top??frame.bottom;
 const content=art.querySelector('.content'),heading=art.querySelector('h1'),kicker=art.querySelector('.kicker');
 if(content&&(overflow(content)||content.getBoundingClientRect().bottom>footTop+2||!within(content.getBoundingClientRect(),frame)))out.push('Текст или блок заходит в нижнюю область');
 if(heading&&(overflow(heading)||heading.getBoundingClientRect().bottom>footTop||!within(heading.getBoundingClientRect(),frame)))out.push('Заголовок не помещается');
 if(kicker&&(overflow(kicker)||!within(kicker.getBoundingClientRect(),frame)||heading&&kicker.getBoundingClientRect().bottom>heading.getBoundingClientRect().top+2))out.push('Надзаголовок не помещается');
 if(foot&&(overflow(foot)||!within(footRect,frame)||[...foot.children].some(e=>overflow(e)||!within(e.getBoundingClientRect(),footRect))))out.push('Подпись источника или номер слайда не помещается');
 if(heading&&content&&heading.getBoundingClientRect().bottom>content.getBoundingClientRect().top+2)out.push('Возможное наложение заголовка и содержания');
 for(const e of art.querySelectorAll('.imagecaption,.item,.comparecard,.freeobj.text')){
  if(overflow(e)||!within(e.getBoundingClientRect(),frame)){out.push('Содержимое объекта обрезается');break}
 }
 for(const e of art.querySelectorAll('.chartrow label,.chartrow span')){
  if(overflow(e)||!within(e.getBoundingClientRect(),frame)){out.push('Подпись диаграммы сокращается');break}
 }
 const grid=art.querySelector('.imagegrid');
 if(grid&&(grid.getBoundingClientRect().bottom>footTop+2||!within(grid.getBoundingClientRect(),frame)))out.push('Изображение или подпись заходит в нижнюю область');
 return out;
}
function measureVisibleIssues(s,i){
 const host=E('div','designMeasure');host.setAttribute('aria-hidden','true');
 const art=renderSlide(s,-1);host.append(art);document.body.append(host);
 try{return inspectRenderedGeometry(art)}finally{host.remove()}
}
function structural(s){const reason=layoutFallbackReason(s);return reason?[reason]:[]}
// Keep the largest readable size unless shrinking actually resolves a warning.
function bestVisibleFit(s,i){let best=s,issues=visibleIssues(s,i);if(!issues.length)return best;for(const n of [110,100,90,80].filter(n=>n<validSize(s.size))){const candidate={...s,size:n},next=visibleIssues(candidate,i);if(next.length<issues.length&&next.every(x=>issues.includes(x))){best=candidate;issues=next}if(!issues.length)break}return best}
// Never accept a layout switch that introduces a new measurable defect.
function checkedLayout(s,i){const layout=safeLayout(s);if(layout===s.layout)return s;const before=new Set([...structural(s),...visibleIssues(s,i)]),next={...s,layout};return [...structural(next),...visibleIssues(next,i)].every(x=>before.has(x))?next:s}
function plan(original,opts){const deck=copy(original),base=palette(opts.audience,opts.profile);deck.theme=base;let changes=0,protectedCount=0;const issues=[];deck.slides=deck.slides.map((s,i)=>{const prev=original.slides[i];if(s.layout==='free'||s.elements?.length||(opts.preserve&&s.theme&&!s.theme.id.startsWith('smart-'))){s.theme=copy(prev.theme||original.theme);protectedCount++}else{if(opts.layout)s=checkedLayout(s,i);const style=s.layout==='title'||s.layout==='quote'?'frame':opts.profile==='editorial'&&i%3===0?'stripe':'classic';s.theme=validTheme({...base,style});if(s.layout==='image'&&opts.profile==='editorial')s.imageSide=i%2?'left':'right';if(opts.fit){s=bestVisibleFit(s,i)}if(s.layout!==prev.layout||validSize(s.size)!==validSize(prev.size)||s.imageSide!==prev.imageSide||JSON.stringify(s.theme)!==JSON.stringify(prev.theme||original.theme))changes++}
const warnings=[...structural(s),...visibleIssues(s,i)];if(warnings.length)issues.push({index:i,warnings});return s});return {deck,changes,protectedCount,issues}}
let pending=null,source=null,comparison=null;
function clearComparison(){comparison=null;$('designComparePanel').hidden=true;$('designCompareCards').replaceChildren();$('designCompareSlide').replaceChildren()}
function showComparison(){if(!comparison)return;const i=Number($('designCompareSlide').value)||0, list=$('designCompareCards');list.replaceChildren();const active=$('designProfile').value;
for(const [profile,result] of comparison){const s=result.deck.slides[i],card=E('article','designVariant'+(profile===active?' active':''));const button=E('button','',profile===active?'Выбрано':'Выбрать вариант');button.type='button';button.setAttribute('aria-pressed',String(profile===active));button.onclick=()=>{$('designProfile').value=profile;preview(result);showComparison()};card.append(E('strong','',variants[profile]),renderSlide(s,i),E('p','muted',`Слайдов с замечаниями: ${result.issues.length} из ${result.deck.slides.length}. Защищено: ${result.protectedCount}.`));const issues=result.issues.find(x=>x.index===i);card.append(E('p','muted',issues?issues.warnings.join('; '):'На этом слайде замечаний не найдено.'),button);list.append(card)}
const min=Math.min(...comparison.map(([,r])=>r.issues.length)),best=comparison.filter(([,r])=>r.issues.length===min).map(([k])=>variants[k]);$('designCompareHint').textContent=`Меньше всего слайдов с замечаниями: ${best.join(', ')} (${min}). Это не оценка художественного качества. Выберите стиль, затем нажмите «Применить дизайн».`}
$('designCompare').onclick=()=>{if(!source)return;const original=JSON.parse(source),options=opts();comparison=Object.keys(variants).map(profile=>[profile,profile===options.profile&&pending?pending:plan(original,{...options,profile})]);const select=$('designCompareSlide');select.replaceChildren();original.slides.forEach((s,i)=>{const o=E('option','',`${i+1}. ${s.heading}`);o.value=String(i);select.append(o)});select.value=String(Math.min(selected,original.slides.length-1));$('designComparePanel').hidden=false;showComparison()};
$('designCompareSlide').onchange=showComparison;
function opts(){return {audience:$('designAudience').value,profile:$('designProfile').value,preserve:$('designPreserve').checked,layout:$('designLayouts').checked,fit:$('designFit').checked}}
function preview(result=null){if(!source)return;pending=result||plan(JSON.parse(source),opts());const list=$('designPreviews');list.replaceChildren();const sample=[...new Set([0,Math.min(1,pending.deck.slides.length-1),pending.deck.slides.length-1])];for(const i of sample){const s=pending.deck.slides[i],card=E('div','designPreviewCard');card.append(E('strong','',`Слайд ${i+1} · ${s.heading}`),renderSlide(s,i));list.append(card)}$('designSummary').textContent=`Изменено: ${pending.changes} · защищено: ${pending.protectedCount} · с замечаниями: ${pending.issues.length}. Содержание не изменено.`;const alerts=$('designIssues');alerts.replaceChildren();for(const x of pending.issues)alerts.append(E('li','',`Слайд ${x.index+1}: ${x.warnings.join('; ')}`));$('designApply').disabled=false}
$('smartDesign').onclick=()=>{clearComparison();source=JSON.stringify(project);$('designDialog').hidden=false;preview()};for(const id of ['designAudience','designProfile','designPreserve','designLayouts','designFit'])$(id).onchange=()=>{clearComparison();preview()};
$('designCancel').onclick=()=>{$('designDialog').hidden=true;clearComparison();pending=null;source=null};$('designApply').onclick=()=>{if(!pending||source!==JSON.stringify(project)){notice('Проект изменился: откройте дизайнер заново');$('designCancel').click();return}project=validate(pending.deck);$('designCancel').click();changed();notice('Дизайн применён. Можно отменить одним действием.')};
// A manual deck-wide theme replaces generated overrides, not user-authored ones.
const previousApplyTheme=applyTheme;applyTheme=function(t){if(scope==='deck'){for(const s of project.slides)if(s.layout!=='free'&&s.theme?.id.startsWith('smart-'))s.theme=null}previousApplyTheme(t)};
// Add browser-based checks to the existing audit without replacing content/structure checks.
const previousAudit=$('audit').onclick;$('audit').onclick=()=>{previousAudit();const panel=$('auditResults');const section=E('section','auditrow');section.append(E('strong','','Визуальная проверка (эталонный холст 960 × 540)'));let count=0;for(const [i,s] of project.slides.entries()){const arr=[...structural(s),...visibleIssues(s,i)];if(arr.length){count+=arr.length;const p=E('p','muted',`Слайд ${i+1}: ${arr.join('; ')}`);section.append(p)}}if(!count)section.append(E('p','muted','Обрезание и переполнение не обнаружены. Это не проверка PowerPoint.'));panel.append(section)};
// v0.26: conservative automatic repair, with explicit review.
function repairIssues(s,i){const t=themeOf(s);return [...new Set([...inspect(s),...structural(s),...visibleIssues(s,i),...(s.layout!=='free'&&themeContrast(t,t.ac)<4.5?['Низкий контраст акцента']:[])])]}
function repairProtected(s){return s.layout==='free'||!!s.elements?.length||!!(s.theme&&!s.theme.id.startsWith('smart-'))}
function repairFit(s,i){let best=s,issues=repairIssues(s,i);for(const n of [110,100,90,80].filter(n=>n<validSize(s.size))){const candidate={...s,size:n},next=repairIssues(candidate,i);if(next.length<issues.length&&next.every(x=>issues.includes(x))){best=candidate;issues=next}if(!issues.length)break}return best}
function repairOne(s,i,budget){const before=repairIssues(s,i);if(!before.length||repairProtected(s))return null;let next=copy(s),actions=[];const t=themeOf(s);if(themeContrast(t,t.fg)<4.5||themeContrast(t,t.ac)<4.5){const fixed=validTheme({...t,id:'smart-repair',fg:accessible(t.bg,t.fg),ac:accessible(t.bg,t.ac)});if(themeContrast(fixed,fixed.fg)<4.5||themeContrast(fixed,fixed.ac)<4.5){delete fixed.gradient;delete fixed.gradientEnd}next.theme=fixed;actions.push('Улучшен контраст')}
if(['chart','metrics','process','comparison'].includes(next.layout)&&layoutFallbackReason(next)){
 const proposed={...next,layout:'body'},oldIssues=repairIssues(next,i),newIssues=repairIssues(proposed,i);
 if(newIssues.length<oldIssues.length&&newIssues.every(w=>oldIssues.includes(w))){next=proposed;actions.push('Несовместимый макет заменён текстовым без потери строк')}
}
const fitted=repairFit(next,i);if(fitted.size!==next.size)actions.push('Уменьшен размер текста');next=fitted;
let parts=[next];const remaining=repairIssues(next,i);
if(s.layout==='body'&&!s.image&&s.body&&!lines(s.body).some(r=>r.includes('|')||r==='---')&&remaining.some(x=>/Перегруженный текст|Более 8 тезисов|нижнюю область|обрезается/.test(x))){
 const groups=[];let current=[];for(const row of s.body.split('\n')){if(current.length&&(current.filter(x=>x.trim()).length>=5||current.join('\n').length+1+row.length>360)){groups.push(current.join('\n'));current=[]}current.push(row)}if(current.length)groups.push(current.join('\n'));
 if(groups.length>1&&groups.length-1<=budget&&groups.every(x=>x.trim())&&groups.join('\n')===s.body){const proposed=groups.map((body,j)=>repairFit({...next,body,notes:j?'':s.notes},i+j));const after=[...new Set(proposed.flatMap((p,j)=>repairIssues(p,i+j)))];if(after.length<remaining.length&&after.every(x=>remaining.includes(x))){parts=proposed;actions.push(`Разделено на ${groups.length} слайда(ов) без удаления текста`)}}
}
const after=[...new Set(parts.flatMap((p,j)=>repairIssues(p,i+j)))];if(!actions.length||after.length>=before.length||!after.every(x=>before.includes(x)))return null;return {i,before,after,actions,parts}}
// A purpose-built cover with the original title, subtitle and source retained.
// Five coordinated design systems, with editable, content-preserving compositions.
function systemComposition(s,t,i,requestedVariant=null){
 const family=t.family||t.id;
 if(!['system-journal','system-studio','system-academic','system-brief','system-atlas'].includes(family)||s.image||s.elements?.length||!s.heading.trim()||hasGradient(t))return null;
 const cover=s.layout==='title',rows=lines(s.body);
 const dense=rows.length>=4;
 const choice=Number.isInteger(requestedVariant)&&requestedVariant>=0&&requestedVariant<(rows.length===1||dense?3:4)?requestedVariant:null;
 if(!cover&&(s.layout!=='body'||!rows.length||rows.length>6||s.body.length>(dense?420:325)||rows.some(v=>v.includes('|')||v.includes('→')||dense&&/^\s*(?:\d+[.)]|[IVX]+[.)])\s+/iu.test(v))))return null;
 const a=[],fg=accessible(t.bg,t.fg),ac=accessible(t.bg,t.ac,3),tint=mix(t.bg,t.ac,.12),soft=mix(t.bg,t.ac,.22),on=accessible(ac,t.bg),tintFg=accessible(tint,fg);
 const shape=(kind,x,y,w,h,color)=>a.push({kind,x,y,w,h,color});
 const rect=(x,y,w,h,color)=>shape('rect',x,y,w,h,color);
 let valid=true;
 const tx=(v,x,y,w,h,pref,bold,color,min=16,align='left')=>{
  if(!v.trim())return;
  const font=exportTextSize(v,w*13.333333/100,h*7.5/100,pref,t.font,bold);
  if(font<min)valid=false;
  a.push({kind:'text',text:v,x,y,w,h,font,bold,color,align});
 };
 // Additional asymmetric geometries retain the palette and all slide fields.
 // No numbering or implied chronology for unrelated statements.
 if(!cover&&dense){
  // The text order is preserved left-to-right, top-to-bottom. No artificial
  // numbering, links, or inferred importance is added to the source material.
  const variant=choice??i%3,inset=6,span=88;
  if(family==='system-brief'){rect(0,0,100,8,ac);tx(s.kicker,inset,1,span,6,13,false,on,10)}
  else if(family==='system-studio'){rect(inset,5,3,7,ac);tx(s.kicker,11,5,83,7,13,false,fg,10)}
  else if(family==='system-atlas'){rect(0,0,2,100,ac);tx(s.kicker,inset,5,span,7,13,false,fg,10)}
  else{rect(inset,5,span,.45,ac);tx(s.kicker,inset,7,span,7,13,false,fg,10)}
  tx(s.heading,inset,15,span,16,35,true,fg,22);
  const area={x:inset,y:35,w:span,h:49},gap=3;
  function card(v,x,y,w,h,mode){
   if(mode==='filled'){rect(x,y,w,h,tint);rect(x,y,w,.7,ac)}
   else if(mode==='rail'){rect(x,y,1.1,h,ac)}
   else{rect(x,y,w,.45,ac);rect(x,y+h-.45,w,.45,soft)}
   tx(v,x+3,y+1.5,w-6,h-3,24,false,mode==='filled'?tintFg:fg,17);
  }
  if(variant===0){
   const columns=rows.length===4?2:3,levels=Math.ceil(rows.length/columns);
   const h=(area.h-(levels-1)*gap)/levels;
   for(let j=0;j<levels;j++){
    const count=Math.min(columns,rows.length-j*columns),w=(area.w-(count-1)*gap)/count;
    for(let k=0;k<count;k++)card(rows[j*columns+k],area.x+k*(w+gap),area.y+j*(h+gap),w,h,'filled');
   }
  }else if(variant===1){
   const levels=Math.ceil(rows.length/2),h=(area.h-(levels-1)*gap)/levels,w=(area.w-gap)/2;
   rows.forEach((v,j)=>card(v,area.x+(j%2)*(w+gap),area.y+Math.floor(j/2)*(h+gap),w,h,'rail'));
  }else{
   // Stagger the proportions without changing the order or emphasizing a
   // particular claim using font weight. Odd rows occupy the full width.
   const levels=Math.ceil(rows.length/2),h=(area.h-(levels-1)*gap)/levels;
   for(let j=0;j<levels;j++){
    const k=j*2,y=area.y+j*(h+gap);
    if(k+1===rows.length){card(rows[k],area.x,y,area.w,h,'rule');continue}
    const left=(area.w-gap)*(j%2?.58:.42);
    card(rows[k],area.x,y,left,h,'rule');
    card(rows[k+1],area.x+left+gap,y,area.w-left-gap,h,'rule');
   }
  }
  rect(inset,89,span,.35,ac);tx(s.source,inset,92,span,5,11,false,fg,9);
 }else if(!cover&&rows.length>1&&choice!==null&&choice>=2){
  const inset=family==='system-atlas'?7:6;
  if(family==='system-brief'){rect(0,0,100,8,ac);tx(s.kicker,inset,1,88,6,13,false,on,10)}
  else{if(family==='system-atlas')rect(0,0,2,100,ac);else rect(inset,5,88,.5,ac);tx(s.kicker,inset,7,88,7,13,false,fg,10)}
  tx(s.heading,inset,15,88,17,36,true,fg,22);
  const panel=(v,x,y,w,h,primary)=>{
   const fill=primary&&family==='system-studio'?ac:tint;
   rect(x,y,w,h,fill);rect(x,y,w,1.1,primary?ac:soft);
   tx(v,x+3,y+4,w-6,h-8,primary?29:26,primary,accessible(fill,primary&&family==='system-studio'?on:fg),17);
  };
  if(choice===2){
   panel(rows[0],inset,36,43,47,true);
   const h=(47-(rows.length-2)*3)/(rows.length-1);
   rows.slice(1).forEach((v,j)=>panel(v,inset+47,36+j*(h+3),41,h,false));
  }else if(rows.length===3){
   panel(rows[0],inset,36,88,22,true);
   panel(rows[1],inset,61,42,22,false);panel(rows[2],inset+46,61,42,22,false);
  }else{
   panel(rows[0],inset,36,88,22,true);
   tx(rows[1],inset+12,63,76,19,27,false,fg,17);
   rect(inset,62,2,21,ac);
  }
  rect(inset,89,88,.35,ac);tx(s.source,inset,92,88,5,11,false,fg,9);
 }else if(family==='system-journal'){
  if(cover){
   rect(5,7,90,.5,ac);rect(5,92,90,.5,ac);rect(70,13,25,73,tint);
   shape('ellipse',74,19,17,30,soft);shape('ellipse',78,26,9,16,ac);rect(77,59,11,.6,ac);
   tx(s.kicker,7,10,59,8,15,true,fg,11);
   tx(s.heading,7,22,59,43,50,true,fg,27);
   tx(s.body,7,69,59,18,24,false,fg,17);
   tx(s.source,7,93,85,5,11,false,fg,9);
  }else{
   rect(6,5,88,.6,ac);tx(s.kicker,6,7,88,7,13,false,fg,10);
   tx(s.heading,6,15,88,17,36,true,fg,22);
   if(rows.length===1){
    const variant=choice??i%3;
    if(variant===0){
     rect(6,36,88,49,tint);rect(9,39,82,.6,ac);
     tx(rows[0],11,43,78,35,32,false,tintFg,20);
    }else if(variant===1){
     rect(6,36,1.2,49,ac);tx(rows[0],11,39,80,43,34,true,fg,20);
    }else{
     rect(6,36,20,1.2,ac);rect(6,40,20,44,tint);
     tx(rows[0],30,37,64,47,30,false,fg,20);
    }
   }
   else if((choice??i%2)===0){const w=(88-(rows.length-1)*4)/rows.length;rows.forEach((v,j)=>{const x=6+j*(w+4);rect(x,39,w,.6,ac);tx(v,x+1,43,w-2,39,26,false,fg,17)})}
   else{const h=49/rows.length;rows.forEach((v,j)=>{const y=36+j*h;rect(6,y,2,h-2,ac);tx(v,11,y+1,81,h-2,28,false,fg,17)})}
   rect(6,88,88,.4,ac);tx(s.source,6,92,88,5,11,false,fg,9);
  }
 }else if(family==='system-studio'){
  if(cover){
   rect(63,0,37,100,tint);shape('ellipse',69,14,25,45,soft);shape('ellipse',77,27,9,17,ac);rect(67,74,27,1,ac);
   tx(s.kicker,7,9,52,9,16,true,fg,11);
   tx(s.heading,7,22,52,46,49,true,fg,26);
   tx(s.body,7,73,52,15,24,false,fg,17);tx(s.source,7,93,86,5,11,false,fg,9);
  }else{
   rect(5,6,3,7,ac);tx(s.kicker,11,6,83,7,13,false,fg,10);
   tx(s.heading,6,15,88,17,37,true,fg,22);
   if(rows.length===1){
    const variant=choice??i%3;
    if(variant===0){rect(6,37,88,45,ac);tx(rows[0],11,41,78,37,34,true,on,20)}
    else if(variant===1){rect(6,37,88,1.2,ac);tx(rows[0],7,43,86,38,34,true,fg,20)}
    else{rect(6,36,88,48,tint);rect(6,36,2,48,ac);tx(rows[0],12,40,78,40,32,false,tintFg,20)}
   }
   else if((choice??i%2)===0){const h=50/rows.length;rows.forEach((v,j)=>{const y=35+j*h;rect(6,y,88,h-2,j===0?ac:tint);tx(v,9,y+1,82,h-4,27,j===0,j===0?on:tintFg,17)})}
   else{const w=(88-(rows.length-1)*3)/rows.length;rows.forEach((v,j)=>{const x=6+j*(w+3);rect(x,37,w,47,j===0?ac:tint);tx(v,x+2,41,w-4,39,25,j===0,j===0?on:tintFg,17)})}
   tx(s.source,6,92,88,5,11,false,fg,9);
  }
 }else if(family==='system-brief'){
  if(cover){
   rect(0,0,100,10,ac);
   tx(s.kicker,6,2,88,6,15,true,on,10);
   tx(s.heading,6,22,88,40,52,true,fg,26);
   rect(6,66,88,.8,ac);
   tx(s.body,6,71,88,17,26,false,fg,17);
   tx(s.source,6,93,88,5,11,false,fg,9);
  }else{
   rect(0,0,100,8,ac);tx(s.kicker,6,1,88,6,13,false,on,10);
   tx(s.heading,6,14,88,18,36,true,fg,22);
   if(rows.length===1){
    const variant=choice??i%3;
    if(variant===0){rect(6,36,88,47,tint);tx(rows[0],10,40,80,39,32,false,tintFg,20)}
    else if(variant===1){tx(rows[0],6,36,88,40,34,true,fg,20);rect(6,80,88,1.3,ac)}
    else{rect(6,36,22,47,ac);rect(32,36,62,47,tint);tx(rows[0],35,40,56,39,30,false,tintFg,20)}
   }else if((choice??i%2)===0){
    const w=(88-(rows.length-1)*3)/rows.length;
    rows.forEach((v,j)=>{const x=6+j*(w+3);rect(x,36,w,48,tint);rect(x,36,w,1.8,ac);tx(v,x+2,43,w-4,38,26,false,tintFg,17)});
   }else{
    const h=49/rows.length;
    rows.forEach((v,j)=>{const y=35+j*h;rect(6,y,88,h-2,tint);rect(6,y,1.2,h-2,ac);tx(v,10,y+1,82,h-4,26,false,tintFg,17)});
   }
   rect(6,89,88,.35,ac);tx(s.source,6,92,88,5,11,false,fg,9);
  }
 }else if(family==='system-atlas'){
  if(cover){
   rect(0,0,3,100,ac);
   tx(s.kicker,10,8,80,8,15,true,fg,11);
   tx(s.heading,10,20,80,45,48,true,fg,26,'center');
   rect(38,68,24,.8,ac);
   tx(s.body,12,73,76,15,24,false,fg,17,'center');
   tx(s.source,10,93,80,5,11,false,fg,9,'center');
  }else{
   rect(0,0,2,100,ac);
   tx(s.kicker,7,5,87,7,13,false,fg,10);
   tx(s.heading,7,15,87,17,36,true,fg,22);
   if(rows.length===1){
    const variant=choice??i%3;
    if(variant===0){rect(7,36,87,48,tint);tx(rows[0],11,40,79,40,32,false,tintFg,20)}
    else if(variant===1){rect(7,36,87,.6,ac);tx(rows[0],9,41,83,38,32,false,fg,20,'center')}
    else{rect(7,36,87,48,ac);tx(rows[0],12,40,77,40,30,false,on,20)}
   }else if((choice??i%2)===0){
    const w=(87-(rows.length-1)*4)/rows.length;
    rows.forEach((v,j)=>{const x=7+j*(w+4);rect(x,37,w,46,j%2?tint:soft);tx(v,x+2,41,w-4,38,25,false,accessible(j%2?tint:soft,fg),17)});
   }else{
    const h=49/rows.length;rows.forEach((v,j)=>{const y=35+j*h;rect(7,y,87,.45,ac);tx(v,9,y+1,83,h-3,26,false,fg,17)});
   }
   tx(s.source,7,92,87,5,11,false,fg,9);
  }
 }else{
  if(cover){
   rect(7,8,86,.7,ac);rect(7,12,86,.25,ac);rect(7,88,86,.4,ac);
   tx(s.kicker,8,16,84,8,15,true,fg,11,'center');
   tx(s.heading,10,27,80,40,47,true,fg,26,'center');
   tx(s.body,12,70,76,15,24,false,fg,17,'center');tx(s.source,7,92,86,5,11,false,fg,9,'center');
  }else{
   rect(6,5,88,.5,ac);tx(s.kicker,6,7,88,7,13,false,fg,10);
   tx(s.heading,6,15,88,17,35,true,fg,22);
   if(rows.length===1){
    const variant=choice??i%3;
    if(variant===0){rect(6,35,88,47,tint);rect(6,35,1,47,ac);tx(rows[0],11,39,78,39,32,false,tintFg,20)}
    else if(variant===1){rect(8,38,84,.45,ac);rect(8,81,84,.45,ac);tx(rows[0],10,42,80,35,30,false,fg,20,'center')}
    else{rect(6,35,25,1.1,ac);tx(rows[0],7,40,86,42,32,false,fg,20)}
   }
   else{const h=50/rows.length;rows.forEach((v,j)=>{const y=35+j*h;rect(6,y,88,.35,ac);tx(v,8,y+1,84,h-3,26,false,fg,17)})}
   rect(6,88,88,.4,ac);tx(s.source,6,92,88,5,11,false,fg,9);
  }
 }
 if(!valid)return null;
 const next={...s,layout:'free',...(cover?{cover:true}:{}),elements:validElements(a)};
 return safeVisual(s,next,i);
}
window.systemComposition=systemComposition;
function editorialCover(s,t,i){
 if(s.layout!=='title'||s.image||s.elements?.length||!s.heading.trim())return null;
 const a=[],fg=accessible(t.bg,t.fg),accent=accessible(t.bg,t.ac,3),tint=mix(t.bg,t.ac,.12);
 const rect=(x,y,w,h,color,kind='rect')=>a.push({kind,x,y,w,h,color});
 let valid=true;const tx=(text,x,y,w,h,preferred,bold,color,min)=>{if(!text.trim())return;const font=exportTextSize(text,w*13.333333/100,h*7.5/100,preferred,t.font,bold);if(font<min)valid=false;a.push({kind:'text',text,x,y,w,h,font,bold,color})};
 if(t.art==='minimal'){rect(7,4,16,5,accent);tx(s.kicker,7,12,86,9,16,true,fg,12);tx(s.heading,7,23,86,39,48,true,fg,26);tx(s.body,7,65,86,17,26,false,fg,18);tx(s.source,7,91,86,6,12,false,fg,9)}
 else if(t.art==='bold'){const on=contrast(accent,'#ffffff')>=4.5?'#ffffff':'#000000';rect(0,0,100,78,accent);rect(7,6,15,5,tint);tx(s.kicker,7,14,86,8,16,true,on,12);tx(s.heading,7,25,86,47,50,true,on,26);tx(s.body,7,81,86,10,23,false,fg,16);tx(s.source,7,93,86,5,11,false,fg,9)}
 else {rect(0,0,1.4,100,accent);rect(72,0,28,100,tint);rect(72,0,28,1.3,accent);rect(8,12,12,1,accent);
 tx(s.kicker,8,16,58,8,16,true,fg,12);tx(s.heading,8,29,60,37,48,true,fg,26);tx(s.body,8,70,60,15,25,false,fg,18);tx(s.source,8,92,60,5,11,false,fg,9)}
 if(!valid)return null;
 const next={...s,layout:'free',cover:true,elements:validElements(a)};
 return visibleIssues(next,i).length?null:next;
}
// Cover variants are native shapes and text, not flattened images.
// Long titles receive more usable area instead of a smaller type scale.
function coverComposition(s,t,i,variant=0){
 if(s.layout!=='title'||s.image||s.elements?.length||!s.heading.trim()||hasGradient(t))return null;
 const a=[],fg=accessible(t.bg,t.fg),ac=accessible(t.bg,t.ac,3),tint=mix(t.bg,t.ac,.12),on=accessible(ac,t.bg);
 const rect=(x,y,w,h,color)=>a.push({kind:'rect',x,y,w,h,color});
 let ok=true;const tx=(text,x,y,w,h,pref,bold,color,min,align='left')=>{
  if(!text.trim())return;
  const font=exportTextSize(text,w*13.333333/100,h*7.5/100,pref,t.font,bold);
  if(!Number.isFinite(font)||font<min)ok=false;
  a.push({kind:'text',text,x,y,w,h,font,bold,color,align});
 };
 const subtitle=!!s.body.trim();
 if(variant===0){
  // Wide editorial title; the bottom band is reserved for the subtitle.
  rect(6,7,88,.65,ac);rect(6,88,88,.45,ac);
  tx(s.kicker,7,10,86,8,16,true,fg,12);
  tx(s.heading,7,22,86,subtitle?39:60,52,true,fg,28);
  if(subtitle){rect(7,66,2,18,ac);tx(s.body,12,66,81,18,25,false,fg,17)}
 }else if(variant===1){
  // Framed title on a lightly tinted field, readable even with a long title.
  rect(4,4,92,82,tint);rect(4,4,92,.8,ac);rect(4,85,92,.8,ac);
  const ink=accessible(tint,fg);
  tx(s.kicker,10,9,80,8,16,true,ink,12,'center');
  tx(s.heading,10,22,80,subtitle?38:56,50,true,ink,28,'center');
  if(subtitle)tx(s.body,11,65,78,15,24,false,ink,17,'center');
 }else{
  // Accent field and separate light footer. No text is placed on a gradient.
  rect(0,0,100,subtitle?65:86,ac);rect(7,6,16,.9,on);
  tx(s.kicker,7,10,86,8,16,true,on,12);
  tx(s.heading,7,22,86,subtitle?37:58,52,true,on,28);
  if(subtitle)tx(s.body,7,69,86,16,25,false,fg,17);
 }
 tx(s.source,7,92,86,5,11,false,fg,9);
 if(!ok)return null;
 return safeVisual(s,{...s,layout:'free',cover:true,elements:validElements(a)},i);
}
function coverOptions(s,t,i){
 if(s.layout!=='title')return [];
 const options=[
  ['Авторская обложка',systemComposition(s,t,i)],
  ['Широкая типографика',coverComposition(s,t,i,0)],
  ['Центральная обложка',coverComposition(s,t,i,1)],
  ['Акцентная обложка',coverComposition(s,t,i,2)],
  ['Редакционная обложка',editorialCover(s,t,i)]
 ];
 return options.map(([label,slide],index)=>({label,slide:safeVisual(s,slide,i),index})).filter(v=>v.slide);
}
function preferredCover(s,t,i){
 const options=coverOptions(s,t,i);
 if(!options.length)return null;
 const titleFont=o=>o.slide.elements.find(e=>e.kind==='text'&&e.text===s.heading)?.font||0;
 // Preserve family styling on compact titles. On long titles choose the
 // largest readable heading, with the original family as the tie-break.
 if(s.heading.length>85||s.body.length>130){
  return options.slice().sort((a,b)=>titleFont(b)-titleFont(a)||a.index-b.index)[0].slide;
 }
 // Keep the user's artistic direction on ordinary palettes; named design
 // systems retain their own cover. Long titles still prioritize legibility.
 const preferred=options.find(o=>o.label==='Авторская обложка')||options.find(o=>o.label==='Редакционная обложка'&&['minimal','bold','editorial'].includes(t.art));
 return (preferred||options[0]).slide;
}
window.coverOptions=coverOptions;
window.coverComposition=coverComposition;
// Role-aware compositions use the same inset, palette and accent band as the cover.
// A heading alone never turns ordinary prose into a quotation or invented conclusion.
function editorialRole(s,t,i,isLast){
 if(s.image||s.elements?.length||!s.heading.trim())return null;
 const rows=lines(s.body),closing=isLast&&s.layout==='body'&&/^(?:\d+(?:\.\d+)*\.?\s+)?(?:выводы|заключение|итоги|резюме|conclusions?|summary)(?:\s*[:·–—-].*)?$/iu.test(s.heading.trim()),section=s.layout==='body'&&!s.body.trim()&&/^(?:раздел|часть|глава)\s+\S/iu.test(s.heading.trim());
 const quote=s.layout==='quote'&&s.body.trim();
 if(!closing&&!section&&!quote)return null;
 if(closing&&(!rows.length||rows.length>3||s.body.length>360))return null;
 const a=[],fg=accessible(t.bg,t.fg),accent=accessible(t.bg,t.ac,3),tint=mix(t.bg,t.ac,.12),on=contrast(accent,'#ffffff')>=4.5?'#ffffff':'#000000',soft=accessible(tint,fg);
 const rect=(x,y,w,h,color)=>a.push({kind:'rect',x,y,w,h,color});
 let valid=true;const tx=(text,x,y,w,h,preferred,bold,color,min)=>{if(!text.trim())return;const font=exportTextSize(text,w*13.333333/100,h*7.5/100,preferred,t.font,bold);if(font<min)valid=false;a.push({kind:'text',text,x,y,w,h,font,bold,color})};
 if(section){rect(0,0,19,100,accent);rect(4,8,11,20,tint);rect(4,31,11,2,tint);rect(4,36,11,42,tint);tx(s.kicker,26,10,67,10,17,true,fg,12);tx(s.heading,26,27,67,45,46,true,fg,26);rect(26,77,17,1.3,accent)}
 else {rect(6,30,88,57,quote?tint:accent);rect(6,30,5,57,quote?accent:tint);tx(s.kicker,6,3,88,7,13,false,fg,10);tx(s.heading,6,11,88,17,36,true,fg,22);
  if(quote)tx(s.body,15,37,75,43,34,true,soft,22);
  else {const h=51/rows.length;rows.forEach((v,j)=>{if(j)rect(15,33+j*h,75,.3,tint);tx(v,15,34+j*h,75,h-3,29,true,on,18)})}
 }
 tx(s.source,section?26:6,91,section?67:88,6,11,false,fg,9);
 if(!valid)return null;const next={...s,layout:'free',elements:validElements(a)};
 return visibleIssues(next,i).length?null:next;
}
// Explicit rhetorical roles, not inferred factual relationships. Equal-weight
// comparisons must not make one side look preferable merely because it is first.
function rhetoricalRole(s){
 if(s.layout!=='body'||s.image||s.elements?.length||!s.heading.trim())return '';
 const rows=lines(s.body);
 if(rows.length<2||rows.length>4||rows.some(v=>/[|→]/u.test(v)||/^\s*(?:\d+[.)]|[IVX]+[.)])\s+/iu.test(v)))return '';
 const heading=s.heading.trim().replace(/^\d+(?:\.\d+)*\.?\s+/u,'');
 if(/^(?:сравнени[ея]|сопоставлени[ея]|сравнительн\p{L}*\s+анализ|comparison|compare|pros and cons|преимущества и недостатки)(?:\s|[:.—–-]|$)/iu.test(heading))return 'comparison';
 if(rows.length<=3&&/^(?:главный тезис|ключевой вывод|основной вывод|главная мысль|key takeaway|main conclusion)(?:\s|[:.—–-]|$)/iu.test(heading)&&/^(?:главный тезис|ключевой вывод|основной вывод|главная мысль|вывод|key takeaway|main conclusion)\s*[:：]/iu.test(rows[0]))return 'takeaway';
 return '';
}
function rhetoricalComposition(s,t,i,variant=0){
 const role=rhetoricalRole(s);if(!role||hasGradient(t))return null;
 const rows=lines(s.body),a=[],fg=accessible(t.bg,t.fg),ac=accessible(t.bg,t.ac,3),tint=mix(t.bg,t.ac,.12),ink=accessible(tint,fg);
 const rect=(x,y,w,h,color)=>a.push({kind:'rect',x,y,w,h,color});
 let ok=true;const tx=(text,x,y,w,h,pref,bold,color,min=16)=>{
  if(!text.trim())return null;
  const font=exportTextSize(text,w*13.333333/100,h*7.5/100,pref,t.font,bold);
  if(!Number.isFinite(font)||font<min)ok=false;
  const o={kind:'text',text,x,y,w,h,font,bold,color,align:'left'};a.push(o);return o;
 };
 tx(s.kicker,6,3,88,7,13,false,fg,10);tx(s.heading,6,11,88,18,36,true,fg,22);
 const peers=[],panel=(row,x,y,w,h,primary=false)=>{
  rect(x,y,w,h,primary?ac:tint);rect(x,y,w,.65,primary?ink:ac);
  const el=tx(row,x+3,y+3,w-6,h-6,primary?29:25,primary,primary?accessible(ac,t.bg):ink,18);
  if(el&&!primary)peers.push(el);
 };
 if(role==='comparison'){
  if(variant===0&&rows.length<=3){
   const w=(88-(rows.length-1)*3)/rows.length;rows.forEach((v,j)=>panel(v,6+j*(w+3),33,w,51));
  }else if(variant===0&&rows.length===4){
   rows.forEach((v,j)=>panel(v,6+45*(j%2),33+27*Math.floor(j/2),43,24));
  }else{
   const h=(51-(rows.length-1)*2)/rows.length;rows.forEach((v,j)=>panel(v,6,33+j*(h+2),88,h));
  }
 }else if(variant===1){
  // Feature the explicitly labelled takeaway on the left. Supporting
  // statements occupy a separate right column in their original order.
  const n=rows.length-1,h=(51-(n-1)*3)/n;
  panel(rows[0],6,33,43,51,true);
  rows.slice(1).forEach((v,j)=>panel(v,52,33+j*(h+3),42,h));
 }else{
  panel(rows[0],6,33,88,23,true);
  const n=rows.length-1,w=(88-(n-1)*3)/n;
  rows.slice(1).forEach((v,j)=>panel(v,6+j*(w+3),59,w,25));
 }
 // Equal text scale for comparable claims, even when their lengths differ.
 if(peers.length){const size=Math.min(...peers.map(o=>o.font));peers.forEach(o=>o.font=size)}
 rect(6,89,88,.35,ac);tx(s.source,6,92,88,5,11,false,fg,9);
 if(!ok)return null;
 const next={...s,layout:'free',elements:validElements(a)};
 return safeVisual(s,next,i);
}
window.rhetoricalRole=rhetoricalRole;
window.rhetoricalComposition=rhetoricalComposition;
// Labelled explanatory patterns. Require both a relevant heading and
// exact, ordered field labels; no causal claims are inferred from plain rows.
function explanationPattern(s){
 if(s.layout!=='body'||s.image||s.elements?.length||!s.heading.trim())return null;
 const rows=lines(s.body);
 if(rows.length<2||rows.length>3||rows.some(v=>/[|→]/u.test(v)))return null;
 const fields=rows.map(row=>row.match(/^([^:：]{1,35})[:：]\s*(\S.*)$/u));
 if(fields.some(v=>!v))return null;
 const labels=fields.map(v=>v[1].trim().toLocaleLowerCase('ru').replace(/ё/g,'е'));
 const heading=s.heading.trim().replace(/^\d+(?:\.\d+)*\.?\s+/u,'');
 const patterns=[
  [/^(?:механизм|принцип работы|как работает|mechanism|how it works)(?:\s|[:.—–-]|$)/iu,['вход','процесс','выход'],'mechanism','Механизм · вход, процесс, выход'],
  [/^(?:механизм|принцип работы|как работает|mechanism|how it works)(?:\s|[:.—–-]|$)/iu,['input','process','output'],'mechanism','Механизм · вход, процесс, выход'],
  [/^(?:причины и последствия|причинно-следственн\p{L}*|cause and effect)(?:\s|[:.—–-]|$)/iu,['причина','следствие'],'causal','Причина и следствие'],
  [/^(?:понятие|определение|что такое|definition)(?:\s|[:.—–-]|$)/iu,['определение','пример'],'definition','Определение и пример'],
  [/^(?:вопрос и ответ|вопросы и ответы|question and answer|q&a)(?:\s|[:.—–-]|$)/iu,['вопрос','ответ'],'question','Вопрос и ответ'],
  [/^(?:проблема и решение|problem and solution)(?:\s|[:.—–-]|$)/iu,['проблема','решение'],'solution','Проблема и решение'],
  [/^(?:исследовательский вопрос|постановка исследования|research question)(?:\s|[:.—–-]|$)/iu,['вопрос','цель','метод'],'researchframe','Исследовательский вопрос · цель и метод'],
  [/^(?:результаты исследования|научные результаты|research findings)(?:\s|[:.—–-]|$)/iu,['результат','интерпретация','ограничение'],'findings','Результат · интерпретация и ограничение'],
  [/^(?:научная дискуссия|дискуссия|academic debate)(?:\s|[:.—–-]|$)/iu,['позиция','контраргумент','ответ'],'debate','Дискуссия · позиция и контраргумент'],
  [/^(?:воспроизводимость|reproducibility)(?:\s|[:.—–-]|$)/iu,['данные','процедура','проверка'],'replication','Воспроизводимость · данные и проверка']
 ];
 const found=patterns.find(([re,keys])=>re.test(heading)&&keys.length===labels.length&&keys.every((v,i)=>v===labels[i]));
 return found?{role:found[2],label:found[3],fields:fields.map(m=>({label:m[1]+m[0][m[1].length],value:m[2],row:m[0]}))}:null;
}
function explanationComposition(s,t,i,variant=0){
 const pattern=explanationPattern(s);if(!pattern||hasGradient(t))return null;
 const a=[],fg=accessible(t.bg,t.fg),ac=accessible(t.bg,t.ac,3),tint=mix(t.bg,t.ac,.12),soft=accessible(tint,fg),on=accessible(ac,t.bg);
 const rect=(x,y,w,h,color)=>a.push({kind:'rect',x,y,w,h,color});
 let ok=true;const tx=(text,x,y,w,h,pref,bold,color,min)=>{
  if(!text.trim())return;
  const font=exportTextSize(text,w*13.333333/100,h*7.5/100,pref,t.font,bold);
  if(!Number.isFinite(font)||font<min)ok=false;
  a.push({kind:'text',text,x,y,w,h,font,bold,color,align:'left'});
 };
 tx(s.kicker,6,3,88,7,13,false,fg,10);tx(s.heading,6,11,88,18,36,true,fg,22);
 const fields=pattern.fields;
 // Keep complete labelled rows in a single editable text object so that
 // punctuation, numerical units and reading order survive all transformations.
 function panel(field,x,y,w,h,primary){
  const fill=primary?ac:tint,ink=primary?on:soft;
  rect(x,y,w,h,fill);rect(x,y,1.1,h,primary?on:ac);
  tx(field.row,x+3,y+2,w-6,h-4,25,false,ink,18);
 }
 if(variant===0&&pattern.role==='mechanism'){
  const w=(88-8)/3;fields.forEach((v,j)=>panel(v,6+j*(w+4),34,w,49,j===1));
 }else if(variant===0&&pattern.role==='causal'){
  fields.forEach((v,j)=>panel(v,6+45*j,34,43,49,false));
 }else if(variant===0&&['definition','question','solution'].includes(pattern.role)){
  // Paired explanatory fields can use a side-by-side reading path.
  // Keep the original label, literal value and source order unchanged.
  panel(fields[0],6,34,43,49,true);
  panel(fields[1],52,34,42,49,false);
 }else if(variant===0&&['researchframe','findings','debate','replication'].includes(pattern.role)){
  // Put the opening claim/question first; preserve the other two fields as
  // equally prominent evidence/context, with no arrows or invented hierarchy.
  panel(fields[0],6,33,88,24,true);
  panel(fields[1],6,60,43,24,false);
  panel(fields[2],51,60,43,24,false);
 }else{
  const h=(51-(fields.length-1)*3)/fields.length;
  fields.forEach((v,j)=>panel(v,6,33+j*(h+3),88,h,pattern.role==='mechanism'?j===1:pattern.role==='causal'?false:j===0));
 }
 rect(6,89,88,.35,ac);tx(s.source,6,92,88,5,11,false,fg,9);
 if(!ok)return null;
 return safeVisual(s,{...s,layout:'free',elements:validElements(a)},i);
}
window.explanationPattern=explanationPattern;
window.explanationComposition=explanationComposition;
// Use specialized compositions only when all required labels are explicitly present.
function structuredEditorialPattern(s){
 if(s.layout!=='body'||s.image||s.elements?.length||!s.heading.trim())return null;
 const rows=lines(s.body);if(rows.length<2||rows.length>4||s.body.length>460)return null;
 const labels=rows.map(v=>v.match(/^([^:：]{1,45})[:：]\s*(\S.*)$/u));if(labels.some(x=>!x))return null;
 const specs=[
  [/гипотез/iu,['гипотеза','критерий проверки','что опровергнет гипотезу'],'hypothesis'],
  [/аргумент|доказательств/iu,['тезис','доказательство'],'evidence'],
  [/границ|ограничен/iu,['допущения','ограничения','что требует проверки'],'limits'],
  [/баланс/iu,['ресурсы','использование'],'balance'],
  [/сценар/iu,['стресс','базовый','рост'],'scenarios'],
  [/риск/iu,['риск','последствия','меры'],'risk'],
  [/паспорт показателя/iu,['определение','единица','методика'],'indicator'],
  [/план.*факт/iu,['план','факт','отклонение'],'planfact'],
  [/сопоставим/iu,['до изменения','после изменения','поправка'],'comparability'],
  [/методолог|дизайн исследования/iu,['объект','метод','данные'],'methodology'],
  [/инвестици/iu,['затраты','эффект','срок окупаемости'],'investment'],
  [/экономическ.*политик|меры регулирования/iu,['проблема','инструмент','ожидаемый эффект'],'policy'],
  [/межотраслев.*анализ|межотраслев.*модел/iu,['прямые затраты','конечный спрос','валовой выпуск'],'inputoutput'],
  [/качество данных|проверка данных/iu,['источник','период','методика','ограничения'],'dataquality'],
  [/swot|свот/iu,['сильные стороны','слабые стороны','возможности','угрозы'],'swot'],
  [/структур.*затрат/iu,['общие затраты','постоянные','переменные'],'coststructure'],
  [/исследовательск.*пробел|пробел.*исследован/iu,['что известно','что не изучено','вопрос'],'researchgap'],
  [/проверка гипотез/iu,['гипотеза','условия проверки','наблюдения'],'hypothesistest'],
  [/паспорт проекта/iu,['цель','срок','результат'],'projectbrief'],
  [/анализ чувствительности/iu,['параметр','диапазон','эффект'],'sensitivity']
 ];
 const norm=v=>v.trim().toLocaleLowerCase('ru'),keys=labels.map(x=>norm(x[1]));
 const matches=specs.filter(([re,k])=>re.test(s.heading)&&k.length===keys.length&&k.every(x=>keys.includes(x)));
 if(matches.length!==1)return null;
 const [,order,role]=matches[0];
 return {role,items:order.map(k=>labels[keys.indexOf(k)])};
}
window.structuredEditorialPattern=structuredEditorialPattern;
function structuredEditorial(s,t,i,variant=0){
 const pattern=structuredEditorialPattern(s);if(!pattern)return null;
 const {role,items}=pattern,a=[];
 const fg=t.fg,ac=t.ac,tint=mix(t.bg,ac,.12),on=contrast(ac,'#ffffff')>=4.5?'#ffffff':'#000000',soft=accessible(tint,fg);
 if(themeContrast(t,fg)<4.5||themeContrast(t,ac)<4.5)return null;
 let ok=true;const rect=(x,y,w,h,color)=>a.push({kind:'rect',x,y,w,h,color});
 const tx=(v,x,y,w,h,pref,bold,color,min=16)=>{if(!v)return;const font=exportTextSize(v,w*13.333333/100,h*7.5/100,pref,t.font,bold);if(font<min)ok=false;a.push({kind:'text',text:v,x,y,w,h,font,bold,color})};
 tx(s.kicker,6,3,88,7,13,false,fg,10);tx(s.heading,6,11,88,17,36,true,fg,22);
 const block=(n,x,y,w,h,fill,ink)=>{rect(x,y,w,h,fill);tx(items[n][1]+':',x+2,y+2,w-4,9,18,true,ink,14);tx(items[n][2],x+2,y+13,w-4,h-15,26,false,ink,18)};
 if(variant===1){
  // Wide equal-weight rows accommodate longer scientific labels and values.
  // Keep the canonical field order and the original literal text. Do not
  // create a causal arrow or turn a scenario into the preferred outcome.
  const h=(56-(items.length-1)*2)/items.length;
  for(let n=0;n<items.length;n++){
   const y=31+n*(h+2);
   rect(6,y,88,h,tint);rect(6,y,1,h,ac);
   tx(items[n][1]+':',9,y+1,29,h-2,20,true,soft,14);
   tx(items[n][2],41,y+1,50,h-2,24,false,soft,18);
  }
 }
 else if(role==='hypothesis'){block(0,6,31,88,25,ac,on);block(1,6,59,43,28,tint,soft);block(2,51,59,43,28,tint,soft)}
 else if(role==='indicator'){block(0,6,31,44,56,ac,on);block(1,53,31,41,27,tint,soft);block(2,53,60,41,27,tint,soft)}
 else if(role==='planfact'){for(let n=0;n<3;n++)block(n,6+30*n,31,28,56,n===2?ac:tint,n===2?on:soft)}
 else if(role==='comparability'){block(0,6,31,43,28,tint,soft);block(1,51,31,43,28,tint,soft);block(2,6,62,88,25,ac,on)}
 else if(role==='evidence'){block(0,6,31,39,56,ac,on);block(1,48,31,46,56,tint,soft)}
 else if(role==='balance'){block(0,6,31,38,56,tint,soft);block(1,56,31,38,56,tint,soft);tx('↔',46,48,8,18,30,true,ac,16)}
 else if(role==='scenarios'){for(let n=0;n<3;n++)block(n,6+30*n,31,28,56,n===1?ac:tint,n===1?on:soft)}
 else if(role==='methodology'){block(0,6,31,43,56,ac,on);block(1,52,31,42,27,tint,soft);block(2,52,60,42,27,tint,soft)}
 else if(role==='investment'){block(0,6,31,43,27,tint,soft);block(1,6,60,43,27,tint,soft);block(2,52,31,42,56,ac,on)}
 else if(role==='policy'){block(0,6,31,28,56,tint,soft);block(1,36,31,28,56,ac,on);block(2,66,31,28,56,tint,soft)}
 else if(role==='inputoutput'){block(0,6,31,43,27,tint,soft);block(1,6,60,43,27,tint,soft);block(2,52,31,42,56,ac,on)}
 else if(role==='coststructure'){block(0,6,31,88,25,ac,on);block(1,6,59,43,28,tint,soft);block(2,51,59,43,28,tint,soft)}
 else if(role==='researchgap'){block(0,6,31,43,31,tint,soft);block(1,51,31,43,31,ac,on);block(2,6,65,88,22,tint,soft)}
 else if(role==='hypothesistest'){block(0,6,31,34,56,ac,on);block(1,43,31,51,27,tint,soft);block(2,43,60,51,27,tint,soft)}
 else if(role==='projectbrief'){block(0,6,31,48,56,tint,soft);block(1,57,31,37,25,ac,on);block(2,57,59,37,28,tint,soft)}
 else if(role==='sensitivity'){block(0,6,31,88,22,tint,soft);block(1,6,56,43,31,ac,on);block(2,51,56,43,31,tint,soft)}
 else if(role==='dataquality'||role==='swot'){for(let n=0;n<4;n++){const highlight=role==='dataquality'&&n===3;block(n,6+45*(n%2),31+29*Math.floor(n/2),43,27,highlight?ac:tint,highlight?on:soft)}}
 else {for(let n=0;n<3;n++){const y=31+n*19;rect(6,y,5,17,ac);tx(items[n][1]+':',14,y,29,17,21,true,fg,16);tx(items[n][2],46,y,48,17,23,false,fg,18)}}
 tx(s.source,6,91,88,6,11,false,fg,9);
 if(!ok)return null;const next={...s,layout:'free',elements:validElements(a)};
 return repairIssues(next,i).length?null:safeVisual(s,next,i);
}
window.structuredEditorialComposition=structuredEditorial;
// New-deck finishing pipeline. Never temporarily overwrite the active project.
// Prefer visual hierarchy that agrees with the actual text structure.
function editorialFamily(n,variant,art='editorial'){
 if(art==='minimal')return ['marker','horizontal','rail','grid'][variant]||'other';
 if(art==='bold')return ['panel','band','grid','rail'][variant]||'other';
 const families=n===1?['panel','rail','panel','side','horizontal','side','horizontal']:['grid','rail','asymmetric','sequence','asymmetric','panel','rail','side','grid','rail'];
 return families[variant]||'other';
}
function editorialVariantOrder(s,art,usage=new Map(),last=null,lastFamily=null,rhythm='balanced'){
 const rows=lines(s.body),n=rows.length,key=art+':'+(n===1?'single':'multi');
 if(!n||n>3)return [];
 let preference;
 if(art==='minimal')preference=n===1?[2,1,0]:Math.max(...rows.map(r=>r.length))>95?[1,2,0]:[3,0,1,2];
 else if(art==='bold')preference=n===1?[0,3]:Math.max(...rows.map(r=>r.length))>95?[0,3,1]:[2,1,0,3];
 else if(n===1){
  // Wide text needs a wide text box rather than ornamental side panels.
  preference=rows[0].length>120?[4,1,2,6,0,3,5]:[3,5,4,1,6,2,0];
 }else{
  const ordered=/^(этапы|последовательность|порядок действий|шаги)(?:\s|:|$)/iu.test(s.heading.trim())&&!rows.some(r=>/^\d+[.)]\s/u.test(r));
  const lengths=rows.map(r=>r.length),long=Math.max(...lengths)>95;
  const asymmetric=lengths[0]>1.45*Math.max(...lengths.slice(1))&&lengths[0]>45;
  // Do not suggest extra sequence numbers for parallel or unrelated statements.
  preference=ordered?[3,6,1,9,5,0,2,4,7,8]:asymmetric?[2,4,8,6,1,5,0,7,9]:long?[6,1,9,5,0,2,4,7,8]:[0,8,7,9,5,6,1,2,4];
 }
 // A real sequence takes precedence over aesthetic alternation.
 const familyPenalty=v=>lastFamily&&editorialFamily(n,v,art)===lastFamily?1:0;
 const weights=rhythm==='calm'?[0,0,0]:rhythm==='varied'?[5,4,4]:[2,2,2];
 const orderCost=v=>preference.indexOf(v)+weights[0]*familyPenalty(v)+weights[1]*Math.min(2,usage.get(key+':'+v)||0)+weights[2]*Number(last===key+':'+v);
 // Balanced and varied modes exhaust eligible unused geometries before repeating.
 const used=v=>Number((usage.get(key+':'+v)||0)>0);
 return preference.slice().sort((a,b)=>(rhythm==='calm'?0:used(a)-used(b))||orderCost(a)-orderCost(b)||preference.indexOf(a)-preference.indexOf(b));
}
window.editorialVariantOrder=editorialVariantOrder;
// Measure the arrangement of visible text blocks, not color or decorative
// icons. Equivalent silhouettes should not count as different compositions.
function textSilhouette(s){
 if(s.layout!=='free')return JSON.stringify([s.layout,s.layout==='image'?(s.imageSide||'left'):'']);
 const boxes=(s.elements||[]).filter(o=>o.kind==='text'&&!o.hidden&&(o.opacity??100)>0&&o.text.trim())
  .map(o=>[o.x,o.y,o.w,o.h].map(v=>Math.round(v/5)*5)).sort((a,b)=>a[1]-b[1]||a[0]-b[0]||a[2]-b[2]||a[3]-b[3]);
 return JSON.stringify(['free',...boxes]);
}
// Candidates arrive in content-appropriate order and are already checked.
// Stop as soon as a suitable geometry is found; only inspect further options
// when repetition would otherwise be excessive.
// Small coordinate adjustments in imported templates are not a new layout.
// Compare the quantized text geometry only; different block counts remain
// distinct. The tight tolerance protects genuinely different reading paths.
function similarSilhouette(a,b){
 if(a===b)return true;
 let x,y;try{x=JSON.parse(a);y=JSON.parse(b)}catch{return false}
 if(x[0]!=='free'||y[0]!=='free'||x.length!==y.length||x.length<2)return false;
 return x.slice(1).every((box,i)=>Array.isArray(box)&&Array.isArray(y[i+1])&&box.length===4&&
  box.every((v,j)=>Number.isFinite(v)&&Math.abs(v-y[i+1][j])<=5));
}
window.similarSilhouette=similarSilhouette;
function chooseRhythmicVisual(options,usage,recent,rhythm){
 let best=null,bestCost=Infinity,index=0;
 // Balanced avoids ABAB; varied also avoids ABCA. A short recent window
 // is independent of total usage, so short cycles cannot appear novel.
 const windowSize=rhythm==='varied'?3:2;
 const history=(Array.isArray(recent)?recent:typeof recent==='string'&&recent?[recent]:[]).slice(0,windowSize);
 const inspected=[];let attempts=0;
 for(const option of options){
  if(rhythm==='calm')return option;
  // Bound rendering work even if every candidate differs only in decoration.
  if(++attempts>36)break;
  const key=textSilhouette(option.slide);
  // Nearby text-block coordinates do not constitute a new composition.
  // Keep the first content-appropriate representative of each geometry.
  if(inspected.some(k=>similarSilhouette(k,key)))continue;
  inspected.push(key);
  const exact=usage.get(key)||0,near=[...usage].reduce((n,[k,v])=>k!==key&&similarSilhouette(key,k)?n+v:n,0);
  const seen=exact+near,age=history.findIndex(k=>similarSilhouette(key,k));
  if(age<0&&seen===0)return option;
  const recentCost=age<0?0:(windowSize-age)*(rhythm==='varied'?6:4);
  const cost=recentCost+(rhythm==='varied'?5:3)*Math.min(seen,6)+index;
  if(cost<bestCost){best=option;bestCost=cost}
  // Preserve the best safe fallback, rather than forcing unsuitable layouts
  // or rendering the entire catalog for every slide in a long presentation.
  if(++index>=12)break;
 }
 return best;
}
window.chooseRhythmicVisual=chooseRhythmicVisual;
function finishNewDeck(original,max,enabled,{rhythm='balanced',templateLayouts=[]}={}){
 if(!['calm','balanced','varied'].includes(rhythm))rhythm='balanced';
 const deck=validate(original);if(deck.slides.length>max)throw Error('Получено больше слайдов, чем выбрано. Измените лимит или повторите генерацию.');if(!enabled)return {deck,report:''};
 let budget=Math.max(0,Math.min(100,max)-deck.slides.length),layoutsChanged=0,repaired=0,visuals=0,added=0,structuredCount=0,importedCount=0,builtInCount=0;
 const imported=Array.isArray(templateLayouts)?templateLayouts.slice(0,32):[];
 const result=[],imageCandidates=[],usedIcons=new Set(),editorialUsage=new Map(),infographicUsage=new Map(),silhouetteUsage=new Map();let lastEditorial=null,lastFamily=null,lastInfographic='';
 const recentSilhouettes=[];
 const rememberSilhouette=slide=>{
  const key=textSilhouette(slide);
  silhouetteUsage.set(key,(silhouetteUsage.get(key)||0)+1);
  recentSilhouettes.unshift(key);if(recentSilhouettes.length>3)recentSilhouettes.pop();
 };
 for(const [sourceIndex,source] of deck.slides.entries()){
  if(repairProtected(source)){result.push(source);rememberSilhouette(source);lastEditorial=lastFamily=null;lastInfographic='';continue}
  // Explicit theme ensures measurement uses the NEW deck, not the editor's current theme.
  const t=source.theme||deck.theme;
  let s={...source,theme:validTheme({...t,id:'smart-finish'})};
  const candidate=checkedLayout(s,result.length);if(candidate.layout!==s.layout){s=candidate;layoutsChanged++}
  const fix=repairOne(s,result.length,budget);
  let parts=fix?fix.parts:[s];if(fix){repaired++;budget-=parts.length-1;added+=parts.length-1}
  for(let part of parts){
   let appliedEditorial=false,appliedInfographic='';
   const composition=(part.layout==='title'?preferredCover(part,part.theme,result.length):null)||safeVisual(part,editorialRole(part,part.theme,result.length,sourceIndex===deck.slides.length-1&&part===parts.at(-1)),result.length);if(composition){part=composition;visuals++}
   if(window.autoVisualCandidate&&!repairIssues(part,result.length).length){
    const i=result.length;
    const auto=structuredOnly=>{
     const option=window.rankedAutoVisualCandidate?.(part,part.theme,structuredOnly,infographicUsage,lastInfographic,rhythm);
     if(option){const checked=safeVisual(part,option.slide,i);if(checked){appliedInfographic=option.styleKey;return checked}}
     return safeVisual(part,window.autoVisualCandidate(part,part.theme,structuredOnly),i);
    };
    // Quantitative and tabular content takes precedence over rhetorical styling.
    let visual=null;
    if(window.hasComparableMetrics?.(part)||window.presentationComparisonMatrix?.(part))visual=auto(true);
    if(!visual){
     function* scientificOptions(){
      for(const variant of [0,1]){
       const next=safeVisual(part,structuredEditorial(part,part.theme,i,variant),i);
       if(next)yield {slide:next};
      }
     }
     visual=chooseRhythmicVisual(scientificOptions(),silhouetteUsage,recentSilhouettes,rhythm)?.slide||null;
     if(visual)structuredCount++;
    }
    if(!visual&&explanationPattern(part)){
     const options=[0,1].map(v=>explanationComposition(part,part.theme,i,v)).filter(v=>v&&!repairIssues(v,i).length).map(slide=>({slide}));
     visual=chooseRhythmicVisual(options,silhouetteUsage,recentSilhouettes,rhythm)?.slide||null;
    }
    if(!visual&&rhetoricalRole(part)){
     const options=[0,1].map(v=>rhetoricalComposition(part,part.theme,i,v)).filter(v=>v&&!repairIssues(v,i).length).map(slide=>({slide}));
     visual=chooseRhythmicVisual(options,silhouetteUsage,recentSilhouettes,rhythm)?.slide||null;
    }
    if(!visual)visual=safeVisual(part,window.explicitDiagramCandidate?.(part,part.theme),i)||auto(true);
    const structured=!!visual;
    if(!visual){
     const n=lines(part.body).length,art=part.theme.art,key=art+':'+(n===1?'single':'multi');
     function* candidates(){
      // User explicitly supplied these layouts. Structured scientific and
      // data-driven slides still take priority above this iterator.
      if(imported.length&&part.layout==='body'){
       for(const option of window.PresentationTemplateGeometry?.candidates(part,part.theme,imported,i)||[]){
        if(safeVisual(part,option.next,i)&&!repairIssues(option.next,i).length)yield {slide:option.next,kind:'imported'};
       }
      }
      const system=safeVisual(part,systemComposition(part,part.theme,i),i);if(system&&!repairIssues(system,i).length)yield {slide:system,kind:'system'};
      // Try other layouts within the selected design family before leaving it.
      // The iterator stays lazy: the common first-fit case renders only once.
      if(['system-journal','system-studio','system-academic','system-brief','system-atlas'].includes(part.theme.family||part.theme.id)&&n>=1&&n<=6){
       const preferred=n===1||n>=4?i%3:i%2;
       const variants=n===1||n>=4?[0,1,2]:[2,3,0,1];
       for(const variant of variants.filter(v=>v!==preferred)){
        const next=safeVisual(part,systemComposition(part,part.theme,i,variant),i);
        if(next&&!repairIssues(next,i).length&&(!system||textSilhouette(next)!==textSilhouette(system)))yield {slide:next,kind:'system'};
       }
      }
      if($('genIcons')?.checked&&window.autoIconCandidate){
       const candidate=window.autoIconCandidate(part,part.theme,i,usedIcons);
       if(candidate&&safeVisual(part,candidate.slide,i)&&!repairIssues(candidate.slide,i).length)yield {slide:candidate.slide,kind:'icon',id:candidate.id};
      }
      // More editorial geometries are bundled locally for every visitor.
      // Keep specialized and icon-based compositions ahead of general cards.
      if(n>=2&&n<=6){
       const api=window.PresentationTemplateGeometry;
       for(const option of api?.candidates(part,part.theme,api.rankedBuiltInLayouts(part),i)||[]){
        if(safeVisual(part,option.next,i)&&!repairIssues(option.next,i).length)yield {slide:option.next,kind:'builtin'};
       }
      }
      if(window.editorialCandidate){
       for(const v of editorialVariantOrder(part,art,editorialUsage,lastEditorial,lastFamily,rhythm)){
        const next=window.editorialCandidate(part,part.theme,v);
        if(safeVisual(part,next,i)&&!repairIssues(next,i).length)yield {slide:next,kind:'editorial',variant:v};
       }
      }
      const option=window.rankedAutoVisualCandidate?.(part,part.theme,false,infographicUsage,lastInfographic,rhythm);
      const next=option?.slide||window.autoVisualCandidate(part,part.theme,false);
      if(safeVisual(part,next,i)&&!repairIssues(next,i).length)yield {slide:next,kind:'infographic',styleKey:option?.styleKey||''};
     }
     const chosen=chooseRhythmicVisual(candidates(),silhouetteUsage,recentSilhouettes,rhythm);
     if(chosen){
      visual=chosen.slide;
      if(chosen.kind==='imported')importedCount++;
      if(chosen.kind==='builtin')builtInCount++;
      if(chosen.kind==='icon')usedIcons.add(chosen.id);
      if(chosen.kind==='editorial'){appliedEditorial=true;lastEditorial=key+':'+chosen.variant;lastFamily=editorialFamily(n,chosen.variant,art);editorialUsage.set(lastEditorial,(editorialUsage.get(lastEditorial)||0)+1)}
      if(chosen.kind==='infographic')appliedInfographic=chosen.styleKey;
     }
    }
    if(visual){if(!structured&&part.layout==='body'&&!source.theme&&part.theme.id==='smart-finish')imageCandidates.push(i);part=visual;visuals++}
   }
   // Keep the user's selected theme name/palette where no contrast correction was needed.
   if(part.theme.id==='smart-finish')part={...part,theme:source.theme||null};
   result.push(part);rememberSilhouette(part);if(!appliedEditorial)lastEditorial=lastFamily=null;
   if(appliedInfographic)infographicUsage.set(appliedInfographic,(infographicUsage.get(appliedInfographic)||0)+1);lastInfographic=appliedInfographic;
  }
 }
 const final=validate({...deck,slides:result});
 const remaining=final.slides.filter((s,i)=>repairIssues({...s,theme:s.theme||final.theme},i).length).length;
 return {deck:final,imageCandidates,importedCount,builtInCount,report:`Визуальный ритм: ${{calm:'единообразный',balanced:'сбалансированный',varied:'разнообразный'}[rhythm]}. Автооформление: макетов ${layoutsChanged}, инфографика ${visuals}, научных и экономических макетов ${structuredCount}, импортированных макетов ${importedCount}, дополнительных композиций ${builtInCount}, разных редакционных композиций ${editorialUsage.size}, вариантов инфографики ${infographicUsage.size}, геометрий текстовых блоков ${silhouetteUsage.size}, тематических пиктограмм ${usedIcons.size}, исправлено ${repaired}, добавлено слайдов ${added}. Слайдов с замечаниями: ${remaining}. Факты требуют проверки.`};
}
window.finishNewDeck=(...args)=>{const previous=measurementCache;measurementCache=new Map();try{return finishNewDeck(...args)}finally{measurementCache=previous}};
// Paginated visual review of actual slide compositions. Does not modify the project.
function textOverlap(s){if(s.layout!=='free')return false;const a=(s.elements||[]).filter(o=>!o.hidden&&o.kind==='text'&&o.text.trim()&&(o.opacity??100)>0);return a.some((x,j)=>a.slice(j+1).some(y=>Math.min(x.x+x.w,y.x+y.w)-Math.max(x.x,y.x)>1&&Math.min(x.y+x.h,y.y+y.h)-Math.max(x.y,y.y)>1))}
// Metadata preservation alone is insufficient: free layouts only render elements.
function visibleTextComplete(s,next){
 if(next.layout!=='free')return true;
 const norm=v=>String(v||'').trim().replace(/\s+/gu,' ');
 const texts=(next.elements||[]).filter(o=>o.kind==='text'&&!o.hidden&&(o.opacity??100)>0).map(o=>norm(o.text));
 function take(pool,value){
  const v=norm(value);if(!v)return true;
  const i=pool.indexOf(v);if(i<0)return false;pool.splice(i,1);return true;
 }
 // Each distinct visible field must have a separate object, even if its text is identical.
 if(![s.heading,s.kicker,s.source].every(v=>take(texts,v)))return false;
 if(take(texts.slice(),s.body))return true;
 const rows=lines(s.body),pool=texts.slice();
 if(rows.every(row=>{
  if(take(pool,row))return true;
  const m=row.match(/^([^:：]{1,45})[:：]\s*(\S.*)$/u);
  if(!m)return false;
  const trial=pool.slice();
  if(!take(trial,m[1]+':')||!take(trial,m[2]))return false;
  pool.splice(0,pool.length,...trial);return true;
 }))return true;
 // A validated comparison matrix must preserve every cell, including duplicates.
 const matrix=window.presentationComparisonMatrix?.(s);
 if(matrix){const cells=texts.slice();if(matrix.flat().every(v=>take(cells,v)))return true;}
 // Only explicit relation diagrams may share endpoint objects. Labels must
 // still be present separately for each edge; fixed header/footer objects
 // cannot substitute for either labels or nodes.
 const relations=rows.map(row=>row.split('→').map(v=>norm(v)));
 if(!relations.length||!relations.every(r=>r.length===3&&r.every(Boolean)))return false;
 const graph=texts.slice();
 if(!relations.every(r=>take(graph,r[1])))return false;
 return [...new Set(relations.flatMap(r=>[r[0],r[2]]))].every(v=>take(graph,v));
}
function safeVisual(s,next,i){return next&&['heading','body','notes','source','kicker','image','imageAlt'].every(k=>next[k]===s[k])&&visibleTextComplete(s,next)&&!visibleIssues(next,i).length&&!textOverlap(next)?next:null}
// Apply the same non-destructive checks in manual infographic preview.
window.isSafeVisualTransformation=(source,next,i=0)=>!!safeVisual(source,next,i);

function compositionBase(s,i=0){
 if(s.image||!s.heading.trim())return null;
 if(s.layout!=='free')return ['title','body','quote'].includes(s.layout)&&!s.elements?.length?{...s,elements:[]}:null;
 const elements=s.elements||[];
 // Refuse to discard protected objects, photos, or object-level animation.
 if(!elements.length||elements.some(o=>o.kind==='photo'||o.hidden||o.locked||(o.opacity??100)===0||o.appearStep>0))return null;
 const norm=v=>String(v||'').trim().replace(/\s+/gu,' ');
 const sorted=a=>a.map(norm).filter(Boolean).sort();
 const actual=sorted(elements.filter(o=>o.kind==='text').map(o=>o.text));
 const fixed=[s.heading,s.kicker,s.source],rows=s.body.split('\n').map(v=>v.trim()).filter(Boolean);
 const split=rows.flatMap(row=>{const m=row.match(/^([^:：]{1,45})[:：]\s*(\S.*)$/u);return m?[m[1]+':',m[2]]:[row]});
 const expected=[[...fixed,s.body],[...fixed,...rows],[...fixed,...split]].map(sorted);
 if(!expected.some(v=>JSON.stringify(v)===JSON.stringify(actual)))return null;
 const legacyCover=!norm(s.body)&&!norm(s.notes)&&actual.every(v=>fixed.map(norm).includes(v));
 return {...s,layout:s.cover===true||legacyCover?'title':'body',elements:[]};
}
window.compositionBase=compositionBase;
function compositionOptions(source,i,baseTheme,{catalog=false}={}){
 const base=compositionBase(source,i);if(!base)return [];
 const previous=measurementCache;measurementCache=new Map();
 try{
  const result=[],seen=new Set(),styles=[['editorial','Редакционный'],['minimal','Минималистичный'],['bold','Контрастный']];
  const add=(label,next,category='editorial')=>{
   if(!next||!safeVisual(source,next,i)||!visibleTextComplete(base,next)||repairIssues(next,i).some(w=>/контраст|обрез|наложен|не помеща|скрыт/iu.test(w)))return;
   const key=JSON.stringify(next.elements);
   if(seen.has(key)||JSON.stringify(source.elements)===key)return;
   seen.add(key);result.push({label,slide:next,category});
  };
  if(base.layout==='title')for(const v of coverOptions(base,baseTheme,i))add(v.label,v.slide,'geometry');
  // Put data-preserving visuals before general layouts and the preview cap.
  const matrix=window.presentationComparisonMatrix?.(base);
  if(matrix||window.hasComparableMetrics?.(base)){
   for(const v of window.autoVisualOptions?.({...base,theme:baseTheme},baseTheme)||[])
    if(matrix||['metrics:bars','metrics:columns'].includes(v.styleKey))add('Инфографика · '+v.label,v.slide,'infographic');
  }
  if(base.layout==='body'){
   add('Научная композиция · смысловые блоки',structuredEditorial(base,baseTheme,i,0),'geometry');
   add('Научная композиция · широкие строки',structuredEditorial(base,baseTheme,i,1),'geometry');
  }
  const explanation=explanationPattern(base);
  if(explanation){
   add(explanation.label,explanationComposition(base,baseTheme,i,0),'geometry');
   add(explanation.label+' · строки',explanationComposition(base,baseTheme,i,1),'geometry');
  }
  if(rhetoricalRole(base)){
   add(rhetoricalRole(base)==='comparison'?'Равноправное сравнение · карточки':'Главный вывод · пояснения',rhetoricalComposition(base,baseTheme,i,0),'geometry');
   add(rhetoricalRole(base)==='comparison'?'Равноправное сравнение · строки':'Главный вывод · боковой акцент',rhetoricalComposition(base,baseTheme,i,1),'geometry');
  }
  if(base.layout==='body'&&['system-journal','system-studio','system-academic','system-brief','system-atlas'].includes(baseTheme.family||baseTheme.id)){
   const n=lines(base.body).length;
   if(n>=1&&n<=6)for(const v of (n===1||n>=4?[0,1,2]:[0,1,2,3]))add('Фирменная композиция '+(v+1),systemComposition({...base,theme:baseTheme},baseTheme,i,v),'system');
  }
  if(base.layout==='body'){
   const api=window.PresentationTemplateGeometry;
   let count=0;
   for(const option of api?.candidates({...base,theme:baseTheme},baseTheme,api.builtInLayouts(),i)||[]){
    const before=result.length;add(option.label,option.next,'geometry');
    if(result.length>before&&++count>=(catalog?12:4))break;
   }
  }
  for(const [art,label] of styles){
   const t=validTheme({...baseTheme,art}),candidate={...base,theme:t};
   if(base.layout==='title')add(label+' · обложка',editorialCover(candidate,t,i));
   else if(base.layout==='quote')add(label+' · цитата',editorialRole(candidate,t,i,false));
   else{
    const variants=editorialVariantOrder(candidate,art);
    let count=0;
    for(const v of variants){const before=result.length;add(label+' · композиция '+(count+1),window.editorialCandidate?.(candidate,t,v));if(result.length>before&&++count>=(catalog?4:2))break}
   }
  }
  if(base.layout==='body')for(const v of window.autoVisualOptions?.({...base,theme:baseTheme},baseTheme)||[])add('Инфографика · '+v.label,v.slide,'infographic');
  return result.slice(0,catalog?36:9);
 }finally{measurementCache=previous}
}
window.slideCompositionOptions=compositionOptions;
const compositionOpen=E('button','','Изменить композицию слайда');compositionOpen.id='compositionOpen';compositionOpen.type='button';
$('body').parentElement.after(compositionOpen);
const compositionDialog=E('dialog');compositionDialog.id='compositionDialog';compositionDialog.setAttribute('aria-labelledby','compositionTitle');compositionDialog.style.cssText='width:min(1100px,96vw);max-height:92vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:16px';
compositionDialog.innerHTML='<h2 id="compositionTitle">Композиция текущего слайда</h2><p class="muted">Сравните разные макеты на одном содержании. Применяется только выбранный вариант. Ручные фигуры и их оформление могут быть заменены; текст, источники и заметки сохраняются. Слайды с фотографиями, защищёнными объектами и анимацией объектов не перестраиваются.</p><div id="compositionOriginal" style="max-width:520px;container-type:inline-size"></div><div class="actions" style="align-items:center;margin-top:12px"><label for="compositionCategory">Категория</label><select id="compositionCategory" style="width:auto;max-width:100%"></select><label for="compositionSearch">Поиск макета</label><input id="compositionSearch" type="search" placeholder="Например, боковой заголовок" maxlength="80" style="flex:1;min-width:120px"></div><p id="compositionStatus" role="status" aria-live="polite"></p><div id="compositionChoices" class="designPreviews"></div><div class="actions" style="align-items:center"><button type="button" id="compositionPrev">Назад</button><span id="compositionPage" role="status"></span><button type="button" id="compositionNext">Далее</button></div><div class="actions"><button type="button" id="compositionCancel">Закрыть</button><button type="button" id="compositionApply" class="primary" disabled>Применить выбранный макет</button></div>';
document.body.append(compositionDialog);
let compositionState=null;
const compositionCategories={all:'Все макеты',system:'Фирменные',geometry:'Геометрические',editorial:'Редакционные',infographic:'Инфографика'};
const compositionPageSize=6;
function renderCompositionCatalog(){
 const st=compositionState;if(!st)return;
 const root=$('compositionChoices'),category=$('compositionCategory').value;
 const words=$('compositionSearch').value.toLocaleLowerCase('ru').replace(/ё/g,'е').trim().split(/\s+/u).filter(Boolean);
 const matches=st.options.map((o,index)=>({o,index})).filter(({o})=>{
  const label=o.label.toLocaleLowerCase('ru').replace(/ё/g,'е');
  return (category==='all'||category===o.category)&&words.every(w=>label.includes(w));
 });
 const pages=Math.max(1,Math.ceil(matches.length/compositionPageSize));
 st.page=Math.max(0,Math.min(pages-1,st.page));
 const visible=matches.slice(st.page*compositionPageSize,(st.page+1)*compositionPageSize);
 if(!matches.some(v=>v.index===st.choice))st.choice=-1;
 root.replaceChildren();
 $('compositionApply').disabled=st.choice<0;
 $('compositionStatus').textContent=st.options.length?(matches.length?'Найдено: '+matches.length+' из '+st.options.length+' совместимых макетов.':'По фильтру ничего не найдено.'):'Не найдено безопасных вариантов. Возможные причины: ручные объекты, несовпадение видимого текста с исходными полями, длинный текст или ограничения макета.';
 $('compositionPage').textContent=(st.page+1)+' / '+pages;
 $('compositionPrev').disabled=st.page===0;$('compositionNext').disabled=st.page+1>=pages;
 for(const {o,index} of visible){
  const b=E('button','designPreviewCard');b.type='button';b.dataset.compositionIndex=String(index);
  const mark=()=>{const active=st.choice===index;b.setAttribute('aria-pressed',String(active));b.style.outline=active?'2px solid #7651cf':''};
  mark();
  b.append(E('strong','',o.label),renderSlide(o.slide,-1));b.onclick=()=>{
   if(compositionState!==st)return;st.choice=index;
   for(const btn of root.querySelectorAll('button[data-composition-index]')){
    const active=Number(btn.dataset.compositionIndex)===index;
    btn.setAttribute('aria-pressed',String(active));btn.style.outline=active?'2px solid #7651cf':'';
   }
   $('compositionApply').disabled=false;
  };root.append(b);
 }
}
compositionOpen.onclick=()=>{
 if(compositionDialog.open)return;
 const source=slide(),index=selected,options=compositionOptions(source,index,themeOf(source),{catalog:true});
 compositionState={snapshot:JSON.stringify(project),index,options,choice:-1,page:0,free:source.layout==='free'};
 $('compositionOriginal').replaceChildren(E('strong','','Исходный слайд'),renderSlide(source,-1));
 const filter=$('compositionCategory');filter.replaceChildren();
 for(const [key,label] of Object.entries(compositionCategories)){
  if(key!=='all'&&!options.some(o=>o.category===key))continue;
  filter.append(new Option(label,key));
 }
 filter.value='all';$('compositionSearch').value='';
 renderCompositionCatalog();compositionDialog.showModal();
};
$('compositionCategory').onchange=$('compositionSearch').oninput=()=>{
 if(!compositionState)return;compositionState.page=0;compositionState.choice=-1;renderCompositionCatalog();
};
$('compositionPrev').onclick=()=>{if(compositionState){compositionState.page--;renderCompositionCatalog()}};
$('compositionNext').onclick=()=>{if(compositionState){compositionState.page++;renderCompositionCatalog()}};
$('compositionCancel').onclick=()=>compositionDialog.close();
$('compositionApply').onclick=()=>{
 const st=compositionState;if(!st||st.choice<0||selected!==st.index||JSON.stringify(project)!==st.snapshot){notice('Проект изменился. Откройте подбор заново.');compositionDialog.close();return}
 if(st.free&&!confirm('Заменить фигуры и оформление текущего свободного слайда? Текст сохраняется.'))return;
 project.slides[st.index]=st.options[st.choice].slide;compositionDialog.close();changed();notice('Композиция изменена. Отмена — одним действием.');
};
compositionDialog.addEventListener('close',()=>{if(compositionDialog.open)return;compositionState=null;$('compositionChoices').replaceChildren();$('compositionOriginal').replaceChildren()});

function reviewWarnings(s,i){const out=[...inspect(s),...structural(s),...visibleIssues(s,i)];
 const visibleText=s.layout==='free'?(s.elements||[]).filter(o=>!o.hidden&&o.kind==='text'&&(o.opacity??100)>0).map(o=>o.text).join('\n'):[s.kicker,s.heading,s.body].join('\n');
 if(/(?:^|\n)\s*#{1,6}\s|\*\*[^*]+\*\*/u.test(visibleText))out.push('Возможны остатки разметки Markdown');
 if(i>0&&/^(?:слайд|ключевые фрагменты|часть|основные тезисы|информация)(?:\s*[·:–—-]?\s*\d+)?$/iu.test(s.heading.trim()))out.push('Обобщённый заголовок: уточните мысль слайда');
 if(s.layout==='free'&&(s.elements||[]).some(o=>!o.hidden&&o.kind==='text'&&(o.opacity??100)>0&&o.text.trim().length>20&&o.font<16&&o.y>=15&&o.y<87))out.push('Мелкий основной текст (менее 16 pt)');if(textOverlap(s))out.push('Возможное наложение текстовых блоков');return [...new Set(out)]}
// Geometry statistics are descriptive, not aesthetic scores. Similar layouts may be intentional.
function designRhythm(deck){
 const signatures=[],palettes=new Set();
 for(const s of deck.slides){
  const t=s.theme||deck.theme;palettes.add(JSON.stringify([t.bg,t.fg,t.ac,t.font,t.gradient,t.gradientEnd]));
  const geometry=s.layout==='free'?['free',...(s.elements||[]).filter(o=>!o.hidden&&(o.opacity??100)>0).map(o=>[o.kind,...['x','y','w','h'].map(k=>Math.round(o[k]/2)*2)])]:[s.layout,t.style||'classic',s.layout==='image'?(s.imageSide||'left'):''];
  signatures.push(JSON.stringify(geometry));
 }
 const counts=new Map(),adjacent=[],textCounts=new Map(),textAdjacent=[];
 signatures.forEach((v,i)=>{counts.set(v,(counts.get(v)||0)+1);if(i&&v===signatures[i-1])adjacent.push([i,i+1])});
 const silhouettes=deck.slides.map(textSilhouette),nearGroups=[],nearAdjacent=[];
 silhouettes.forEach((v,i)=>{
  textCounts.set(v,(textCounts.get(v)||0)+1);if(i&&v===silhouettes[i-1])textAdjacent.push([i,i+1]);
  if(i&&similarSilhouette(v,silhouettes[i-1]))nearAdjacent.push([i,i+1]);
  const group=nearGroups.find(g=>similarSilhouette(g.key,v));if(group)group.count++;else nearGroups.push({key:v,count:1});
 });
 return {unique_geometries:counts.size,palettes:palettes.size,adjacent_repeats:adjacent,
  largest_geometry_group:Math.max(0,...counts.values()),
  unique_text_silhouettes:textCounts.size,adjacent_text_repeats:textAdjacent,
  largest_text_silhouette_group:Math.max(0,...textCounts.values()),
  distinct_text_arrangements:nearGroups.length,adjacent_similar_text_arrangements:nearAdjacent,
  limitations:'Геометрическая повторяемость не оценивает художественное качество; одинаковые макеты могут быть намеренными.'};
}
// Read-only deck-wide textual diagnostics, separate from layout warnings.
function contentReview(deck){
 const norm=v=>String(v||'').toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
 const groups=new Map(),headings=new Map();
 function add(map,key,i){if(!map.has(key))map.set(key,[]);map.get(key).push(i+1)}
 for(const [i,s] of deck.slides.entries()){
  if(i===0||s.layout==='title')continue;
  const heading=norm(s.heading);
  const rawFields=s.layout==='free'?(s.elements||[]).filter(o=>o.kind==='text'&&!o.hidden&&(o.opacity??100)>0).map(o=>o.text):[s.body];
  const fields=rawFields.map(norm);
  // On free slides the text objects, not the old body metadata, are the source.
  const excluded=new Set([heading,norm(s.kicker),norm(s.source),'']);
  const body=(s.layout==='free'?fields.filter(v=>!excluded.has(v)).join(' '):fields.join(' '));
  // Preserve signs, decimals and percent marks when comparing otherwise identical text.
  const rawBody=(s.layout==='free'?rawFields.filter(v=>!excluded.has(norm(v))):rawFields).join(' ');
  const numbers=(rawBody.match(/[+−-]?\d+(?:[.,]\d+)*(?:\s*[%‰])?/gu)||[]).map(v=>v.replace(/−/g,'-').replace(/\s+/g,''));
  if(body.length>=30&&body.split(' ').length>=5)add(groups,JSON.stringify([body,numbers]),i);
  if(heading.length>=8&&(s.layout!=='free'||fields.includes(heading)))add(headings,heading,i);
 }
 const duplicates=map=>[...map.values()].filter(v=>v.length>1);
 return {repeated_text:duplicates(groups),repeated_headings:duplicates(headings),limitations:'Буквальные повторы после нормализации регистра и пунктуации. Для свободного холста используются видимые текстовые объекты; порядок объектов учитывается. Заметки и изображения не анализируются. Повторы могут быть намеренными.'};
}
function searchableSlide(s){
 const visible=s.layout==='free'?(s.elements||[]).filter(o=>o.kind==='text'&&!o.hidden&&(o.opacity??100)>0).map(o=>o.text):[s.heading,s.body,s.kicker,s.source];
 return visible.join(' ').toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/\s+/gu,' ').trim();
}
window.presentationContentReview=contentReview;
// Categories are navigation aids, not an aesthetic score.
function reviewIssueCategory(message){
 if(/контраст/iu.test(message))return 'contrast';
 if(/обрез|перегруж|помеща|нижнюю область|наложен|мелкий|длинный заголовок|сокраща/iu.test(message))return 'readability';
 if(/макет|карточ|колон|диаграм|тезисов|этапов|пустой холст/iu.test(message))return 'structure';
 if(/источник|заголов|markdown|поля статьи/iu.test(message))return 'content';
 return 'other';
}
function reviewCategoryCounts(rows){
 const counts={};
 for(const row of rows)for(const category of new Set(row.warnings.map(reviewIssueCategory)))counts[category]=(counts[category]||0)+1;
 return counts;
}
function planSelectedRepairs(deck,indices,repair,protect,issues){
 const targets=new Set(indices),repairs=[];let budget=100-deck.slides.length,protectedCount=0,unresolved=0,clean=0;
 for(const [i,s] of deck.slides.entries()){
  if(!targets.has(i))continue;
  if(!issues(s,i).length){clean++;continue}
  if(protect(s)){protectedCount++;continue}
  const result=repair(s,i,budget);
  if(!result||!Array.isArray(result.parts)||!result.parts.length||result.parts.length-1>budget){unresolved++;continue}
  budget-=result.parts.length-1;repairs.push(result);
 }
 return {repairs,protectedCount,unresolved,clean,requested:deck.slides.filter((_,i)=>targets.has(i)).length};
}
window.reviewIssueCategory=reviewIssueCategory;
window.reviewCategoryCounts=reviewCategoryCounts;
window.planSelectedRepairs=planSelectedRepairs;

// Read-only structured report shared by the editor and benchmark.
window.presentationQualityReport=(input)=>{
 const deck=validate(input),previous=measurementCache;measurementCache=new Map();
 try{
  const slides=deck.slides.map((s,i)=>({index:i+1,heading:s.heading,layout:s.layout,warnings:reviewWarnings({...s,theme:s.theme||deck.theme},i)}));
  const counts={};for(const s of slides)for(const w of s.warnings)counts[w]=(counts[w]||0)+1;
  return {total:slides.length,flagged:slides.filter(s=>s.warnings.length).length,counts,categories:reviewCategoryCounts(slides),slides,rhythm:designRhythm(deck),content:contentReview(deck),limitations:'Проверка браузерного макета; не подтверждает достоверность фактов, художественное качество или отображение в PowerPoint.'};
 }finally{measurementCache=previous}
};
const reviewOpen=E('button','','Обзор слайдов');reviewOpen.id='deckReviewOpen';reviewOpen.type='button';$('audit').before(reviewOpen);
const reviewDialog=E('dialog');reviewDialog.id='deckReviewDialog';reviewDialog.setAttribute('aria-labelledby','deckReviewTitle');reviewDialog.style.cssText='width:min(1120px,96vw);max-height:92vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:18px';
reviewDialog.innerHTML='<h2 id="deckReviewTitle">Обзор презентации</h2><p class="muted">Проверка браузерного макета: контраст, переполнение, обрезание и возможное наложение текста. Не проверяет факты или отображение в PowerPoint. Нажмите слайд, чтобы перейти к редактору.</p><div class="actions"><button id="deckReviewPrev">Назад</button><button id="deckReviewNext">Далее</button><label style="display:inline-flex;align-items:center;gap:6px"><input type="checkbox" id="deckReviewFlagged"> Только с замечаниями</label><label style="display:inline-flex;align-items:center;gap:6px"><input type="checkbox" id="deckReviewRepeated"> Только повторы</label><input id="deckReviewSearch" aria-label="Поиск слайдов" placeholder="Поиск по заголовку или тексту" style="width:min(270px,100%)"><label for="deckReviewCategory">Тип замечания</label><select id="deckReviewCategory"><option value="">Все типы</option><option value="readability">Читаемость</option><option value="contrast">Контраст</option><option value="structure">Структура макета</option><option value="content">Содержание</option><option value="other">Другие</option></select><span id="deckReviewStatus" role="status" aria-live="polite"></span><button id="deckReviewDownload">Отчёт JSON</button><button id="deckReviewClose">Закрыть</button></div><div class="actions" style="margin-top:8px"><button type="button" id="deckReviewSelectFiltered">Выбрать найденные</button><button type="button" id="deckReviewClearSelection">Снять выбор</button><button type="button" id="deckReviewRepairSelected" disabled>Исправить выбранные</button><span id="deckReviewSelectionStatus" aria-live="polite"></span></div><div id="deckReviewGrid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:12px;margin-top:12px"></div>';
document.body.append(reviewDialog);let reviewPage=0,reviewCache=new Map(),reviewContent=null,reviewSelected=new Set(),reviewFiltered=[],reviewSnapshot='';
function cachedReview(i){if(!reviewCache.has(i))reviewCache.set(i,reviewWarnings(project.slides[i],i));return reviewCache.get(i)}
function repeatNotes(i){const out=[];for(const [key,label] of [['repeated_text','Повтор текста'],['repeated_headings','Повтор заголовка']]){const group=reviewContent?.[key].find(g=>g.includes(i+1));if(group)out.push(label+': слайды '+group.filter(v=>v!==i+1).join(', '))}return out}
function reviewSlidePreview(s,i){const preview=renderSlide(s,-1),number=preview.querySelector('.foot span:last-child');if(number)number.textContent=String(i+1).padStart(2,'0');return preview}
function reviewSelectionStatus(){const n=reviewSelected.size;$('deckReviewSelectionStatus').textContent='Выбрано '+n+' из '+project.slides.length+' · выбор сохраняется при фильтрации';$('deckReviewRepairSelected').disabled=!n;$('deckReviewClearSelection').disabled=!n;$('deckReviewSelectFiltered').disabled=!reviewFiltered.length;}
function renderReview(){
 const pageSize=12,filter=$('deckReviewFlagged').checked,repeated=$('deckReviewRepeated').checked,query=$('deckReviewSearch').value.toLocaleLowerCase('ru').replace(/ё/g,'е').replace(/\s+/gu,' ').trim(),all=project.slides.map((_,i)=>i);
 const category=$('deckReviewCategory').value,indices=all.filter(i=>(!query||searchableSlide(project.slides[i]).includes(query))&&(!repeated||repeatNotes(i).length)&&(!filter||cachedReview(i).length)&&(!category||cachedReview(i).some(w=>reviewIssueCategory(w)===category))),total=indices.length;reviewFiltered=indices;
 reviewPage=Math.max(0,Math.min(reviewPage,Math.ceil(total/pageSize)-1));
 const start=reviewPage*pageSize,end=Math.min(total,start+pageSize),grid=$('deckReviewGrid');grid.replaceChildren();let flagged=0;
 for(const i of indices.slice(start,end)){const s=project.slides[i],warnings=cachedReview(i),b=E('button','designPreviewCard');b.type='button';b.style.cssText='text-align:left;padding:8px;align-content:start';b.dataset.reviewIndex=String(i);if(warnings.length)flagged++;b.append(E('strong','',String(i+1).padStart(2,'0')+' · '+s.heading),reviewSlidePreview(s,i),E('p',warnings.length?'warn':'muted',warnings.join('; ')||'В проверке макета замечаний нет'));const repeats=repeatNotes(i);if(repeats.length)b.append(E('p','muted',repeats.join('; ')+' · проверьте необходимость повтора'));b.onclick=()=>{reviewDialog.close();selected=i;refresh()};const card=E('section','designPreviewCard'),label=E('label'),check=E('input');check.type='checkbox';check.checked=reviewSelected.has(i);check.dataset.reviewSelect=String(i);check.setAttribute('aria-label','Выбрать слайд '+(i+1));check.onchange=()=>{if(check.checked)reviewSelected.add(i);else reviewSelected.delete(i);reviewSelectionStatus()};label.append(check,document.createTextNode(' Выбрать для исправления'));card.append(label,b);grid.append(card)}
 if(!total)grid.append(E('p','muted','По выбранным условиям слайды не найдены. Измените фильтры.'));
 $('deckReviewStatus').textContent=(total?(start+1)+'–'+end:'0')+' из '+total+' · всего слайдов: '+all.length+' · с замечаниями на странице: '+flagged+' · групп повторов текста: '+(reviewContent?.repeated_text.length||0)+'; заголовков: '+(reviewContent?.repeated_headings.length||0);
 $('deckReviewPrev').disabled=!start;$('deckReviewNext').disabled=end===total;reviewSelectionStatus();
}
reviewOpen.onclick=()=>{reviewCache=new Map();reviewSelected=new Set();reviewSnapshot=JSON.stringify(project);$('deckReviewCategory').value='';reviewContent=contentReview(project);$('deckReviewFlagged').checked=false;$('deckReviewRepeated').checked=false;$('deckReviewSearch').value='';reviewPage=Math.floor(selected/12);renderReview();reviewDialog.showModal()};
$('deckReviewFlagged').onchange=$('deckReviewRepeated').onchange=$('deckReviewCategory').onchange=$('deckReviewSearch').oninput=()=>{reviewPage=0;renderReview()};
$('deckReviewSelectFiltered').onclick=()=>{reviewFiltered.forEach(i=>reviewSelected.add(i));renderReview()};
$('deckReviewClearSelection').onclick=()=>{reviewSelected.clear();renderReview()};
$('deckReviewRepairSelected').onclick=()=>{if(reviewSnapshot!==JSON.stringify(project)){reviewDialog.close();notice('Проект изменился. Откройте обзор повторно.');return}const indices=[...reviewSelected];if(!indices.length)return;reviewDialog.close();repairOpen(indices)};
$('deckReviewPrev').onclick=()=>{reviewPage--;renderReview()};$('deckReviewNext').onclick=()=>{reviewPage++;renderReview()};$('deckReviewClose').onclick=()=>reviewDialog.close();
$('deckReviewDownload').onclick=()=>{try{download(JSON.stringify(window.presentationQualityReport(project),null,2),'application/json',filename()+'-quality.json')}catch(e){notice('Не удалось создать отчёт: '+e.message)}};
reviewDialog.addEventListener('close',()=>{reviewCache.clear();reviewContent=null;reviewSelected.clear();reviewFiltered=[];reviewSnapshot=''});
// Check the complete deck before downloading; process in small batches to keep the UI responsive.
const originalPptx=$('pptx').onclick;
let checkingExport=false;
$('pptx').onclick=async()=>{
 if(checkingExport)return;
 checkingExport=true;const button=$('pptx'),snapshot=JSON.stringify(project),flagged=[];button.disabled=true;
 try{
  const total=project.slides.length;
  for(let i=0;i<total;i++){
   if(i%6===0&&JSON.stringify(project)!==snapshot){notice('Проект изменился. Повторите экспорт.');return}
   const issues=reviewWarnings(project.slides[i],i);
   if(issues.length)flagged.push({i,issues});
   if(i%6===5&&i+1<total){notice('Проверка слайдов: '+(i+1)+' из '+total);await new Promise(resolve=>setTimeout(resolve,0))}
  }
  if(flagged.length){const details=flagged.slice(0,8).map(x=>'Слайд '+(x.i+1)+': '+x.issues.join('; ')).join('\n');
   if(!confirm('Перед экспортом обнаружены замечания на '+flagged.length+' из '+total+' слайдов.\n'+details+(flagged.length>8?'\nОстальные замечания доступны в обзоре.':'')+'\n\nСкачать несмотря на замечания?')){notice('Экспорт отменён. Откройте обзор слайдов для проверки.');return}
  }
  if(JSON.stringify(project)!==snapshot){notice('Проект изменился. Повторите экспорт.');return}
  await originalPptx();
 }catch(e){notice('Ошибка предварительной проверки: '+e.message)}finally{button.disabled=false;checkingExport=false}
};
let repairSnapshot='',repairs=[];
function repairClose(){$('repairDialog').hidden=true;repairSnapshot='';repairs=[]}
function repairSelection(){const chosen=new Set([...$('repairList').querySelectorAll('input:checked')].map(e=>Number(e.dataset.index)));$('repairApply').disabled=!chosen.size;$('repairSelectAll').disabled=!repairs.length||chosen.size===repairs.length;$('repairSelectNone').disabled=!chosen.size;const extra=repairs.filter(r=>chosen.has(r.i)).reduce((n,r)=>n+r.parts.length-1,0);$('repairSelection').textContent=`Выбрано: ${chosen.size} · итоговое число слайдов: ${project.slides.length+extra}`;return chosen}
const repairControls=E('div','actions'),repairAll=E('button','','Выбрать все исправления'),repairNone=E('button','','Снять выбор');
repairAll.id='repairSelectAll';repairNone.id='repairSelectNone';repairAll.type=repairNone.type='button';
repairControls.append(repairAll,repairNone);$('repairList').before(repairControls);
function chooseRepairs(value){for(const input of $('repairList').querySelectorAll('input[type=checkbox]'))input.checked=value;repairSelection()}
repairAll.onclick=()=>chooseRepairs(true);repairNone.onclick=()=>chooseRepairs(false);
function repairOpen(indices=project.slides.map((_,i)=>i)){
 repairSnapshot=JSON.stringify(project);
 const planned=planSelectedRepairs(project,indices,repairOne,repairProtected,repairIssues);
 repairs=planned.repairs;const list=$('repairList');list.replaceChildren();
 for(const result of repairs){const i=result.i,s=project.slides[i];const card=E('section','auditrow'),label=E('label'),check=E('input');check.type='checkbox';check.checked=true;check.dataset.index=String(i);check.onchange=repairSelection;label.append(check,document.createTextNode(` Слайд ${i+1}: ${s.heading}`));card.append(label,E('p','',result.actions.join(' · ')),E('p','muted','До: '+result.before.join('; ')),E('p','muted','После: '+(result.after.join('; ')||'Замечаний этого типа нет')));const previews=E('div','designPreviews');previews.append(reviewSlidePreview(s,i),...result.parts.map((p,j)=>reviewSlidePreview(p,i+j)));card.append(previews);list.append(card)}
 $('repairSummary').textContent=`Проверено: ${planned.requested}. Предложено исправлений для ${repairs.length} слайдов. Защищено с замечаниями: ${planned.protectedCount}. Без безопасного исправления: ${planned.unresolved}. Без замечаний: ${planned.clean}. Факты и источники не меняются.`;
 $('auditDialog').hidden=true;$('repairDialog').hidden=false;repairSelection();
}
$('repairOpen').onclick=()=>repairOpen();$('repairCancel').onclick=()=>{repairClose();$('audit').click()};$('repairApply').onclick=()=>{if(repairSnapshot!==JSON.stringify(project)){repairClose();notice('Проект изменился: повторите проверку');return}const chosen=repairSelection();if(!chosen.size)return;const byIndex=new Map(repairs.filter(r=>chosen.has(r.i)).map(r=>[r.i,r.parts]));const before=selected;selected=project.slides.slice(0,before).reduce((n,s,i)=>n+(byIndex.get(i)?.length||1),0);project=validate({...project,slides:project.slides.flatMap((s,i)=>byIndex.get(i)||[s])});repairClose();changed();notice('Безопасные исправления применены. Отмена — одним действием.');$('audit').click()};
})();
