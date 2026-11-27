'use strict';
// Browser presentation controller; does not modify slide content.
(()=>{
 const panel=$('show'),stage=$('showstage'),dialog=$('motionDialog');
 const transitions=['none','fade','slide','zoom'];let auto=false,timer=null,revealed=0,bullets=[],oldFocus=null,ownFullscreen=false;
 const stopTimer=()=>{clearTimeout(timer);timer=null};
 function setAuto(value){auto=value;$('showAuto').setAttribute('aria-pressed',String(auto));$('showAuto').textContent=auto?'Пауза':'Автопоказ';schedule()}
 function schedule(){stopTimer();if(auto&&!panel.hidden){if(shown===project.slides.length-1){setAuto(false);return}timer=setTimeout(()=>move(1,true),Math.round(clamp(project.slides[shown].duration??10,2,120,10))*1000)}}
 function status(){ $('showcount').textContent=`${shown+1} / ${project.slides.length}`+(bullets.length?` · ${revealed}/${bullets.length}`:'');$('prevshow').disabled=shown===0&&revealed===0;$('nextshow').disabled=shown===project.slides.length-1&&revealed>=bullets.length; }
 function reveal(n){revealed=Math.max(0,Math.min(bullets.length,n));bullets.forEach((b,i)=>b.classList.toggle('unrevealed',i>=revealed));status()}
 function render(all=false){const s=project.slides[shown],el=renderSlide(s,shown);el.querySelectorAll('[data-element]').forEach(n=>n.removeAttribute('data-element'));if(transitions.includes(s.transition)&&s.transition!=='none')el.classList.add('motion-'+s.transition);stage.replaceChildren(el);bullets=s.reveal&&s.layout==='body'?[...el.querySelectorAll('.bullet')]:[];reveal(all||auto?bullets.length:0);$('presentNotesText').textContent=s.notes||'Заметок нет';$('presentNext').textContent=shown+1<project.slides.length?'Далее: '+project.slides[shown+1].heading:'Последний слайд';schedule()}
 function move(d,automatic=false){if(!automatic&&d>0&&revealed<bullets.length){reveal(revealed+1);schedule();return}if(!automatic&&d<0&&revealed>0&&revealed<bullets.length){reveal(revealed-1);schedule();return}const next=Math.max(0,Math.min(project.slides.length-1,shown+d));if(next!==shown){shown=next;render(d<0||automatic)}else schedule()}
 function open(){oldFocus=document.activeElement;shown=selected;panel.hidden=false;setAuto(false);render();$('exitshow').focus()}
 function close(){setAuto(false);panel.hidden=true;if(ownFullscreen&&document.fullscreenElement===panel)document.exitFullscreen?.().catch(()=>{});ownFullscreen=false;oldFocus?.focus?.()}
 $('present').onclick=open;$('exitshow').onclick=close;$('prevshow').onclick=()=>move(-1);$('nextshow').onclick=()=>move(1);
 $('showAuto').onclick=()=>{if(!auto)reveal(bullets.length);setAuto(!auto)};
 $('showNotes').onclick=()=>{const show=$('presentNotes').hidden;$('presentNotes').hidden=!show;panel.classList.toggle('with-notes',show);$('showNotes').setAttribute('aria-pressed',String(show))};
 $('showFull').onclick=async()=>{try{if(document.fullscreenElement===panel){await document.exitFullscreen();ownFullscreen=false}else if(panel.requestFullscreen){await panel.requestFullscreen();ownFullscreen=true}else notice('Полноэкранный режим недоступен в этом браузере')}catch{ $('showFull').textContent='Полный экран недоступен' }};
 document.addEventListener('fullscreenchange',()=>{$('showFull').textContent=document.fullscreenElement===panel?'Выйти из полного экрана':'На весь экран'});
 document.addEventListener('keydown',e=>{if(panel.hidden){if(!dialog.hidden&&e.key==='Escape')dialog.hidden=true;return}const keys=['Escape','ArrowRight','ArrowLeft','PageDown','PageUp','Home','End',' ','Tab'];if(!keys.includes(e.key)||e.ctrlKey||e.metaKey||e.altKey)return;if(e.key==='Tab'){const buttons=[...panel.querySelectorAll('button:not(:disabled)')];if(buttons.length&&((e.shiftKey&&document.activeElement===buttons[0])||(!e.shiftKey&&document.activeElement===buttons.at(-1)))){e.preventDefault();buttons[e.shiftKey?buttons.length-1:0].focus()}return}if(e.key===' '&&e.target.closest?.('button'))return;e.preventDefault();e.stopImmediatePropagation();if(e.key==='Escape')close();else if(e.key==='Home'||e.key==='End'){shown=e.key==='Home'?0:project.slides.length-1;render(true)}else move(['ArrowLeft','PageUp'].includes(e.key)?-1:1)},true);
 $('motionOpen').onclick=()=>{const s=slide();$('motionType').value=s.transition||'none';$('motionDuration').value=s.duration??10;$('motionReveal').checked=!!s.reveal;dialog.hidden=false;$('motionType').focus()};
 $('motionClose').onclick=()=>{dialog.hidden=true;$('motionOpen').focus()};
 function apply(all){const raw=$('motionDuration').value,n=Number(raw);if(!raw||!Number.isInteger(n)||n<2||n>120){$('motionDuration').reportValidity();return}const transition=$('motionType').value;if(!transitions.includes(transition))return;for(const s of all?project.slides:[slide()])Object.assign(s,{transition,duration:n,reveal:$('motionReveal').checked});dialog.hidden=true;changed();$('motionOpen').focus()}
 $('motionSave').onclick=()=>apply(false);$('motionAll').onclick=()=>apply(true);
})();
