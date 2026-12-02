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
// Explicit scalar values only: keep the original spelling, sign, decimal
// separator and unit. Do not compare unlike units or infer missing values.
function metricValue(value){
 return /^[+\-−]?(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:[.,]\d+)?(?:[ \u00a0\u202f]*(?:%|‰|п\.?\s*п\.?|руб\.?|₽|€|\$|тыс\.?|млн\.?|млрд\.?|трлн\.?|шт\.?|чел\.?|кг|тонн?|т|км²?|м²|га|кВт(?:·ч)?|kWh|USD|EUR|RUB|kg|km|million|billion)){0,2}$/iu.test(value);
}
// A labelled series of years is valid only when the heading explicitly
// denotes a comparison/trend and the years are unique and increasing.
// Do not turn dates embedded in narrative into numbers or sort input silently.
function annualRows(heading,rows){
 if(!/^(?:\d+(?:\.\d+)*\.?\s+)?(?:сравнени[ея]|сопоставлени[ея]|динамика|comparison|compare|trend)(?:\s|[:.—–-]|$)/iu.test(heading.trim())||rows.length<2||rows.length>6)return null;
 const matches=rows.map(v=>v.match(/^((\d{4})(?:\s+(?:г\.|год|year))?):\s+(\S.*)$/iu));
 if(matches.some(m=>!m))return null;
 const years=matches.map(m=>Number(m[2]));
 if(years.some((y,i)=>y<1000||y>2199||i>0&&y<=years[i-1]))return null;
 const items=matches.map(m=>({label:m[1]+':',value:m[3]}));
 return items.every(v=>v.value.length<=34&&metricValue(v.value))?items:null;
}
// Compare only explicit values with exactly the same unit spelling (apart
// from whitespace and case). Never convert currencies, scales or percentages.
function comparableMetrics(heading,items){
 if(!/^(?:\d+(?:\.\d+)*\.?\s+)?(?:сравнени[ея]|сопоставлени[ея]|динамика|comparison|compare|trend)(?:\s|[:.—–-]|$)/iu.test(heading.trim())||
    !Array.isArray(items)||items.length<2||items.length>6)return null;
 const parsed=items.map(({value})=>{
  const m=value.match(/^([+\-−]?(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:[.,]\d+)?)(.*)$/u);
  if(!m||!metricValue(value))return null;
  const n=chartNumber(m[1]),unit=m[2].trim().toLocaleLowerCase('ru').replace(/[ \u00a0\u202f]+/gu,' ');
  return n===null||!Number.isFinite(n)?null:{n,unit};
 });
 if(parsed.some(v=>!v)||!parsed.every(v=>v.unit===parsed[0].unit))return null;
 const values=parsed.map(v=>v.n),min=Math.min(0,...values),max=Math.max(0,...values);
 if(min===max)return null;
 const scale=Math.max(Math.abs(min),max),span=max/scale-min/scale,zero=-min/scale/span;
 const bars=values.map(n=>({start:zero+Math.min(0,n/scale/span),width:Math.abs(n/scale/span)}));
 // Native elements have a minimum width. Decline a chart rather than inflate
 // a tiny nonzero value to the minimum shape size.
 if(bars.some(b=>b.width>0&&b.width*40<.2))return null;
 return {zero,bars};
}
// An explicit composition of percentages must be complete before a
// 100%-scale chart is offered. Never normalize incomplete or rounded totals.
function completeShares(heading,items){
 if(!/^(?:\d+(?:\.\d+)*\.?\s+)?(?:структура|доли|распределение|composition|shares|distribution)(?:\s|[:.—–-]|$)/iu.test(heading.trim())||
    !Array.isArray(items)||items.length<2||items.length>6)return null;
 const values=items.map(({value})=>{
  const m=value.match(/^(\d+(?:[.,]\d+)?)\s*%$/u);
  return m?chartNumber(m[1]):null;
 });
 if(values.some(v=>v===null||!Number.isFinite(v)||v<0||v>100)||
    Math.abs(values.reduce((sum,v)=>sum+v,0)-100)>1e-8||
    values.some(v=>v>0&&v/100*40<.2))return null;
 return {zero:0,bars:values.map(v=>({start:0,width:v/100})),shares:true};
}
// Strict rectangular comparison matrix. No inferred headings, scores or weights.
function comparisonMatrix(s){
 if(s.layout!=='body'||s.image||s.elements?.length||!s.heading.trim()||s.heading.length>85)return null;
 if(!/^(?:\d+(?:\.\d+)*\.?\s+)?(?:сравнени[ея]|сопоставлени[ея]|матрица|comparison|matrix)(?:\s|[:.—–-]|$)/iu.test(s.heading.trim()))return null;
 const rows=lines(s.body);
 if(rows.length<3||rows.length>5)return null;
 const grid=rows.map(r=>r.split('|').map(v=>v.trim()));
 const cols=grid[0].length;
 if(cols<3||cols>4||cols*grid.length>16||grid.some(r=>r.length!==cols||r.some(v=>!v||v.length>42||v==='---'||v.includes('→'))))return null;
 if(!/^(?:критерий|критерии|параметр|показатель|criterion|criteria|metric|parameter)$/iu.test(grid[0][0]))return null;
 const unique=arr=>new Set(arr.map(v=>v.toLocaleLowerCase('ru').replace(/ё/g,'е'))).size===arr.length;
 if(!unique(grid[0])||!unique(grid.slice(1).map(r=>r[0])))return null;
 return grid;
}
function classify(s){
 if(s.layout!=='body'||s.image||s.elements?.length||s.heading.length>85||!s.heading.trim())return null;
 const matrix=comparisonMatrix(s);
 if(matrix)return {type:'matrix',name:'Матрица сравнения',rows:lines(s.body),matrix};
 const rows=lines(s.body);if(rows.length<2||rows.length>6||rows.some(r=>r.length>(rows.length>4?65:95)||r==='---'))return null;
 // A pipe-delimited table belongs in the chart tool, not in this transformation.
 if(rows.some(r=>r.includes('|')))return null;
 // A leading number alone does not establish a date or causal sequence.
 const heading=s.heading.toLocaleLowerCase('ru').replace(/ё/g,'е');
 const timeHeading=/(?:^|[^\p{L}])(?:хронолог\p{L}*|истори\p{L}*|временн\p{L}*\s+шкал\p{L}*|событи\p{L}*|timeline|chronology|history|milestones)(?!\p{L})/u.test(heading);
 const dates=rows.map(r=>r.match(/^(\d{4})(\s*(?:г(?:од(?:а|у|ом)?)?\.?|year)\s*)?(?:\s*[-–—:]\s*|\s+)(\S.*)$/iu));
 const plausible=dates.every(d=>d&&Number(d[1])>=1000&&Number(d[1])<=2199);
 const datedEvents=plausible&&dates.every(d=>/^\p{L}/u.test(d[3]))&&(timeHeading||dates.every(d=>d[2]?.trim()));
 if(datedEvents&&dates.every((d,i)=>i===0||Number(d[1])>=Number(dates[i-1][1])))return rows.length<=4?{type:'timeline',name:'Хронология',rows}:null;
 const processHeading=/(?:^|[^\p{L}])(?:этап\p{L}*|шаг\p{L}*|процесс\p{L}*|последовательност\p{L}*|алгоритм\p{L}*|порядок\s+действий|workflow|process|steps|procedure)(?!\p{L})/u.test(heading);
 const steps=rows.map(r=>r.match(/^(?:(этап|шаг|step|stage)\s+)?(\d+)[.):–—-]\s+\S/iu));
 if((processHeading||steps.every(d=>d&&d[1]))&&steps.every((d,i)=>d&&Number(d[2])===i+1))return rows.length<=4?{type:'process',name:'Последовательность',rows}:null;
 const annual=annualRows(s.heading,rows);
 if(annual){
  const comparison=comparableMetrics(s.heading,annual);
  // Mixed units, all zeros and unrepresentably small bars remain text.
  if(comparison)return {type:'metrics',name:'Динамика по годам',rows,items:annual,comparison,annual:true};
 }
 const items=labelledRows(rows);
 if(items&&items.every(v=>v.label.length<=26&&v.value.length<=34&&metricValue(v.value))){
  const shares=completeShares(s.heading,items);
  if(shares)return {type:'metrics',name:'Структура в процентах',rows,items,comparison:shares,shares:true};
  // Five or six categories use the same common baseline as annual data.
  if(rows.length>4){
   const comparison=comparableMetrics(s.heading,items);
   if(comparison)return {type:'metrics',name:'Сравнение показателей',rows,items,comparison,dense:true};
  }
 }
 // A membership diagram requires an explicit composition heading. No arrows,
 // implied reporting lines, ranking or causal links between components.
 const membership=/^(?:\d+(?:\.\d+)*\.?\s+)?(?:структура|состав|компоненты|элементы|structure|composition|components)(?:\s|[:.—–-]|$)/iu.test(heading.trim());
 if(membership&&rows.length<=4&&rows.every(r=>r.length<=65&&!/[?？→←↔]/u.test(r)&&!/^\d/u.test(r))&&new Set(rows.map(r=>r.toLocaleLowerCase('ru').replace(/ё/g,'е'))).size===rows.length&&(!items||!items.some(v=>metricValue(v.value))))return {type:'structure',name:'Состав и структура',rows};
 if(items&&rows.length<=4){
  if(items.every(v=>v.label.length<=26&&v.value.length<=34&&metricValue(v.value)))return {type:'metrics',name:'Числовые показатели',rows,items,comparison:comparableMetrics(s.heading,items)};
  return {type:'labelled',name:'Подписанные смысловые блоки',rows,items};
 }
 return {type:'cards',name:'Карточки тезисов',rows};
}
window.classifyAutoVisual=s=>classify(s)?.type||null;
window.presentationComparisonMatrix=comparisonMatrix;
window.hasComparableMetrics=s=>!!classify(s)?.comparison;
// Adapted from Presenton layoutWrappedFlexChildren (Apache-2.0),
// Copyright 2025 presenton; pinned source and full license below.
// Changes: JS-only, horizontal wrapping, bounded native slide geometry,
// text-length basis, equal row heights and no manual children.
function wrappedCardBoxes(rows){
 if(!Array.isArray(rows)||rows.length<5||rows.length>6||rows.some(v=>typeof v!=='string'||!v.trim()||v.length>65))return null;
 const availableMain=88,availableCross=52,mainGap=3,crossGap=2.5;
 const lines=[];
 rows.forEach((child,index)=>{
  const basis=child.length>43?43:(availableMain-2*mainGap)/3;
  let line=lines.at(-1);
  if(!line){line=[];lines.push(line)}
  const used=line.reduce((sum,entry)=>sum+entry.basis,0)+mainGap*line.length;
  if(line.length>0&&used+basis>availableMain+1e-8){line=[];lines.push(line)}
  line.push({basis,child,index});
 });
 if(lines.length<2||lines.length>3)return null;
 const lineCross=(availableCross-crossGap*(lines.length-1))/lines.length;
 const laidOut=new Map();let crossCursor=0;
 lines.forEach(line=>{
  const gapTotal=mainGap*Math.max(0,line.length-1);
  const free=Math.max(0,availableMain-gapTotal-line.reduce((sum,entry)=>sum+entry.basis,0));
  const mainSizes=line.map(entry=>entry.basis+free/line.length);
  let mainCursor=0;
  line.forEach((entry,lineIndex)=>{
   const main=mainSizes[lineIndex];
   laidOut.set(entry.index,{x:6+mainCursor,y:32+crossCursor,w:main,h:lineCross});
   mainCursor+=main+mainGap;
  });
  crossCursor+=lineCross+crossGap;
 });
 return rows.map((_,i)=>laidOut.get(i));
}
function build(s,info,t,style='adaptive'){
 const classic=style==='classic';
 const a=[],put=(kind,x,y,w,h,color,text='',font=24,bold=false,group='')=>a.push({kind,x,y,w,h,color,text,font,bold,group});
 const titleColor=[t.fg,'#000000','#ffffff'].find(c=>themeContrast(t,c)>=4.5);
 if(!titleColor)return null; // No uniform text color is legible over the complete gradient.
 let tint=mix(t.bg,t.ac,.12);if(contrast(tint,titleColor)<4.5)tint=t.bg;
 const accent=contrast(t.bg,t.ac)>=3?t.ac:titleColor;
 let valid=true;
 const txt=(v,x,y,w,h,font,bold=false,group='',color=titleColor,min=16)=>{const fitted=exportTextSize(v,w*13.333333/100,h*7.5/100,font,t.font,bold);if(fitted<min)valid=false;put('text',x,y,w,h,color,v,fitted,bold,group)};
 if(s.kicker)txt(s.kicker,6,3,88,7,15,false,'',titleColor,10);
 txt(s.heading,6,10,88,15,s.heading.length>54?25:32,true,'',titleColor,20);
 put('rect',6,26,13,1.1,accent);
 const n=info.rows.length;
 // Full-width rows on timelines and sequences provide readable space even with long labels.
 if(info.type==='matrix'){
  const grid=info.matrix,cols=grid[0].length, gap=1.1,headerW=25,w=(88-headerW-gap*(cols-1))/(cols-1),h=(52-gap*(grid.length-1))/grid.length;
  const headerInk=[titleColor,'#ffffff','#000000'].find(c=>contrast(accent,c)>=4.5);
  if(!headerInk)return null;
  grid.forEach((row,i)=>row.forEach((v,j)=>{
   const x=j===0?6:6+headerW+gap+(j-1)*(w+gap),y=32+i*(h+gap),cw=j===0?headerW:w,g='matrix-'+i+'-'+j;
   const dark=i===0&&style!=='classic';
   const fill=dark?accent:(j===0||i%2===1?tint:t.bg);
   put('rect',x,y,cw,h,fill,'',24,false,g);
   if(style==='classic'&&i===0)put('rect',x,y+h-.5,cw,.5,accent,'',24,false,g);
   txt(v,x+1.4,y+.7,cw-2.8,h-1.6,cols===4?17:20,i===0||j===0,g,dark?headerInk:titleColor,14);
  }));
 }else if(info.type==='metrics'&&style==='columns'&&info.comparison){
  // Keep the same signed zero baseline and literal values as horizontal bars.
  const gap=3,w=(88-(n-1)*gap)/n,trackY=43,trackH=30,zero=trackY+trackH*(1-info.comparison.zero);
  if(info.comparison.bars.some(b=>b.width>0&&b.width*trackH<.2))return null;
  info.items.forEach((v,i)=>{
   const x=6+i*(w+gap),g='auto-'+i,b=info.comparison.bars[i],barW=Math.min(13,w*.55);
   txt(v.value,x,32,w,9,20,true,g,titleColor,17);
   put('rect',x+(w-barW)/2,trackY,barW,trackH,tint,'',24,false,g);
   if(b.width>0)put('rect',x+(w-barW)/2,trackY+(1-b.start-b.width)*trackH,barW,b.width*trackH,accent,'',24,false,g);
   txt(v.label,x,75,w,10,19,false,g,titleColor,16);
  });
  put('rect',6,Math.max(trackY,Math.min(trackY+trackH-.2,zero-.1)),88,.2,titleColor);
 }else if(info.type==='metrics'&&style==='bars'&&info.comparison){
  const gap=2,h=(51-(n-1)*gap)/n,trackX=35,trackW=40,zero=trackX+trackW*info.comparison.zero;
  info.items.forEach((v,i)=>{
   const y=33+i*(h+gap),g='auto-'+i,b=info.comparison.bars[i];
   txt(v.label,6,y,27,h,20,false,g);
   put('rect',trackX,y+h*.32,trackW,h*.36,tint,'',24,false,g);
   if(b.width>0)put('rect',trackX+b.start*trackW,y+h*.32,b.width*trackW,h*.36,accent,'',24,false,g);
   txt(v.value,77,y,17,h,21,true,g,titleColor,17);
  });
  // For a complete percentage composition show the actual full scale;
  // axis labels describe the chart, not additional observations.
  if(info.shares){
   txt('0%',trackX,27.8,12,4,12,false,'',titleColor,10);
   txt('100%',trackX+trackW-9,27.8,12,4,12,false,'',titleColor,10);
  }
  // An editable reference line at zero, including signed data.
  put('rect',Math.max(trackX,Math.min(trackX+trackW-.2,zero-.1)),32,.2,53,titleColor);
 }else if(info.type==='structure'&&!classic){
  // The title is the common parent; the rail indicates membership only.
  if(style==='rows'){
   const h=(49-(n-1)*2)/n;
   put('rect',10,30,.5,4+h/2+(n-1)*(h+2),accent);
   info.rows.forEach((v,i)=>{
    const y=34+i*(h+2),g='auto-'+i;
    put('rect',10,y+h/2,6,.45,accent);
    put('roundRect',16,y,78,h,tint,'',24,false,g);
    txt(v,19,y+1,72,h-2,22,false,g);
   });
  }else{
   const gap=3,w=(88-(n-1)*gap)/n,first=6+w/2,last=94-w/2;
   put('rect',49.75,28,.5,10,accent);
   put('rect',first,37.5,last-first,.5,accent);
   info.rows.forEach((v,i)=>{
    const x=6+i*(w+gap),g='auto-'+i;
    put('rect',x+w/2-.25,38,.5,7,accent);
    put('roundRect',x,45,w,37,tint,'',24,false,g);
    txt(v,x+2,48,w-4,31,n===4?20:24,false,g);
   });
  }
 }else if(info.type==='metrics'&&!classic){
  const stacked=style==='rows',gap=3,columns=stacked?1:2,levels=Math.ceil(n/columns);
  const h=(52-(levels-1)*gap)/levels;
  const metrics=[];
  info.items.forEach((v,i)=>{
   const y=33+Math.floor(i/columns)*(h+gap),w=stacked||n===3&&i===2?88:(88-gap)/2;
   const x=stacked||n===3&&i===2?6:6+(i%2)*(w+gap),g='auto-'+i;
   put('roundRect',x,y,w,h,tint,'',24,false,g);
   put('rect',x,y,1,h,accent,'',24,false,g);
   if(stacked){
    txt(v.label,x+3,y+1,36,h-2,18,false,g);
    txt(v.value,x+41,y+1,44,h-2,29,true,g,titleColor,19);
   }else{
    txt(v.label,x+3,y+1,w-6,7,17,false,g);
    txt(v.value,x+3,y+9,w-6,h-11,34,true,g,titleColor,19);
   }
   metrics.push(a.at(-1));
  });
  // Equal type scale means a short value is not falsely ranked above others.
  const uniform=Math.min(...metrics.map(e=>e.font));
  for(const e of metrics)e.font=uniform;
 }else if(info.type==='cards'&&n>=5&&style==='flow'){
  const boxes=wrappedCardBoxes(info.rows);if(!boxes)return null;
  const textBlocks=[];
  info.rows.forEach((v,i)=>{const {x,y,w,h}=boxes[i],g='auto-'+i;
   put('roundRect',x,y,w,h,tint,'',24,false,g);
   put('rect',x,y,1,h,accent,'',24,false,g);
   txt(v,x+3,y+1,w-5,h-2,23,false,g,titleColor,16);
   textBlocks.push(a.at(-1));
  });
  const uniform=Math.min(...textBlocks.map(e=>e.font));
  for(const e of textBlocks)e.font=uniform;
 }else if(info.type==='cards'&&n>=5){
  // Equal visual weight: no ranking, causal connection or invented labels.
  // Three columns for six short ideas; five uses a balanced 3+2 arrangement.
  const columns=style==='rows'?2:3,levels=Math.ceil(n/columns),gapX=3,gapY=2.5,h=(52-(levels-1)*gapY)/levels;
  for(const [i,v] of info.rows.entries()){
   const level=Math.floor(i/columns),count=Math.min(columns,n-level*columns),w=(88-(columns-1)*gapX)/columns,x=6+(columns-count)*(w+gapX)/2+(i%columns)*(w+gapX),y=32+level*(h+gapY),g='auto-'+i;
   if(style==='classic'){
    put('rect',x,y,w,.9,accent,'',24,false,g);
    txt(v,x+1,y+3,w-2,h-4,23,false,g);
   }else if(style==='rows'){
    put('roundRect',x,y,w,h,tint,'',24,false,g);put('rect',x,y,1.3,h,accent,'',24,false,g);
    txt(v,x+3,y+1,w-5,h-2,21,false,g);
   }else{
    put('roundRect',x,y,w,h,tint,'',24,false,g);put('rect',x+2,y+2,Math.min(w-4,7),.7,accent,'',24,false,g);
    txt(v,x+2,y+5,w-4,h-7,23,false,g);
   }
  }
 }else if(style==='horizontal'&&info.type==='timeline'){
  // A horizontal rail is chronological, not causal. Preserve the full date and event.
  const gap=3,w=(88-(n-1)*gap)/n;
  put('rect',6+w/2,36,(n-1)*(w+gap),.6,accent);
  info.rows.forEach((v,i)=>{const x=6+i*(w+gap),g='auto-'+i;
   put('ellipse',x+w/2-1.6,34,3.2,5,accent,'',24,false,g);
   put('roundRect',x,43,w,40,tint,'',24,false,g);
   txt(v,x+2,46,w-4,34,23,false,g);
  });
 }else if(style==='rows'&&info.type==='cards'){
  const h=(52-(n-1)*1.5)/n;
  info.rows.forEach((v,i)=>{const y=33+i*(h+1.5),g='auto-'+i;
   put('rect',6,y,2,h,accent,'',24,false,g);
   put('roundRect',10,y,84,h,tint,'',24,false,g);
   txt(v,13,y+1,78,h-2,24,false,g);
  });
 }else if(style==='vertical'&&info.type==='process'){
  const h=(52-(n-1)*3)/n;
  info.rows.forEach((v,i)=>{const y=33+i*(h+3),g='auto-'+i;
   put('roundRect',12,y,76,h,tint,'',24,false,g);
   txt(v,15,y+.5,70,h-1,22,true,g);
   if(i<n-1)put('rect',49.7,y+h,.6,3,accent);
  });
 }else if(!classic&&info.type==='labelled'){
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
 if(s.source)txt(s.source,6,87,88,10,s.source.length>100?13:15,false,'',titleColor,10);
 return valid?{...s,layout:'free',theme:{...t},elements:validElements(a)}:null;
}
function fits(s){const host=E('div','designMeasure');host.setAttribute('aria-hidden','true');const art=renderSlide(s,-1);host.append(art);document.body.append(host);try{return [...art.querySelectorAll('.freeobj.text')].every(e=>e.scrollHeight<=e.clientHeight+3&&e.scrollWidth<=e.clientWidth+3)}finally{host.remove()}}
// Every alternative is derived from the same unmodified source.
function visualStyleChoices(info){
 // Dense annual series need a common zero axis and enough room for every
 // value. Keep a plain text fallback, not a crowded decorative card grid.
 if(info.shares)return [['bars','Структура · шкала 0–100%'],['classic','Список исходных долей']];
 if(info.dense)return [['bars','Сравнение · полосы от нуля'],['columns','Сравнение · столбцы от нуля'],['classic','Список исходных значений']];
 if(info.annual&&info.rows.length>4)return [['bars','Динамика · полосы от нуля'],['columns','Динамика · столбцы от нуля'],['classic','Список исходных значений']];
 const extra={structure:[['rows','Вертикальная схема состава']],metrics:[['rows','Показатели по строкам']],labelled:[['rows','Горизонтальные смысловые блоки']],cards:[...(info.rows.length>4?[['flow','Адаптивные блоки по длине текста']]:[]),['rows',info.rows.length>4?'Две колонки':'Широкие строки']],timeline:[['horizontal','Горизонтальная хронология']],process:[['vertical','Вертикальная последовательность']]};
 return [...(info.comparison?[['bars','Сравнение · полосы от нуля'],['columns','Сравнение · столбцы от нуля']]:[]),['adaptive','Адаптивная композиция'],...(extra[info.type]||[]),['classic','Классическая композиция']];
}
// Rank only equivalent compositions of the same identified content type.
function autoVisualStyleOrder(info,usage=new Map(),last='',rhythm='balanced'){
 const styles=visualStyleChoices(info),key=style=>info.type+':'+style;
 if(rhythm==='calm')return styles;
 const penalty=rhythm==='varied'?4:2;
 return styles.map((v,i)=>({v,i,used:usage.get(key(v[0]))||0,repeat:key(v[0])===last}))
  .sort((a,b)=>Number(!!info.comparison&&!['bars','columns'].includes(a.v[0]))-Number(!!info.comparison&&!['bars','columns'].includes(b.v[0]))||Number(a.used>0)-Number(b.used>0)||(a.i+penalty*a.used+penalty*Number(a.repeat))-(b.i+penalty*b.used+penalty*Number(b.repeat))||a.i-b.i)
  .map(x=>x.v);
}
function visualOptions(s,t,info,firstOnly=false,styles=visualStyleChoices(info)){
 const seen=new Set(),out=[];
 for(const [style,label] of styles){
  const next=build(s,info,t,style);if(!next)continue;
  const key=JSON.stringify(next.elements);
  if(seen.has(key)||!fits(next)||!window.isSafeVisualTransformation(s,next))continue;
  seen.add(key);out.push({label,slide:next,styleKey:info.type+':'+style});
  if(firstOnly)break;
 }
 return out;
}
window.autoVisualStyleOrder=autoVisualStyleOrder;
window.autoVisualOptions=(s,t)=>{const info=classify(s);return info?visualOptions(s,t,info):[]};
window.autoVisualCandidate=(s,t,structuredOnly=false)=>{const info=classify(s);if(!info||structuredOnly&&info.type==='cards')return null;return visualOptions(s,t,info,true)[0]?.slide||null};
window.rankedAutoVisualCandidate=(s,t,structuredOnly=false,usage=new Map(),last='',rhythm='balanced')=>{
 const info=classify(s);if(!info||structuredOnly&&info.type==='cards')return null;
 return visualOptions(s,t,info,true,autoVisualStyleOrder(info,usage,last,rhythm))[0]||null;
};
let snapshot='',candidates=[];
const controls=E('div','actions');controls.style.margin='8px 0';
const all=E('button','','Выбрать все'),none=E('button','','Снять выбор'),current=E('button','','Только текущий слайд'),selectionStatus=E('span','muted');
for(const b of [all,none,current])b.type='button';controls.append(all,none,current,selectionStatus);$('autoVisualList').before(controls);
function choose(predicate){for(const input of $('autoVisualList').querySelectorAll('input[type=checkbox]'))input.checked=predicate(Number(input.dataset.index));toggle()}
all.onclick=()=>choose(()=>true);none.onclick=()=>choose(()=>false);current.onclick=()=>choose(i=>i===selected);
function close(){$('autoVisualDialog').hidden=true;snapshot='';candidates=[]}
function toggle(){const n=$('autoVisualList').querySelectorAll('input:checked').length;$('autoVisualApply').disabled=!n;all.disabled=none.disabled=!candidates.length;current.disabled=!candidates.some(c=>c.i===selected);selectionStatus.textContent='Выбрано: '+n+' из '+candidates.length}
function open(){snapshot=JSON.stringify(project);candidates=[];const list=$('autoVisualList');list.replaceChildren();project.slides.forEach((s,i)=>{const info=classify(s);if(!info)return;const options=visualOptions(s,themeOf(s),info);if(!options.length)return;const candidate={i,next:options[0].slide};candidates.push(candidate);const card=E('section','designPreviewCard'),label=E('label'),check=E('input');check.type='checkbox';check.checked=true;check.dataset.index=String(i);check.onchange=toggle;label.append(check,document.createTextNode(` Слайд ${i+1} · ${info.name}`));card.append(label);const preview=E('div');preview.style.containerType='inline-size';const select=E('select');select.className='autoVisualChoice';select.setAttribute('aria-label','Композиция слайда '+(i+1));options.forEach((v,j)=>select.append(new Option(v.label,String(j))));const show=()=>{candidate.next=options[Number(select.value)].slide;preview.replaceChildren(renderSlide(candidate.next,i))};select.onchange=show;if(options.length>1)card.append(select);card.append(preview);show();list.append(card)});$('autoVisualSummary').textContent=candidates.length?`Подходит ${candidates.length} из ${project.slides.length}. Выберите композицию и отметьте нужные слайды. Остальные слайды не меняются. Тезисы, числа, заметки и источники сохраняются.`:'Подходящих слайдов нет. Нужен текстовый слайд с 2–6 короткими тезисами. Таблицы, длинный текст и ручной дизайн не преобразуются.';$('autoVisualDialog').hidden=false;toggle()}
$('autoVisualOpen').onclick=open;$('autoVisualClose').onclick=close;$('autoVisualApply').onclick=()=>{if(snapshot!==JSON.stringify(project)){close();notice('Проект изменился: откройте инфографику заново');return}const chosen=new Set([...$('autoVisualList').querySelectorAll('input:checked')].map(e=>Number(e.dataset.index)));if(!chosen.size)return;for(const c of candidates)if(chosen.has(c.i))project.slides[c.i]=c.next;close();changed();notice(`Преобразовано слайдов: ${chosen.size}. Можно отменить одним действием.`)};
})();

/*
Third-party attribution: Presenton, Copyright 2025 presenton.
Adapted from layoutWrappedFlexChildren at:
https://github.com/presenton/presenton/blob/3794a5c7467a285d5f497849c7391bec663fc869/servers/nextjs/components/slide-editor/layout/wrappedFlexLayout.ts
No third-party packages or assets from Presenton's dependency NOTICE are incorporated.
Full upstream license follows.

                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright 2025 presenton

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.

*/
