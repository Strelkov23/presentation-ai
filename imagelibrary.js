'use strict';
// User-owned, offline assets. No remote URL fetches and no synthetic factual illustrations.
(()=>{
const MAX=60, LIMIT=20_000_000;
let dbPromise,assets=[],suggestions=[],snapshot='',busy=false;
const db=()=>dbPromise??=(new Promise((resolve,reject)=>{const r=indexedDB.open('presentation-ai-images',1);r.onupgradeneeded=()=>r.result.createObjectStore('images',{keyPath:'id'});r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error('База изображений занята другим окном'))}));
async function tx(mode,fn){const d=await db();return new Promise((resolve,reject)=>{const t=d.transaction('images',mode),r=fn(t.objectStore('images'));t.oncomplete=()=>resolve(r.result);t.onerror=()=>reject(t.error);t.onabort=()=>reject(t.error||Error('Операция отменена'))})}
const stop=new Set('это как для при или над под что где все его она они наш ваш был были есть быть через между также слайд презентация'.split(' '));
function tokens(s){return [...new Set((s.toLowerCase().replace(/ё/g,'е').match(/[\p{L}\p{N}]+/gu)||[]).filter(w=>w.length>=3&&!stop.has(w)))];}
function overlap(a,b){return a===b?2:a.length>=5&&b.length>=5&&a.slice(0,5)===b.slice(0,5)?1:0}
function score(q,a){const terms=tokens(q), tags=tokens(a.tags),title=tokens(a.name);return terms.reduce((n,w)=>n+Math.max(0,...tags.map(v=>overlap(w,v)*3),...title.map(v=>overlap(w,v)*2)),0)}
// Automatic illustration matching uses distinct metadata tokens, with heading priority.
// This is lexical relevance, not recognition of image pixels or factual verification.
const genericAuto=new Set('анализ обзор исследование результаты данные информация пример выводы заключение введение основной общий основные проблема тема метод подход вопрос наука научный study analysis results data overview example research report'.split(' '));
function autoMatch(slide,asset){
 const heading=tokens(slide.heading).filter(w=>!genericAuto.has(w)&&!/^\d+$/u.test(w)),body=tokens(slide.body).filter(w=>!genericAuto.has(w)&&!/^\d+$/u.test(w)&&!heading.includes(w));
 const tags=new Set(tokens(asset.tags||'')),names=new Set(tokens(asset.name||'')),terms=[...new Set([...tags,...names])].filter(w=>!genericAuto.has(w)&&!/^\d+$/u.test(w));
 const pairs=[];for(const [words,head] of [[heading,true],[body,false]])for(const w of words)for(const v of terms){const exact=w===v;if(!exact&&!(w.length>=6&&v.length>=6&&w.slice(0,6)===v.slice(0,6)))continue;pairs.push({w,v,head,exact,n:(head?5:2)+(exact?3:0)+(tags.has(v)?1:0)})}
 pairs.sort((a,b)=>b.n-a.n||a.w.localeCompare(b.w,'ru')||a.v.localeCompare(b.v,'ru'));const usedQ=new Set(),usedA=new Set(),matches=[];
 for(const m of pairs){if(usedQ.has(m.w)||usedA.has(m.v))continue;usedQ.add(m.w);usedA.add(m.v);matches.push(m)}
 const titleExact=heading.length===1&&names.has(heading[0])&&matches.some(m=>m.head&&m.exact);
 if(!matches.some(m=>m.head)||!matches.some(m=>m.exact)||matches.length<2&&!titleExact)return null;
 return {n:matches.reduce((n,m)=>n+m.n,0),words:matches.map(m=>m.w),headingMatches:matches.filter(m=>m.head).length};
}
function autoRank(slide,assets){const candidates=assets.map(a=>({a,match:autoMatch(slide,a)})).filter(x=>x.match).sort((a,b)=>b.match.n-a.match.n||b.match.headingMatches-a.match.headingMatches||a.a.name.localeCompare(b.a.name,'ru'));
 if(!candidates.length)return {choice:null,reason:'Нет достаточного совпадения с заголовком и содержанием.'};
 if(candidates.length>1&&candidates[0].match.n-candidates[1].match.n<3)return {choice:null,candidates:candidates.filter(x=>candidates[0].match.n-x.match.n<3).slice(0,3),reason:'Несколько равноценных изображений; требуется ручной выбор.'};
 return {choice:candidates[0],alternatives:candidates.slice(1,4),reason:'Совпадения в метаданных: '+candidates[0].match.words.join(', ')+'.'};
}
window.creationLibraryRank=autoRank;
function ranked(query){return assets.map(a=>({a,n:score(query,a)})).filter(x=>x.n>=2).sort((a,b)=>b.n-a.n||a.a.name.localeCompare(b.a.name,'ru'))}
function eligible(s){return ['body','image'].includes(s.layout)&&!s.image&&!s.elements?.length&&!s.theme&&s.heading.trim()&&s.body.length<=260&&lines(s.body).length<=5;}
function withImage(s,a){return {...s,layout:'image',image:a.data,imageAlt:clean(a.name+(a.credit?' · '+a.credit:''),200)}}
function fits(s){const host=E('div','designMeasure');host.setAttribute('aria-hidden','true');const art=renderSlide(s,-1);host.append(art);document.body.append(host);try{const c=art.querySelector('.imagecaption'),h=art.querySelector('h1'),f=art.querySelector('.foot');return c&&c.scrollHeight<=c.clientHeight+3&&c.scrollWidth<=c.clientWidth+3&&h.getBoundingClientRect().bottom<f.getBoundingClientRect().top;}finally{host.remove()}}
const status=s=>$('imageLibraryStatus').textContent=s;
function report(e){status(e?.message||'Хранилище недоступно. Запустите локальный сервер.');}
async function load(){assets=await tx('readonly',s=>s.getAll());assets.sort((a,b)=>a.name.localeCompare(b.name,'ru'));$('imageLibraryCount').textContent=`${assets.length} из ${MAX} изображений · ${(assets.reduce((n,a)=>n+a.data.length,0)/1e6).toFixed(1)} МБ`;render();}
function card(a){const el=E('div','imageAsset');const im=E('img');im.src=a.data;im.alt=a.name;const info=E('div');info.append(E('strong','',a.name),E('p','muted',a.tags||'Без ключевых слов'),E('p','muted',a.credit||'Источник не указан'));el.append(im,info);return el;}
function render(){const q=$('imageLibrarySearch').value.trim(),list=$('imageLibraryList');list.replaceChildren();const results=q?ranked(q).map(x=>x.a):assets;for(const a of results){const el=card(a),actions=E('div','actions'),use=E('button','','Вставить'),del=E('button','','Удалить');use.disabled=!eligible(slide())||!fits(withImage(slide(),a));use.title='Только для короткого текстового слайда без своего оформления или иллюстрации';use.onclick=()=>{if(!eligible(slide())||!fits(withImage(slide(),a))){status('Слайд не подходит для безопасной вставки');return}project.slides[selected]=withImage(slide(),a);changed();close();};del.onclick=async()=>{if(busy||!confirm('Удалить из библиотеки? Уже вставленные изображения останутся в презентациях.'))return;try{busy=true;await tx('readwrite',s=>s.delete(a.id));invalidate();await load();status('Изображение удалено из библиотеки');}catch(e){report(e)}finally{busy=false}};actions.append(use,del);el.append(actions);list.append(el)}if(!results.length)list.append(E('p','muted',q?'Совпадений нет.':'Добавьте изображения и ключевые слова.'));}
function invalidate(){suggestions=[];snapshot='';$('imageLibrarySuggestions').replaceChildren();$('imageLibraryApply').disabled=true;}
function close(){$('imageLibraryDialog').hidden=true;invalidate()}
$('imageLibraryOpen').onclick=async()=>{$('imageLibraryDialog').hidden=false;invalidate();status('Загрузка локальной библиотеки…');try{await load();status('Изображения хранятся только в этом браузере.')}catch(e){report(e)}};
$('imageLibraryClose').onclick=close;$('imageLibrarySearch').oninput=render;
$('imageLibraryAdd').onclick=async()=>{if(busy)return;const file=$('imageLibraryFile').files[0],name=$('imageLibraryName').value.trim(),tags=$('imageLibraryTags').value.trim(),credit=$('imageLibraryCredit').value.trim();if(!file||!name||!tags){status('Выберите файл, укажите название и ключевые слова.');return}busy=true;$('imageLibraryAdd').disabled=true;try{const im=await encodeLocalPhoto(file);const id=crypto.randomUUID?.()||`${Date.now()}-${Math.random()}`;const a={id,name:clean(name,100),tags:clean(tags,300),credit:clean(credit,95),data:im.data}; // Atomic capacity and duplicate check even with two browser tabs.
 const d=await db();await new Promise((resolve,reject)=>{const t=d.transaction('images','readwrite'),s=t.objectStore('images'),r=s.getAll();let failure;r.onsuccess=()=>{const all=r.result;if(all.some(x=>x.data===a.data))failure=Error('Такое изображение уже есть в библиотеке');else if(all.length>=MAX||all.reduce((n,x)=>n+x.data.length,0)+a.data.length>LIMIT)failure=Error('Лимит библиотеки: 60 изображений или 20 МБ');if(failure)t.abort();else s.add(a)};t.oncomplete=resolve;t.onabort=()=>reject(failure||t.error||Error('Не удалось сохранить'));t.onerror=()=>reject(t.error)});
 $('imageLibraryFile').value='';for(const key of ['Name','Tags','Credit'])$('imageLibrary'+key).value='';invalidate();await load();status('Изображение сохранено локально.');}catch(e){report(e)}finally{busy=false;$('imageLibraryAdd').disabled=false}};
$('imageLibrarySuggest').onclick=()=>{invalidate();snapshot=JSON.stringify(project);const list=$('imageLibrarySuggestions');const used=new Set();let chars=0;project.slides.forEach((s,i)=>{if(!eligible(s))return;const {choice:match,reason}=autoRank(s,assets.filter(a=>!used.has(a.id)&&validImage(a.data)&&chars+a.data.length<=2_000_000));if(!match||!fits(withImage(s,match.a)))return;used.add(match.a.id);chars+=match.a.data.length;const next=withImage(s,match.a);suggestions.push({i,next});const el=E('section','designPreviewCard'),label=E('label'),check=E('input');check.type='checkbox';check.checked=true;check.dataset.index=String(i);check.onchange=()=>$('imageLibraryApply').disabled=!list.querySelector('input:checked');label.append(check,document.createTextNode(` Слайд ${i+1} · ${match.a.name}`));el.append(label,renderSlide(next,i),E('p','muted',match.a.credit||'Источник изображения не указан'),E('p','muted',reason));list.append(el)});$('imageLibraryApply').disabled=!suggestions.length;status(suggestions.length?`Найдено ${suggestions.length} предложений. Проверьте соответствие изображений смыслу.`:'Подходящих совпадений нет. Слайды не изменены.');};
// Read-only snapshot for creation; no UI refresh or changes to the active deck.
window.creationLibraryAssets=async()=>await tx('readonly',s=>s.getAll());
window.creationLibraryScore=score;
$('imageLibraryApply').onclick=()=>{if(JSON.stringify(project)!==snapshot){invalidate();status('Проект изменился. Повторите подбор.');return}const chosen=new Set([...$('imageLibrarySuggestions').querySelectorAll('input:checked')].map(e=>Number(e.dataset.index)));if(!chosen.size)return;for(const s of suggestions)if(chosen.has(s.i))project.slides[s.i]=s.next;changed();close();if(!$('notice').textContent.includes('недоступно'))notice(`Добавлено иллюстраций: ${chosen.size}. Можно отменить одним действием.`);};
})();
