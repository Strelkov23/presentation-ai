'use strict';
// Browser presentation controller; does not modify slide content.
(()=>{
 const panel=$('show'),stage=$('showstage'),dialog=$('motionDialog');
 const transitions=['none','fade','slide','zoom'];let auto=false,timer=null,revealed=0,bullets=[],oldFocus=null,ownFullscreen=false;
 const stopTimer=()=>{clearTimeout(timer);timer=null};
 function setAuto(value){auto=value;$('showAuto').setAttribute('aria-pressed',String(auto));$('showAuto').textContent=auto?'Пауза':'Автопоказ';schedule()}
 function schedule(){stopTimer();if(auto&&!panel.hidden){if(shown===project.slides.length-1){setAuto(false);return}timer=setTimeout(()=>move(1,true),Math.round(clamp(project.slides[shown].duration??10,2,120,10))*1000)}}
 function status(){ $('showJump').value=String(shown);$('showcount').textContent=`${shown+1} / ${project.slides.length}`+(bullets.length?` · ${revealed}/${bullets.length}`:'');$('prevshow').disabled=shown===0&&revealed===0;$('nextshow').disabled=shown===project.slides.length-1&&revealed>=bullets.length; }
 function reveal(n,animate=true){const before=revealed;revealed=Math.max(0,Math.min(bullets.length,n));bullets.forEach((group,i)=>group.forEach(b=>{b.classList.remove('object-enter-fade','object-enter-rise');b.classList.toggle('unrevealed',i>=revealed);if(animate&&i>=before&&i<revealed&&b.dataset.appearEffect)b.classList.add('object-enter-'+b.dataset.appearEffect)}));status()}
 function buildSteps(s,el){if(s.layout==='free'){const nodes=[...el.querySelectorAll('.freeobj')],groups=new Map();let j=0;for(const o of s.elements||[]){if(o.hidden)continue;const node=nodes[j++];if(!node||!o.appearStep)continue;node.dataset.appearEffect=o.appearEffect==='rise'?'rise':'fade';if(!groups.has(o.appearStep))groups.set(o.appearStep,[]);groups.get(o.appearStep).push(node)}return [...groups.entries()].sort((a,b)=>a[0]-b[0]).map(x=>x[1])}return s.reveal&&s.layout==='body'?[...el.querySelectorAll('.bullet')].map(b=>[b]):[]}
 function render(all=false){const s=project.slides[shown],el=renderSlide(s,shown);el.querySelectorAll('[data-element]').forEach(n=>n.removeAttribute('data-element'));if(transitions.includes(s.transition)&&s.transition!=='none')el.classList.add('motion-'+s.transition);stage.replaceChildren(el);bullets=buildSteps(s,el);revealed=0;reveal(all||auto?bullets.length:0,false);$('presentNotesText').textContent=s.notes||'Заметок нет';$('presentNext').textContent=shown+1<project.slides.length?'Далее: '+project.slides[shown+1].heading:'Последний слайд';schedule()}
 function move(d,automatic=false){if(!automatic&&d>0&&revealed<bullets.length){reveal(revealed+1);schedule();return}if(!automatic&&d<0&&revealed>0){reveal(revealed-1);schedule();return}const next=Math.max(0,Math.min(project.slides.length-1,shown+d));if(next!==shown){shown=next;render(d<0||automatic)}else schedule()}
 function open(){oldFocus=document.activeElement;shown=selected;$('showJump').replaceChildren(...project.slides.map((s,i)=>new Option((i+1)+'. '+(s.heading||'Без заголовка'),String(i))));panel.hidden=false;setAuto(false);render();$('exitshow').focus()}
 function close(){setAuto(false);panel.hidden=true;if(ownFullscreen&&document.fullscreenElement===panel)document.exitFullscreen?.().catch(()=>{});ownFullscreen=false;oldFocus?.focus?.()}
 $('present').onclick=open;$('exitshow').onclick=close;$('prevshow').onclick=()=>move(-1);$('nextshow').onclick=()=>move(1);$('showJump').onchange=()=>{const i=Number($('showJump').value);if(!Number.isInteger(i)||i<0||i>=project.slides.length)return;setAuto(false);shown=i;render();};
 $('showAuto').onclick=()=>{if(!auto)reveal(bullets.length,false);setAuto(!auto)};
 $('showNotes').onclick=()=>{const show=$('presentNotes').hidden;$('presentNotes').hidden=!show;panel.classList.toggle('with-notes',show);$('showNotes').setAttribute('aria-pressed',String(show))};
 $('showFull').onclick=async()=>{try{if(document.fullscreenElement===panel){await document.exitFullscreen();ownFullscreen=false}else if(panel.requestFullscreen){await panel.requestFullscreen();ownFullscreen=true}else notice('Полноэкранный режим недоступен в этом браузере')}catch{ $('showFull').textContent='Полный экран недоступен' }};
 document.addEventListener('fullscreenchange',()=>{$('showFull').textContent=document.fullscreenElement===panel?'Выйти из полного экрана':'На весь экран'});
 document.addEventListener('keydown',e=>{if(panel.hidden){if(!dialog.hidden&&e.key==='Escape')dialog.hidden=true;return}const keys=['Escape','ArrowRight','ArrowLeft','PageDown','PageUp','Home','End',' ','Tab'];if(!keys.includes(e.key)||e.ctrlKey||e.metaKey||e.altKey)return;if(e.key==='Tab'){const buttons=[...panel.querySelectorAll('button:not(:disabled),select:not(:disabled)')];if(buttons.length&&((e.shiftKey&&document.activeElement===buttons[0])||(!e.shiftKey&&document.activeElement===buttons.at(-1)))){e.preventDefault();buttons[e.shiftKey?buttons.length-1:0].focus()}return}if(e.target.closest?.('select,input,textarea')&&e.key!=='Escape')return;if(e.key===' '&&e.target.closest?.('button'))return;e.preventDefault();e.stopImmediatePropagation();if(e.key==='Escape')close();else if(e.key==='Home'||e.key==='End'){shown=e.key==='Home'?0:project.slides.length-1;render(true)}else move(['ArrowLeft','PageUp'].includes(e.key)?-1:1)},true);
 // This controller is serialized into the exported document. It reads only that document.
 function standaloneController() {
  const slides = Array.from(document.querySelectorAll('#showstage > article'));
  const prev = document.getElementById('back'), next = document.getElementById('forward'), jump = document.getElementById('jump');
  let index = 0, step = 0;
  const steps = () => Number(slides[index].dataset.steps);
  function update(animate=false) {
   slides.forEach((el,i)=>{ el.hidden=i!==index; });
   for (const node of slides[index].querySelectorAll('[data-step]')) {
    const hide=Number(node.dataset.step)>step;
    const entering=animate && node.classList.contains('unrevealed') && !hide;
    node.classList.toggle('unrevealed',hide);
    node.classList.toggle('object-enter-rise', entering && node.dataset.appearEffect==='rise');
    node.classList.toggle('object-enter-fade', entering && node.dataset.appearEffect==='fade');
   }
   document.getElementById('position').textContent=(index+1)+' / '+slides.length+(steps()?' · '+step+'/'+steps():'');
   jump.value=String(index);
   prev.disabled=index===0 && step===0;
   next.disabled=index===slides.length-1 && step===steps();
  }
  function move(direction) {
   if (direction>0 && step<steps()) step++;
   else if (direction<0 && step>0) step--;
   else {
    const target=index+direction;
    if (target<0 || target>=slides.length) return;
    index=target;
    step=direction<0?steps():0;
   }
   update(direction>0);
  }
  prev.onclick=()=>move(-1);
  next.onclick=()=>move(1);
  jump.onchange=()=>{const target=Number(jump.value);if(!Number.isInteger(target)||target<0||target>=slides.length)return;index=target;step=0;update();};
  document.addEventListener('keydown',event=>{
   if (event.ctrlKey||event.altKey||event.metaKey||event.target.closest('select,input,textarea')) return;
   if (event.key===' ' && event.target.closest('button')) return;
   if (['ArrowRight','PageDown',' '].includes(event.key)) move(1);
   else if (['ArrowLeft','PageUp'].includes(event.key)) move(-1);
   else if (event.key==='Home') { index=0;step=0;update(); }
   else if (event.key==='End') { index=slides.length-1;step=steps();update(); }
   else return;
   event.preventDefault();
  });
  update();
 }

 $('downloadShow').onclick=()=>{
  const doc=document.implementation.createHTMLDocument(project.slides[0].heading);
  doc.documentElement.lang='ru';
  const charset=doc.createElement('meta');charset.setAttribute('charset','utf-8');doc.head.prepend(charset);
  const viewport=doc.createElement('meta');viewport.name='viewport';viewport.content='width=device-width, initial-scale=1';doc.head.append(viewport);
  const policy=doc.createElement('meta');policy.httpEquiv='Content-Security-Policy';
  policy.content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'";
  doc.head.append(policy);
  const style=doc.createElement('style');
  style.textContent=Array.from(document.querySelectorAll('style'),n=>n.textContent).join('\n')+`
   body{display:grid;height:100vh;height:100dvh;grid-template-rows:minmax(0,1fr) auto;background:#10141d}
   #showstage>article[hidden]{display:none!important}
   #showstage .unrevealed{visibility:hidden}
   #showstage .slide{max-height:100%;border-radius:0}
   nav{display:flex;gap:1rem;justify-content:center;align-items:center;min-height:3rem;padding:.4rem;color:#fff}
   nav{flex-wrap:wrap}nav button,nav select{color:white;background:#273445;border:1px solid #596679;border-radius:6px;padding:.45rem .9rem}nav select{width:auto;max-width:min(250px,45vw)}
   @media print{body,#showstage{display:block;height:auto;overflow:visible;container-type:normal}nav{display:none}
   #showstage>article.slide,#showstage>article.slide[hidden]{display:flex!important;width:13.333in;height:7.5in;break-after:page;box-shadow:none;print-color-adjust:exact}
   #showstage .slide:last-child{break-after:auto}#showstage .unrevealed{visibility:visible;opacity:1}}
  `;
  doc.head.append(style);
  const stage=doc.createElement('main');stage.id='showstage';doc.body.append(stage);
  for (const [i,s] of project.slides.entries()) {
   const art=renderSlide(s,i);
   art.querySelectorAll('[data-element]').forEach(el=>el.removeAttribute('data-element'));
   const groups=buildSteps(s,art);
   groups.forEach((nodes,j)=>nodes.forEach(node=>{node.dataset.step=String(j+1);}));
   art.dataset.steps=String(groups.length);
   if (transitions.includes(s.transition) && s.transition!=='none') art.classList.add('motion-'+s.transition);
   art.hidden=i>0;
   stage.append(art);
  }
  const nav=doc.createElement('nav');nav.setAttribute('aria-label','Управление показом');
  nav.innerHTML='<button id="back">Назад</button><span id="position" aria-live="polite"></span><select id="jump" aria-label="Перейти к слайду"></select><button id="forward">Далее</button>';
  for(const [i,s] of project.slides.entries()){const opt=doc.createElement('option');opt.value=String(i);opt.textContent=(i+1)+'. '+(s.heading||'Без заголовка');nav.querySelector('#jump').append(opt)}
  const controller=doc.createElement('script');controller.textContent='('+standaloneController.toString()+')()';
  doc.body.append(nav,controller);
  download('<!doctype html>\n'+doc.documentElement.outerHTML,'text/html;charset=utf-8',filename()+'.html');
 };
 const objectPanel=E('section');objectPanel.id='objectMotion';objectPanel.innerHTML='<h3>Появление объектов</h3><p class="muted">0 — виден сразу; 1–40 — порядок появления по нажатию. Одинаковый номер объединяет объекты в один шаг. В автопоказе все видны сразу. PPTX остаётся статическим.</p><div id="objectMotionRows"></div>'; $('motionReveal').closest('label').after(objectPanel);
 let motionOwner=null,motionItems=[];
 function objectSettings(s){motionOwner=s;motionItems=[];objectPanel.hidden=s.layout!=='free';const list=$('objectMotionRows');list.replaceChildren();if(objectPanel.hidden)return;for(const [i,o] of (s.elements||[]).entries()){if(o.hidden)continue;const row=E('div','object-motion-row'),name=E('span','',String(i+1)+'. '+(o.kind==='text'?(o.text.slice(0,55)||'Текст'):shapeNames[o.kind]||o.kind)),step=E('input'),fx=E('select');step.type='number';step.min='0';step.max='40';step.step='1';step.value=o.appearStep||0;step.setAttribute('aria-label','Шаг объекта '+(i+1));fx.setAttribute('aria-label','Эффект объекта '+(i+1));fx.add(new Option('Плавно','fade'));fx.add(new Option('Снизу','rise'));fx.value=o.appearEffect||'fade';step.disabled=fx.disabled=!!o.locked;row.append(name,step,fx);list.append(row);motionItems.push({i,o,step,fx})}}
 $('motionOpen').onclick=()=>{const s=slide();objectSettings(s);$('motionType').value=s.transition||'none';$('motionDuration').value=s.duration??10;$('motionReveal').checked=!!s.reveal;dialog.hidden=false;$('motionType').focus()};
 $('motionClose').onclick=()=>{dialog.hidden=true;$('motionOpen').focus()};
 function apply(all){const raw=$('motionDuration').value,n=Number(raw);if(!raw||!Number.isInteger(n)||n<2||n>120){$('motionDuration').reportValidity();return}const transition=$('motionType').value;if(!transitions.includes(transition))return;if(motionOwner!==slide()||motionItems.some(x=>slide().elements[x.i]!==x.o)){notice('Слайд изменился. Откройте настройки заново.');dialog.hidden=true;return}if(!all){for(const x of motionItems){if(x.o.locked)continue;const v=Number(x.step.value);if(!x.step.value||!Number.isInteger(v)||v<0||v>40){x.step.reportValidity();return}}for(const x of motionItems)if(!x.o.locked)Object.assign(x.o,{appearStep:Number(x.step.value),appearEffect:x.fx.value==='rise'?'rise':'fade'})}for(const s of all?project.slides:[slide()])Object.assign(s,{transition,duration:n,reveal:$('motionReveal').checked});dialog.hidden=true;changed();if(all&&motionItems.length)notice('Общие переходы применены. Настройки отдельных объектов не изменены.');$('motionOpen').focus()}
 $('motionSave').onclick=()=>apply(false);$('motionAll').onclick=()=>apply(true);
})();
