'use strict';
(()=>{
const ui=id=>document.getElementById(id);let busy=false, stop=false, runId=0;
const local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);
function message(s){ui('aimsg').textContent=s}
function coverageSummary(r){const c=r.coverage;if(!c)return '';return 'Слайды с найденной цитатой (без обложки): '+c.supported_slides+' из '+c.content_slides+'\nРазных цитат: '+c.distinct_quotes+'; использовано фрагментов: '+c.used_fragments+' из '+c.total_fragments+'\n'+(c.total_documents?'Документов с найденной цитатой: '+c.used_documents+' из '+c.total_documents+'\n':'')+(r.source_details?.unused_documents?.length?'Документы без найденной цитаты: '+r.source_details.unused_documents.join('; ')+'\n':'')+(r.source_details?.unused_ids?.length?'Фрагменты без найденной цитаты: '+r.source_details.unused_ids.join(', ')+'\n':'')+'Это охват совпадений, не проверка смысла.\n'}
function mode(){ui('contentVariants').hidden=ui('genmode').value!=='variants';ui('aifields').hidden=['rules','summary'].includes(ui('genmode').value);ui('make').hidden=!['rules','summary'].includes(ui('genmode').value);if(!local)message('Для ИИ запустите server.py на компьютере. Обычная сборка работает без сервера.');}
async function request(path, options={}){if(!local)throw Error('Требуется локальный сервер Presentation AI');const r=await fetch(path,{...options,signal:AbortSignal.timeout(options.method==='POST'?570000:6000),cache:'no-store'});const d=await r.json();if(!r.ok)throw Error(d.error||'Ошибка сервера');return d;}
ui('genmode').onchange=mode;
function snapshot(){return JSON.stringify([project,...['topic','material','count','genTheme','genArt','genGradient','audience','aimodel','genmode','creationImages'].map(id=>ui(id).value),ui('autoFinish').checked,ui('genProof').checked,ui('genIcons').checked])}
ui('variantStop').onclick=()=>{stop=true;ui('variantStop').disabled=true;message('Остановка после текущего варианта…')};
for(const id of ['generate','cancelgen'])ui(id).addEventListener('click',()=>{runId++;stop=true;ui('variantList').replaceChildren()});
async function compareContent(params,theme,autoFinish){
 const id=++runId,frozen=snapshot(),list=ui('variantList'),seen=new Set(),actions=[];let completed=0,failed=0;
 const current=()=>id===runId&&!ui('gen').hidden&&snapshot()===frozen;
 stop=false;list.replaceChildren();ui('variantStop').disabled=false;
 try{for(const [perspective,label] of [['research','Научный доклад'],['decision','Аналитическая записка'],['learning','Учебное объяснение']]){
  if(stop||!current())break;
  message(`Создание ${completed+failed+1} из 3: ${label}…`);
  try{
   const d=await request('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...params,mode:'pipeline',perspective})});
   if(!current())break;
   const next=validate({theme,slides:d.slides}),prepared=window.finishNewDeck(next,params.count,autoFinish),r=d.report;
   const summary=r?`Этапы: ${r.stages.join(' → ')}\nЦитат с точным совпадением: ${r.matched_quotes}\n${coverageSummary(r)}Замечаний: ${r.warnings.length}\n${r.stage_warning||''}\n${r.warnings.map(w=>(w.slide?'Слайд '+w.slide+': ':'')+w.message).join('\n')}\n${r.limitations}`:'Отчёт модели отсутствует. Проверьте содержание.';
   const key=JSON.stringify(next.slides.map(s=>[s.heading,s.body].map(v=>v.toLocaleLowerCase().replace(/\s+/g,' ').trim()))),duplicate=seen.has(key);seen.add(key);
   const card=E('section','auditrow'),preview=E('div');preview.style.cssText='container-type:inline-size;max-width:560px;margin:12px auto';
   const select=E('select');select.setAttribute('aria-label','Слайд: '+label);prepared.deck.slides.forEach((s,i)=>select.append(new Option(`${i+1}. ${s.heading}`,String(i))));
   const details=E('details'),content=E('div');details.append(E('summary','','Текст, источники и отчёт'),content);content.style.whiteSpace='pre-wrap';
   function show(){const i=Number(select.value),s=prepared.deck.slides[i];preview.replaceChildren(renderSlide({...s,theme:s.theme||prepared.deck.theme},i));content.textContent=[s.heading,s.body,s.source,s.notes,'Отчёт по черновику:',summary,prepared.report].filter(Boolean).join('\n\n')}
   select.onchange=show;show();const button=E('button','primary','Выбрать этот вариант');button.disabled=true;actions.push(button);
   button.onclick=async()=>{if(window.creationImagesBusy)return;if(!current()){message('Настройки или проект изменились. Создайте варианты заново.');return}if(ui('creationImages').value==='none'&&!ui('genProof').checked){if(!confirm('Заменить текущий проект вариантом «'+label+'»?'))return;project=validate(prepared.deck);selected=0;ui('gen').hidden=true;changed();notice('Выбран вариант: '+label+'. Проверьте факты и источники.');}else if(!await commitPrepared(prepared,'Выбран вариант: '+label+'. Проверьте факты и источники.'))return;runId++;list.replaceChildren()};
   card.append(E('h3','',label),E('p','muted',`Слайдов: ${prepared.deck.slides.length}. ${duplicate?'Содержание совпадает с предыдущим вариантом.':'Проверьте, отличается ли аргументация.'}`),select,preview,details,button);list.append(card);completed++;
  }catch(e){if(!current())break;failed++;list.append(E('p','warn',label+': '+e.message));}
 }
 if(current()){for(const button of actions)button.disabled=false;message(`Готово вариантов: ${completed}; ошибок: ${failed}. ${stop?'Очередь остановлена. ':''}Выберите вариант; исходный проект пока не изменён.`)}else if(id===runId){list.replaceChildren();message('Настройки изменились. Результаты не применены.')}
 }finally{ui('variantStop').disabled=true}
}

ui('loadmodels').onclick=async()=>{try{message('Проверка локальных моделей…');const d=await request('/api/models');ui('aimodel').replaceChildren();for(const n of d.models){const opt=document.createElement('option');opt.value=n;opt.textContent=n;ui('aimodel').append(opt)}message(d.models.length?'Найдены локальные модели.':'Нет установленных локальных моделей.')}catch(e){message(e.message)}};
ui('makeai').onclick=async()=>{if(busy||window.creationImagesBusy)return;const topic=resolveTopic(),count=Number(ui('count').value);let model=ui('aimodel').value;if(!topic){message('Введите тему или вставьте материал.');return}busy=true;ui('makeai').disabled=true;ui('loadmodels').disabled=true;const original=JSON.stringify(project),initialSettings=snapshot(),theme=generatedTheme(),material=ui('material').value,audience=ui('audience').value,autoFinish=ui('autoFinish').checked;const pipeline=ui('genmode').value==='pipeline',variants=ui('genmode').value==='variants';ui('aireport').hidden=true;message(pipeline?'Локальная модель выполняет три этапа: план, черновик, рецензия…':'Локальная модель формирует черновик…');try{if(!model){const m=await request('/api/models');if(m.models.length!==1)throw Error(m.models.length?'Найдено несколько моделей. Нажмите «Найти модели» и выберите одну.':'Нет установленных локальных моделей.');model=m.models[0];}if(variants){if(ui('gen').hidden||snapshot()!==initialSettings)throw Error('Настройки изменились. Повторите создание.');await compareContent({topic,model,count,material,audience},theme,autoFinish);return}const d=await request('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({topic,model,count,mode:pipeline?'pipeline':'draft',material,audience})});const next=validate({theme,slides:d.slides});if(ui('gen').hidden||JSON.stringify(project)!==original||snapshot()!==initialSettings){message('Проект изменился во время генерации. Результат не применён.');return}let summary='';if(d.report){const r=d.report;summary='Этапы: '+r.stages.join(' → ')+'\nЦитат с точным совпадением: '+r.matched_quotes+'\n'+coverageSummary(r)+'Замечаний: '+r.warnings.length+'\n'+(r.stage_warning?r.stage_warning+'\n':'')+r.warnings.map(w=>(w.slide?'Слайд '+w.slide+': ':'')+w.message).join('\n')+'\n'+r.limitations;ui('aireport').textContent=summary;ui('aireport').hidden=false;}if(!await commitGenerated(next,count,(summary?summary.slice(0,1200)+'\n\n':'')+'Черновик ИИ. Проверьте факты и источники.',autoFinish)){message('Черновик не применён.');return}}catch(e){message('Не удалось создать черновик: '+e.message)}finally{busy=false;ui('makeai').disabled=false;ui('loadmodels').disabled=false}};
mode();
})();
