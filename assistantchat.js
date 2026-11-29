'use strict';
(()=>{
 const by=id=>document.getElementById(id),open=by('assistantChatOpen');
 if(!open)return;
 const local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);
 const hosted=()=>!local&&window.PresentationHostedAI?.enabled===true;
 const dialog=document.createElement('dialog');dialog.id='assistantChatDialog';
 dialog.setAttribute('aria-labelledby','assistantChatTitle');
 dialog.style.cssText='width:min(720px,94vw);max-height:90vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:16px';
 dialog.innerHTML='<h2 id="assistantChatTitle">Помощник по презентациям</h2><p class="muted">Обсуждайте тему, структуру и тезисы. Чат не изменяет презентацию. Ответы требуют проверки.</p><div id="assistantChatLog" role="log" aria-live="polite" style="max-height:40vh;overflow:auto;display:grid;gap:8px"></div><label for="assistantChatQuestion">Ваш вопрос</label><textarea id="assistantChatQuestion" maxlength="1200" rows="3" placeholder="Например: как объяснить эту тему аудитории?"></textarea><label><input id="assistantChatContext" type="checkbox" style="width:auto"> Добавить видимый текст текущего слайда</label><div class="actions"><button id="assistantChatModels" type="button">Найти модели</button><select id="assistantChatModel" aria-label="Локальная модель"></select><button id="assistantChatSend" type="button" class="primary">Отправить</button><button id="assistantChatClear" type="button">Новый диалог</button><button id="assistantChatClose" type="button">Закрыть</button></div><p id="assistantChatStatus" role="status"></p><p class="muted">История хранится в открытой вкладке; в запрос включаются последние четыре пары сообщений.</p>';
 document.body.append(dialog);
 let rows=[],busy=false,loading=false,controller=null,serial=0;
 const status=v=>by('assistantChatStatus').textContent=v;
 const available=()=>local||hosted();
 function context(s){
  if(!s)return '';
  const visible=s.layout==='free'?(s.elements||[]).filter(e=>e.kind==='text'&&!e.hidden&&(e.opacity??100)>0).map(e=>e.text).join('\n'):[s.heading,s.body,s.source,s.kicker].filter(Boolean).join('\n');
  // Do not include notes, project-wide data, or images.
  return visible.length<=4000?visible:null;
 }
 window.assistantChatVisibleContext=context;
 function render(){
  const log=by('assistantChatLog');log.replaceChildren();
  for(const row of rows)for(const [role,value] of [['Вы',row.question],['Помощник',row.answer]]){
   const block=document.createElement('div'),label=document.createElement('strong'),text=document.createElement('p');
   label.textContent=role;text.textContent=value;text.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;margin:6px 0 0';
   block.style.cssText='border:1px solid var(--line);border-radius:10px;padding:10px';block.append(label,text);log.append(block);
  }
  log.scrollTop=log.scrollHeight;
 }
 function controls(){
  by('assistantChatSend').disabled=busy||loading||!available()||(local&&!by('assistantChatModel').value);
  by('assistantChatModels').disabled=!local||busy||loading;
  by('assistantChatModel').disabled=!local||busy||loading;
  by('assistantChatQuestion').disabled=busy;by('assistantChatContext').disabled=busy;
  by('assistantChatClear').disabled=busy||loading;
 }
 async function request(path,data,signal){
  const r=await fetch('/api/'+path,{...(data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{}),signal,cache:'no-store',credentials:'same-origin'});
  const out=await r.json();if(!r.ok)throw Error(out.error||'Модель недоступна.');return out;
 }
 by('assistantChatModels').onclick=async()=>{
  if(!local||loading||busy)return;
  loading=true;controls();const ticket=serial;status('Поиск локальных моделей…');
  try{
   const d=await request('models',null,AbortSignal.timeout(8000));
   if(ticket!==serial||!dialog.open)return;
   const field=by('assistantChatModel'),previous=field.value;
   field.replaceChildren();
   for(const name of (Array.isArray(d.models)?d.models:[]).filter(n=>typeof n==='string'&&n.length<=200&&!/cloud/i.test(n)).slice(0,100))field.append(new Option(name,name));
   if([...field.options].some(o=>o.value===previous))field.value=previous;
   status(field.options.length?'Выберите модель.':'Нет установленных локальных моделей.');
  }catch(e){if(ticket===serial)status(e.message||'Модель недоступна.')}
  finally{loading=false;controls()}
 };
 open.onclick=()=>{
  if(dialog.open)return;
  render();controls();dialog.showModal();
  status(available()?(local?'Выберите локальную модель.':'Серверный диалог.'): 'Чат требует подключённой локальной или серверной модели.');
  if(local&&!by('assistantChatModel').options.length)by('assistantChatModels').click();
 };
 by('assistantChatSend').onclick=async()=>{
  if(busy||loading||!available()||!dialog.open)return;
  const question=by('assistantChatQuestion').value.trim(),model=by('assistantChatModel').value;
  if(!question||question.length>1200||local&&!model){status('Введите вопрос и выберите модель.');return}
  const selectedContext=by('assistantChatContext').checked?context(slide()):'';
  if(selectedContext===null){status('Текст слайда слишком длинный. Снимите отметку или задайте вопрос с нужной выдержкой.');return}
  const history=rows.slice(-4).map(r=>({question:r.question,answer:r.answer}));
  if(hosted()&&!confirm('Отправить вопрос, последние сообщения диалога'+(selectedContext?' и видимый текст текущего слайда':'')+' на сервер ИИ?'))return;
  const ticket=++serial,c=new AbortController();controller=c;busy=true;controls();status('ИИ готовит ответ…');
  const timer=setTimeout(()=>c.abort(),220000);
  try{
   const payload={question,history,context:selectedContext};
   const result=local?await request('chat',{...payload,model},c.signal):await window.PresentationHostedAI.chat(payload,c.signal);
   if(ticket!==serial||!dialog.open||c.signal.aborted)return;
   if(typeof result?.answer!=='string'||!result.answer.trim()||result.answer.length>2500)throw Error('Ответ модели не завершён.');
   rows.push({question,answer:result.answer});rows=rows.slice(-16);by('assistantChatQuestion').value='';render();status('Ответ получен. Проверьте факты.');
  }catch(e){if(ticket===serial&&dialog.open)status(c.signal.aborted?'Запрос отменён или превышено время ожидания.':e.message||'Не удалось получить ответ.')}
  finally{clearTimeout(timer);if(controller===c){controller=null;busy=false;controls()}}
 };
 by('assistantChatClear').onclick=()=>{if(busy||loading)return;rows=[];by('assistantChatQuestion').value='';by('assistantChatContext').checked=false;render();status('Начат новый диалог.')};
 by('assistantChatClose').onclick=()=>dialog.close();
 dialog.addEventListener('close',()=>{serial++;controller?.abort();controller=null;busy=false;by('assistantChatContext').checked=false;controls()});
})();
