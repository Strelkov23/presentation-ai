'use strict';
(()=>{
const ui=id=>document.getElementById(id);let busy=false, stop=false, runId=0;
const local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);
function message(s){ui('aimsg').textContent=s}
function generationResultSummary(r){
 const g=r?.generation_result;
 if(!g||!Number.isInteger(g.actual_slides)||!Number.isInteger(g.requested_slides))return '';
 const status=g.response_status==='incomplete'?'модель сообщила о незавершённом ответе':g.response_status==='reported_complete'?'модель сообщила о завершении ответа':'нет достоверного статуса завершения от модели';
 const lines=['Сохранённый результат: '+g.actual_slides+' из '+g.requested_slides+' слайдов · '+String(g.selected_stage||'этап неизвестен')+'.',status+'.'];
 const c=g.completion;
 if(c&&Number.isInteger(c.preserved_slides)&&Number.isInteger(c.appended_slides))lines.push('Сохранено из черновика: '+c.preserved_slides+'; дописано: '+c.appended_slides+'. Полная повторная рецензия не выполнялась.');
 if(Array.isArray(g.other_incomplete_stages)&&g.other_incomplete_stages.length)lines.push('Другие незавершённые этапы (не итоговый ответ): '+g.other_incomplete_stages.join(', ')+'.');
 return lines.join('\n')+'\n';
}
function metricsSummary(r){
 const result=generationResultSummary(r),rows=r.generation_metrics;
 if(!Array.isArray(rows)||!rows.length)return result;
 return result+rows.map(m=>[m.stage,m.eval_count===undefined?'':m.eval_count+' токенов ответа',m.requested_num_predict===undefined?'':'запрошенный предел ответа '+m.requested_num_predict,m.requested_num_ctx===undefined?'':'запрошенный контекст '+m.requested_num_ctx,m.total_duration_seconds===undefined?'':m.total_duration_seconds+' с',m.done_reason?'завершение: '+m.done_reason:'',m.error||''].filter(Boolean).join(' · ')).join('\n')+'\n';
}
function coverageSummary(r){const c=r.coverage;if(!c)return '';const n=r.numeric_coverage;const numeric=n&&n.source_values?'Исходных числовых значений на слайдах: '+n.visible_values+' из '+n.source_values+'\n'+(n.notes_only.length?'Только в заметках: '+n.notes_only.join(', ')+'\n':'')+(n.absent.length?'Не вошли: '+n.absent.join(', ')+'\n':'')+'Совпадение чисел не доказывает правильность контекста.\n':'';return numeric+'Слайды с найденной цитатой (без обложки): '+c.supported_slides+' из '+c.content_slides+'\nРазных цитат: '+c.distinct_quotes+'; использовано фрагментов: '+c.used_fragments+' из '+c.total_fragments+'\n'+(c.total_documents?'Документов с найденной цитатой: '+c.used_documents+' из '+c.total_documents+'\n':'')+(r.source_details?.unused_documents?.length?'Документы без найденной цитаты: '+r.source_details.unused_documents.join('; ')+'\n':'')+(r.source_details?.unused_ids?.length?'Фрагменты без найденной цитаты: '+r.source_details.unused_ids.join(', ')+'\n':'')+(r.plan_alignment?'Цитаты из запланированных фрагментов: '+r.plan_alignment.aligned_slides+' из '+r.plan_alignment.planned_slides+' слайдов с привязкой в плане.\n'+(r.plan_alignment.unmatched_slides.length?'Нет совпадения с планом на слайдах: '+r.plan_alignment.unmatched_slides.join(', ')+'\n':''):'')+'Это охват совпадений, не проверка смысла.\n'}
function contentDiagnosticsSummary(r){
 const p=r.outline_content,defects=r.content_defects,lines=[];
 if(p){
  lines.push('План: '+p.planned+' из '+p.requested+' слайдов.');
  if(p.assessed_slides)lines.push('Лексическое совпадение заголовков плана с содержанием: '+p.matched_slides.length+' из '+p.assessed_slides+'.');
  if(p.unmatched_slides?.length)lines.push('Слабое буквальное совпадение: слайды '+p.unmatched_slides.join(', ')+'. Проверьте вручную.');
  if(p.missing_slides?.length)lines.push('Запланированные позиции отсутствуют: '+p.missing_slides.join(', ')+'.');
  if(p.unassessed_slides?.length)lines.push('Недостаточно слов для сравнения: '+p.unassessed_slides.join(', ')+'.');
  if(p.limitations)lines.push(p.limitations);
 }
 const labels={empty_body:'Пустые тезисы',repeated_heading:'Повторы заголовков',generic_heading:'Обобщённые заголовки',title_only:'Тезис повторяет заголовок',copied_notes:'Заметки повторяют тезис',invalid_structure:'Некорректная структура',markup:'Остатки разметки'};
 if(defects)for(const [key,label] of Object.entries(labels))if(Array.isArray(defects[key])&&defects[key].length)lines.push(label+': слайды '+defects[key].join(', ')+'.');
 return lines.length?lines.join('\n')+'\n':'';
}
window.contentDiagnosticsSummary=contentDiagnosticsSummary;

function evidenceSummary(r){
 const terms=r.term_coverage;
 const termText=terms&&terms.visible.length+terms.notes_only.length+terms.absent.length?'Обязательные понятия: '+terms.visible.length+' из '+(terms.visible.length+terms.notes_only.length+terms.absent.length)+' на содержательных слайдах.\n'+(terms.notes_only.length?'Только в заметках: '+terms.notes_only.join(', ')+'\n':'')+(terms.absent.length?'Не найдены: '+terms.absent.join(', ')+'\n':'')+terms.limitations+'\n':'';

 const rows=Array.isArray(r.missing_numeric_evidence)?r.missing_numeric_evidence:[];
 return termText+contentDiagnosticsSummary(r)+(rows.length?'Исходные выдержки с числами, отсутствующими на слайдах:\n'+rows.map(v=>[v.fragment,v.document,v.location].filter(Boolean).join(' · ')+' · '+v.values.join(', ')+'\n'+v.text) .join('\n\n')+'\n':'');
}
let lastReport=null;
const reportOpen=E('button','','Отчёт ИИ');reportOpen.id='lastAiReportOpen';reportOpen.type='button';reportOpen.disabled=true;ui('audit').after(reportOpen);
const reportDialog=E('dialog');reportDialog.id='lastAiReportDialog';reportDialog.setAttribute('aria-labelledby','lastAiReportTitle');reportDialog.style.cssText='width:min(780px,94vw);max-height:88vh;overflow:auto;border:1px solid var(--line);border-radius:14px;background:var(--panel);color:inherit;padding:18px';
const reportTitle=E('h2','','Отчёт последней генерации ИИ');reportTitle.id='lastAiReportTitle';
const reportContext=E('p','muted'),reportBody=E('div'),reportSave=E('button','','Сохранить JSON'),reportClose=E('button','','Закрыть'),reportActions=E('div','actions');
reportContext.id='lastAiReportContext';reportBody.id='lastAiReportBody';reportBody.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere';reportSave.id='lastAiReportSave';reportClose.id='lastAiReportClose';reportSave.type=reportClose.type='button';
const evidencePanel=E('section','stack');evidencePanel.id='lastAiEvidencePanel';
const currentTermsPanel=E('section','stack');currentTermsPanel.id='lastAiCurrentTerms';
const defectPanel=E('section','stack');defectPanel.id='lastAiDefectPanel';
reportActions.append(reportSave,reportClose);reportDialog.append(reportTitle,reportContext,reportBody,defectPanel,currentTermsPanel,evidencePanel,reportActions);document.body.append(reportDialog);
function rememberReport(report,topic,summary){
 if(!report){lastReport=null;reportOpen.disabled=true;return}
 lastReport={topic,report:JSON.parse(JSON.stringify(report)),summary,projectState:JSON.stringify(project),proofEdited:window.lastGeneratedProofEdited===true,created:new Date().toISOString()};
 reportOpen.disabled=false;
}
reportOpen.onclick=()=>{if(!lastReport)return;reportContext.textContent='Тема: '+lastReport.topic+' · отчёт исходного черновика до автооформления. '+(lastReport.proofEdited?'Черновик был отредактирован перед применением. ':'')+(JSON.stringify(project)!==lastReport.projectState?'Текущая презентация изменена; отчёт может не соответствовать ей. ':'')+'Хранится только в текущем сеансе. Совпадение чисел не доказывает правильность фактов.';reportBody.textContent=lastReport.summary;renderCurrentTerms();renderDefectPanel();renderEvidencePanel();reportDialog.showModal()};
// Compare the originally requested terms against the currently open deck.
function currentTermCoverage(deck,terms){
 const norm=v=>String(v||'').toLocaleLowerCase('ru').replace(/ё/g,'е').trim().replace(/\s+/gu,' ');
 const rows=deck.slides.map((s,i)=>{
  const legacyTitleOnly=s.layout==='free'&&!norm(s.body)&&!norm(s.notes)&&
   (s.elements||[]).filter(o=>o.kind==='text'&&!o.hidden&&(o.opacity??100)>0)
    .every(o=>[s.heading,s.kicker,s.source].some(value=>norm(value)===norm(o.text)));
  const cover=s.layout==='title'||(s.layout==='free'&&(s.cover===true||legacyTitleOnly));
  if(cover)return null;
  const visible=s.layout==='free'?(s.elements||[]).filter(o=>o.kind==='text'&&!o.hidden&&(o.opacity??100)>0&&norm(o.text)!==norm(s.source)&&norm(o.text)!==norm(s.kicker)).map(o=>norm(o.text)):[norm(s.heading),norm(s.body)];
  return {slide:i+1,visible,notes:norm(s.notes)};
 }).filter(Boolean);
 const matches=terms.map(term=>{
  const escaped=norm(term).replace(/[.*+?^${}()|[\]\\]/g,c=>'\\'+c);
  const pattern=new RegExp('(?:^|[^\\p{L}\\p{N}_])'+escaped+'(?=$|[^\\p{L}\\p{N}_])','u');
  const visible=rows.filter(r=>r.visible.some(v=>pattern.test(v))).map(r=>r.slide);
  const notes=rows.filter(r=>pattern.test(r.notes)).map(r=>r.slide);
  return {term,status:visible.length?'visible':notes.length?'notes_only':'absent',slides:visible,notes_slides:notes};
 });
 return {matches,visible:matches.filter(m=>m.status==='visible').length,total:matches.length,limitations:'Проверяются буквальные совпадения в текстовых полях содержательных слайдов и видимых текстовых объектах. Не проверяются обрезание, перекрытие, цвет, синонимы и содержание изображений.'};
}
window.currentTermCoverage=currentTermCoverage;
function requestedTerms(){
 const t=lastReport?.report?.term_coverage;
 return t?[...new Set([...(t.visible||[]),...(t.notes_only||[]),...(t.absent||[])])]:[];
}
function renderCurrentTerms(){
 currentTermsPanel.replaceChildren();
 const terms=requestedTerms();if(!terms.length)return;
 const r=currentTermCoverage(project,terms);
 currentTermsPanel.append(E('h3','','Обязательные понятия в открытом проекте'),E('p','muted',r.visible+' из '+r.total+' в тексте содержательных слайдов. Список взят из последней генерации, даже если открыт другой проект. '+r.limitations));
 for(const m of r.matches){
  const row=E('div','actions'),label=E('span',m.status==='visible'?'':'warn',m.term+' · '+(m.status==='visible'?'На слайдах '+m.slides.join(', '):m.status==='notes_only'?'Только в заметках '+m.notes_slides.join(', '):'Не найдено'));
  row.append(label);
  const target=(m.slides.length?m.slides:m.notes_slides)[0];
  if(target){const b=E('button','','Перейти');b.type='button';b.onclick=()=>{reportDialog.close();selected=target-1;refresh()};row.append(b)}
  currentTermsPanel.append(row);
 }
}
function renderDefectPanel(){
 defectPanel.replaceChildren();
 const r=lastReport;if(!r)return;
 const issues=new Map(),add=(id,label)=>{
  if(!Number.isInteger(id)||id<1||id>project.slides.length)return;
  if(!issues.has(id))issues.set(id,new Set());
  issues.get(id).add(label);
 };
 const d=r.report.content_defects||{};
 for(const [key,label] of Object.entries({filler_rows:'Строки-заготовки',duplicate_rows:'Повтор строк',duplicate_words:'Повтор соседних слов',repeated_theses:'Повтор тезисов',similar_theses:'Похожие тезисы',title_only:'Текст повторяет заголовок',markup:'Остатки разметки'}))
  if(Array.isArray(d[key]))for(const id of d[key])add(id,label);
 for(const id of Array.isArray(r.report.generic_headings)?r.report.generic_headings:[])add(id,'Общий заголовок');
 for(const id of Array.isArray(r.report.long_body)?r.report.long_body:[])add(id,'Длинный текст');
 for(const pair of Array.isArray(r.report.repeated_bodies)?r.report.repeated_bodies:[])if(pair&&typeof pair==='object')add(pair.slide,'Повтор текста');
 if(!issues.size)return;
 defectPanel.append(E('h3','','Слайды для проверки'));
 const current=()=>lastReport===r&&!r.proofEdited&&JSON.stringify(project)===r.projectState;
 if(!current()){
  defectPanel.append(E('p','muted','Переходы отключены: исходный отчёт может не соответствовать изменённой презентации.'));
  return;
 }
 defectPanel.append(E('p','muted','Замечания относятся к исходному черновику, не являются проверкой фактов. Откройте слайд для ручной правки.'));
 for(const [id,labels] of [...issues].sort((a,b)=>a[0]-b[0])){
  const row=E('div','actions'),b=E('button','','Слайд '+id);b.type='button';
  b.dataset.slide=String(id);b.onclick=()=>{if(!current()){renderDefectPanel();return}reportDialog.close();selected=id-1;refresh()};
  row.append(b,E('span','',Array.from(labels).join(' · ')));defectPanel.append(row);
 }
}
function renderEvidencePanel(){
 evidencePanel.replaceChildren();
 const r=lastReport;if(!r)return;
 const rows=(r.report.missing_numeric_evidence||[]).filter(v=>typeof v.text==='string'&&v.text.trim()&&v.text.length<=350);
 if(!rows.length)return;
 const original=r.projectState;
 evidencePanel.append(E('h3','','Восстановить исходные выдержки'),E('p','muted','Добавьте выбранные выдержки отдельными слайдами в конец доклада. Текст переносится дословно, без интерпретации. Числа могут быть несущественными; проверьте контекст. Количество слайдов увеличится.'));
 if(r.proofEdited||JSON.stringify(project)!==original){evidencePanel.append(E('p','warn','Проект или черновик изменён после генерации. Автоматическое добавление по старому отчёту отключено.'));return}
 const chosen=new Set(),checks=[],status=E('p','muted'),apply=E('button','primary','Предпросмотр дополнительных слайдов');apply.id='lastAiEvidencePreview';apply.type='button';status.id='lastAiEvidenceStatus';
 function update(){status.textContent='Выбрано: '+chosen.size+' · итоговое количество слайдов: '+(project.slides.length+chosen.size);apply.disabled=!chosen.size||project.slides.length+chosen.size>100}
 rows.forEach((v,i)=>{const label=E('label'),check=E('input'),body=E('span');check.type='checkbox';check.dataset.evidenceRow=String(i);check.style.width='auto';label.style.cssText='display:flex;align-items:flex-start;gap:8px;white-space:pre-wrap;overflow-wrap:anywhere';body.textContent=[v.fragment,v.document,v.location].filter(Boolean).join(' · ')+'\n'+v.text;label.append(check,body);check.onchange=()=>{if(check.checked)chosen.add(i);else chosen.delete(i);update()};checks.push(check);evidencePanel.append(label)});
 evidencePanel.append(status,apply);update();
 apply.onclick=async()=>{
  if(!chosen.size||JSON.stringify(project)!==original||project.slides.length+chosen.size>100){renderEvidencePanel();return}
  const picked=rows.filter((_,i)=>chosen.has(i));
  const added=picked.map(v=>({...blank(),layout:'body',heading:'Выдержка из исходного материала',body:v.text,notes:'Дословная выдержка. Проверьте её значение для темы доклада.',source:[v.fragment,v.document,v.location].filter(Boolean).join(' · ').slice(0,160),kicker:'Дополнение к докладу'}));
  const extra=window.finishNewDeck(validate({theme:project.theme,slides:added}),added.length,true).deck.slides;
  const next=validate({...project,slides:[...project.slides,...extra]});
  // Refuse any normalization that loses text or changes the existing deck.
  if(extra.some((s,i)=>s.body!==picked[i].text)||JSON.stringify(next.slides.slice(0,project.slides.length))!==JSON.stringify(project.slides)){status.textContent='Не удалось сохранить исходный текст без изменений.';return}
  reportDialog.close();
  const ok=await previewGeneratedDeck(next,'Добавляются '+extra.length+' дословных выдержек. Исходные слайды сохраняются. Проверьте необходимость добавления.',{editable:false});
  if(ok&&JSON.stringify(project)===original){selected=project.slides.length;project=next;changed();notice('Добавлено выдержек: '+extra.length+'. Можно отменить.');}
 };
}
reportClose.onclick=()=>reportDialog.close();
reportSave.onclick=()=>{if(lastReport)download(JSON.stringify({topic:lastReport.topic,created:lastReport.created,scope:'Исходный черновик до автооформления',report:lastReport.report,current_project_terms:currentTermCoverage(project,requestedTerms()),proof_edited:!!lastReport.proofEdited,current_project_changed:JSON.stringify(project)!==lastReport.projectState},null,2),'application/json;charset=utf-8','ai-generation-report.json')};
if(window.PresentationHostedAI?.enabled){
 const modes=ui('genmode');
 modes.add(new Option('Облачный ИИ · без загрузок','hosted'),0);
 // A public cloud build must not offer local server modes that cannot run
 // at its HTTPS origin. Explicit browser and non-AI fallbacks remain.
 for(const option of [...modes.options])if(['ai','refine','pipeline','variants'].includes(option.value))option.remove();
}
function mode(){
 const selectedMode=ui('genmode').value,browser=selectedMode==='browser',hosted=selectedMode==='hosted',ordinary=['rules','summary'].includes(selectedMode);
 ui('contentVariants').hidden=selectedMode!=='variants';ui('aifields').hidden=ordinary;ui('make').hidden=!ordinary;
 ui('localModelFields').hidden=browser||hosted;ui('browserModelFields').hidden=!browser;
 ui('loadmodels').hidden=hosted;ui('loadmodels').textContent=hosted?'Проверить доступность':browser?'Подготовить модель':'Найти модели';ui('makeai').textContent=browser||hosted?'✦ Создать с ИИ':'Создать с ИИ';
 ui('aiModeHelp').textContent=hosted?'Модель работает на сервере. Тема и введённые материалы передаются туда для генерации. Установка и загрузка весов не нужны.':browser?'ИИ работает на видеокарте вашего компьютера. При первом запуске загрузит движок и веса модели через интернет (до нескольких ГБ). Нужен WebGPU; ключ API и установка Python не нужны. Черновик требует проверки.':'Локальный сервер и установленная модель Ollama. Можно создать объяснение по теме без документа, но оно не подтверждено источниками.';
 if(hosted)message('Для облачного ИИ установка модели не нужна. Доступность проверяется перед генерацией.');
 else if(browser)message(navigator.gpu?'При первом создании потребуется загрузка модели. Установка программ не нужна.':'На этом устройстве недоступно ускорение видеокартой. Можно создать презентацию на процессоре; облегчённая модель работает медленнее и требует проверки содержания.');
 else if(!local&&!ordinary)message('Для этого режима требуется локальный сервер. Для работы по ссылке выберите «ИИ прямо в браузере».');
 else message('');
}
async function request(path, options={}){
 if(!local)throw Error('Откройте Presentation AI через локальный сервер: Start-Presentation.cmd на Windows или python start.py.');
 const {signal:external,...rest}=options,c=new AbortController();
 if(external?.aborted)throw Error('Запрос отменён.');
 const abort=()=>c.abort();
 external?.addEventListener('abort',abort,{once:true});
 const timer=setTimeout(abort,rest.method==='POST'?570000:6000);
 try{
  let r;
  try{r=await fetch(path,{...rest,signal:c.signal,cache:'no-store'})}
  catch(e){if(c.signal.aborted)throw Error(external?.aborted?'Запрос отменён.':'Превышено время ожидания. Проверьте работу локального сервера и модели.');throw Error('Нет связи с локальным сервером. Проверьте, запущены ли Presentation AI и Ollama.')}
  let d;try{d=await r.json()}catch{if(c.signal.aborted)throw Error(external?.aborted?'Запрос отменён.':'Превышено время ожидания.');throw Error('Локальный сервер вернул некорректный ответ. Проверьте адрес и перезапустите сервер.')}
  if(c.signal.aborted)throw Error(external?.aborted?'Запрос отменён.':'Превышено время ожидания.');
  if(!r.ok)throw Error(typeof d?.error==='string'?d.error:'Ошибка локального сервера (HTTP '+r.status+')');
  return d;
 }finally{clearTimeout(timer);external?.removeEventListener('abort',abort)}
}
function modelNames(d){
 if(!Array.isArray(d?.models)||d.models.some(n=>typeof n!=='string'))throw Error('Сервер вернул некорректный список моделей.');
 return [...new Set(d.models.map(n=>n.trim()).filter(Boolean))];
}
function showModels(names){
 const select=ui('aimodel'),previous=select.value;
 select.replaceChildren();
 if(names.length>1&&!names.includes(previous)){
  const prompt=document.createElement('option');prompt.value='';prompt.textContent='Выберите локальную модель';prompt.disabled=true;select.append(prompt);
 }
 for(const name of names){const opt=document.createElement('option');opt.value=name;opt.textContent=name;select.append(opt)}
 if(names.includes(previous))select.value=previous;
 else select.value=names.length===1?names[0]:'';
}
let modelLookup=0;

ui('genmode').onchange=mode;
function generationSettings(){return [['topic','material','count','genTheme','genArt','genRhythm','genGradient','audience','genTask','genTerms','genGenre','aimodel','browserModel','genmode','creationImages','creationImageCount','creationImageDistribution','creationImageStyle','creationImageShape','creationImageComposition'].map(id=>ui(id).value),ui('autoFinish').checked,ui('genProof').checked,ui('genIcons').checked,window.PresentationTemplateGeometry?.generationToken?.()||[]]}
window.presentationGenerationSettings=generationSettings;
window.presentationGenerationSession=()=>runId;
function snapshot(){return JSON.stringify([project,...generationSettings()])}
ui('variantStop').onclick=()=>{stop=true;ui('variantStop').disabled=true;message('Остановка после текущего варианта…')};
for(const id of ['generate','cancelgen'])ui(id).addEventListener('click',()=>{runId++;stop=true;ui('variantList').replaceChildren();if(id==='cancelgen'&&busy){window.PresentationHostedAI?.cancel?.();if(ui('genmode').value==='browser')window.PresentationBrowserAI?.cancel?.()}});
const profiles={
 auto:[['research','Научный доклад'],['decision','Аналитическая записка'],['learning','Учебное объяснение']],
 overview:[['thematic','Тематический обзор'],['audience','Вопросы аудитории'],['concept','Центральная идея']],
 learning:[['learning','Объяснение понятий'],['practical','Практическое применение'],['audience','Вопросы учащихся']],
 story:[['narrative','Связное повествование'],['chronology','Развитие событий'],['thematic','Темы и образы']],
 creative:[['concept','Концепция и образы'],['narrative','История идеи'],['audience','Восприятие аудиторией']],
 tutorial:[['practical','Пошаговое применение'],['learning','Объяснение принципов'],['audience','Типичные вопросы']],
 product:[['audience','Потребности аудитории'],['concept','Концепция продукта'],['practical','Применение продукта']],
 report:[['thematic','Результаты по направлениям'],['chronology','Ход работы'],['decision','Решения и риски']],
 research:[['research','Методология и результаты'],['thematic','Тематический анализ'],['learning','Объяснение результатов']]
};
function selectedProfiles(genre){return profiles[genre]||profiles.auto}
window.generationProfiles=selectedProfiles;
// Lexical overlap, not a semantic or factual quality score.
function variantSimilarity(a,b){
 const normalize=value=>String(value||'').toLocaleLowerCase('ru').replace(/ё/g,'е').match(/[\p{L}\p{N}]+/gu)||[];
 const fingerprint=deck=>{
  const slides=deck.slides||[], chunks=slides.slice(slides.length>1?1:0).flatMap(s=>[s.heading,s.body]);
  const words=new Set(),phrases=new Set();
  for(const chunk of chunks){
   const tokens=normalize(chunk);
   for(const token of tokens)words.add(token);
   for(let i=0;i+2<tokens.length;i++)phrases.add(tokens.slice(i,i+3).join(' '));
  }
  return {words,phrases};
 };
 const left=fingerprint(a),right=fingerprint(b);
 const jaccard=(x,y)=>{const union=new Set([...x,...y]);return union.size?[...x].filter(v=>y.has(v)).length/union.size:0};
 return left.phrases.size&&right.phrases.size?.65*jaccard(left.phrases,right.phrases)+.35*jaccard(left.words,right.words):jaccard(left.words,right.words);
}
window.variantSimilarity=variantSimilarity;
async function compareContent(params,theme,autoFinish){
 const id=++runId,frozen=snapshot(),list=ui('variantList'),seen=new Set(),previous=[],actions=[];let completed=0,failed=0;
 const current=()=>id===runId&&!ui('gen').hidden&&snapshot()===frozen;
 stop=false;list.replaceChildren();ui('variantStop').disabled=false;
 try{for(const [perspective,label] of selectedProfiles(params.genre)){
  if(stop||!current())break;
  message(`Создание ${completed+failed+1} из 3: ${label}…`);
  try{
   const d=await request('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...params,mode:'pipeline',perspective})});
   if(!current())break;
   const next=validate({theme,slides:d.slides}),prepared=window.finishNewDeck(next,params.count,autoFinish,{rhythm:ui('genRhythm').value,templateLayouts:window.PresentationTemplateGeometry?.generationLayouts?.()||[]}),r=d.report;
   const summary=r?`Этапы: ${r.stages.join(' → ')}\nЦитат с точным совпадением: ${r.matched_quotes}\n${coverageSummary(r)}${evidenceSummary(r)}${metricsSummary(r)}Замечаний: ${r.warnings.length}\n${r.stage_warning||''}\n${r.warnings.map(w=>(w.slide?'Слайд '+w.slide+': ':'')+w.message).join('\n')}\n${r.limitations}`:'Отчёт модели отсутствует. Проверьте содержание.';
   const key=JSON.stringify(next.slides.map(s=>[s.heading,s.body].map(v=>v.toLocaleLowerCase().replace(/\s+/g,' ').trim()))),duplicate=seen.has(key);seen.add(key);
   const nearest=previous.map(v=>({label:v.label,score:variantSimilarity(next,v.deck)})).sort((a,b)=>b.score-a.score)[0];previous.push({label,deck:next});
   const overlap=nearest?'Сходство текста с «'+nearest.label+'»: '+Math.round(nearest.score*100)+'%. '+(nearest.score>=.65?'Высокое совпадение формулировок; варианты могут дублировать друг друга.':'Сравните аргументацию и структуру вручную.'):'Первый вариант для сравнения.';
   const quality=r?.coverage?'Цитаты найдены на '+r.coverage.supported_slides+' из '+r.coverage.content_slides+' содержательных слайдов. ':'';
   const warnings=Array.isArray(r?.warnings)?'Замечаний проверки: '+r.warnings.length+'. ':'';
   const card=E('section','auditrow'),preview=E('div');preview.style.cssText='container-type:inline-size;max-width:560px;margin:12px auto';
   const select=E('select');select.setAttribute('aria-label','Слайд: '+label);prepared.deck.slides.forEach((s,i)=>select.append(new Option(`${i+1}. ${s.heading}`,String(i))));
   const details=E('details'),content=E('div');details.append(E('summary','','Текст, источники и отчёт'),content);content.style.whiteSpace='pre-wrap';
   function show(){const i=Number(select.value),s=prepared.deck.slides[i];preview.replaceChildren(renderSlide({...s,theme:s.theme||prepared.deck.theme},i));content.textContent=[s.heading,s.body,s.source,s.notes,'Отчёт по черновику:',summary,prepared.report].filter(Boolean).join('\n\n')}
   select.onchange=show;show();const button=E('button','primary','Выбрать этот вариант');button.disabled=true;actions.push(button);
   button.onclick=async()=>{if(window.creationImagesBusy)return;if(!current()){message('Настройки или проект изменились. Создайте варианты заново.');return}if(ui('creationImages').value==='none'&&!ui('genProof').checked){if(!confirm('Заменить текущий проект вариантом «'+label+'»?'))return;window.lastGeneratedProofEdited=false;project=validate(prepared.deck);selected=0;ui('gen').hidden=true;changed();notice('Выбран вариант: '+label+'. Проверьте факты и источники.');}else if(!await commitPrepared(prepared,'Выбран вариант: '+label+'. Проверьте факты и источники.'))return;rememberReport(r,params.topic,summary);runId++;list.replaceChildren()};
   card.append(E('h3','',label),E('p','muted',`Слайдов: ${prepared.deck.slides.length}. ${duplicate?'Содержание совпадает с предыдущим вариантом.':'Проверьте, отличается ли аргументация.'}`),E('p','muted',overlap+' Оценка по словам и фразам, не по смыслу.'),E('p','muted',quality+warnings+(r?'Проверка не подтверждает истинность фактов.':'Отчёт ИИ отсутствует.')),select,preview,details,button);list.append(card);completed++;
  }catch(e){if(!current())break;failed++;list.append(E('p','warn',label+': '+e.message));}
 }
 if(current()){for(const button of actions)button.disabled=false;message(`Готово вариантов: ${completed}; ошибок: ${failed}. ${stop?'Очередь остановлена. ':''}Выберите вариант; исходный проект пока не изменён.`)}else if(id===runId){list.replaceChildren();message('Настройки изменились. Результаты не применены.')}
 }finally{ui('variantStop').disabled=true}
}

ui('loadmodels').onclick=async()=>{
 if(busy)return;
 if(ui('genmode').value==='hosted'){const r=runId;try{await window.PresentationHostedAI.status();if(r===runId&&!ui('gen').hidden)message('Сервер готов.')}catch(e){if(r===runId&&!ui('gen').hidden)message(e.message)}return;}
 if(ui('genmode').value==='browser'){
  busy=true;ui('loadmodels').disabled=ui('makeai').disabled=true;
  const dialogRun=runId,size=ui('browserModel').value;
  const progress=s=>{if(dialogRun===runId&&!ui('gen').hidden&&ui('genmode').value==='browser')message(s)};
  try{await window.PresentationBrowserAI.prepare(size,progress);progress('Модель готова. Можно создавать презентацию.')}catch(e){progress(e.message)}finally{busy=false;ui('loadmodels').disabled=ui('makeai').disabled=false}
  return;
 }
 const lookup=++modelLookup,dialogRun=runId;
 ui('loadmodels').disabled=true;ui('makeai').disabled=true;
 try{
  message('Проверка локальных моделей…');
  const names=modelNames(await request('/api/models'));
  if(lookup!==modelLookup||dialogRun!==runId||ui('gen').hidden)return;
  showModels(names);message(names.length>1?'Выберите нужную локальную модель.':names.length?'Найдена локальная модель.':'Нет установленных локальных моделей. Установите модель в Ollama.');
 }catch(e){if(lookup===modelLookup&&dialogRun===runId&&!ui('gen').hidden)message(e.message)}
 finally{if(lookup===modelLookup&&!busy){ui('loadmodels').disabled=false;ui('makeai').disabled=false}}
};
let partialBrowserDeck=null;
const partialButton=ui('openPartialDeck'),sourceFallback=ui('openSourceDeck');
const cloudFallback=document.createElement('div');cloudFallback.id='cloudFallback';cloudFallback.className='actions';cloudFallback.hidden=true;
const fallbackBrowser=document.createElement('button'),fallbackText=document.createElement('button');
fallbackBrowser.type=fallbackText.type='button';fallbackBrowser.textContent='ИИ на устройстве';fallbackText.textContent='Создать без ИИ';
const fallbackShort=document.createElement('button');fallbackShort.type='button';fallbackShort.id='cloudShortDeck';fallbackShort.textContent='Повторить на 5 слайдах';fallbackShort.hidden=true;
cloudFallback.append(fallbackShort,fallbackText,fallbackBrowser);sourceFallback?.after(cloudFallback);
fallbackShort.onclick=()=>{
 if(busy||window.creationImagesBusy||ui('gen').hidden||cloudFallback.hidden||fallbackShort.hidden||ui('genmode').value!=='hosted')return;
 if(Number(ui('count').value)<=5)return;
 ui('count').value='5';ui('count').dispatchEvent(new Event('change',{bubbles:true}));
 clearPartialBrowserDeck();
 message('Выбрано 5 слайдов. Тема, материал и стиль сохранены. Нажмите «Создать с ИИ» для нового запроса.');
};
function chooseFallback(value){
 if(busy||window.creationImagesBusy||ui('gen').hidden||cloudFallback.hidden||ui('genmode').value!=='hosted')return;
 ui('genmode').value=value;ui('genmode').dispatchEvent(new Event('change',{bubbles:true}));
 message(value==='browser'?'Выбран ИИ на устройстве. Для первого запуска может понадобиться загрузка модели. Нажмите «Создать с ИИ», чтобы продолжить.':'Выбрана сборка без ИИ. Тема, материал и стиль сохранены. Проверьте настройки и нажмите кнопку создания.');
}
fallbackBrowser.onclick=()=>chooseFallback('browser');fallbackText.onclick=()=>chooseFallback('summary');
function clearPartialBrowserDeck(){partialBrowserDeck=null;if(partialButton)partialButton.hidden=true;if(sourceFallback)sourceFallback.hidden=true;cloudFallback.hidden=true;fallbackShort.hidden=true}
for(const id of ['generate','cancelgen','genmode'])ui(id).addEventListener(id==='genmode'?'change':'click',clearPartialBrowserDeck);
if(partialButton)partialButton.onclick=async()=>{
 const saved=partialBrowserDeck;
 if(busy||window.creationImagesBusy||!saved)return;
 if(ui('gen').hidden||saved.snapshot!==snapshot()){clearPartialBrowserDeck();message('Настройки изменились. Создайте новый черновик.');return}
 busy=true;partialButton.disabled=true;ui('makeai').disabled=ui('loadmodels').disabled=true;
 try{if(await commitGenerated(validate({theme:saved.theme,slides:saved.deck.slides}),saved.deck.slides.length,saved.deck.warning,saved.autoFinish))clearPartialBrowserDeck()}
 catch(e){message('Не удалось открыть черновик: '+e.message)}
 finally{busy=false;partialButton.disabled=false;ui('makeai').disabled=ui('loadmodels').disabled=false}
};
// An explicit alternative when the browser model fails. Only the typed
// public topic is sent to Wikipedia; never send uploaded documents or notes.
if(sourceFallback)sourceFallback.onclick=async()=>{
 if(busy||window.creationImagesBusy||ui('gen').hidden)return;
 const topic=ui('topic').value.trim(),count=Number(ui('count').value);
 if(!topic){message('Введите тему в поле названия. Документы не отправляются в поиск.');return}
 const withPicture=!!ui('sourceArticleImage')?.checked;
 if(!confirm('Найти материалы по названию «'+topic+'» в русской Википедии? Только эта тема будет отправлена в поиск. Загруженные документы и настройки не передаются. Получится конспект по источнику, без нейросети.'+(withPicture?' Также проверим свободную иллюстрацию из найденной статьи на Wikimedia Commons.':'')))return;
 const initial=snapshot(),dialogRun=runId,theme=generatedTheme(),autoFinish=ui('autoFinish').checked;
 const active=()=>dialogRun===runId&&!ui('gen').hidden&&snapshot()===initial;
 busy=true;sourceFallback.disabled=ui('makeai').disabled=ui('loadmodels').disabled=true;
 try{
  message('Ищем открытую статью по теме…');
  const article=await window.PresentationOpenSources.findArticle(topic);
  if(!active())return;
  if(window.PresentationOpenSources.key(article.title)!==window.PresentationOpenSources.key(topic)&&!confirm('Найдена статья «'+article.title+'». Использовать именно её?')){message('Поиск отменён. Исходный проект сохранён.');return}
  if(!active())return;
  const result=window.PresentationOpenSources.buildDeck(topic,article,count);
  let draft=validate({theme,slides:result.slides}),illustration='';
  if(withPicture){
   message('Подбираем свободные иллюстрации из статьи…');
   try{
    const visual=await window.PresentationOpenSources.illustrateDeck(draft,article,theme,active);
    draft=visual.deck;illustration=visual.added?' Добавлено иллюстраций: '+(visual.count||1)+'. Авторство и лицензии указаны.':' Подходящая свободная иллюстрация не найдена или не поместилась.';
   }catch(e){window.PresentationOpenSources?.onDiagnostic?.({stage:'illustration-error',message:String(e.message||e)});illustration=' Иллюстрация недоступна; текст сохранён.'}
  }
  if(!active())return;
  const warning='Конспект из русской Википедии, без нейросети. '+result.slides.length+' из '+count+' слайдов. '+(result.slides.length<count?'Недостаточно самостоятельных фрагментов; пустые слайды не добавлены. ':'')+'Источник: '+article.title+'. Проверьте актуальность и точность материала.'+illustration;
  if(await commitGenerated(draft,count,warning,autoFinish))clearPartialBrowserDeck();
  else if(active())message('Конспект не применён.');
 }catch(e){if(active())message('Не удалось собрать конспект: '+e.message)}
 finally{busy=false;sourceFallback.disabled=ui('makeai').disabled=ui('loadmodels').disabled=false}
};
// Leave an empty brief empty: the server owns default generation guidance.
async function makeBrowserDeck(){
 clearPartialBrowserDeck();
 const topic=resolveTopic(),count=Number(ui('count').value);if(!topic){message('Введите тему или вставьте материал.');return}
 const hosted=ui('genmode').value==='hosted';
 if(hosted&&!confirm('Передать тему и введённый исходный текст на сервер Presentation AI для создания презентации? Не отправляйте конфиденциальные данные.'))return;
 const original=snapshot(),dialogRun=runId,theme=generatedTheme(),autoFinish=ui('autoFinish').checked;
 const active=()=>dialogRun===runId&&!ui('gen').hidden&&snapshot()===original;
 const progress=s=>{if(active())message(s)};
 busy=true;ui('makeai').disabled=ui('loadmodels').disabled=true;ui('aireport').hidden=true;
 try{
  const engine=hosted?window.PresentationHostedAI:window.PresentationBrowserAI;
  const material=ui('material').value;
  const task=ui('genTask').value;
  const d=await engine.generate({topic,count,material,audience:ui('audience').value,task,required_terms:ui('genTerms').value,genre:ui('genGenre').value,model:ui('browserModel').value},progress,active);
  if(!active()){if(dialogRun===runId&&!ui('gen').hidden)message('Настройки изменились. Черновик не применён.');return}
  let summary='';
  if(d.report){
   const t=d.report.term_coverage,rows=['Проверка содержания (буквальные совпадения, не проверка фактов)'];
   if(t){rows.push('Обязательные понятия: '+t.visible.length+' из '+(t.visible.length+t.notes_only.length+t.absent.length));if(t.notes_only.length)rows.push('Только в заметках: '+t.notes_only.join(', '));if(t.absent.length)rows.push('Пропущено: '+t.absent.join(', '))}
   if(d.report.repeated_bodies?.length)rows.push('Повтор текста: '+d.report.repeated_bodies.map(r=>r.slide+' и '+r.duplicates).join('; '));
   if(d.report.generic_headings?.length)rows.push('Общие заголовки: '+d.report.generic_headings.join(', '));
   if(d.report.long_body?.length)rows.push('Длинный текст: слайды '+d.report.long_body.join(', ')+'. Текст сохранён целиком; проверьте читаемость и при необходимости разделите его.');
   const audit=d.report.source_audit;
   if(audit){
    rows.push('Слайды с буквальной цитатой: '+audit.supported_slides.length+' из '+(audit.supported_slides.length+audit.without_quote.length));
    if(audit.without_quote.length)rows.push('Без подтверждённой цитаты: слайды '+audit.without_quote.join(', '));
    if(audit.visible_unmatched.length)rows.push('Числа без буквального совпадения с материалом: слайды '+audit.visible_unmatched.join(', '));
    if(audit.notes_unmatched.length)rows.push('Числа без совпадения в заметках: слайды '+audit.notes_unmatched.join(', '));
    rows.push('Совпадение цитат и чисел не подтверждает достоверность утверждения.');
   }
   const defects=d.report.content_defects;
   if(defects){for(const [key,label] of Object.entries({filler_rows:'Заготовки вместо текста',duplicate_rows:'Повтор строк',duplicate_words:'Повтор соседних слов (проверьте формулировку)',repeated_theses:'Повтор тезисов между слайдами',similar_theses:'Лексически близкие тезисы (проверьте смысл)',title_only:'Повтор заголовка в тексте',markup:'Остатки разметки'})){if(Array.isArray(defects[key])&&defects[key].length)rows.push(label+': слайды '+defects[key].join(', '))}}
   if(Array.isArray(d.report.literal_cleanup)&&d.report.literal_cleanup.length)rows.push('Удалены точные повторы и строки-заготовки на слайдах: '+d.report.literal_cleanup.join(', ')+'.');
   const review={improved:'Содержание уточнено.',unchanged:'Сохранён исходный черновик: улучшение не подтверждено.',rejected:'Сохранён исходный черновик: правка не прошла проверку.',quota_exhausted:'Дополнительная проверка не выполнена: дневной лимит исчерпан.',not_completed:'Дополнительная проверка не завершена.',public_limit:'В ограниченном публичном режиме дополнительная рецензия не выполняется.'}[d.report.review_status];if(review)rows.push(review);
   summary=rows.join('\n');ui('aireport').textContent=summary;ui('aireport').hidden=false;
  }
  if(!await commitGenerated(validate({theme,slides:d.slides}),count,d.warning,autoFinish)){message('Черновик не применён.');return}
  rememberReport(d.report,topic,summary);
 }catch(e){if(dialogRun===runId&&!ui('gen').hidden){
  message('Не удалось создать презентацию: '+e.message);
  if(active()&&sourceFallback)sourceFallback.hidden=false;
  if(active()&&hosted&&['access','network','quota','unavailable','output'].includes(e.code)){
   cloudFallback.hidden=false;
   fallbackShort.hidden=e.code!=='output'||count<=5;
  }
  if(active()&&partialButton&&Array.isArray(e.partialDeck?.slides)&&e.partialDeck.slides.length>1&&e.partialDeck.slides.length<count){
   partialBrowserDeck={snapshot:original,theme,autoFinish,deck:e.partialDeck};
   partialButton.textContent='Открыть черновик ('+e.partialDeck.slides.length+' из '+count+' слайдов)';partialButton.hidden=false;
  }
 }}
 finally{busy=false;ui('makeai').disabled=ui('loadmodels').disabled=false}
}
ui('makeai').onclick=async()=>{if(busy||window.creationImagesBusy)return;if(['browser','hosted'].includes(ui('genmode').value)){await makeBrowserDeck();return}const topic=resolveTopic(),count=Number(ui('count').value);let model=ui('aimodel').value;if(!topic){message('Введите тему или вставьте материал.');return}busy=true;ui('makeai').disabled=true;ui('loadmodels').disabled=true;const dialogRun=runId,original=JSON.stringify(project),initialSettings=snapshot(),theme=generatedTheme(),material=ui('material').value,audience=ui('audience').value,task=ui('genTask').value,required_terms=ui('genTerms').value,genre=ui('genGenre').value,autoFinish=ui('autoFinish').checked;const pipeline=ui('genmode').value==='pipeline',refine=ui('genmode').value==='refine',variants=ui('genmode').value==='variants';ui('aireport').hidden=true;message(pipeline?'Локальная модель выполняет три этапа: план, черновик, рецензия…':refine?'Локальная модель формирует черновик и исправляет обнаруженные ошибки…':'Локальная модель формирует черновик…');try{if(!model){const names=modelNames(await request('/api/models'));if(dialogRun!==runId||ui('gen').hidden||snapshot()!==initialSettings)throw Error('Настройки изменились. Повторите создание.');if(names.length!==1){showModels(names);message(names.length?'Выберите модель из списка и снова нажмите «Создать с ИИ».':'Нет установленных локальных моделей. Установите модель в Ollama.');return}model=names[0];}if(variants){if(dialogRun!==runId||ui('gen').hidden||snapshot()!==initialSettings)throw Error('Настройки изменились. Повторите создание.');await compareContent({topic,model,count,material,audience,task,genre,required_terms},theme,autoFinish);return}const d=await request('/api/generate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({topic,model,count,mode:pipeline?'pipeline':refine?'refine':'draft',material,audience,task,genre,required_terms})});const next=validate({theme,slides:d.slides});if(dialogRun!==runId||ui('gen').hidden||JSON.stringify(project)!==original||snapshot()!==initialSettings){message('Проект изменился во время генерации. Результат не применён.');return}let summary='';if(d.report){const r=d.report;summary='Этапы: '+r.stages.join(' → ')+'\nЦитат с точным совпадением: '+r.matched_quotes+'\n' +coverageSummary(r)+evidenceSummary(r)+metricsSummary(r)+'Замечаний: '+r.warnings.length+'\n'+(r.stage_warning?r.stage_warning+'\n':'')+r.warnings.map(w=>(w.slide?'Слайд '+w.slide+': ':'')+w.message).join('\n')+'\n'+r.limitations;ui('aireport').textContent=summary;ui('aireport').hidden=false;}if(!await commitGenerated(next,count,(summary?summary.slice(0,1200)+'\n\n':'')+'Черновик ИИ. Проверьте факты и источники.',autoFinish)){message('Черновик не применён.');return}rememberReport(d.report,topic,summary)}catch(e){if(dialogRun===runId&&!ui('gen').hidden)message('Не удалось создать черновик: '+e.message)}finally{busy=false;ui('makeai').disabled=false;ui('loadmodels').disabled=false}};

// Targeted text revision: preserve all non-text properties and never overwrite a source label.
function revisionMetadata(s,index){
 const o=s.elements[index],v=o.text;if(!v.trim())return {kind:'independent'};
 // A converted long body is represented by consecutive, lossless chunks.
 // Only synchronize when all body objects still reconstruct the original exactly.
 const excluded=new Set([s.heading,s.kicker,s.source,'']);
 const parts=s.elements.map((e,j)=>({e,j})).filter(({e})=>e.kind==='text'&&!e.hidden&&(e.opacity??100)>0&&!excluded.has(e.text));
 if(parts.length>1&&parts.map(({e})=>e.text).join('')===s.body&&parts.some(p=>p.j===index)){
  let start=0;
  for(const p of parts){if(p.j===index)return {kind:'chunk',start,end:start+p.e.text.length,limit:1500};start+=p.e.text.length}
 }
 const matches=[];
 for(const [key,limit] of [['heading',180],['kicker',100],['body',1500]])if(s[key]===v)matches.push({kind:'field',key,limit});
 if(s.body!==v){
  const rows=s.body.split('\n');
  rows.forEach((row,i)=>{
   if(row.trim()===v){matches.push({kind:'row',i,limit:1500});return}
   const m=row.match(/^(\s*[^:：]{1,45})([:：]\s*)(\S.*)$/u);
   if(m&&m[3]===v)matches.push({kind:'value',i,prefix:m[1]+m[2],limit:1500});
   if(m&&(m[1].trim()+':')===v)matches.push({kind:'label',i,suffix:m[2]+m[3],limit:1500});
  });
 }
 if(matches.length>1||matches.length&&s.elements.some((e,j)=>j!==index&&e.kind==='text'&&e.text===v))return {kind:'ambiguous'};
 return matches[0]||{kind:'independent'};
}
function revisionTarget(s,key,index=-1){
 if(s.layout!=='free')return ['heading','body'].includes(key)?{kind:'field',key,original:s[key],limit:key==='heading'?180:1500}:null;
 const o=s.elements?.[index];
 if(!o||o.kind!=='text'||o.hidden||(o.opacity??100)<=0||o.locked||(o.group&&s.elements.some(v=>v.group===o.group&&(v.hidden||v.locked)))||o.text===s.source&&s.source)return null;
 const mapping=revisionMetadata(s,index);
 if(mapping.kind==='ambiguous')return null;
 let limit=500;
 if(mapping.kind==='field')limit=Math.min(limit,mapping.limit);
 if(['row','value','label','chunk'].includes(mapping.kind))limit=Math.min(limit,1500-s.body.length+o.text.length);
 if(limit<1)return null;
 return {kind:'object',index,original:o.text,limit,mapping};
}
function revisedSlide(s,target,value){
 if(!target||typeof value!=='string'||!value.trim()||value.length>target.limit)return null;
 const current=revisionTarget(s,target.key,target.index);
 if(!current||current.kind!==target.kind||current.original!==target.original||value.length>current.limit)return null;
 const next=JSON.parse(JSON.stringify(s));
 if(target.kind==='field')next[target.key]=value;
 else{
  const m=current.mapping;
  if(m.kind==='label'&&(!value.trim().endsWith(':')||/[\r\n]/u.test(value)))return null;
  if(['row','value'].includes(m.kind)&&/[\r\n]/u.test(value))return null;
  next.elements[target.index].text=value;
  if(m.kind==='field')next[m.key]=value;
  if(m.kind==='chunk')next.body=s.body.slice(0,m.start)+value+s.body.slice(m.end);
  if(['row','value','label'].includes(m.kind)){
   const rows=s.body.split('\n');
   rows[m.i]=m.kind==='value'?m.prefix+value:m.kind==='label'?value.trim().slice(0,-1)+m.suffix:value;
   const body=rows.join('\n');if(body.length>1500)return null;next.body=body;
  }
 }
 return next;
}
window.revisionTarget=revisionTarget;window.revisedSlide=revisedSlide;
// Literal integrity review: not a fact checker. Preserve signs, units,
// decimal spelling and repeated occurrences. Treat a changed quote as a risk.
function revisionIntegrity(before,after){
 const collect=(text,pattern)=>{const counts=new Map();for(const m of String(text||'').matchAll(pattern)){const token=m[0].trim().replace(/\s+/gu,' ');counts.set(token,(counts.get(token)||0)+1)}return counts};
 const delta=(a,b)=>{const out=[];for(const [v,n] of a){const diff=n-(b.get(v)||0);if(diff>0)out.push(v+(diff>1?' (×'+diff+')':''))}return out};
 const numeric=/(?<![\p{L}\p{N}_])[+−-]?(?:\d{1,3}(?:[ \u00a0\u202f]\d{3}(?!\d))+|\d+)(?:[.,]\d+)?(?:[ \t\u00a0\u202f]*(?:%|‰|п\.\s*п\.|процентн[а-яё]*\s+пункт[а-яё]*|процент(?:а|ов|ы)?|тыс\.?|млн\.?|млрд\.?|трлн\.?|руб\.?|₽|€|\$|кг|тонн?[а-яё]*|км²?|м²|чел\.?|шт\.?|USD|EUR|RUB)(?!\p{L})){0,2}/giu;
 const quotes=/«[^»\n]+»|“[^”\n]+”|"[^"\n]+"/gu;
 const a=collect(before,numeric),b=collect(after,numeric),q=collect(before,quotes),r=collect(after,quotes);
 return {removed:delta(a,b),added:delta(b,a),removedQuotes:delta(q,r),addedQuotes:delta(r,q)};
}
window.presentationRevisionIntegrity=revisionIntegrity;
function revisionIntegrityWarnings(before,after){
 const d=revisionIntegrity(before,after),show=a=>a.slice(0,8).join('; ')+(a.length>8?' …':'');
 return [d.removed.length?'Удалены или изменены числа: '+show(d.removed):'',d.added.length?'Добавлены или изменены числа: '+show(d.added):'',d.removedQuotes.length?'Удалены или изменены цитаты: '+show(d.removedQuotes):'',d.addedQuotes.length?'Добавлены или изменены цитаты: '+show(d.addedQuotes):''].filter(Boolean);
}

const reviseOpen=E('button','','Редактировать текст с предпросмотром');reviseOpen.id='reviseTextOpen';reviseOpen.type='button';ui('body').parentElement.after(reviseOpen);
const reviseDialog=E('dialog');reviseDialog.id='reviseTextDialog';reviseDialog.setAttribute('aria-labelledby','reviseTextTitle');reviseDialog.style.cssText='width:min(980px,94vw);max-height:90vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:16px';
reviseDialog.innerHTML='<h2 id="reviseTextTitle">ИИ-редактор слайда</h2><p class="muted">Измените текст вручную или попросите ИИ. Композиция, изображения и заметки сохраняются. Цитаты и смысл необходимо проверить самостоятельно.</p><label for="reviseField">Что редактировать</label><select id="reviseField"></select><label for="reviseOriginal">Исходный текст</label><textarea id="reviseOriginal" readonly rows="4"></textarea><div style="margin:10px 0"><label><input id="revisionRemember" type="checkbox" style="width:auto"> Сохранять историю правок на этом устройстве</label><p id="revisionStorageStatus" class="muted" role="status"></p><button id="revisionClearAll" type="button">Очистить все диалоги</button></div><section id="revisionHistory" hidden aria-label="История правок" style="border:1px solid var(--line);border-radius:8px;padding:10px;margin:10px 0"><div class="actions" style="justify-content:space-between;align-items:center"><strong>Диалог правок</strong><button type="button" id="revisionHistoryClear">Очистить историю</button></div><div id="revisionHistoryList" role="log" aria-live="polite" style="max-height:300px;overflow:auto;display:grid;gap:8px;margin-top:8px"></div></section><label for="reviseInstruction">Задание ИИ</label><textarea id="reviseInstruction" maxlength="1000" rows="2" placeholder="Например: сделай формулировку яснее и короче"></textarea><div class="actions"><button type="button" id="reviseModels">Найти модели</button><select id="reviseModel" aria-label="Локальная модель"></select><button type="button" id="reviseRun">Предложить правку ИИ</button></div><label for="reviseNew">Новый текст (можно редактировать)</label><textarea id="reviseNew" rows="4"></textarea><div class="actions"><button type="button" id="revisePreview">Сравнить до / после</button><button type="button" id="reviseApply" class="primary" disabled>Применить правку</button><button type="button" id="reviseClose">Закрыть</button></div><p id="reviseStatus" role="status" aria-live="polite"></p><div id="revisePreviews" class="designPreviews"></div>';
document.body.append(reviseDialog);
let revisionState=null,revisionPreview=null,revisionSerial=0,revisionBusy=false,revisionAbort=null;
const hostedRevision=()=>!local&&typeof window!=='undefined'&&window.PresentationHostedAI?.enabled===true;
const revisionAvailable=()=>local||hostedRevision();
// Private, bounded working history. Persistent storage is opt-in; only digests
// and revision text are stored, never full project snapshots or model requests.
const revisionThreads=new Map(),MAX_REVISION_THREADS=12,MAX_REVISION_TURNS=12;
let revisionScope='';
const REVISION_STORAGE='presentation-ai-revision-history-v1';
let revisionStorageEpoch=0;
function readRevisionStorage(){
 try{
  const raw=localStorage.getItem(REVISION_STORAGE);
  if(!raw)return {enabled:false,threads:[]};
  if(raw.length>900000)return {enabled:false,threads:[]};
  const data=JSON.parse(raw);
  if(data?.enabled!==true||!Array.isArray(data.threads))return {enabled:false,threads:[]};
  const threads=data.threads.filter(t=>t&&typeof t.key==='string'&&/^[a-f0-9]{64}$/.test(t.key)&&Array.isArray(t.rows)).slice(-MAX_REVISION_THREADS).map(t=>({
   key:t.key,rows:t.rows.filter(r=>r&&typeof r.instruction==='string'&&r.instruction.length<=1000&&typeof r.answer==='string'&&r.answer.length<=1500&&r.answer.trim()).slice(-MAX_REVISION_TURNS)
  }));
  return {enabled:true,threads};
 }catch{return {enabled:false,threads:[]}}
}
const storageStatus=value=>ui('revisionStorageStatus').textContent=value;
function writeRevisionStorage(data){
 try{localStorage.setItem(REVISION_STORAGE,JSON.stringify(data));return true}
 catch{storageStatus('Не удалось сохранить историю. Она доступна только в текущей вкладке.');return false}
}
async function revisionDigest(scope){
 // Bound encoding cost on exceptionally large image-rich projects.
 if(!scope||scope.length>16000000||typeof crypto==='undefined'||!crypto.subtle)return null;
 try{
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(scope));
  return Array.from(new Uint8Array(bytes),b=>b.toString(16).padStart(2,'0')).join('');
 }catch{return null}
}
function revisionStorageEnabled(){return !!ui('revisionRemember').checked}
async function saveRevisionScope(scope,rows){
 if(!revisionStorageEnabled()||!scope)return;
 const epoch=revisionStorageEpoch,key=await revisionDigest(scope);
 if(epoch!==revisionStorageEpoch||!revisionStorageEnabled())return;
 if(!key){storageStatus('Для этого проекта постоянная история недоступна.');return}
 const data=readRevisionStorage();
 if(!data.enabled)return;
 data.threads=data.threads.filter(t=>t.key!==key);
 if(rows.length)data.threads.push({key,rows:rows.slice(-MAX_REVISION_TURNS)});
 data.threads=data.threads.slice(-MAX_REVISION_THREADS);
 if(writeRevisionStorage(data))storageStatus('История сохранена в этом браузере.');
}
async function restoreRevisionScope(scope){
 if(!scope||!revisionStorageEnabled()||revisionThreads.has(scope))return;
 const epoch=revisionStorageEpoch,serial=revisionSerial,initial=ui('reviseNew').value;
 const key=await revisionDigest(scope);
 if(epoch!==revisionStorageEpoch||scope!==revisionScope||serial!==revisionSerial||!revisionStorageEnabled()||revisionThreads.has(scope)||ui('reviseNew').value!==initial)return;
 if(!key){storageStatus('Для этого проекта постоянная история недоступна.');return}
 const rows=readRevisionStorage().threads.find(t=>t.key===key)?.rows||[];
 const valid=rows.filter(r=>revisionState&&revisedSlide(revisionState.slide,revisionState.target,r.answer));
 if(!valid.length)return;
 revisionThreads.set(scope,valid);
 while(revisionThreads.size>MAX_REVISION_THREADS)revisionThreads.delete(revisionThreads.keys().next().value);
 ui('reviseNew').value=valid.at(-1).answer;
 invalidateRevision();renderRevisionHistory();refreshRevisionRun();
 storageStatus('История восстановлена из браузера.');
}
ui('revisionRemember').checked=readRevisionStorage().enabled;
ui('revisionRemember').onchange=()=>{
 revisionStorageEpoch++;
 if(revisionStorageEnabled()){
  if(!writeRevisionStorage({enabled:true,threads:readRevisionStorage().threads})){
   ui('revisionRemember').checked=false;return
  }
  storageStatus('История будет сохраняться на этом устройстве.');
  for(const [scope,rows] of revisionThreads)void saveRevisionScope(scope,rows);
  void restoreRevisionScope(revisionScope);
 }else{
  try{localStorage.removeItem(REVISION_STORAGE);storageStatus('Сохранённая история удалена. Текущие диалоги доступны до закрытия вкладки.')}
  catch{storageStatus('Не удалось удалить сохранённую историю. Очистите данные сайта в браузере.')}
 }
};
ui('revisionClearAll').onclick=()=>{
 if(revisionBusy)return;
 revisionStorageEpoch++;revisionThreads.clear();
 if(revisionStorageEnabled())writeRevisionStorage({enabled:true,threads:[]});
 else try{localStorage.removeItem(REVISION_STORAGE)}catch{storageStatus('Не удалось очистить данные браузера.')}
 renderRevisionHistory();
 if(revisionState?.target){ui('reviseNew').value=revisionState.target.original;invalidateRevision();refreshRevisionRun()}
};
function revisionThread(){
 if(!revisionScope)return [];
 return revisionThreads.get(revisionScope)||[];
}
function renderRevisionHistory(){
 const list=ui('revisionHistoryList'),section=ui('revisionHistory'),rows=revisionThread();
 list.replaceChildren();section.hidden=!rows.length;
 ui('revisionHistoryClear').disabled=ui('revisionClearAll').disabled=revisionBusy;
 ui('revisionRemember').disabled=revisionBusy;
 for(const [i,row] of rows.entries()){
  const card=E('div','');card.style.cssText='border-top:1px solid var(--line);padding-top:8px;min-width:0;overflow-wrap:anywhere';
  const user=E('p','','Вы: '+row.instruction),assistant=E('p','','ИИ: '+row.answer);
  assistant.style.whiteSpace='pre-wrap';
  const restore=E('button','','Использовать вариант '+(i+1));restore.type='button';
  restore.disabled=revisionBusy;
  restore.onclick=()=>{
   if(revisionBusy||!revisionState||selected!==revisionState.index||JSON.stringify(project)!==revisionState.snapshot||!revisedSlide(revisionState.slide,revisionState.target,row.answer))return;
   ui('reviseNew').value=row.answer;ui('revisePreview').click();refreshRevisionRun();
  };
  card.append(user,assistant,restore);list.append(card);
 }
}
function rememberRevision(input,answer){
 if(!revisionScope)return;
 const rows=[...revisionThread(),{instruction:input.instruction,answer}].slice(-MAX_REVISION_TURNS);
 revisionThreads.delete(revisionScope);revisionThreads.set(revisionScope,rows);
 while(revisionThreads.size>MAX_REVISION_THREADS)revisionThreads.delete(revisionThreads.keys().next().value);
 renderRevisionHistory();void saveRevisionScope(revisionScope,rows);
}
ui('revisionHistoryClear').onclick=()=>{if(revisionBusy)return;revisionStorageEpoch++;revisionThreads.delete(revisionScope);void saveRevisionScope(revisionScope,[]);renderRevisionHistory();if(revisionState?.target){ui('reviseNew').value=revisionState.target.original;invalidateRevision();refreshRevisionRun()}};
function revisionRequestMatches(before,after){return ['serial','snapshot','index','field','model','instruction','value'].every(k=>before[k]===after[k])}
function revisionInputs(){return {serial:revisionSerial,snapshot:JSON.stringify(project),index:selected,field:ui('reviseField').value,model:ui('reviseModel').value||ui('aimodel').value,instruction:ui('reviseInstruction').value.trim(),value:ui('reviseNew').value}}
function refreshRevisionRun(){ui('reviseRun').disabled=!revisionAvailable()||revisionBusy||revisionModelsBusy||!revisionState?.target||!ui('reviseNew').value.trim()||ui('reviseNew').value.length>revisionState.target.limit}
const revStatus=v=>ui('reviseStatus').textContent=v,revStatusText=()=>ui('reviseStatus').textContent;
const invalidateRevision=()=>{revisionPreview=null;ui('reviseApply').disabled=true;ui('revisePreviews').replaceChildren()};
function resetRevisionTarget(){
 invalidateRevision();if(!revisionState)return;
 const s=revisionState.slide,choice=ui('reviseField').value,target=revisionTarget(s,choice.startsWith('object:')?null:choice,choice.startsWith('object:')?Number(choice.slice(7)):-1);
 revisionState.target=target;
 revisionScope=target?JSON.stringify([revisionState.snapshot,revisionState.index,choice]):'';
 ui('reviseOriginal').value=target?.original||'';
 ui('reviseNew').value=revisionThread().at(-1)?.answer||target?.original||'';
 renderRevisionHistory();
 ui('reviseNew').maxLength=target?.limit||1;
 ui('revisePreview').disabled=!target;
 refreshRevisionRun();void restoreRevisionScope(revisionScope);
 revStatus(target?((local?'Редактирование одного поля.':hostedRevision()?'ИИ предложит правку выбранного текста.':'Ручная правка доступна; ИИ сейчас не подключён.')+(target.mapping?.kind==='independent'?' Независимый объект: исходные поля не изменяются.':target.mapping?.kind==='label'?' Сохраните двоеточие в конце метки.':'')):'Выберите доступный текстовый объект. Неоднозначные совпадения защищены.');
}
reviseOpen.onclick=()=>{
 const s=slide(),options=ui('reviseField');options.replaceChildren();revisionState={snapshot:JSON.stringify(project),index:selected,slide:JSON.parse(JSON.stringify(s)),target:null};revisionSerial++;
 if(s.layout==='free'){
  for(const [i,o] of (s.elements||[]).entries())if(revisionTarget(s,null,i))options.add(new Option((i+1)+'. '+(o.text.slice(0,65)||'Текст'),'object:'+i));
  if([...options.options].some(o=>o.value==='object:'+elementIndex))options.value='object:'+elementIndex;
 }else{options.add(new Option('Заголовок','heading'));options.add(new Option('Основной текст','body'));options.value='body'}
 ui('reviseInstruction').value='';ui('reviseModels').disabled=!local||revisionBusy||revisionModelsBusy;ui('reviseModel').disabled=!local;
 resetRevisionTarget();reviseDialog.showModal();
};
ui('reviseField').onchange=()=>{revisionSerial++;resetRevisionTarget()};
ui('reviseNew').oninput=()=>{invalidateRevision();refreshRevisionRun()};
let revisionModelsBusy=false;
ui('reviseModels').onclick=async()=>{
 if(!local||revisionModelsBusy||revisionBusy)return;
 const serial=revisionSerial;revisionModelsBusy=true;ui('reviseModels').disabled=true;refreshRevisionRun();
 try{
  const d=await request('/api/models');if(serial!==revisionSerial||!reviseDialog.open)return;
  if(!Array.isArray(d.models)||!d.models.every(n=>typeof n==='string'))throw Error('Некорректный список моделей');
  const current=ui('reviseModel').value;
  ui('reviseModel').replaceChildren(...d.models.map(n=>new Option(n,n)));
  if(d.models.includes(current))ui('reviseModel').value=current;
  revStatus(d.models.length?'Выберите модель.':'Локальных моделей нет.');
 }catch(e){if(serial===revisionSerial&&reviseDialog.open)revStatus(e.message)}
 finally{revisionModelsBusy=false;ui('reviseModels').disabled=!local||revisionBusy;refreshRevisionRun()}
};
ui('reviseRun').onclick=async()=>{
 if(!revisionAvailable()||revisionBusy||revisionModelsBusy||!revisionState?.target)return;
 const target=revisionState.target;
 if(!revisedSlide(revisionState.slide,target,ui('reviseNew').value)){revStatus('Введите допустимый текст перед правкой ИИ.');return}
 if(JSON.stringify(project)!==revisionState.snapshot||selected!==revisionState.index){revStatus('Проект изменился. Откройте правку заново.');return}
 const input=revisionInputs();
 if(!input.instruction||(local&&!input.model)){revStatus(local?'Введите задание и выберите локальную модель.':'Введите задание для ИИ.');return}
 const hosted=hostedRevision();
 if(hosted&&!confirm('Отправить только выбранный текст и задание серверному ИИ для правки? Остальная презентация не передаётся.'))return;
 const abort=new AbortController();revisionAbort=abort;
 revisionSerial++;input.serial=revisionSerial;
 revisionBusy=true;ui('reviseModels').disabled=true;refreshRevisionRun();renderRevisionHistory();invalidateRevision();revStatus('ИИ готовит правку текущего текста…');
 try{
  const body={instruction:input.instruction,original:input.value,limit:target.limit};
  const d=hosted?await window.PresentationHostedAI.revise(body,abort.signal):await request('/api/revise-text',{method:'POST',signal:abort.signal,headers:{'Content-Type':'application/json'},body:JSON.stringify({model:input.model,...body})});
  if(!reviseDialog.open||input.serial!==revisionSerial)return;
  if(!revisionRequestMatches(input,revisionInputs())){revStatus('Текст, проект или параметры изменились. Ответ модели не применён.');return}
  if(!revisedSlide(revisionState.slide,target,d.text))throw Error('Неподходящий текст модели');
  rememberRevision(input,d.text);
  ui('reviseNew').value=d.text;ui('revisePreview').click();
  revStatus(revStatusText()+' '+(d.limitations||'Проверьте предложенный текст.'));
 }catch(e){if(input.serial===revisionSerial&&reviseDialog.open)revStatus(e.message)}finally{if(revisionAbort===abort)revisionAbort=null;revisionBusy=false;ui('reviseModels').disabled=!local||revisionModelsBusy;refreshRevisionRun();renderRevisionHistory()}
};
ui('revisePreview').onclick=()=>{
 invalidateRevision();if(!revisionState||JSON.stringify(project)!==revisionState.snapshot||selected!==revisionState.index){revStatus('Проект или выбранный слайд изменились. Откройте правку заново.');return}
 const value=ui('reviseNew').value,next=revisedSlide(revisionState.slide,revisionState.target,value);
 if(!next){revStatus('Новый текст пуст, слишком длинный или недоступен.');return}
 const root=ui('revisePreviews'),before=revisionState.slide;
 for(const [label,s] of [['До',before],['После',next]]){const card=E('section','designPreviewCard');card.append(E('strong','',label),renderSlide(s,-1));root.append(card)}
 const quality=window.presentationQualityReport?.({theme:project.theme,slides:[next]});const warnings=quality?.slides?.[0]?.warnings||[];
 const integrity=revisionIntegrityWarnings(revisionState.target.original,value);
 revisionPreview={value,next,warnings,integrity};ui('reviseApply').disabled=value===revisionState.target.original;
 if(integrity.length)root.prepend(E('p','warn',integrity.join('\n')));
 revStatus((warnings.length?'Замечания макета: '+warnings.join('; ')+'. ':'')+(integrity.length?'Изменены числа или цитаты. Требуется отдельное подтверждение. ':'')+'Сравните текст и проверьте факты. Источники не меняются.');
};
ui('reviseApply').onclick=()=>{
 if(!revisionPreview||!revisionState||selected!==revisionState.index||JSON.stringify(project)!==revisionState.snapshot||ui('reviseNew').value!==revisionPreview.value){invalidateRevision();revStatus('Предпросмотр устарел. Повторите сравнение.');return}
 if(revisionPreview.integrity.length&&!confirm(revisionPreview.integrity.join('\n')+'\n\nПодтвердить изменение чисел или цитат?'))return;
 if(revisionPreview.warnings.length&&!confirm('В новом макете есть замечания. Всё равно применить?'))return;
 project.slides[selected]=revisionPreview.next;reviseDialog.close();changed();notice('Текст слайда изменён. Отмена — одним действием.');
};
ui('reviseClose').onclick=()=>reviseDialog.close();
reviseDialog.addEventListener('close',()=>{revisionAbort?.abort();revisionSerial++;revisionState=null;revisionScope='';invalidateRevision();refreshRevisionRun();renderRevisionHistory()});

if(!local&&location.protocol==='https:')ui('genmode').value=window.PresentationHostedAI?.enabled?'hosted':'browser';
mode();
// Batch assistant uses a single bounded inference, with an explicit slide scope.
// Existing single-object revision and protected free slides remain unchanged.
function batchTargets(deck,indices,field){
 return indices.filter(i=>Number.isInteger(i)&&i>=0&&i<deck.slides.length).flatMap(i=>{
  const s=deck.slides[i];
  if(s.layout==='free'||s.elements?.length||field==='body'&&!['body','title','quote','image'].includes(s.layout)||!['heading','body'].includes(field))return [];
  const original=s[field],limit=field==='heading'?180:1500;
  return typeof original==='string'&&original.trim()&&original.length<=limit?[{id:i+1,original,limit}]:[];
 });
}
function batchCandidates(deck,targets,field,result){
 if(!Array.isArray(result)||result.length!==targets.length)throw Error('Не получены все правки.');
 const byId=new Map(targets.map(t=>[t.id,t])),seen=new Set(),out=[];
 for(const row of result){
  const t=byId.get(row?.id);
  if(!t||seen.has(row.id)||typeof row.text!=='string'||!row.text.trim()||row.text.length>t.limit)throw Error('Некорректная правка блока.');
  seen.add(row.id);
  const old=deck.slides[t.id-1],target=revisionTarget(old,field);
  if(!target||target.original!==t.original)throw Error('Исходный текст изменился.');
  const next=revisedSlide(old,target,row.text);
  if(!next)throw Error('Не удалось подготовить правку.');
  if(row.text!==t.original)out.push({index:t.id-1,next,integrity:revisionIntegrityWarnings(t.original,row.text)});
 }
 return out.sort((x,y)=>x.index-y.index);
}
window.presentationBatchTargets=batchTargets;
window.presentationBatchCandidates=batchCandidates;
const batchOpen=E('button','','ИИ: правка нескольких слайдов');batchOpen.id='batchRevisionOpen';batchOpen.type='button';reviseOpen.after(batchOpen);
const batchDialog=E('dialog');batchDialog.id='batchRevisionDialog';batchDialog.setAttribute('aria-labelledby','batchRevisionTitle');
batchDialog.style.cssText='width:min(980px,94vw);max-height:90vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:16px';
batchDialog.innerHTML='<h2 id="batchRevisionTitle">Правка презентации с ИИ</h2><label for="batchRevisionField">Что изменить</label><select id="batchRevisionField"><option value="body">Основной текст</option><option value="heading">Заголовки</option></select><p class="muted">Выберите до четырёх слайдов за один запрос. Свободный холст и структурированные данные защищены.</p><div id="batchRevisionSlides" style="max-height:220px;overflow:auto"></div><label for="batchRevisionInstruction">Задание</label><textarea id="batchRevisionInstruction" maxlength="1000" rows="2" placeholder="Например: сделай формулировки короче и яснее"></textarea><div class="actions"><button id="batchRevisionRun" type="button" class="primary">Предложить правки</button><button id="batchRevisionApply" type="button" disabled>Применить выбранные</button><button id="batchRevisionClose" type="button">Закрыть</button></div><p id="batchRevisionStatus" role="status"></p><div id="batchRevisionPreview" class="stack"></div>';
document.body.append(batchDialog);
let batchState=null,batchAbort=null,batchBusy=false,batchPreview=[];
const batchStatus=v=>ui('batchRevisionStatus').textContent=v;
const batchSelected=()=>[...ui('batchRevisionSlides').querySelectorAll('input:checked')].map(e=>Number(e.value));
function batchInvalidate(){batchPreview=[];ui('batchRevisionPreview').replaceChildren();ui('batchRevisionApply').disabled=true}
function batchSync(){
 const count=batchSelected().length;
 ui('batchRevisionRun').disabled=batchBusy||!revisionAvailable()||!count||count>4||!ui('batchRevisionInstruction').value.trim();
 ui('batchRevisionField').disabled=batchBusy;ui('batchRevisionInstruction').disabled=batchBusy;
 for(const e of ui('batchRevisionSlides').querySelectorAll('input'))e.disabled=batchBusy||count>=4&&!e.checked;
}
function batchList(){
 batchInvalidate();const root=ui('batchRevisionSlides');root.replaceChildren();
 const field=ui('batchRevisionField').value;
 const all=batchTargets(project,project.slides.map((_,i)=>i),field);
 for(const t of all){
  const label=E('label','');label.style.cssText='display:flex;align-items:flex-start;gap:8px;margin:6px 0;overflow-wrap:anywhere';
  const c=E('input');c.type='checkbox';c.style.width='auto';c.value=String(t.id-1);c.checked=t.id-1===selected;
  c.onchange=()=>{batchInvalidate();batchSync()};label.append(c,E('span','',t.id+'. '+(project.slides[t.id-1].heading||'Без заголовка')));root.append(label);
 }
 batchSync();
}
batchOpen.onclick=()=>{
 if(batchBusy)return;
 batchState={snapshot:JSON.stringify(project),deck:JSON.parse(JSON.stringify(project))};
 ui('batchRevisionInstruction').value='';batchList();
 batchStatus(revisionAvailable()?'Выберите слайды и сформулируйте задание.':'ИИ сейчас не подключён.');
 batchDialog.showModal();
};
ui('batchRevisionField').onchange=batchList;
ui('batchRevisionInstruction').oninput=()=>{batchInvalidate();batchSync()};
ui('batchRevisionRun').onclick=async()=>{
 if(batchBusy||!batchState||JSON.stringify(project)!==batchState.snapshot){batchStatus('Проект изменился. Откройте диалог заново.');return}
 const state=batchState,field=ui('batchRevisionField').value,instruction=ui('batchRevisionInstruction').value.trim();
 const targets=batchTargets(state.deck,batchSelected(),field),model=ui('reviseModel').value||ui('aimodel').value;
 if(!instruction||!targets.length||targets.length>4||!revisionAvailable())return;
 if(local&&!model){batchStatus('Сначала выберите локальную модель в окне создания или точечной правки.');return}
 if(hostedRevision()&&!confirm('Передать ИИ только выбранные текстовые блоки и задание?'))return;
 const controller=new AbortController();batchAbort=controller;batchBusy=true;batchInvalidate();batchSync();batchStatus('ИИ готовит правки…');
 try{
  const body={instruction,targets};
  const result=hostedRevision()?await window.PresentationHostedAI.reviseBatch(body,controller.signal):await request('/api/revise-batch',{method:'POST',signal:controller.signal,headers:{'Content-Type':'application/json'},body:JSON.stringify({model,...body})});
  if(controller.signal.aborted||batchState!==state||!batchDialog.open||JSON.stringify(project)!==state.snapshot)return;
  const rows=batchCandidates(state.deck,targets,field,result.revisions);
  const root=ui('batchRevisionPreview');
  for(const row of rows){
   const box=E('section','designPreviewCard'),check=E('input');check.type='checkbox';check.checked=true;check.style.width='auto';
   const label=E('label','','Слайд '+(row.index+1));label.prepend(check);box.append(label);
   const preview=E('div','designPreviews');preview.append(renderSlide(state.deck.slides[row.index],-1),renderSlide(row.next,-1));box.append(preview);
   const q=window.presentationQualityReport?.({theme:state.deck.theme,slides:[row.next]});
   const warnings=q?.slides?.[0]?.warnings||[];
   if(warnings.length){check.checked=false;box.append(E('p','muted','Проверьте макет: '+warnings.join('; ')))}
   if(row.integrity.length){check.checked=false;box.append(E('p','warn',row.integrity.join('\n')))}
   row.check=check;check.onchange=()=>{ui('batchRevisionApply').disabled=!batchPreview.some(r=>r.check.checked)};root.append(box);
  }
  batchPreview=rows;ui('batchRevisionApply').disabled=!rows.some(r=>r.check.checked);
  batchStatus(rows.length?'Сравните слайды и проверьте факты. Презентация пока не изменена.':'ИИ не предложил изменений.');
 }catch(e){if(!controller.signal.aborted&&batchState===state)batchStatus(e.message||'Не удалось подготовить правки.')}
 finally{if(batchAbort===controller)batchAbort=null;batchBusy=false;batchSync()}
};
ui('batchRevisionApply').onclick=()=>{
 if(batchBusy||!batchState||JSON.stringify(project)!==batchState.snapshot){batchInvalidate();batchStatus('Проект изменился. Откройте диалог заново.');return}
 const rows=batchPreview.filter(r=>r.check.checked);if(!rows.length)return;
 if(rows.some(r=>r.integrity.length)&&!confirm('Выбранные правки изменяют числа или цитаты. Подтвердить после проверки?'))return;
 rows.forEach(r=>{project.slides[r.index]=r.next});batchDialog.close();changed();notice('Применено правок: '+rows.length+'. Отмена — одним действием.');
};
ui('batchRevisionClose').onclick=()=>batchDialog.close();
batchDialog.addEventListener('close',()=>{batchAbort?.abort();batchState=null;batchInvalidate()});
})();
