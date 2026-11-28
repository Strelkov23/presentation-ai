'use strict';
// Strict table-to-chart conversion. Never infer units or values from prose.
(function(root){
// In the editor use the same parser as preview and PowerPoint export.
// The standalone fallback keeps table extraction usable in Node tests.
function standaloneChartNumber(raw){
 const value=String(raw).trim().replace('−','-').replace(/[,]/g,'.').replace(/[ \u00a0\u202f]/g,'');
 if(!/^[+-]?\d+(?:\.\d+)?$/u.test(value)||!(/^[+−-]?\d+(?:[.,]\d+)?$/u.test(String(raw).trim())||/^[+−-]?\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?$/u.test(String(raw).trim())))return null;
 const n=Number(value);
 if(!Number.isFinite(n)||Math.abs(n)>Number.MAX_SAFE_INTEGER)return null;
 const canonical=v=>v.replace(/^\+/,'').replace(/^(-?)0+(?=\d)/,'$1').replace(/(\.\d*?)0+$/,'$1').replace(/\.$/,'').replace(/^-0$/,'0');
 if(canonical(value)!==String(n))return null;
 return n;
}
const number=raw=>typeof root.chartNumber==='function'?root.chartNumber(raw):standaloneChartNumber(raw);
function parse(text){const blocks=[];let source='',sheet='',rows=[];function flush(){if(rows.length>=3){const [head,...data]=rows;const width=head.cells.length;if(width>=2&&head.cells.every(x=>x)&&data.every(r=>r.cells.length===width)){for(let c=1;c<width;c++){const points=data.map(r=>({label:r.cells[0],value:number(r.cells[c]),raw:r.cells[c],row:r.row}));if(points.every(p=>p.label&&p.label.length<=60&&!p.label.includes('|')&&p.value!==null)&&new Set(points.map(p=>p.label)).size===points.length&&number(head.cells[c])===null&&head.cells[c].length<=120){blocks.push({title:head.cells[c],category:head.cells[0],source,sheet,headerRow:head.row,points});}}}}rows=[];}
const rawText=String(text);const bounded=rawText.length>20000?rawText.slice(0,20000).replace(/[^\n]*$/,''):rawText;for(const [i,line] of bounded.split(/\r?\n/).entries()){const s=line.trim();if(!s){if(!rows.at(-1)?.numbered)flush();continue;}let m=s.match(/^\[Источник: (.+)\]$/);if(m){flush();source=m[1];sheet='';continue}m=s.match(/^\[Лист: (.+)\]$/);if(m){flush();sheet=m[1];continue}m=s.match(/^Строка (\d+):\s*(.*)$/);const row=m?Number(m[1]):i+1,raw=m?m[2]:s;const cells=raw.split(raw.includes('\t')?'\t':'|').map(x=>x.trim());if(cells.length<2){flush();continue}if(rows.length&&(cells.length!==rows[0].cells.length||(!!m!==rows.at(-1).numbered)||(m&&row!==rows.at(-1).row+1)))flush();rows.push({row,cells,numbered:!!m});}flush();return blocks.slice(0,100);}
function windowOf(series,start=0){if(!series||!Number.isInteger(start)||start<0||start>=series.points.length)throw Error('Выберите диапазон');return series.points.slice(start,start+7);}
function make(series,start){
 const p=windowOf(series,start);if(p.length<2)throw Error('Нужно не менее двух строк');
 const range='строки '+p[0].row+'–'+p.at(-1).row;
 const origin=[series.source,series.sheet&&'Лист: '+series.sheet].filter(Boolean).join(' · ');
 const label=[origin,range].filter(Boolean).join(' · ');
 const body=p.map(x=>x.label+' | '+x.raw).join('\n');
 const notes='Источник: '+label+'\nЗаголовок столбца: '+series.title+'\nКатегория: '+series.category+'\nБез агрегации и округления; выбранные строки:\n'+p.map(x=>x.row+': '+x.label+' | '+x.raw).join('\n');
 if(body.length>1500||notes.length>10000||series.title.length>180||series.category.length>100)
  throw Error('Выбранные данные превышают лимиты редактируемого слайда. Сократите подписи или выберите меньший диапазон.');
 let source=label;
 if(source.length>160){
  const prefix=origin.slice(0,Math.max(0,160-range.length-5)).replace(/[\uD800-\uDBFF]$/u,'');
  source=prefix+'… · '+range;
 }
 return {layout:'chart',heading:series.title,kicker:series.category,body,source,notes};
}
root.TableCharts={parse,windowOf,make,number};if(typeof document==='undefined')return;
const $=id=>document.getElementById(id);let series=[];const input=$('chartInput'),pick=$('chartSeries'),start=$('chartStart'),info=$('chartInfo'),preview=$('chartPreview'),insert=$('chartInsert');
function show(){preview.replaceChildren();insert.disabled=true;const s=series[Number(pick.value)];if(!s)return;const from=Number(start.value);try{const slideData=make(s,from);preview.append(renderSlide({...blank(),...slideData,theme:themeOf(slide())},0));info.textContent=`${s.title}: показаны строки ${from+1}–${Math.min(from+7,s.points.length)} из ${s.points.length}. Значения показаны относительно нуля.`;insert.disabled=false}catch(e){info.textContent=e.message}}
function range(){start.replaceChildren();const s=series[Number(pick.value)];if(s){for(let i=0;i<s.points.length-1;i+=7){const o=document.createElement('option');o.value=i;o.textContent=`${i+1}–${Math.min(i+7,s.points.length)}`;start.append(o)}if(s.points.length%7===1&&s.points.length>7){const o=document.createElement('option');o.value=s.points.length-2;o.textContent=`${s.points.length-1}–${s.points.length} (с перекрытием)`;start.append(o)}}show()}
function scan(){series=parse(input.value);pick.replaceChildren();for(const [i,s] of series.entries()){const o=document.createElement('option');o.value=i;o.textContent=[s.source,s.sheet,s.title].filter(Boolean).join(' / ');pick.append(o)}range();if(!series.length)info.textContent='Не найдены однозначные числовые столбцы. Нужна строка заголовков и минимум две строки: категория | число.';}
$('chartOpen').onclick=()=>{$('chartDialog').hidden=false;if(!input.value)input.value=$('material').value;scan()};$('chartClose').onclick=()=>{$('chartDialog').hidden=true};$('chartUseMaterial').onclick=()=>{input.value=$('material').value;scan()};$('chartScan').onclick=scan;input.oninput=()=>{series=[];pick.replaceChildren();start.replaceChildren();preview.replaceChildren();insert.disabled=true;info.textContent='Нажмите «Найти числовые столбцы».'};pick.onchange=range;start.onchange=show;
insert.onclick=()=>{if(project.slides.length>=100){info.textContent='Максимум 100 слайдов';return}const s=series[Number(pick.value)];if(!s)return;const data=make(s,Number(start.value));const next=validate({theme:project.theme,slides:[{...blank(),...data,theme:themeOf(slide())}]}).slides[0];project.slides.splice(++selected,0,next);$('chartDialog').hidden=true;changed();notice('Диаграмма добавлена из исходных значений. Проверьте единицы измерения.')};
})(typeof window==='undefined'?globalThis:window);
