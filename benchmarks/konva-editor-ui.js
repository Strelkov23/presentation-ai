'use strict';
// Opt-in packaged editor; no CDN or remote asset requests.
(()=>{
 if(!window.KonvaPrototype||window.Konva?.version!=='10.11.0')return;
 const open=E('button','','Расширенное перемещение и размер');open.id='konvaEditOpen';open.type='button';
 $('freePanel').append(open);
 const dialog=E('dialog');dialog.id='konvaEditDialog';dialog.setAttribute('aria-labelledby','konvaEditTitle');
 dialog.style.cssText='max-width:96vw;width:1040px;max-height:92vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:14px';
 dialog.innerHTML='<h2 id="konvaEditTitle">Положение и размер объектов</h2><p class="muted">Выберите объект или группу. Измените положение и размер. Текст и оформление сохраняются; проверьте итоговый макет перед применением.</p><div style="overflow:auto;max-height:55vh"><div id="konvaCanvas" style="width:960px;height:540px"></div></div><div class="actions" style="margin-top:8px"><button type="button" data-konva-nudge="-1,0" aria-label="Влево">←</button><button type="button" data-konva-nudge="0,-1" aria-label="Вверх">↑</button><button type="button" data-konva-nudge="0,1" aria-label="Вниз">↓</button><button type="button" data-konva-nudge="1,0" aria-label="Вправо">→</button><button id="konvaReset" type="button">Сбросить</button><button id="konvaPreview" type="button">Проверить макет</button><button id="konvaApply" class="primary" type="button" disabled>Применить</button><button id="konvaClose" type="button">Закрыть</button></div><p id="konvaStatus" role="status"></p><div id="konvaNativePreview" style="max-width:600px;container-type:inline-size"></div>';
 document.body.append(dialog);
 let state=null,engine=null,candidate=null,serial=0;
 const status=v=>$('konvaStatus').textContent=v;
 function invalidate(){candidate=null;$('konvaApply').disabled=true;$('konvaNativePreview').replaceChildren()}
 function cleanup(){serial++;engine?.destroy();engine=null;state=null;invalidate();$('konvaCanvas').replaceChildren()}
 function current(){return state&&selected===state.index&&JSON.stringify(project)===state.snapshot}
 function ready(value){for(const id of ['konvaReset','konvaPreview'])$(id).disabled=!value;dialog.querySelectorAll('[data-konva-nudge]').forEach(e=>e.disabled=!value)}
 open.onclick=async()=>{
  if(dialog.open)return;
  cleanup();ready(false);
  const source=slide(),theme=themeOf(source);
  if(!KonvaPrototype.supportedSlide(source,theme)){notice('Для этого слайда используйте основной редактор.');return}
  const ticket=serial,stateHere={snapshot:JSON.stringify(project),index:selected};
  state=stateHere;status('Подготовка холста…');dialog.showModal();
  try{
   const next=await KonvaPrototype.create($('konvaCanvas'),source,theme);
   if(ticket!==serial||!dialog.open||!current()){next.destroy();if(ticket===serial)dialog.close();return}
   engine=next;
   for(const n of engine.nodes.values())n.on('dragstart transformstart dragend transformend',invalidate);
   engine.select([Math.max(0,elementIndex)]);
   ready(true);status('Выберите объекты. Shift добавляет их к выделению.');
  }catch(e){if(ticket===serial)status('Холст недоступен. Используйте основной редактор.')}
 };
 for(const btn of dialog.querySelectorAll('[data-konva-nudge]'))btn.onclick=()=>{
  if(!engine||!current())return;invalidate();
  try{engine.moveSelection(...btn.dataset.konvaNudge.split(',').map(Number));status('Положение изменено. Проверьте макет.')}
  catch{status('Выберите доступный объект и не выходите за границы слайда.')}
 };
 $('konvaReset').onclick=()=>{if(engine){engine.discard();invalidate();status('Изменения сброшены.')}};
 $('konvaPreview').onclick=()=>{
  invalidate();
  if(!engine||!current()){status('Проект изменился. Откройте окно заново.');return}
  try{
   engine.propose();const next=engine.accept(slide());
   if(JSON.stringify(next)===JSON.stringify(slide())){status('Изменений нет.');return}
   $('konvaNativePreview').append(renderSlide(next,-1));
   candidate=next;$('konvaApply').disabled=false;
   status('Проверьте итоговое расположение и читаемость текста. Изменения ещё не применены.');
  }catch{status('Не удалось подготовить безопасную правку.')}
 };
 $('konvaApply').onclick=()=>{
  if(!candidate||!engine||!current()){invalidate();status('Проект изменился. Откройте окно заново.');return}
  try{
   const next=engine.propose();
   if(JSON.stringify(next)!==JSON.stringify(candidate)){invalidate();status('Макет изменился. Повторите предпросмотр.');return}
   project.slides[state.index]=candidate;dialog.close();cleanup();changed();notice('Положение и размер объектов изменены.');
  }catch{invalidate();status('Не удалось применить правку.')}
 };
 $('konvaClose').onclick=()=>dialog.close();
 dialog.addEventListener('close',cleanup);
})();
