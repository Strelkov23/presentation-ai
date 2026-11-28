'use strict';
(()=>{
// Only reformat existing claims; never infer causal links or manufacture data.
function labelledRows(rows){
 const items=rows.map(v=>v.match(/^([\p{L}][\p{L}\p{N} ()/–—-]{0,32}):\s+(\S.*)$/u));
 if(items.some(v=>!v))return null;
 const keys=items.map(v=>v[1].trim().toLocaleLowerCase('ru').replace(/ё/g,'е'));
 if(new Set(keys).size!==keys.length)return null;
 return items.map(v=>({label:v[1]+':',value:v[2]}));
}
function classify(s){
 if(s.layout!=='body'||s.image||s.elements?.length||s.heading.length>85||!s.heading.trim())return null;
 const rows=lines(s.body);if(rows.length<2||rows.length>4||rows.some(r=>r.length>95||r==='---'))return null;
 // A pipe-delimited table belongs in the chart tool, not in this transformation.
 if(rows.some(r=>r.includes('|')))return null;
 const dates=rows.map(r=>r.match(/^(\d{4})(?:\s*[-–—:]\s*|\s+)(\S.*)$/u));
 if(dates.every(Boolean)&&dates.every((d,i)=>i===0||Number(d[1])>=Number(dates[i-1][1])))return {type:'timeline',name:'Хронология',rows};
 const steps=rows.map(r=>r.match(/^(?:этап\s+|шаг\s+)?(\d+)[.):–—-]\s+\S/iu));
 if(steps.every(Boolean)&&steps.every((d,i)=>Number(d[1])===i+1))return {type:'process',name:'Последовательность',rows};
 const items=labelledRows(rows);
 if(items)return {type:'labelled',name:'Подписанные смысловые блоки',rows,items};
 return {type:'cards',name:'Карточки тезисов',rows};
}
function build(s,info,t,style='adaptive'){
 const classic=style==='classic';
 const a=[],put=(kind,x,y,w,h,color,text='',font=24,bold=false,group='')=>a.push({kind,x,y,w,h,color,text,font,bold,group});
 const titleColor=contrast(t.bg,t.fg)>=4.5?t.fg:contrast(t.bg,'#000000')>=4.5?'#000000':'#ffffff';
 let tint=mix(t.bg,t.ac,.12);if(contrast(tint,titleColor)<4.5)tint=t.bg;
 const accent=contrast(t.bg,t.ac)>=3?t.ac:titleColor;
 const txt=(v,x,y,w,h,font,bold=false,group='',color=titleColor)=>put('text',x,y,w,h,color,v,font,bold,group);
 if(s.kicker)txt(s.kicker,6,3,88,7,15,false,'',titleColor);
 txt(s.heading,6,10,88,15,s.heading.length>54?25:32,true);
 put('rect',6,26,13,1.1,accent);
 const n=info.rows.length;
 // Full-width rows on timelines and sequences provide readable space even with long labels.
 if(!classic&&info.type==='labelled'){
  // Keep the original order and equal visual emphasis. No inferred sequence or hierarchy.
  const stacked=style==='rows'||info.items.some(v=>v.value.length>55||v.label.length>22);
  const h=stacked?(52-(n-1)*1.5)/n:n<=2?48:25;
  info.items.forEach((v,i)=>{
   const x=stacked?6:6+(i%2)*45,y=33+(stacked?i:Math.floor(i/2))*(h+1.5),w=stacked?88:n===3&&i===2?88:43,g='auto-'+i;
   put('roundRect',x,y,w,h,tint,'',24,false,g);
   put('rect',x,y,1.3,h,accent,'',24,false,g);
   if(stacked){
    txt(v.label,x+3,y+1,25,h-2,18,true,g);
    txt(v.value,x+30,y+1,w-33,h-2,21,false,g);
   }else{
    txt(v.label,x+3,y+2,w-6,9,20,true,g);
    txt(v.value,x+3,y+12,w-6,h-14,24,false,g);
   }
  });
 }else if(!classic&&info.type==='timeline'){
  // A chronology uses an unarrowed rail; it does not assert causality.
  const h=51/n;
  put('rect',10,33+h/2,.45,h*(n-1),accent);
  info.rows.forEach((v,i)=>{const y=33+i*h,g='auto-'+i;
   put('ellipse',8.4,y+h/2-2.8,3.7,5.6,accent,'',24,false,g);
   put('roundRect',15,y,79,h-1.6,tint,'',24,false,g);
   txt(v,18,y+1,73,h-3.6,n===4?19:22,false,g);
  });
 }else if(!classic&&info.type==='process'&&n<=3&&info.rows.every(v=>v.length<=60)){
  const gap=5,w=(88-(n-1)*gap)/n;
  info.rows.forEach((v,i)=>{const x=6+i*(w+gap),g='auto-'+i;
   put('roundRect',x,37,w,39,tint,'',24,false,g);
   put('rect',x,37,w,1.6,accent,'',24,false,g);
   txt(v,x+2,43,w-4,28,v.length>42?20:24,true,g);
   if(i<n-1)put('rightArrow',x+w+.6,51,gap-1.2,8,accent);
  });
 }else if(!classic&&info.type==='cards'&&n===3){
  // The third thesis spans both columns rather than leaving an empty quadrant.
  info.rows.forEach((v,i)=>{const x=i===2?6:6+i*45,y=i===2?59:33,w=i===2?88:43,h=24,g='auto-'+i;
   put('roundRect',x,y,w,h,tint,'',24,false,g);put('rect',x,y,1.5,h,accent,'',24,false,g);
   txt(v,x+4,y+2,w-7,h-4,v.length>65?19:23,false,g);
  });
 }else if(info.type!=='cards'){
  const h=51/n;
  info.rows.forEach((v,i)=>{const y=33+i*h,g='auto-'+i;put('roundRect',6,y,88,h-1.6,tint,'',24,false,g);put('rect',6,y,5,h-1.6,accent,'',24,false,g);txt(v,14,y+.5,77,h-2.6,n===4?19:22,false,g);});
 }else{
  const cols=2, countRows=Math.ceil(n/cols),h=countRows===1?46:24;
  info.rows.forEach((v,i)=>{const x=6+(i%cols)*45,y=33+Math.floor(i/cols)*(h+2),g='auto-'+i;put('roundRect',x,y,43,h,tint,'',24,false,g);put('rect',x,y,5,h,accent,'',24,false,g);txt(v,x+7,y+1,34,h-2,v.length>65?19:23,false,g);});
 }
 if(s.source)txt(s.source,6,86,88,11,s.source.length>100?13:15);
 return {...s,layout:'free',theme:{...t},elements:validElements(a)};
}
function fits(s){const host=E('div','designMeasure');host.setAttribute('aria-hidden','true');const art=renderSlide(s,-1);host.append(art);document.body.append(host);try{return [...art.querySelectorAll('.freeobj.text')].every(e=>e.scrollHeight<=e.clientHeight+3&&e.scrollWidth<=e.clientWidth+3)}finally{host.remove()}}
// Every alternative is derived from the same unmodified source.
function visualOptions(s,t,info,firstOnly=false){
 const styles=[['adaptive','Адаптивная композиция'],...(info.type==='labelled'?[['rows','Горизонтальные смысловые блоки']]:[]),['classic','Классическая композиция']];
 const seen=new Set(),out=[];
 for(const [style,label] of styles){
  const next=build(s,info,t,style),key=JSON.stringify(next.elements);
  if(seen.has(key)||!fits(next))continue;
  seen.add(key);out.push({label,slide:next});
  if(firstOnly)break;
 }
 return out;
}
window.autoVisualOptions=(s,t)=>{const info=classify(s);return info?visualOptions(s,t,info):[]};
window.autoVisualCandidate=(s,t,structuredOnly=false)=>{const info=classify(s);if(!info||structuredOnly&&info.type==='cards')return null;return visualOptions(s,t,info,true)[0]?.slide||null};
let snapshot='',candidates=[];
function close(){$('autoVisualDialog').hidden=true;snapshot='';candidates=[]}
function toggle(){ $('autoVisualApply').disabled=!$('autoVisualList').querySelector('input:checked') }
function open(){snapshot=JSON.stringify(project);candidates=[];const list=$('autoVisualList');list.replaceChildren();project.slides.forEach((s,i)=>{const info=classify(s);if(!info)return;const options=visualOptions(s,themeOf(s),info);if(!options.length)return;const candidate={i,next:options[0].slide};candidates.push(candidate);const card=E('section','designPreviewCard'),label=E('label'),check=E('input');check.type='checkbox';check.checked=true;check.dataset.index=String(i);check.onchange=toggle;label.append(check,document.createTextNode(` Слайд ${i+1} · ${info.name}`));card.append(label);const preview=E('div');preview.style.containerType='inline-size';const select=E('select');select.className='autoVisualChoice';select.setAttribute('aria-label','Композиция слайда '+(i+1));options.forEach((v,j)=>select.append(new Option(v.label,String(j))));const show=()=>{candidate.next=options[Number(select.value)].slide;preview.replaceChildren(renderSlide(candidate.next,i))};select.onchange=show;if(options.length>1)card.append(select);card.append(preview);show();list.append(card)});$('autoVisualSummary').textContent=candidates.length?`Подходит ${candidates.length} из ${project.slides.length}. Выберите композицию и отметьте нужные слайды. Остальные слайды не меняются. Тезисы, числа, заметки и источники сохраняются.`:'Подходящих слайдов нет. Нужен текстовый слайд с 2–4 короткими тезисами. Таблицы, длинный текст и ручной дизайн не преобразуются.';$('autoVisualDialog').hidden=false;toggle()}
$('autoVisualOpen').onclick=open;$('autoVisualClose').onclick=close;$('autoVisualApply').onclick=()=>{if(snapshot!==JSON.stringify(project)){close();notice('Проект изменился: откройте инфографику заново');return}const chosen=new Set([...$('autoVisualList').querySelectorAll('input:checked')].map(e=>Number(e.dataset.index)));if(!chosen.size)return;for(const c of candidates)if(chosen.has(c.i))project.slides[c.i]=c.next;close();changed();notice(`Преобразовано слайдов: ${chosen.size}. Можно отменить одним действием.`)};
})();
