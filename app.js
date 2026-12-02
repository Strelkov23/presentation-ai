'use strict';
const $=id=>document.getElementById(id), E=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e};
const themes=[['science','Научный','#f4f7fb','#182b48','#176b93','Arial'],['tech','Технократ','#10243a','#eef7ff','#38bdf8','Arial'],['business','Деловой','#ffffff','#172e44','#126c68','Arial'],['minimal','Минимализм','#f5f4f0','#222222','#6c6d6c','Arial'],['history','Исторический','#e9dfcc','#473327','#a04f32','Georgia'],['education','Образование','#fff5dc','#283553','#df6c35','Trebuchet MS'],['state','Государственный','#202e48','#ffffff','#d2a96c','Georgia'],['future','Футуризм','#211738','#f4eaff','#a78bfa','Verdana'],['forest','Природа','#133b32','#f3f5e9','#b8d47e','Arial'],['editorial','Редакционный','#f5e7e4','#452f35','#b8425b','Georgia'],['mono','Графит','#181818','#f5f5f5','#d4d4d4','Arial'],['ocean','Океан','#e6f4f8','#17374b','#087eab','Arial']].map(([id,name,bg,fg,ac,font])=>({id,name,bg,fg,ac,font}));
const families=themes.map(t=>({id:t.id,name:t.name}));
const mix=(a,b,k)=>'#'+[1,3,5].map(i=>Math.round(parseInt(a.slice(i,i+2),16)*(1-k)+parseInt(b.slice(i,i+2),16)*k).toString(16).padStart(2,'0')).join('');
for(const t of [...themes]){
  const variants=[['Светлый',mix('#ffffff',t.ac,.09),'#172033',mix(t.ac,'#172033',.45),'classic'],['Тёмный',mix('#101522',t.ac,.13),'#ffffff',mix(t.ac,'#ffffff',.40),'classic'],['Контур',t.bg,t.fg,t.ac,'frame'],['Полоса',t.bg,t.fg,t.ac,'stripe'],['Контур светлый',mix('#ffffff',t.ac,.13),'#172033',mix(t.ac,'#172033',.45),'frame'],['Контур тёмный',mix('#101522',t.ac,.20),'#ffffff',mix(t.ac,'#ffffff',.4),'frame'],['Полоса светлая',mix('#ffffff',t.ac,.06),'#172033',mix(t.ac,'#172033',.45),'stripe'],['Полоса тёмная',mix('#101522',t.ac,.08),'#ffffff',mix(t.ac,'#ffffff',.4),'stripe']];
  t.family=t.id;t.style='classic';
  variants.forEach(([name,bg,fg,ac,style],i)=>themes.push({...t,id:t.id+'-'+(i+1),name:t.name+' / '+name,bg,fg,ac,style}));
}
// Additional palettes, each with a light/dark and classic/frame/stripe composition.
const paletteExtras=[['Морская','#117f98'],['Янтарная','#a15b13'],['Сливовая','#814da0'],['Изумрудная','#16805d'],['Коралловая','#b74e49'],['Стальная','#526e91'],['Индиго','#4859b2'],['Оливковая','#657c38']];
for(const t of themes.filter(t=>t.id===t.family))for(const [i,[name,ac]] of paletteExtras.entries())for(const dark of [false,true]){const style=['classic','frame','stripe'][i%3];themes.push({...t,id:`${t.id}-p${i}${dark?'d':'l'}`,name:`${t.name} / ${name} · ${dark?'тёмная':'светлая'}`,bg:dark?mix('#111827',ac,.13):mix('#ffffff',ac,.07),fg:dark?'#f8fafc':'#172033',ac:dark?mix(ac,'#ffffff',.47):mix(ac,'#172033',.30),style})}
// Coordinated role-specific design systems, separate from generated palette variants.
for(const [id,name,bg,fg,ac,font] of [
 ['system-journal','Журнал / авторская композиция','#f5eee4','#2e2b27','#925039','Georgia'],
 ['system-studio','Студия / контрастная типографика','#141c2c','#f6f7fb','#b5e3b2','Arial'],
 ['system-academic','Монография / научная композиция','#f7f8fa','#1b2b45','#285c89','Georgia'],
 ['system-brief','Бриф / деловая композиция','#f4f6f7','#182c35','#126b65','Arial'],
 ['system-atlas','Атлас / природная палитра','#eef1e6','#233c32','#536c40','Georgia']
]){themes.push({id,name,bg,fg,ac,font,family:id,style:'classic'});families.push({id,name})}
// Curated palettes reuse the coordinated native geometry of their parent system.
// IDs are stable and distinct; no external font or asset download is needed.
for(const [family,suffix,name,bg,fg,ac,font] of [
 ["system-journal","sepia","Журнал · тёплая охра","#faf3e6","#352d23","#8b4c23","Georgia"],
 ["system-journal","ink","Журнал · чернила","#f0f3f8","#202c41","#405988","Georgia"],
 ["system-studio","violet","Студия · фиолетовый свет","#201a35","#faf7ff","#d5bcff","Arial"],
 ["system-studio","cyan","Студия · ледяной свет","#102936","#f2faff","#8be6ef","Arial"],
 ["system-academic","paper","Монография · слоновая кость","#faf8ed","#263229","#426047","Cambria"],
 ["system-academic","slate","Монография · сланец","#edf2f6","#202f40","#345b75","Georgia"],
 ["system-brief","navy","Бриф · деловой синий","#f4f7fc","#192c46","#294e85","Arial"],
 ["system-brief","wine","Бриф · бордовый","#fbf3f4","#39242b","#843c52","Arial"],
 ["system-atlas","sand","Атлас · песчаник","#fbf1df","#403125","#88542e","Georgia"],
 ["system-atlas","sea","Атлас · морской","#eaf6f5","#183d40","#1d646c","Georgia"],
 ["system-journal","gallery","Журнал · галерея","#f9f4f2","#35262d","#8c3657","Georgia"],
 ["system-studio","space","Студия · космос","#13182e","#f4f5ff","#a9b5ff","Arial"],
 ["system-academic","classroom","Монография · аудитория","#fff8e9","#293447","#8c4d22","Arial"],
 ["system-academic","law","Монография · право","#f2f4f9","#202d48","#63512b","Georgia"],
 ["system-brief","economy","Бриф · экономика","#f3f8f6","#17382f","#21684e","Arial"],
 ["system-atlas","botany","Атлас · ботаника","#eff6e8","#253e24","#416834","Georgia"]
])themes.push({id:family+'-'+suffix,name,bg,fg,ac,font,family,style:'classic'});
// Shared definitions: manual kits and the generation palette selector use
// exactly the same colors and fonts. Automatic layout is still content-driven.
const deckKits=[
 {id:'academic',name:'Научный доклад',description:'Цель, методика, доказательства, ограничения и выводы',bg:'#f6f1e7',fg:'#24323e',ac:'#285b66',font:'Georgia',pages:['cover','question','research','evidence','limits','takeaways','bibliography']},
 {id:'business',name:'Деловой отчёт',description:'Задача, показатели, альтернативы и план действий',bg:'#f3f6fb',fg:'#20354c',ac:'#315c89',font:'Arial',pages:['cover','agenda','problem','numbers','compare','roadmap','closing']},
 {id:'economics',name:'Экономический анализ',description:'Ресурсы, динамика, сценарии и риски',bg:'#edf5f2',fg:'#1e3832',ac:'#27664f',font:'Arial',pages:['cover','indicator','balance','planfact','scenarios','risk','takeaways']},
 {id:'education',name:'Учебное занятие',description:'Понятия, примеры, практика и самопроверка',bg:'#f5f0fa',fg:'#332a48',ac:'#65499d',font:'Arial',pages:['cover','chapter','lesson','formula','workshop','lessoncheck','closing']},
 {id:'product',name:'Презентация проекта',description:'Идея, преимущества, команда и реализация',bg:'#192c3e',fg:'#f4f7fb',ac:'#9bd8cb',font:'Arial',pages:['split','problem','productintro','featuregrid','teamintro','milestones','closing']},
 {id:'story',name:'История и культура',description:'Контекст, герои, события и итог',bg:'#faf2e7',fg:'#49372e',ac:'#985c3b',font:'Georgia',pages:['cover','chapter','character','storyarc','museumobject','quote','closingvisual']}
];
families.push({id:'deck-kits',name:'Тематические наборы'});
for(const kit of deckKits)themes.push({id:'kit-'+kit.id,name:kit.name+' · набор',family:'deck-kits',bg:kit.bg,fg:kit.fg,ac:kit.ac,font:kit.font,style:'classic'});
function kitTheme(kit){return validTheme(themes.find(t=>t.id==='kit-'+kit.id))}
const layouts=['title','body','metrics','chart','process','quote','image','comparison','free'],fonts=['Arial','Georgia','Verdana','Trebuchet MS','Calibri','Aptos','Cambria','Tahoma','Times New Roman','Courier New','Segoe UI','Century Gothic'];
const blank=()=>({layout:'body',kicker:'',heading:'Новый слайд',body:'',source:'',notes:''});
const initial=()=>({version:4,theme:{...themes[1]},slides:[
 {...blank(),layout:'title',kicker:'Учебный пример · план и факт',heading:'Почему выпуск оказался ниже плана?',body:'Три участка одного предприятия за один месяц',notes:'Все величины условны. Источник для проверки — таблица в заметках к диаграмме.'},
 {...blank(),heading:'Как посчитано отклонение',body:'Сравниваем выпуск трёх участков за один месяц.\nЕдиница измерения — готовое изделие.\nОтклонение = фактический выпуск минус план.\nСумма отклонений участков даёт отклонение по предприятию.',source:'Условия учебного примера'},
 {...blank(),layout:'chart',kicker:'Отклонение от плана · изделий',heading:'Участок Б дал наибольшее отставание',body:'Участок А | 8\nУчасток Б | -15\nУчасток В | 3',source:'Учебные данные · исходная таблица в заметках',notes:'Участок | План | Факт\nА | 100 | 108\nБ | 100 | 85\nВ | 100 | 103\nИтого | 300 | 296'},
 {...blank(),layout:'process',heading:'Из 300 запланированных изделий выпущено 296',body:'Итог | Отставание составило 4 изделия.\nВклад участков | А и В компенсировали 11 из 15 недостающих изделий.\nЧто проверить | Для объяснения причин нужны данные о простоях и поставках.',source:'Учебный расчёт по трём участкам'}
]});
const clean=(x,n)=>typeof x==='string'?x.slice(0,n):''; const hex=x=>typeof x==='string'&&/^#[a-fA-F0-9]{6}$/.test(x);
function validTheme(t={}){t=t||{};return {id:clean(t.id,30),name:clean(t.name,80),family:clean(t.family,30),style:['classic','frame','stripe'].includes(t.style)?t.style:'classic',bg:hex(t.bg)?t.bg:themes[1].bg,fg:hex(t.fg)?t.fg:themes[1].fg,ac:hex(t.ac)?t.ac:themes[1].ac,font:fonts.includes(t.font)?t.font:'Arial',art:['minimal','bold'].includes(t.art)?t.art:'editorial',...(['horizontal','vertical'].includes(t.gradient)&&hex(t.gradientEnd)?{gradient:t.gradient,gradientEnd:t.gradientEnd}:{})}}
// Gradient geometry is identical in CSS and the PowerPoint background image.
function hasGradient(t){return ['horizontal','vertical'].includes(t.gradient)&&hex(t.gradientEnd)}
function themeBackground(t){return hasGradient(t)?'linear-gradient(to '+(t.gradient==='horizontal'?'right':'bottom')+', '+t.bg+', '+t.gradientEnd+')':t.bg}
function gradientColors(t,start=0,end=1){return hasGradient(t)?Array.from({length:9},(_,i)=>mix(t.bg,t.gradientEnd,start+(end-start)*i/8)):[t.bg]}
function themeContrast(t,color){return Math.min(...gradientColors(t).map(bg=>contrast(bg,color)))}
function gradientPng(t){const c=document.createElement('canvas');c.width=960;c.height=540;const ctx=c.getContext('2d'),g=ctx.createLinearGradient(0,0,t.gradient==='horizontal'?c.width:0,t.gradient==='vertical'?c.height:0);g.addColorStop(0,t.bg);g.addColorStop(1,t.gradientEnd);ctx.fillStyle=g;ctx.fillRect(0,0,c.width,c.height);return c.toDataURL('image/png')}
const validSize=x=>[80,90,100,110,120].includes(Number(x))?Number(x):100;
function validImage(x){return typeof x==='string'&&x.length<=1000000&&/^data:image\/(png|jpeg);base64,[A-Za-z0-9+/]+={0,2}$/.test(x)?x:''}
const clamp=(v,min,max,def)=>Number.isFinite(Number(v))?Math.max(min,Math.min(max,Number(v))):def;
// Decorative shapes may be thin rules; text and photos keep a practical minimum.
function elementMinSize(kind){return kind==='text'||kind==='photo'?5:0.2}
function validElements(items){return (Array.isArray(items)?items:[]).slice(0,40).filter(e=>e&&['text','rect','ellipse','triangle','diamond','hexagon','chevron','rightArrow','pentagon','roundRect','photo'].includes(e.kind)&&(e.kind!=='photo'||validImage(e.image))).map(e=>{const min=elementMinSize(e.kind),w=clamp(e.w,min,100,30),h=clamp(e.h,min,100,15);return {kind:e.kind,...(e.kind==='photo'?{image:validImage(e.image),alt:clean(e.alt,200),original:validImage(e.original)}:{}),text:clean(e.text,500),w,h,x:clamp(e.x,0,100-w,5),y:clamp(e.y,0,100-h,5),font:clamp(e.font,10,64,24),color:hex(e.color)?e.color:'#ffffff',bold:!!e.bold,locked:e.locked===true,hidden:e.hidden===true,opacity:clamp(e.opacity??100,0,100,100),italic:!!e.italic,underline:!!e.underline,align:['left','center','right'].includes(e.align)?e.align:'left',fontFace:fonts.includes(e.fontFace)?e.fontFace:'',lineSpacing:clamp(e.lineSpacing??115,90,200,115),letterSpacing:clamp(e.letterSpacing??0,0,6,0),verticalAlign:['top','mid','bottom'].includes(e.verticalAlign)?e.verticalAlign:'mid',appearStep:Math.round(clamp(e.appearStep??0,0,40,0)),appearEffect:e.appearEffect==='rise'?'rise':'fade',shadow:['soft','strong'].includes(e.shadow)?e.shadow:'none',group:typeof e.group==='string'&&/^[a-zA-Z0-9_-]{1,64}$/.test(e.group)?e.group:''}})}
function validate(d){if(!d||!Array.isArray(d.slides)||!d.slides.length||d.slides.length>100)throw Error('Проект должен содержать от 1 до 100 слайдов');return {version:4,theme:validTheme(d.theme),slides:d.slides.map(s=>{if(!s||typeof s!=='object')throw Error('Некорректный слайд');return {layout:layouts.includes(s.layout)?s.layout:'body',...(s.layout==='free'&&s.cover===true?{cover:true}:{}),kicker:clean(s.kicker,100),heading:clean(s.heading,180),body:clean(s.body,1500),source:clean(s.source,160),notes:clean(s.notes,10000),transition:['none','fade','slide','zoom'].includes(s.transition)?s.transition:'none',duration:Math.round(clamp(s.duration??10,2,120,10)),reveal:!!s.reveal,theme:s.theme?validTheme(s.theme):null,image:validImage(s.image),imageAlt:clean(s.imageAlt,200),size:validSize(s.size),imageSide:s.imageSide==='right'?'right':'left',elements:validElements(s.elements)}})};}
const themeOf=s=>s.theme||project.theme;

// Track the exact storage value that this tab loaded or wrote.
function createProjectStore(read,write,parse,serialize,initial){
 let baseline=null,known=false,protectedCopy=false,saved=null,status='ready';
 let project=initial;
 try{
  baseline=read();known=true;
  if(baseline!==null){
   try{project=parse(baseline);saved=serialize(project)}
   catch(e){protectedCopy=true;status='invalid'}
  }
 }catch(e){status='unavailable'}
 if(saved===null)saved=serialize(initial);
 function save(value,override=false,expected=null){
  try{
   const current=read();
   if(override&&current!==expected){status='conflict';return false}
   if(!override&&(!known||protectedCopy||current!==baseline)){
    status=protectedCopy&&current===baseline?'invalid':'conflict';return false;
   }
   if(current!==value)write(value);baseline=value;known=true;protectedCopy=false;saved=value;status='saved';return true;
  }catch(e){status='unavailable';return false}
 }
 function inspect(){try{return {ok:true,raw:read()}}catch(e){return {ok:false,raw:null}}}
 function externalChanged(){const current=inspect();if(!current.ok){status='unavailable';return}if(!known||current.raw!==baseline)status='conflict'}
 function adopt(expected){
  const current=inspect();if(!current.ok){status='unavailable';return null}
  if(current.raw!==expected){status='conflict';return null}
  if(current.raw===null)return null;
  try{
   const next=parse(current.raw),serialized=serialize(next);
   baseline=current.raw;known=true;protectedCopy=false;saved=serialized;status='saved';
   return next;
  }catch(e){status='invalid';return null}
 }
 return {project,save,inspect,externalChanged,adopt,dirty:value=>value!==saved,get status(){return status}};
}
const storage='presentation-ai-v1',projectStore=createProjectStore(()=>localStorage.getItem(storage),v=>localStorage.setItem(storage,v),v=>validate(JSON.parse(v)),JSON.stringify,initial());
let project=projectStore.project,selected=0,shown=0;
const history=[],future=[];let lastState=JSON.stringify(project),lastSelected=selected,scope='deck',typingSession=null;
// Batch only frequent typing writes. The first edit sets a bounded deadline;
// later keystrokes replace the pending snapshot without extending it forever.
function createTypingSaveQueue(write,schedule=setTimeout,cancelTimer=clearTimeout,delay=300){
 let timer=null,pending=null;
 function cancel(){if(timer!==null)cancelTimer(timer);timer=null;pending=null}
 function flush(){if(pending===null)return false;const value=pending;cancel();write(value);return true}
 function push(value){pending=value;if(timer===null)timer=schedule(flush,delay)}
 return {push,flush,cancel,get pending(){return pending!==null}};
}
const typingSaves=createTypingSaveQueue(snapshot=>saveLocal(snapshot));
const endTyping=()=>{typingSession=null;typingSaves.flush()};
function notice(s){$('notice').textContent=s}
function historyButtons(){$('undo').disabled=!history.length;$('redo').disabled=!future.length}
const storageAlert=E('section','notice'),storageMessage=E('p'),storageBackup=E('button','','Скачать сохранённую версию'),storageReplace=E('button','','Заменить сохранённую версию'),storageCurrent=E('button','','Скачать текущий проект'),storageRetry=E('button','','Повторить автосохранение'),storageOpen=E('button','','Открыть сохранённую версию');
storageAlert.id='storageAlert';storageAlert.setAttribute('role','status');storageAlert.hidden=true;
const storageActions=E('div','actions');for(const button of [storageCurrent,storageBackup,storageReplace,storageRetry,storageOpen])button.type='button';
 storageCurrent.id='storageDownloadCurrent';storageBackup.id='storageDownloadSaved';storageReplace.id='storageReplaceSaved';storageRetry.id='storageRetry';storageOpen.id='storageOpenSaved';
storageActions.append(storageCurrent,storageBackup,storageOpen,storageReplace,storageRetry);storageAlert.append(storageMessage,storageActions);$('notice').after(storageAlert);
function updateStorageAlert(){
 const status=projectStore.status,blocked=['conflict','invalid','unavailable'].includes(status);
 storageAlert.hidden=!blocked;
 storageMessage.textContent=status==='invalid'?'Сохранённый проект повреждён. Он защищён от перезаписи; скачайте его для восстановления.':status==='conflict'?'Сохранённая версия изменилась в другой вкладке или недоступна для безопасного сравнения. Автосохранение остановлено.':status==='unavailable'?'Автосохранение недоступно (возможно, хранилище заполнено). Скачайте текущий проект JSON.':'';
 storageBackup.hidden=storageReplace.hidden=!['conflict','invalid'].includes(status);storageRetry.hidden=status!=='unavailable';storageOpen.hidden=status!=='conflict';
}
storageRetry.onclick=()=>saveLocal();
storageCurrent.onclick=()=>download(JSON.stringify(project,null,2),'application/json',filename()+'.json');
storageBackup.onclick=()=>{const current=projectStore.inspect();if(!current.ok||current.raw===null){notice('Сохранённая версия недоступна.');return}download(current.raw,'application/octet-stream','presentation-recovery-'+Date.now()+'.json')};
storageOpen.onclick=()=>{
 const current=projectStore.inspect();if(!current.ok||current.raw===null){notice('Сохранённая версия недоступна.');return}
 if(!confirm('Открыть сохранённую версию? Текущая работа останется в истории отмены до закрытия страницы. Для надёжности скачайте её JSON.'))return;
 const next=projectStore.adopt(current.raw);updateStorageAlert();
 if(!next){notice('Не удалось открыть: данные повреждены или версия изменилась.');return}
 typingSaves.cancel();project=next;selected=0;refresh();persist(false);
 notice('Открыта сохранённая версия. Предыдущий проект доступен через отмену.');
};
storageReplace.onclick=()=>{
 const current=projectStore.inspect();if(!current.ok){notice('Хранилище недоступно.');return}
 if(!confirm('Перезаписать сохранённую версию текущим проектом? Сначала скачайте обе версии, если хотите их сохранить.'))return;
 typingSaves.cancel();const ok=projectStore.save(JSON.stringify(project),true,current.raw);updateStorageAlert();
 notice(ok?'Сохранено в браузере':'Не удалось сохранить: версия изменилась или хранилище недоступно.');
};
function saveLocal(snapshot=JSON.stringify(project)){
 typingSaves.cancel();
 const ok=projectStore.save(snapshot);updateStorageAlert();
 notice(ok?'Сохранено в браузере':'Автосохранение остановлено. Скачайте проект JSON.');
}
window.addEventListener('storage',e=>{if(e.key===storage||e.key===null){projectStore.externalChanged();updateStorageAlert()}});
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden')typingSaves.flush()});
window.addEventListener('pagehide',()=>typingSaves.flush());
window.addEventListener('beforeunload',e=>{typingSaves.flush();if(projectStore.dirty(JSON.stringify(project))){e.preventDefault();e.returnValue=''}});
updateStorageAlert();
function persist(save=true,typingField=null){
 const next=JSON.stringify(project),now=performance.now(),current=project.slides[selected];
 const merge=typingField!==null&&typingSession?.slide===current&&typingSession.field===typingField&&now-typingSession.at<=750&&lastSelected===selected&&history.length>0;
 if(typingField===null){typingSession=null;if(save)typingSaves.cancel();}
 if(next!==lastState){
  if(!merge){
   history.push({data:lastState,selected:lastSelected});
   let total=history.reduce((sum,h)=>sum+h.data.length,0);
   while(history.length>25||history.length>1&&total>16000000)total-=history.shift().data.length;
  }
  typingSession=typingField!==null?{slide:current,field:typingField,at:now}:null;
  future.length=0;lastState=next;
 }
 lastSelected=selected;historyButtons();if(save){if(typingField===null)saveLocal(next);else{typingSaves.push(next);if(!['conflict','invalid','unavailable'].includes(projectStore.status))notice('Сохранение изменений…')}}
}
function restore(from,to){typingSession=null;if(!from.length)return;typingSaves.cancel();to.push({data:lastState,selected});const item=from.pop();project=JSON.parse(item.data);selected=Math.min(item.selected,project.slides.length-1);lastState=item.data;lastSelected=selected;refresh();historyButtons();saveLocal(lastState)}
$('undo').onclick=()=>restore(history,future);$('redo').onclick=()=>restore(future,history);
function activeTheme(){return scope==='slide'?themeOf(slide()):project.theme}
function applyTheme(t){if(scope==='slide')slide().theme={...t};else project.theme={...t};refresh();persist()}

const slide=()=>project.slides[selected], lines=s=>s.split('\n').map(x=>x.trim()).filter(Boolean), pairs=s=>lines(s).map(x=>{const i=x.indexOf('|');return i<0?[x,'']:[x.slice(0,i).trim(),x.slice(i+1).trim()]});
const comparisonData=s=>{const parts=s.split(/\n\s*---\s*\n/);return parts.slice(0,2).map(p=>{const [a,...rest]=p.trim().split('\n');return [a||'Колонка',rest.join('\n')]})};
// Use decimal data only; reject ambiguous formats and precision loss.
function chartNumber(raw){
 const value=String(raw).trim().replace('−','-').replace(/[,]/g,'.').replace(/[ \u00a0\u202f]/g,'');
 if(!/^[+-]?\d+(?:\.\d+)?$/u.test(value)||!(/^[+−-]?\d+(?:[.,]\d+)?$/u.test(String(raw).trim())||/^[+−-]?\d{1,3}(?:[ \u00a0\u202f]\d{3})+(?:[.,]\d+)?$/u.test(String(raw).trim())))return null;
 const n=Number(value);
 if(!Number.isFinite(n)||Math.abs(n)>Number.MAX_SAFE_INTEGER)return null;
 const canonical=v=>v.replace(/^\+/,'').replace(/^(-?)0+(?=\d)/,'$1').replace(/(\.\d*?)0+$/,'$1').replace(/\.$/,'').replace(/^-0$/,'0');
 if(canonical(value)!==String(n))return null;
 return n;
}
const chartData = body => lines(body)
 .map(row=>row.split('|').map(v=>v.trim()))
 .filter(parts=>parts.length===2&&parts[0])
 .map(([label,raw])=>[label,chartNumber(raw)])
 .filter(([,n])=>n!==null)
 .slice(0,7);

/* Adapted from d3-array v3.2.4 src/ticks.js (ISC).
 * https://github.com/d3/d3-array/blob/v3.2.4/src/ticks.js
 * Changes: bounded zero-inclusive axis, fixed target count, shared domain
 * for HTML and native PowerPoint. No dependencies or network requests.
 * Copyright 2010-2023 Mike Bostock
 * 
 * Permission to use, copy, modify, and/or distribute this software for any purpose
 * with or without fee is hereby granted, provided that the above copyright notice
 * and this permission notice appear in all copies.
 * 
 * THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH
 * REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
 * FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT,
 * INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS
 * OF USE, DATA OR PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
 * TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
 * THIS SOFTWARE.
 * 
 */
function chartAxis(values){
 if(!Array.isArray(values)||!values.length||values.length>7||values.some(v=>!Number.isFinite(v)||Math.abs(v)>Number.MAX_SAFE_INTEGER))return null;
 const low=Math.min(0,...values),high=Math.max(0,...values);
 if(low===high)return {min:0,max:1,step:.25,ticks:[0,.25,.5,.75,1]};
 // D3 tickSpec chooses a 1/2/5/10 step based on logarithmic error.
 const e10=Math.sqrt(50),e5=Math.sqrt(10),e2=Math.sqrt(2);
 const step=(high-low)/4,power=Math.floor(Math.log10(step)),error=step/Math.pow(10,power);
 const factor=error>=e10?10:error>=e5?5:error>=e2?2:1;
 const inc=power<0?-Math.pow(10,-power)/factor:Math.pow(10,power)*factor;
 if(!Number.isFinite(inc)||inc===0)return null;
 const first=inc<0?Math.floor(low*-inc):Math.floor(low/inc);
 const last=inc<0?Math.ceil(high*-inc):Math.ceil(high/inc);
 if(!Number.isSafeInteger(first)||!Number.isSafeInteger(last)||last-first<1||last-first>8)return null;
 const ticks=Array.from({length:last-first+1},(_,i)=>{const index=first+i;return index===0?0:inc<0?index/-inc:index*inc});
 const min=ticks[0],max=ticks.at(-1),major=inc<0?1/-inc:inc;
 if(![min,max,major].every(Number.isFinite)||min>low||max<high||max<=min||major<=0)return null;
 return {min,max,step:major,ticks};
}
function renderBarChart(body, theme) {
 const chart=E('div','chart'), data=chartData(body);
 const values=data.map(([,v])=>v);
 const axisSpec=chartAxis(values),min=axisSpec?.min??Math.min(0,...values),max=axisSpec?.max??Math.max(0,...values);
 // Scaling before subtraction also handles imported very large finite values.
 const scale=Math.max(Math.abs(min),max) || 1;
 const span=max/scale-min/scale || 1, zero=-min/scale/span;
 for (const [label,value] of data) {
  const row=E('div','chartrow'), track=E('div','track'), fill=E('div');
  track.style.position='relative';
  fill.style.position='absolute';
  const length=value/scale/span;
  fill.style.left=(zero+Math.min(0,length))*100+'%';
  fill.style.width=Math.abs(length)*100+'%';
  fill.style.background=theme.ac;
  track.append(fill);
  if (min<0) {
   const axis=E('i');
   axis.style.cssText='position:absolute;top:-10%;height:120%;border-left:1px solid currentColor';
   axis.style.left=(zero*100)+'%';
   track.append(axis);
  }
  row.append(E('label','',label),track,E('span','',String(value)));
  chart.append(row);
 }
 if(axisSpec&&axisSpec.ticks.length<=7&&axisSpec.ticks.every(v=>String(v).length<=12)){
  const axisRow=E('div','chart-axis-row'),axis=E('div','chart-axis-scale');
  axisRow.append(E('span'),axis,E('span'));
  for(const v of axisSpec.ticks){
   const label=E('span','chart-axis-tick',String(v).replace('.',','));
   const fraction=(v/scale-min/scale)/span;
   label.style.left=(fraction*100)+'%';
   if(v===axisSpec.min)label.style.transform='none';
   else if(v===axisSpec.max)label.style.transform='translateX(-100%)';
   axis.append(label);
  }
  chart.append(axisRow);
 }
 if (!data.length) chart.append(E('span','','Введите значения: Категория | 42'));
 return chart;
}

function exportBarChart(slide, ppt, content, theme, y) {
 const data=chartData(content.body);
 if (!data.length) return;
 const values=data.map(([,v])=>v),axis=chartAxis(values);
 slide.addChart(ppt.ChartType.bar,[{
  // PptxGenJS drops numeric zero from embedded workbook cells; the numeric
  // XML writer retains the literal "0" in both the cell and chart cache.
  name:content.heading,labels:data.map(([label])=>label),values:values.map(v=>v===0?'0':v)
 }],{
  x:.69,y,w:11.9,h:Math.min(4.15,1.1+data.length*.54),
  barDir:'bar',barGrouping:'clustered',showLegend:false,showTitle:false,
  chartColors:[col(theme.ac)],showValue:true,dataLabelPosition:'outEnd',
  dataLabelColor:col(theme.fg),dataLabelFormatCode:'General',dataLabelFontSize:13,
  catAxisLabelFontFace:theme.font,catAxisLabelFontSize:14,catAxisLabelColor:col(theme.fg),
  catAxisLabelPos:'low',catAxisOrientation:'maxMin',
  valAxisLabelFontFace:theme.font,valAxisLabelColor:col(theme.fg),valAxisLabelFontSize:10,
  valAxisMinVal:axis?.min??(Math.min(...values)>=0?0:undefined),
  valAxisMaxVal:axis?.max??(Math.max(...values)<=0 && Math.min(...values)<0?0:undefined),
  valAxisMajorUnit:axis?.step,
  valGridLine:{color:col(mix(theme.bg,theme.fg,.22)),size:.5}
 });
}

// An incompatible structured layout must not silently omit rows or columns.
// Use one structural classifier for manual recommendations and smart finishing.
// Automatic charts require attribution; manual charts retain the user's data.
function recommendedStructuredLayout(s,{requireSource=true}={}){
 const rows=lines(s.body),parts=pairs(s.body);
 const uniqueLabels=new Set(parts.map(([label])=>label.toLocaleLowerCase('ru'))).size===parts.length;
 if(rows.length>=2&&rows.length<=7&&(!requireSource||String(s.source||'').trim())&&uniqueLabels&&
    parts.every(([label])=>label&&label.length<=60)&&!layoutFallbackReason({...s,layout:'chart'}))return 'chart';
 if(s.body.length<=520&&!layoutFallbackReason({...s,layout:'comparison'})&&
    comparisonData(s.body).every(([title,body])=>title.length<=35&&body.trim()))return 'comparison';
 if(rows.length>=2&&rows.length<=4&&parts.every(([label,value])=>label.length<=25&&value.length<=90)&&
    !layoutFallbackReason({...s,layout:'process'}))return 'process';
 return null;
}
function layoutFallbackReason(s){
 const rows=lines(s.body);
 if(s.layout==='body'&&rows.length>8)return 'Более 8 тезисов: показан полный исходный текст';
 if(['metrics','process'].includes(s.layout)&&(!rows.length||rows.length>4||rows.some(r=>r.split('|').length!==2||r.split('|').some(v=>!v.trim()))))return 'Карточки требуют до 4 строк «название | описание»: показан полный исходный текст';
 if(s.layout==='comparison'){const columns=s.body.split(/\n\s*---\s*\n/);if(columns.length!==2||columns.some(c=>!c.trim()))return 'Сравнение требует ровно 2 непустые колонки: показан полный исходный текст';}
 if(s.layout==='chart'&&(rows.length>7||rows.length===0||rows.some(r=>r.split('|').length!==2)||chartData(s.body).length!==rows.length))return 'Диаграмма требует до 7 корректных числовых строк: показан полный исходный текст';
 return '';
}
// Miniatures may defer image decoding; actual slides and measurement previews never do.
function configureThumbnailImage(img,thumbnail){if(thumbnail){img.loading='lazy';img.decoding='async'}return img}
function renderSlide(s,i,thumbnail=false){const t=themeOf(s), el=E('article','slide '+s.layout+' design-'+(t.style||'classic'));el.style.setProperty('--design-accent',t.ac);el.style.setProperty('--type-scale',validSize(s.size)/100);if(s.imageSide==='right')el.classList.add('image-right');el.style.background=themeBackground(t);el.style.color=t.fg;el.style.fontFamily=t.font+', sans-serif';if(s.layout==='free'){renderFree(el,s,i,thumbnail);return el}const k=E('div','kicker',s.kicker);k.style.color=t.ac;el.append(k);const h=E('h1','',s.heading);el.append(h);const bar=E('div','bar');bar.style.background=t.ac;el.append(bar);const c=E('div','content');el.append(c);const fallback=layoutFallbackReason(s);if(fallback){c.textContent=s.body;c.style.whiteSpace='pre-wrap';c.style.overflowWrap='anywhere';el.dataset.layoutFallback='true';}else if(s.layout==='body'){const b=E('div','bullets');for(const v of lines(s.body).slice(0,8)){const r=E('div','bullet'),dot=E('span','dot');dot.style.background=t.ac;r.append(dot,E('span','',v));b.append(r)}c.append(b)}else if(s.layout==='metrics'||s.layout==='process'){const arr=pairs(s.body).slice(0,4);const items=E('div','items');items.style.setProperty('--n',Math.max(1,arr.length));for(const [a,b] of arr){const item=E('div','item');item.style.borderColor=t.ac;const v=E('b','',a);v.style.color=t.ac;item.append(v,E('span','',b));items.append(item)}c.append(items)}else if(s.layout==='comparison'){const items=E('div','comparegrid');for(const [a,b] of comparisonData(s.body)){const card=E('section','comparecard');card.style.borderColor=t.ac;const head=E('b','',a);head.style.color=t.ac;card.append(head,E('div','',b));items.append(card)}c.append(items)}else if(s.layout==='chart'){c.append(renderBarChart(s.body,t))}else if(s.layout==='image'){const wrap=E('div','imagegrid');if(s.image){const img=configureThumbnailImage(E('img'),thumbnail);img.src=s.image;img.alt=s.imageAlt||'Иллюстрация';wrap.append(img)}else wrap.append(E('div','imageplaceholder','Добавьте изображение'));wrap.append(E('div','imagecaption',s.body));c.append(wrap)}else{c.textContent=s.body}const f=E('div','foot');f.append(E('span','',s.source),E('span','',String(i+1).padStart(2,'0')));el.append(f);return el;}
function contrast(a,b){function lum(h){return [1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((s,v,i)=>s+v*[.2126,.7152,.0722][i],0)}const l=[lum(a),lum(b)].sort((a,b)=>b-a);return (l[0]+.05)/(l[1]+.05)}
function warnings(){const s=slide(),t=themeOf(s), arr=[];if(s.layout==='free'){if(!s.elements?.some(o=>!o.hidden))arr.push('Добавьте видимые элементы');$('warning').textContent=arr.join(' · ');return;}if(layoutFallbackReason(s))arr.push(layoutFallbackReason(s));if(s.layout==='comparison'&&(comparisonData(s.body).length!==2||s.body.length>520))arr.push('Для сравнения: две колонки через строку ---; до 520 символов');if(s.layout==='image'&&!s.image)arr.push('Добавьте изображение');if(s.layout==='image'&&s.body.length>250)arr.push('Сократите подпись к изображению');if(themeContrast(t,t.fg)<4.5)arr.push('Низкий контраст текста');if(themeContrast(t,t.ac)<3)arr.push('Низкий контраст акцента');if(s.heading.length>95)arr.push('Длинный заголовок');if(s.layout==='body'&&(lines(s.body).length>8||s.body.length>440))arr.push('Много текста: разделите на несколько слайдов');if(['title','quote'].includes(s.layout)&&s.body.length>240)arr.push('Сократите текст');if(['metrics','process'].includes(s.layout)&&(pairs(s.body).length>4||pairs(s.body).some(([a,b])=>a.length>25||b.length>90)))arr.push('Рекомендуется до 4 коротких карточек');if(s.layout==='chart'){const p=pairs(s.body);if(chartData(s.body).length!==p.length)arr.push('Диаграмма: максимум 7 строк с числовыми значениями');}const art=$('stage').firstElementChild, content=art?.querySelector('.content');if(content&&content.scrollHeight>content.clientHeight+3)arr.push('Часть текста не помещается');$('warning').textContent=arr.length?'⚠ '+arr.join(' · '):'';}
// Track objects rather than indexes so filtering and reordering cannot change the selection.
const batchSlides=new Set();
function batchPrune(){for(const s of batchSlides)if(!project.slides.includes(s))batchSlides.delete(s)}
function batchStatus(){
 batchPrune();const n=batchSlides.size,open=$('slideBatchPanel').open;
 $('slideBatchCount').textContent='Выбрано '+n+' из '+project.slides.length;
 $('batchClear').disabled=!n;$('batchDuplicate').disabled=!n||project.slides.length+n>100;
 $('batchStart').disabled=$('batchEnd').disabled=!n||n===project.slides.length;
 $('batchDelete').disabled=!n||n===project.slides.length;
 for(const c of $('thumbs').querySelectorAll('[data-batch-index]')){
  c.checked=batchSlides.has(project.slides[Number(c.dataset.batchIndex)]);
  c.closest('label').hidden=!open;
 }
}
$('slideBatchPanel').ontoggle=batchStatus;
$('batchSelectVisible').onclick=()=>{for(const t of $('thumbs').querySelectorAll('.slide-batch-tile:not([hidden])'))batchSlides.add(project.slides[Number(t.dataset.batchTile)]);batchStatus()};
$('batchClear').onclick=()=>{batchSlides.clear();batchStatus()};
function batchOperate(mode){
 batchPrune();const current=slide(),picked=project.slides.filter(s=>batchSlides.has(s)),others=project.slides.filter(s=>!batchSlides.has(s));
 if(!picked.length)return;
 if(mode==='duplicate'){
  if(project.slides.length+picked.length>100)return;
  const copies=picked.map(s=>JSON.parse(JSON.stringify(s)));
  const at=Math.max(...picked.map(s=>project.slides.indexOf(s)))+1;
  project.slides.splice(at,0,...copies);selected=at;batchSlides.clear();copies.forEach(s=>batchSlides.add(s));
 }else{
  if(!others.length)return;
  if(mode==='delete'){
   if(!confirm('Удалить выбранные слайды: '+picked.length+'?'))return;
   const old=selected;project.slides=others;selected=others.includes(current)?others.indexOf(current):Math.min(old,others.length-1);batchSlides.clear();
  }else if(mode==='start'||mode==='end'){
   project.slides=mode==='start'?[...picked,...others]:[...others,...picked];selected=project.slides.indexOf(current);
  }else return;
 }
 changed();
}
for(const [id,mode] of [['batchDuplicate','duplicate'],['batchStart','start'],['batchEnd','end'],['batchDelete','delete']])$(id).onclick=()=>batchOperate(mode);
// Cache only searchable text, never embedded image bytes. Compare live fields
// on every lookup so in-place edits, hidden objects and undo cannot go stale.
const slideSearchIndex=new WeakMap();
function searchableSlideText(s,cache=slideSearchIndex){
 const fields=[s.heading,s.kicker,s.body,s.notes,s.source,s.imageAlt];
 for(const o of s.elements||[])if(!o.hidden)fields.push(o.text,o.alt);
 const old=cache.get(s);
 if(old&&old.fields.length===fields.length&&fields.every((v,i)=>v===old.fields[i]))return old.text;
 // Preserve the original spacing and ordering of searchable object fields.
 const text=fields.filter(Boolean).join(' ').toLocaleLowerCase('ru').replace(/ё/g,'е');
 cache.set(s,{fields,text});return text;
}
function filterSlideList(){
 const q=$('slideSearch').value.trim().toLocaleLowerCase('ru').replace(/ё/g,'е').split(/\s+/).filter(Boolean);
 let count=0;const th=$('thumbs');
 for(const b of th.querySelectorAll('.thumb')){
  const i=Number(b.dataset.slideIndex),s=project.slides[i];
  // The unfiltered view needs no search index or text normalization.
  const hay=q.length?searchableSlideText(s):'';
  const visible=!q.length||q.every(word=>hay.includes(word));if(b.hidden===visible)b.hidden=!visible;const tile=b.closest('.slide-batch-tile');if(tile.hidden===visible)tile.hidden=!visible;if(visible)count++;
 }
 $('slideSearchCount').textContent=q.length?count+' из '+project.slides.length+' · найдено':project.slides.length+' слайдов';
 $('clearSlideSearch').hidden=!$('slideSearch').value;
 let empty=$('slideSearchEmpty');if(!count){if(!empty){empty=E('p','muted','Нет совпадений');empty.id='slideSearchEmpty';th.append(empty)}}else empty?.remove();
 $('batchSelectVisible').disabled=!count;batchStatus();
}
$('slideSearch').oninput=()=>{endTyping();filterSlideList()};
$('clearSlideSearch').onclick=()=>{$('slideSearch').value='';filterSlideList();$('slideSearch').focus()};
// Preserve actual preview nodes across navigation and edits to unrelated slides.
const thumbnailNodes=new Map();
function thumbnailVisualKey(s,t){
 const values=[s.layout,s.imageSide,s.size,t.bg,t.fg,t.ac,t.font,t.style,t.gradient,t.gradientEnd];
 if(s.layout!=='free')values.push(s.kicker,s.heading,s.body,s.source);
 if(s.layout==='image')values.push(s.image,s.imageAlt);
 if(s.layout==='free')for(const o of s.elements||[])values.push(o.kind,o.text,o.image,o.alt,o.x,o.y,o.w,o.h,o.font,o.color,o.bold,o.hidden,o.opacity,o.italic,o.underline,o.align,o.fontFace,o.lineSpacing,o.letterSpacing,o.verticalAlign,o.shadow);
 return values;
}
function sameThumbnailKey(a,b){return !!a&&a.length===b.length&&a.every((v,i)=>v===b[i])}
function createThumbnail(s){
 const tile=E('div','slide-batch-tile'),button=E('button','thumb'),mini=E('div','mini'),caption=E('small'),label=E('label','slide-batch-check'),check=E('input');
 button.type='button';check.type='checkbox';button.draggable=true;
 const index=()=>project.slides.indexOf(s);
 button.onclick=()=>{const i=index();if(i<0)return;endTyping();selected=i;lastSelected=i;refresh()};
 button.ondragstart=e=>{const i=index();if(i<0){e.preventDefault();return}e.dataTransfer.setData('text/plain',String(i));e.dataTransfer.effectAllowed='move'};
 button.ondragover=e=>{e.preventDefault();e.dataTransfer.dropEffect='move'};
 button.ondrop=e=>{e.preventDefault();const raw=e.dataTransfer.getData('text/plain'),i=index();if(!/^\d+$/.test(raw)||i<0)return;const from=Number(raw);if(from<0||from>=project.slides.length||from===i)return;const [moved]=project.slides.splice(from,1);project.slides.splice(i,0,moved);selected=i;changed()};
 check.onchange=()=>{if(index()<0)return;if(check.checked)batchSlides.add(s);else batchSlides.delete(s);batchStatus()};
 label.append(check,document.createTextNode('Выбрать'));button.append(mini,caption);tile.append(button,label);
 return {tile,button,mini,caption,check,key:null,index:-1};
}
function updateThumbnail(s,i,n){
  const t=themeOf(s),key=thumbnailVisualKey(s,t);
  n.tile.dataset.batchTile=String(i);n.button.dataset.slideIndex=String(i);n.check.dataset.batchIndex=String(i);
  n.button.classList.toggle('active',i===selected);n.button.setAttribute('aria-current',i===selected?'true':'false');
  n.button.setAttribute('aria-label','Слайд '+(i+1)+': '+s.heading);n.check.setAttribute('aria-label','Выбрать слайд '+(i+1));
  const caption=(i+1)+'. '+s.heading;if(n.caption.textContent!==caption)n.caption.textContent=caption;
  if(!sameThumbnailKey(n.key,key)){
   const preview=renderSlide(s,-1,true);n.mini.replaceChildren(preview);n.mini.style.background=themeBackground(t);n.mini.style.color=t.fg;n.mini.style.fontFamily=t.font;
   n.key=key;n.index=-1;
  }
  if(n.index!==i){const number=n.mini.querySelector('.foot span:last-child');if(number)number.textContent=String(i+1).padStart(2,'0');n.index=i}

}
function syncThumbnails(){
 const root=$('thumbs'),current=new Set(project.slides);
 for(const [s,n] of thumbnailNodes)if(!current.has(s)){n.tile.remove();thumbnailNodes.delete(s)}
 project.slides.forEach((s,i)=>{
  let n=thumbnailNodes.get(s);if(!n){n=createThumbnail(s);thumbnailNodes.set(s,n)}
  updateThumbnail(s,i,n);
  if(root.children[i]!==n.tile)root.insertBefore(n.tile,root.children[i]||null);
 });
}
// Only use the single-slide path for direct text input, where structure and
// theme cannot change. A missing or stale thumbnail falls back to full sync.
function syncEditedThumbnail(){
 const s=slide(),n=thumbnailNodes.get(s),root=$('thumbs');
 if(!n||n.index!==selected||root.children[selected]!==n.tile||thumbnailNodes.size!==project.slides.length)return false;
 updateThumbnail(s,selected,n);
 return true;
}
function updateStage(singleSlide=false){
 $('stage').replaceChildren(renderSlide(slide(),selected));$('counter').textContent='Слайд '+(selected+1)+' из '+project.slides.length;
 $('up').disabled=selected===0;$('down').disabled=selected===project.slides.length-1;$('remove').disabled=project.slides.length===1;
 $('add').disabled=$('copy').disabled=project.slides.length>=100;
 if(singleSlide===true&&syncEditedThumbnail()){
  if($('slideSearch').value.trim())filterSlideList();
 }else{syncThumbnails();filterSlideList()}
 warnings();if(typeof syncFree==='function')syncFree()
}
let themeCatalogKey='';
function themePanel(){const p=$('themes'),current=activeTheme(),query=$('themeSearch').value.toLowerCase().trim(),family=$('family').value; const key=JSON.stringify([themes,query,family]);if(key!==themeCatalogKey||!p.children.length){themeCatalogKey=key;p.replaceChildren();const results=themes.filter(t=>(!family||t.family===family)&&(!query||t.name.toLowerCase().includes(query)));$('themeCount').textContent=`${results.length} из ${themes.length} дизайнов`;for(const t of results){const b=E('button','theme'+(t.id===current.id?' active':''));b.title=t.name;b.dataset.themeId=t.id;const m=E('div','sample design-'+t.style);m.style.background=themeBackground(t);m.style.color=t.fg;m.style.fontFamily=t.font;m.style.setProperty('--design-accent',t.ac);const l=E('i');l.style.background=t.ac;m.append(l,E('span','','Заголовок'));b.append(m,E('span','',t.name));b.onclick=()=>applyTheme(t);p.append(b)}}for(const b of p.children)b.classList.toggle('active',b.dataset.themeId===current.id);for(const k of ['bg','fg','ac','font','style'])$(k).value=current[k]||'classic';$('gradientMode').value=current.gradient||'solid';$('gradientEnd').value=current.gradientEnd||mix(current.bg,current.ac,.18);$('gradientEnd').disabled=!hasGradient(current);$('gradientPreview').style.background=themeBackground(current);$('gradientStatus').textContent=hasGradient(current)?(themeContrast(current,current.fg)<4.5?'Внимание: низкий контраст текста на градиенте':themeContrast(current,current.ac)<3?'Внимание: слабый контраст акцента':'Контраст основного текста по 9 пробам достаточен'):'Однотонный фон';$('scope').value=scope;$('clearTheme').disabled=!slide().theme;$('scopeHint').textContent=slide().theme?'У слайда индивидуальный дизайн':'Слайд наследует дизайн презентации';}
for(const f of families){const o=E('option','',f.name);o.value=f.id;$('family').append(o)}
$('themeSearch').oninput=themePanel;$('family').onchange=themePanel;$('scope').onchange=()=>{scope=$('scope').value;themePanel()};$('clearTheme').onclick=()=>{slide().theme=null;changed()};
// Plan a photo insertion without hiding a free-form composition or changing
// its original textual fields. The caller commits only to the same slide.
// Prefer a readable, empty rectangle. Ignore only full-slide background shapes.
// Existing content is never moved, resized or deleted to make room.
function photoPlacement(s,img){
 const ratio=img.width/img.height*9/16,defaultW=Math.max(5,Math.min(60,55*ratio)),defaultH=Math.max(5,Math.min(55,60/ratio));
 const items=(s.elements||[]).filter(o=>!o.hidden&&(o.opacity??100)>0&&[o.x,o.y,o.w,o.h].every(Number.isFinite)&&o.w>0&&o.h>0&&
  !(['rect','roundRect'].includes(o.kind)&&o.x<=2&&o.y<=2&&o.x+o.w>=98&&o.y+o.h>=98));
 const overlap=(r,o)=>Math.max(0,Math.min(r.x+r.w,o.x+o.w)-Math.max(r.x,o.x))*Math.max(0,Math.min(r.y+r.h,o.y+o.h)-Math.max(r.y,o.y));
 const center=(w,h)=>({x:(100-w)/2,y:(100-h)/2,w,h});
 if(!items.length)return {...center(defaultW,defaultH),overlap:false};
 for(const scale of [1,.85,.7,.55,.4]){
  const w=Math.max(5,defaultW*scale),h=Math.max(5,defaultH*scale);
  if(w*h<100&&scale!==1)continue;
  const xs=[(100-w)/2,3,97-w,...items.flatMap(o=>[o.x-w-2,o.x+o.w+2])],ys=[(100-h)/2,3,97-h,...items.flatMap(o=>[o.y-h-2,o.y+o.h+2])];
  let best=null,score=Infinity;
  for(const x of xs)for(const y of ys){
   if(x<0||y<0||x+w>100||y+h>100)continue;
   const r={x,y,w,h};
   if(items.some(o=>overlap(r,o)>.01))continue;
   const distance=(x+w/2-50)**2+(y+h/2-50)**2;
   if(distance<score){best=r;score=distance}
  }
  if(best)return {...best,overlap:false};
 }
 // A densely populated slide requires explicit confirmation, not hidden overlap.
 return {...center(defaultW,defaultH),overlap:true};
}
function photoInsertion(s,img,name){
 if(!validImage(img.data)||!Number.isFinite(img.width)||!Number.isFinite(img.height)||img.width<=0||img.height<=0)throw Error('Некорректное изображение');
 if(s.layout!=='free'){
  const next={...s,image:img.data,imageAlt:clean(name,200),layout:'image'};delete next.cover;
  return {next,index:null};
 }
 if((s.elements||[]).length>=40)throw Error('Максимум 40 элементов на слайде');
 const {overlap,...geometry}=photoPlacement(s,img);
 const photo=validElements([{kind:'photo',image:img.data,alt:name,...geometry}])[0];
 if(!photo)throw Error('Не удалось подготовить фотографию');
 const elements=[...(s.elements||[]),photo];
 return {next:{...s,elements},index:elements.length-1,overlap};
}
let imageUploadSerial=0;
$('imageFile').onchange=async()=>{
 const input=$('imageFile'),file=input.files[0],target=slide(),before=JSON.stringify(target),serial=++imageUploadSerial;
 input.value='';
 if(!file)return;
 try{
  if(typeof encodeLocalPhoto!=='function')throw Error('Модуль локальной обработки фотографий недоступен');
  const img=await encodeLocalPhoto(file);
  if(serial!==imageUploadSerial)return;
  if(slide()!==target||!project.slides.includes(target)||JSON.stringify(target)!==before)throw Error('Слайд изменился во время загрузки. Повторите операцию.');
  const result=photoInsertion(target,img,file.name);
  if(result.overlap&&!confirm('На слайде нет достаточно свободного места. Добавить фотографию поверх существующих объектов?'))return;
  Object.assign(target,result.next);
  if(!Object.hasOwn(result.next,'cover'))delete target.cover;
  if(result.index!==null){elementSlide=target;elementIndex=result.index}
  changed();
 }catch(e){if(serial===imageUploadSerial)notice(e.message||'Не удалось загрузить фото')}
};
$('clearImage').onclick=()=>{slide().image='';changed()};
$('imageAlt').addEventListener('blur',endTyping);
$('imageAlt').oninput=()=>{
 const s=slide(),value=$('imageAlt').value;
 if(s.imageAlt===value)return;
 s.imageAlt=value;
 if(s.layout==='image')updateStage(true);
 else if($('slideSearch').value.trim())filterSlideList();
 persist(true,'imageAlt');
};

// A metadata field is directly editable on a free canvas only when it maps
// unambiguously to one visible, editable object. Never edit invisible metadata.
function freeFieldObject(s,key){
 if(s.layout!=='free'||!['heading','kicker','body','source'].includes(key))return -1;
 const value=s[key];
 if(typeof value!=='string'||!value.trim()||['heading','kicker','body','source'].some(k=>k!==key&&s[k]===value))return -1;
 const items=s.elements||[],matches=items.map((o,i)=>({o,i})).filter(({o})=>o.kind==='text'&&o.text===value);
 if(matches.length!==1)return -1;
 const {o,i}=matches[0];
 if(o.hidden||o.locked||(o.opacity??100)<=0||o.group&&items.some(v=>v.group===o.group&&(v.hidden||v.locked)))return -1;
 // A heading or caption may also occur as one of the structured body rows.
 if(key!=='body'&&String(s.body||'').split('\n').some(row=>{
  const label=row.match(/^\s*([^:：]{1,45})[:：]\s*(\S.*)$/u);
  return row.trim()===value||label&&(label[1].trim()+':'===value||label[2]===value);
 }))return -1;
 return i;
}
function freeFieldEdit(s,key,value){
 const index=freeFieldObject(s,key),limit={heading:180,kicker:100,body:500,source:160}[key];
 if(index<0||typeof value!=='string'||!value.trim()||value.length>limit)return null;
 const elements=s.elements.slice();
 elements[index]={...elements[index],text:value};
 return {...s,[key]:value,elements};
}
function syncFieldEditors(){
 const s=slide(),free=s.layout==='free';
 for(const key of ['heading','kicker','body','source']){
  const input=$(key),direct=!free||freeFieldObject(s,key)>=0;
  input.readOnly=!direct;
  input.maxLength=key==='body'?(free?500:1500):({heading:180,kicker:100,source:160}[key]);
  input.title=direct?'':'Это поле хранит исходное содержание. Измените видимые текстовые объекты на свободном холсте.';
 }
}
function hint(){const l=slide().layout;$('bodylabel').textContent=l==='chart'?'Данные диаграммы':l==='process'||l==='metrics'?'Карточки':'Текст';$('hint').textContent=l==='comparison'?'Заголовок и текст первой колонки, строка --- , затем заголовок и текст второй колонки.':l==='chart'?'Строка: категория | число. До 7 строк.':l==='process'||l==='metrics'?'Строка: заголовок | пояснение. До 4 карточек.':l==='body'?'Каждая строка — отдельный тезис. До 8 строк.':l==='free'?'Поля связаны с видимым текстом только при однозначном совпадении. Сложные блоки редактируйте на холсте.':'Введите текст.';syncFieldEditors();}
function refresh(committing=false){
 // Navigation alone must update the undo anchor. changed() already calls
 // persist synchronously: avoid a second full serialization and an obsolete
 // queued save when the edit also changes the selected slide.
 if(selected!==lastSelected){
  if(committing)typingSession=null;
  else{endTyping();if(JSON.stringify(project)===lastState)lastSelected=selected;}
 }
 $('size').value=validSize(slide().size);$('imageSide').value=slide().imageSide||'left';$('imageAlt').value=slide().imageAlt||'';$('clearImage').disabled=!slide().image;for(const k of ['layout','kicker','heading','body','source','notes'])$(k).value=slide()[k];hint();themePanel();updateStage()}
for(const k of ['kicker','heading','body','source','notes']){
 const input=$(k);
 input.addEventListener('blur',endTyping);
 input.addEventListener('input',()=>{
  const s=slide();if(s.layout==='free'&&k!=='notes')return;
  if(s[k]===input.value)return;
  s[k]=input.value;
  // Speaker notes are not visible slide objects. Preserve selection and the
  // canvas DOM on every keystroke; refresh only an active search if needed.
  if(k==='notes'){if($('slideSearch').value.trim())filterSlideList();persist(true,k);return}
  updateStage(true);persist(true,k)
 });
 if(k!=='notes')input.addEventListener('change',()=>{
  const s=slide();if(s.layout!=='free')return;
  if(s[k]===input.value)return;
  const next=freeFieldEdit(s,k,input.value);
  if(!next){input.value=s[k];notice('Поле не изменено: отредактируйте соответствующие объекты на холсте.');return}
  Object.assign(s,next);changed();
 });
}$('layout').onchange=()=>{slide().layout=$('layout').value;if(slide().layout!=='free')delete slide().cover;hint();updateStage();persist()};for(const k of ['bg','fg','ac','font','style'])$(k).addEventListener('input',()=>applyTheme({...activeTheme(),[k]:$(k).value,id:'custom',name:'Свой дизайн'}));
$('size').onchange=()=>{slide().size=validSize($('size').value);changed()};$('imageSide').onchange=()=>{slide().imageSide=$('imageSide').value;changed()};
function changed(){refresh(true);persist()}
$('add').onclick=()=>{if(project.slides.length>=100)return;project.slides.splice(++selected,0,blank());changed()};$('copy').onclick=()=>{if(project.slides.length>=100)return;const s=JSON.parse(JSON.stringify(slide()));project.slides.splice(++selected,0,s);changed()};$('remove').onclick=()=>{if(project.slides.length>1&&confirm('Удалить текущий слайд?')){project.slides.splice(selected,1);selected=Math.min(selected,project.slides.length-1);changed()}};function move(dir){const n=selected+dir;if(n<0||n>=project.slides.length)return;[project.slides[n],project.slides[selected]]=[project.slides[selected],project.slides[n]];selected=n;changed()}$('up').onclick=()=>move(-1);$('down').onclick=()=>move(1);$('new').onclick=()=>{if(confirm('Создать новый проект? Текущий будет заменён.')){project={version:4,theme:{...project.theme},slides:[{...blank(),layout:'title',heading:'Новая презентация'}]};selected=0;changed()}};
function download(data,type,name){const url=URL.createObjectURL(new Blob([data],{type})),a=E('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),2000)}function filename(){return (project.slides[0].heading||'presentation').replace(/[\\/:*?"<>|\x00-\x1f]/g,'_').slice(0,80)||'presentation'}$('save').onclick=()=>download(JSON.stringify(project,null,2),'application/json',filename()+'.json');$('import').onclick=()=>$('file').click();$('file').onchange=async()=>{const f=$('file').files[0];if(!f)return;const before=JSON.stringify(project);try{if(f.size>110e6)throw Error('Файл слишком большой');const next=validate(JSON.parse(await f.text()));if(JSON.stringify(project)!==before){notice('Проект изменился во время чтения файла. Откройте файл заново, чтобы не потерять правки.');return}if(confirm('Заменить текущий проект открытым файлом?')){project=next;selected=0;changed()}}catch(e){alert('Не удалось открыть: '+e.message)}finally{$('file').value=''}};
for(const id of ['gradientMode','gradientEnd'])$(id).addEventListener('change',()=>{const t=activeTheme(),mode=$('gradientMode').value;applyTheme(validTheme({...t,id:'custom',name:'Свой дизайн',gradient:mode,gradientEnd:$('gradientEnd').value}))});
// Opening creation must not depend on the optional visual preview.
function openGenerationDialog(){
 const dialog=$('gen'),status=$('genmsg');
 dialog.hidden=false;status.textContent='';
 try{fillGenThemes()}catch(error){status.textContent='Не удалось обновить предпросмотр оформления. Можно продолжить с текущим дизайном.';console.error('Generation preview:',error)}
 $('topic').focus();
}
$('generate').onclick=openGenerationDialog;$('cancelgen').onclick=()=>$('gen').hidden=true;
function chunkText(text){const out=[];for(let p of lines(text)){while(p.length>180){let split=p.lastIndexOf(' ',180);if(split<60)split=180;out.push(p.slice(0,split).trim());p=p.slice(split).trim()}if(p)out.push(p)}return out}
function resolveTopic(){const title=$('topic').value.trim();if(title)return cleanMaterialLine(title);const rows=lines($('material').value);const first=rows.find(x=>!/^\[(Источник|Страница|Лист)(?:\s|:)/u.test(x)&&!/^\s*(?:[-*_]\s*){3,}$/.test(x)&&!materialMetadata(cleanMaterialLine(x))&&cleanMaterialLine(x));return first?cleanMaterialLine(first).slice(0,180):''}
// Optional topic-aware palette recommendation: local lexical rules, no external calls.
function rankGenThemes(topic,genre='auto'){
 const tokens=String(topic||'').toLocaleLowerCase('ru').replace(/ё/g,'е').match(/[\p{L}\p{N}]+/gu)||[];
 const categories=[
  ['forest',[/^(природ|растен|животн|эколог|лес|биоразнообраз|климат|ботан|зоолог|nature|forest|wildlife|ecolog|plant|climate)/u]],
  ['ocean',[/^(океан|морск|море$|река$|рек[аиуе]$|водоем|аквариум|ocean|marine|river|sea$)/u]],
  ['history',[/^(истори|археолог|древн|средневек|биограф|литератур|history|ancient|medieval|biograph|literature)/u]],
  ['editorial',[/^(искусств|живопис|театр|выставк|музык|дизайн|мод[аыу]$|культур|сказк|art$|arts$|painting|theatr|music|design|culture|fashion)/u]],
  ['tech',[/^(технолог|программ|робот|компьютер|цифров|кибер|алгоритм|technology|software|robot|computer|digital|cyber|algorithm)/u]],
  ['science',[/^(исследован|эксперимент|физик|хими|математик|лаборатор|медицин|здоров|анатом|биолог|research|experiment|physics|chemistry|math|laborator|medic|health|anatom|biolog)/u]],
  ['business',[/^(бизнес|маркетинг|продукт|продаж|финанс|экономик|инвестици|бюджет|предприним|business|market|product|sales|financ|econom|invest|budget)/u]],
  ['education',[/^(обучен|урок|школ|педагог|учеб|инструкци|образован|education|teach|school|lesson|tutorial|learn)/u]],
  ['state',[/^(государств|правов|законодат|конституц|административн|правительств|судебн|юриспруден|government|constitution|legislation|legal|law$|public)/u]],
  ['future',[/^(будущ|космос|космическ|футур|астроном|галактик|future|space|astronom|galax)/u]]
 ];
 const fallback={overview:'minimal',learning:'education',story:'history',creative:'editorial',tutorial:'tech',product:'business',report:'business',research:'science'}[genre]||'minimal';
 const unique=[...new Set(tokens)],isAI=/\bai\b|\bartificial intelligence\b|искусственн\p{L}*\s+интеллект/iu.test(String(topic).toLowerCase());
 const result=categories.map(([id,res])=>{
  const hits=unique.filter(w=>res.some(re=>re.test(w)));
  if(id==='tech'&&isAI&&!hits.includes('ai'))hits.push('ИИ / AI');
  if(id==='tech'&&unique.includes('ии')&&!hits.includes('ИИ / AI'))hits.push('ии');
  return {id,hits,score:hits.length*3+(id===fallback?2:0)};
 });
 for(const id of ['minimal','mono'])result.push({id,hits:[],score:id===fallback?2:0});
 return result.sort((a,b)=>b.score-a.score||(a.id===fallback?-1:b.id===fallback?1:0));
}
function recommendGenTheme(topic,genre='auto'){
 return themes.find(t=>t.id===rankGenThemes(topic,genre)[0].id)||themes[0];
}
// Keep the genre's coordinated geometry while choosing a content-specific
// palette. No randomization between preview, generation and saved project.
function publicThemeChoices(topic,genre='auto'){
 const rank=rankGenThemes(topic,genre)[0].id;
 const familiesByTopic={forest:'system-atlas',ocean:'system-atlas',history:'system-journal',editorial:'system-journal',tech:'system-studio',future:'system-studio',science:'system-academic',business:'system-brief',state:'system-academic',education:'system-academic',minimal:'system-journal',mono:'system-journal'};
 const family=({research:'system-academic',report:'system-brief',learning:'system-academic',product:'system-brief',tutorial:'system-studio',creative:'system-journal',story:'system-journal'})[genre]||familiesByTopic[rank]||'system-journal';
 const preferred={
  'system-journal':{history:'sepia',editorial:'gallery',tech:'ink',science:'ink',state:'ink'},
  'system-studio':{tech:'cyan',future:'space',editorial:'violet'},
  'system-academic':{science:'paper',state:'law',education:'classroom',tech:'slate',future:'slate',business:'slate'},
  'system-brief':{business:'economy',state:'navy',tech:'navy',editorial:'wine'},
  'system-atlas':{forest:'botany',ocean:'sea',history:'sand'}
 };
 const suffix=preferred[family]?.[rank],primary=suffix?family+'-'+suffix:family;
 const eligible=themes.filter(t=>t.family===family&&contrast(t.bg,t.fg)>=4.5&&contrast(t.bg,t.ac)>=4.5);
 return [...new Set([primary,family,...eligible.map(t=>t.id)])].map(id=>eligible.find(t=>t.id===id)).filter(Boolean);
}
function recommendPublicTheme(topic,genre='auto'){
 return publicThemeChoices(topic,genre)[0]||recommendGenTheme(topic,genre);
}
window.publicThemeChoices=publicThemeChoices;
function generatedTheme(){const chosen=$('genTheme').value,genre=['rules','summary'].includes($('genmode').value)?'auto':$('genGenre').value;
 const base=chosen==='auto-topic'?(document.body.classList.contains('public-studio')&&['browser','hosted'].includes($('genmode').value)?recommendPublicTheme(resolveTopic(),genre):recommendGenTheme(resolveTopic(),genre)):[...themes,...(window.brandThemes?.()||[])].find(t=>t.id===chosen)||project.theme;
 const art=$('genArt').value==='auto'?(genre==='research'||genre==='report'?'minimal':genre==='creative'||genre==='product'?'bold':'editorial'):$('genArt').value;
 const t=validTheme({...base,art}),mode=$('genGradient').value;if(mode==='inherit')return t;if(mode==='solid')return validTheme({...t,gradient:'solid'});for(const strength of [.18,.12,.06]){const next=validTheme({...t,gradient:mode,gradientEnd:mix(t.bg,t.ac,strength)});if(themeContrast(next,next.fg)>=4.5&&themeContrast(next,next.ac)>=4.5)return next}return validTheme({...t,gradient:'solid'})}
function fillGenThemes(){const select=$('genTheme'),previous=select.value;select.replaceChildren(new Option('Текущий дизайн','current'),new Option('Автоподбор по теме и жанру','auto-topic'));for(const t of [...themes,...(window.brandThemes?.()||[])])select.add(new Option(t.name,t.id));if([...select.options].some(o=>o.value===previous))select.value=previous;updateGenTheme()}
function updateGenTheme(){const t=generatedTheme(),e=$('genThemePreview'),reason=$('genThemeReason'),genre=['rules','summary'].includes($('genmode').value)?'auto':$('genGenre').value;
 const ranked=rankGenThemes(resolveTopic(),genre),auto=$('genTheme').value==='auto-topic';
 reason.textContent=auto?(String(t.family).startsWith('system-')?'Рекомендованный дизайн: ':'Рекомендованная палитра: ')+t.name+(ranked[0].hits.length?' · признаки темы: '+ranked[0].hits.slice(0,5).join(', '):' · подбор по жанру или нейтральная палитра')+'. Локальная эвристика, не оценка художественного качества.':'';
 let suggestions=$('genThemeSuggestions');if(!suggestions){suggestions=E('div','actions');suggestions.id='genThemeSuggestions';reason.after(suggestions)}
 suggestions.replaceChildren();if(auto){const system=String(t.family).startsWith('system-'),ids=system?publicThemeChoices(resolveTopic(),genre).filter(v=>v.id!==t.id).slice(0,3).map(v=>v.id):[...new Set([ranked[0].id,...ranked.filter(x=>x.score>0).map(x=>x.id),'minimal','editorial','mono'])].slice(0,3);for(const id of ids){const theme=themes.find(v=>v.id===id);if(!theme||id===t.id)continue;const b=E('button','','Вариант: '+theme.name);b.type='button';b.onclick=()=>{$('genTheme').value=id;$('genTheme').dispatchEvent(new Event('change',{bubbles:true}))};suggestions.append(b)}}e.style.background=t.bg;e.style.color=t.fg;e.style.borderLeft='6px solid '+t.ac;e.style.fontFamily=t.font;e.textContent=resolveTopic()||'Заголовок презентации';e.style.borderLeft=t.art==='minimal'?'1px solid '+t.ac:'6px solid '+t.ac;e.style.background=t.art==='bold'?t.ac:themeBackground(t);e.style.color=t.art==='bold'?(contrast(t.ac,'#ffffff')>=4.5?'#ffffff':'#000000'):t.fg;$('genGradientStatus').textContent=['horizontal','vertical'].includes($('genGradient').value)&&!hasGradient(t)?'Градиент отключён: недостаточный контраст исходной палитры.':hasGradient(t)?'Градиент будет использован для фона.':'Однотонный фон.'}
$('genTheme').onchange=()=>{const t=window.brandThemes?.().find(x=>x.id===$('genTheme').value);if(t){$('genArt').value=t.art;$('genGradient').value='inherit'}updateGenTheme()};$('genArt').onchange=updateGenTheme;$('genGradient').onchange=updateGenTheme;$('topic').addEventListener('input',updateGenTheme);$('material').addEventListener('input',updateGenTheme);$('genGenre').addEventListener('change',updateGenTheme);$('genmode').addEventListener('change',updateGenTheme);
// Offline outline: parse document structure, not arbitrary line fragments.
function cleanMaterialLine(value){return value.replace(/^\s{0,3}#{1,6}\s+/,'').replace(/\*\*([^*]+)\*\*/g,'$1').replace(/__([^_]+)__/g,'$1').replace(/`([^`]+)`/g,'$1').replace(/^\s*(?:[-*+]\s+|>\s*)/,'').trim()}
function materialMetadata(txt){return /^(?:ключевые слова|keywords|аннотация|abstract|удк|doi|список литературы|литература|библиография|references)(?:\s*[:：]|\s*$)/iu.test(txt)}
// Conservative document parsing: preserve abbreviations and explicit structured rows.
function materialHeading(row,txt){
 const label=txt.replace(/^(?:\d+(?:\.\d+)*\.?\s+|[IVX]+\.\s+)/u,'');
 const known=/^(?:введение|заключение|выводы|результаты(?: исследования)?|методология|материалы и методы|методы(?: исследования)?|обсуждение|список литературы|литература|библиография|references|bibliography|аннотация|abstract|ключевые слова|keywords|introduction|background|methods|materials and methods|methodology|results|discussion|conclusions?|limitations)$/iu;
 const explicit=/^\s{0,3}#{1,6}\s+/.test(row)||(/^\s*\*\*[^*]+\*\*\s*$/.test(row)&&txt.length<100);
 const numbered=/^\d+(?:\.\d+)+\.?\s+\p{L}/u.test(txt)&&txt.length<=100&&!/[.!?;:]$/u.test(txt);
 return {heading:explicit||known.test(label)||numbered,skip:/^(?:аннотация|abstract|ключевые слова|keywords|список литературы|литература|библиография|references|bibliography)$/iu.test(label)};
}
function materialSentenceParts(txt,allowNarrative=false){
 // A labelled field is one logical row, not a series of independent claims.
 if(/^[\p{L}][\p{L}\p{N}\s()/–-]{0,40}[:：]\s*\S/u.test(txt)&&!(allowNarrative&&/^(?:учебные данные|исходные данные|условные данные|результаты|(?:три|четыре|пять|\d+) этапа?)\s*[:：]/iu.test(txt)))return [txt];
 const out=[];let start=0;
 for(const hit of txt.matchAll(/[.!?]\s+(?=[\p{Lu}«“])/gu)){
  const end=hit.index+1,prefix=txt.slice(start,end),tail=txt.slice(hit.index+hit[0].length);
  // A currency abbreviation can also terminate a sentence when the following
  // clause explicitly starts a new independent measurement.
  const metricBoundary=allowNarrative&&/\d[\d\s.,]*(?:тыс\.|млн\.?|млрд\.?|трлн\.?)?\s*руб\.$/iu.test(prefix)&&/^(?:Срок|Бюджет|Объём|Объем|Выпуск|Выручка|Прибыль|Затраты|Инвестиции|Стоимость|Потребление|Спрос|Цена|Расходы|Доходы)(?=\s|[:：])/u.test(tail)&&/\d/u.test(tail.split(/[.!?]/u)[0]);
  if(!metricBoundary&&hit[0][0]==='.'&&(/(?:^|[^\p{L}\p{N}])(?:г|гг|руб|тыс|млн|млрд|трлн|стр|рис|табл|им|см|др|ред|т|п|и|е|д|с|ст|проф|акад|доц|канд|докт|fig|etc|vs|e\.g|i\.e|no|pp|p)\.$/iu.test(prefix)||/(?:^|[^\p{L}])\p{Lu}\.$/u.test(prefix)))continue;
  const part=prefix.trim();if(part)out.push(part);start=hit.index+hit[0].length;
 }
 const rest=txt.slice(start).trim();if(rest)out.push(rest);
 if(!allowNarrative)return out;
 // Split only explicit parallel numeric entries. Keep the punctuation and qualifiers
 // in the original excerpts; never break an ordinary semicolon-linked argument.
 return out.flatMap(part=>{
  const rows=part.match(/[^;]+(?:;|$)/gu)?.map(x=>x.trim()).filter(Boolean)||[];
  return rows.length>1&&rows.every(row=>/[\p{L}][\s\S]*?\s[–—]\s*[+-]?\d/u.test(row)&&row.length>=12)?rows:[part];
 });
}
function meaningfulMaterialPart(part){return part.length>=12||/[:：|→]/u.test(part)||(/[\p{L}%‰]/u.test(part)&&/\d/u.test(part))}
// Rank source excerpts, not generated claims. Never treat a high score as factual proof.
function excerptPriority(g,topic){
 const stop=new Set('это как для при или над под что где все его она они наш ваш был были есть быть через между также исследование доклад статья анализ материал'.split(' '));
 const tokens=v=>new Set((v.toLocaleLowerCase('ru').replace(/ё/g,'е').match(/[\p{L}]+/gu)||[]).filter(w=>w.length>=4&&!stop.has(w)));
 const query=tokens(topic+' '+g.heading),text=g.items.map(x=>x.text).join('\n'),words=tokens(text);
 let hits=0;for(const w of query)if(words.has(w))hits++;
 const cues=(text.match(/(?:^|\s)(?:установлено|выявлено|показано|получено|составил[аио]?|снизил(?:ся|ась|ось|ись)|увеличил(?:ся|ась|ось|ись)|приводит|обусловлен[оаы]?|заключается|необходимо|ограничен[оаы]?)(?=\s|[.,:;!?]|$)/giu)||[]).length;
 const boiler=g.items.filter(x=>/^(?:в данной статье|в настоящей статье|в данном разделе|далее рассматривается|в рамках данной работы)(?=\s|[.,:;!?]|$)/iu.test(x.text)).length;
 const role=/^(?:\d+(?:\.\d+)*\.?\s+)?(?:результаты|выводы|заключение|conclusions?|results)(?:\s|$)/iu.test(g.heading)?3:0;
 return Math.min(hits,6)*2+Math.min(cues,3)*3+role-boiler*3;
}
function excerptDisplay(text){
 if(text.length<=325)return text;
 const limit=240,cut=text.lastIndexOf(' ',limit);return text.slice(0,cut>=100?cut:limit)+'… [полный фрагмент в заметках]';
}
// An offline outline describes what the user needs to add, never invented facts.
function offlineOutlineSections(topic){
 const t=String(topic||'').toLocaleLowerCase('ru').replace(/ё/g,'е');
 const variants=[
  [/сказк|повествован|приключени|рассказ|сюжет|истори[яию]\s+(?:о|об)\s/u,[
   ['Завязка','Представить героя, обстановку и его цель'],
   ['Испытание','Придумать препятствие и показать его значение для героя'],
   ['Поворот сюжета','Продумать действия героя, помощь и последствия выбора'],
   ['Развязка','Завершить историю и показать, что изменилось']]],
  [/^как\s|инструкци|руководство|пошагов|настройк/u,[
   ['Цель и подготовка','Указать ожидаемый результат, необходимые материалы и условия'],
   ['Порядок действий','Разбить процесс на последовательные шаги и добавить пример'],
   ['Проверка результата','Описать способ проверки и типичные ошибки'],
   ['Практическая памятка','Собрать основные действия и меры предосторожности']]],
  [/выставк|арт.проект|творческ|концепци[яию]\s+(?:праздник|спектакл|инсталляци)/u,[
   ['Замысел','Раскрыть центральную идею и предполагаемую аудиторию'],
   ['Визуальный язык','Подобрать композицию, материалы, цвет и настроение'],
   ['Опыт посетителя','Продумать маршрут, взаимодействие и интерактивные объекты'],
   ['Реализация','Добавить требования к пространству и следующий этап проекта']]],
  [/^введение в\s|обучени|урок|учебн|основы\s|^что такое\s/u,[
   ['Цель обучения','Сформулировать, что слушатель должен понять'],
   ['Ключевые понятия','Добавить определения и связи между ними'],
   ['Разбор примера','Подготовить учебный пример и объяснить ход решения'],
   ['Самопроверка','Добавить контрольный вопрос и краткое обобщение']]],
  [/эксперимент|исследован|научн[а-я]*\s+доклад/u,[
   ['Исследовательский вопрос','Уточнить проблему, цель и гипотезу'],
   ['Методика','Добавить описание выборки, процедуры и измерений'],
   ['Результаты','Вставить проверенные результаты и их ограничения'],
   ['Интерпретация','Сформулировать обоснованные выводы и указать источники']]],
  [/приложени|продукт|сервис|услуг/u,[
   ['Потребность','Уточнить проблему и целевую аудиторию'],
   ['Возможности','Описать предполагаемые функции и сценарии применения'],
   ['Пользовательский путь','Добавить пример взаимодействия и макет решения'],
   ['Следующие шаги','Указать ограничения, проверку концепции и план развития']]],
 ];
 return variants.find(([pattern])=>pattern.test(t))?.[1]||[['Введение','Уточнить актуальность темы и цель выступления'],['Основные понятия','Добавить определения и ключевые вопросы'],['Анализ','Добавить подтверждённые данные, аргументы и примеры'],['Выводы','Сформулировать результаты и указать источники']];
}
// Only split explicit short enumerations with a recognizable context label.
function explicitMaterialList(text){
 const m=text.match(/^([^:：\n]{3,76})[:：]\s+(.+)$/u);
 if(!m||!/^(?:проект|концепция|условн[а-я]*|вымышленн[а-я]*|функции|возможности|перечень|состав|компоненты|этапы)(?=\s|$)/iu.test(m[1]))return null;
 const context=m[1].trim(),list=m[2].replace(/\.$/u,'');
 if(/[\d;:：!?()[\]«»]/u.test(list)||/[.!?]/u.test(list)||/(?:^|\s)(?:не|нет|без|кроме|исключая|либо|или|но|если|однако)(?=\s|,|$)/iu.test(list))return null;
 const items=list.split(/,\s+/u).map(v=>v.trim());
 if(items.length<3||items.length>12||items.some(v=>! /^[\p{L}][\p{L}\s–-]{3,69}$/u.test(v)||v.split(/\s+/u).length>6)||new Set(items.map(v=>v.toLocaleLowerCase('ru'))).size!==items.length)return null;
 return {context,items};
}
function extractiveDeck(topic,material,max,{distribute=false}={}){
 const deck=[{...blank(),layout:'title',heading:cleanMaterialLine(topic),kicker:material?'ДОКЛАД':'ПЛАН ВЫСТУПЛЕНИЯ',body:''}];
 if(!material){for(const [heading,body] of offlineOutlineSections(topic).slice(0,max-1))deck.push({...blank(),heading,body,kicker:'Заготовка · без фактов'});return {deck,total:0,used:0,requested:max,actual:deck.length,shortfall:Math.max(0,max-deck.length),outlineOnly:true}}
 const sections=[];let section={heading:'',items:[]},source='Материал пользователя',location='',skip=false,duplicates=0,total=0;let seenExcerpts=new Set();
 function flush(){if(section.items.length)sections.push(section);section={heading:'',items:[]};seenExcerpts=new Set()}
 const same=(a,b)=>a.toLocaleLowerCase('ru').replace(/[^\p{L}\p{N}]+/gu,'')===b.toLocaleLowerCase('ru').replace(/[^\p{L}\p{N}]+/gu,'');
 for(const row of lines(material)){
  const marker=row.match(/^\[(Источник|Страница|Лист)\s*:?\s+([^\]\n]+)\]$/u);if(marker){if(marker[1]==='Источник'){flush();source=marker[2];location='';skip=false}else location=marker[1]+' '+marker[2];continue}
  if(/^\s*(?:[-*_]\s*){3,}$/.test(row))continue;
  const txt=cleanMaterialLine(row);if(!txt||same(txt,topic))continue;
  if(/^(?:ключевые слова|keywords|аннотация|abstract|удк|doi)\s*[:：]/iu.test(txt))continue;
  const h=materialHeading(row,txt);
  if(h.heading){flush();skip=h.skip;section.heading=txt;continue}
  if(skip)continue;
  const listing=distribute?explicitMaterialList(txt):null;
  for(const sentence of listing?listing.items:materialSentenceParts(txt,distribute)){
   if(!listing&&!meaningfulMaterialPart(sentence))continue;
   const attribution=[source,location].filter(Boolean).join(' · '),key=JSON.stringify([attribution,listing?.context||'',sentence.replace(/\s+/gu,' ').trim()]);total++;
   if(seenExcerpts.has(key)){duplicates++;continue}seenExcerpts.add(key);
   if((listing?txt:sentence).length+attribution.length+2>10000)throw Error('Один фрагмент превышает объём заметок. Разделите его в исходном материале.');
   const text=excerptDisplay(sentence);section.items.push({text,source:attribution,document:source,...(text!==sentence?{full:sentence}:{}),...(listing?{context:listing.context,original:txt}:{})});
  }
 }
 flush();if(!sections.length)throw Error('Не найден содержательный текст. Вставьте основной раздел статьи.');
 const groups=[];for(const [sectionId,sec] of sections.entries()){let items=[];function push(){if(items.length){groups.push({heading:sec.heading,items,sectionId});items=[]}}for(const f of sec.items){if(items.length&&(items.length>=3||f.full||f.context||items.some(x=>x.full||x.context)||items[0].source!==f.source||items.map(x=>x.text).join('\n').length+1+f.text.length>325))push();items.push(f)}push()}
 // Prefer informative excerpts within sections, then fill unused capacity. Keep source order.
 const cap=Math.max(1,max-1),scores=new Map(groups.map((g,i)=>[g,{score:excerptPriority(g,topic),i}]));
 const rank=(a,b)=>scores.get(b).score-scores.get(a).score||scores.get(a).i-scores.get(b).i;
 const best=new Map();for(const g of groups){const prev=best.get(g.sectionId);if(!prev||rank(g,prev)<0)best.set(g.sectionId,g)}
 let chosen=groups;
 if(groups.length>cap){
  const representatives=[...best.values()].sort(rank);
  // First reserve one representative per document, then per section.
  // Never let many sections from a single document crowd out a second source.
  const docs=new Map();
  for(const g of representatives){const doc=g.items[0].document;if(!docs.has(doc))docs.set(doc,g)}
  const first=[...docs.values()].sort(rank).slice(0,cap),used=new Set(first);
  chosen=first.slice();
  for(const g of [...representatives,...groups.slice().sort(rank)]){
   if(chosen.length>=cap)break;
   if(!used.has(g)){chosen.push(g);used.add(g)}
  }
  chosen.sort((a,b)=>scores.get(a).i-scores.get(b).i)
 }
 // Expand compact groups up to the number of independent source excerpts available.
 // A shortfall must reflect a shortage of evidence, not an arbitrary grouping rule.
 if(distribute&&chosen.length<cap){
  chosen=chosen.slice();
  while(chosen.length<cap){
   const candidates=chosen.map((g,i)=>({i,length:g.items.length,size:g.items.reduce((n,x)=>n+x.text.length,0)})).filter(x=>x.length>1).sort((a,b)=>b.length-a.length||b.size-a.size||a.i-b.i);
   if(!candidates.length)break;
   const i=candidates[0].i,g=chosen[i],cut=Math.ceil(g.items.length/2);
   chosen.splice(i,1,{...g,items:g.items.slice(0,cut)},{...g,items:g.items.slice(cut)});
  }
 }
 const seen=new Map();let used=0;for(const g of chosen){const original=g.items[0].text.replace(/[.!?;:]$/u,'');
 let excerpt=original.split(/\s+/).slice(0,7).join(' ');
 if(distribute){
  // Use an intact short statement, or a literal label before a separator.
  // Never synthesize a conclusion unsupported by the original.
  const label=original.match(/^([^:：–—]{3,48})\s*(?::|：|\s[–—]\s)/u)?.[1]?.trim();
  if(label&&label.length>=3&&!/^(?:учебные|исходные|условные) данные$/iu.test(label))excerpt=label;
  else if(original.length<=88)excerpt=original;
  else{const stop=original.lastIndexOf(' ',82);excerpt=original.slice(0,stop>=25?stop:82)+'…'}
  excerpt=excerpt.replace(/^\p{Ll}/u,c=>c.toLocaleUpperCase('ru'));
 }
 const title=(g.heading||excerpt).slice(0,100);const n=(seen.get(title)||0)+1;seen.set(title,n);deck.push({...blank(),heading:n>1?title+' · '+n:title,kicker:g.items[0].context||'',body:g.items.map(x=>x.text).join('\n'),notes:g.items.map(x=>x.source+': '+(x.original||x.full||x.text)).join('\n'),source:[...new Set(g.items.map(x=>x.source))].join('; ').slice(0,160)});used+=g.items.length}
 const selectedItems=new Set(chosen.flatMap(g=>g.items)),coverage=new Map(),omitted=[];
 for(const sec of sections)for(const item of sec.items){
  if(!coverage.has(item.document))coverage.set(item.document,{document:item.document,total:0,used:0});
  const c=coverage.get(item.document);c.total++;if(selectedItems.has(item))c.used++;else omitted.push({section:sec.heading,source:item.source,text:item.original||item.full||item.text});
 }
 return {deck,total,used,duplicates,documentCoverage:[...coverage.values()],omitted,shortened:chosen.reduce((n,g)=>n+g.items.filter(x=>x.full).length,0),sectionsTotal:sections.length,sectionsUsed:new Set(chosen.map(g=>g.sectionId)).size,requested:max,actual:deck.length,shortfall:Math.max(0,max-deck.length)};
}
// Optional full-deck proof before replacing the current project.
// Work on an isolated draft. Reordering and manual corrections never change the live project.
function proofDraftOperation(deck,action){
 const slides=deck.slides,index=action.index;
 if(!Number.isInteger(index)||index<0||index>=slides.length)return null;
 const next=slides.slice(),s=slides[index];
 if(action.type==='move'){
  const to=action.to;if(!Number.isInteger(to)||to<0||to>=slides.length||to===index)return null;
  next.splice(index,1);next.splice(to,0,s);
 }else if(action.type==='remove'){
  if(slides.length<=1)return null;next.splice(index,1);
 }else if(action.type==='text'){
  const target=action.target,value=action.value;
  if(!target||typeof value!=='string')return null;
  const revised=window.revisedSlide?.(s,target,value);
  if(!revised)return null;next[index]=revised;
 }else return null;
 return {...deck,slides:next};
}
window.proofDraftOperation=proofDraftOperation;
function previewGeneratedDeck(deck,report,{editable=true}={}){
 return new Promise(resolve=>{
 const before=JSON.stringify(project),d=E('dialog');let draft=validate(deck),quality=null,page=0,done=false,history=[];const initial=JSON.stringify(draft);
 d.id='generatedProof';d.style.cssText='width:min(1100px,96vw);max-height:92vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:18px';d.setAttribute('aria-labelledby','generatedProofTitle');
 const heading=E('h2','','Предпросмотр новой презентации');heading.id='generatedProofTitle';
 const info=E('p','muted',report),grid=E('div'),tools=E('div','actions'),prev=E('button','','Назад'),next=E('button','','Далее'),status=E('span'),cancel=E('button','','Отмена'),apply=E('button','primary','Заменить проект'),undo=E('button','','Отменить правку черновика'),reset=E('button','','Восстановить черновик');
 const feedback=E('p','muted',editable?'Изменения здесь относятся только к новому черновику. Действующий проект не меняется.':'Предпросмотр без редактирования. Действующий проект не меняется.');
 feedback.id='generatedProofFeedback';feedback.setAttribute('role','status');
 grid.id='generatedProofGrid';grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(240px,100%),1fr));gap:12px;margin:12px 0';status.setAttribute('role','status');
 apply.id='generatedProofApply';cancel.id='generatedProofCancel';prev.id='generatedProofPrev';next.id='generatedProofNext';undo.id='generatedProofUndo';reset.id='generatedProofReset';
 for(const b of [prev,next,cancel,apply,undo,reset])b.type='button';
 tools.append(prev,next,status);if(editable)tools.append(undo,reset);tools.append(cancel,apply);d.append(heading,info,feedback,tools,grid);document.body.append(d);
 const filter=E('input'),filterLabel=E('label'),qualityStatus=E('p','muted'),reportBtn=E('button','','Скачать отчёт');
 filter.type='checkbox';filter.id='generatedProofFlagged';filter.style.width='auto';filterLabel.style.cssText='display:flex;align-items:center;gap:6px';filterLabel.append(filter,document.createTextNode('Только с замечаниями'));
 qualityStatus.id='generatedProofQuality';qualityStatus.setAttribute('role','status');
 reportBtn.type='button';reportBtn.id='generatedProofReport';reportBtn.onclick=()=>{if(quality)download(JSON.stringify(quality,null,2),'application/json;charset=utf-8','presentation-quality.json')};
 tools.insertBefore(filterLabel,status);tools.insertBefore(reportBtn,cancel);d.insertBefore(qualityStatus,grid);
 function measure(){
  try{quality=window.presentationQualityReport?.(draft)||null}catch(e){quality=null;feedback.textContent='Не удалось проверить макет: '+e.message}
  filter.disabled=reportBtn.disabled=!quality;if(!quality)filter.checked=false;
  qualityStatus.textContent=quality?'Проверка макета: '+quality.flagged+' из '+quality.total+' слайдов с замечаниями. Факты требуют отдельной проверки.':'Проверка макета недоступна.';
  undo.disabled=!history.length;reset.disabled=JSON.stringify(draft)===initial;
 }
 function operate(action){
  if(!editable)return;
  const proposal=proofDraftOperation(draft,action);if(!proposal){feedback.textContent='Правка недоступна: проверьте текст, ограничения и выбранный слайд.';return}
  history.push(draft);if(history.length>25)history.shift();draft=proposal;
  feedback.textContent='Черновик изменён. Текущий проект не затронут; первоначальный отчёт ИИ относится к исходному черновику.';
  measure();render();
 }
 function render(){
  const indices=draft.slides.map((_,i)=>i).filter(i=>!filter.checked||quality?.slides[i]?.warnings.length);
  page=Math.max(0,Math.min(page,Math.ceil(indices.length/8)-1));
  const start=page*8,end=Math.min(indices.length,start+8);grid.replaceChildren();
  for(const i of indices.slice(start,end)){
   const s=draft.slides[i],card=E('div','designPreviewCard'),warnings=quality?.slides[i]?.warnings||[];
   card.dataset.proofIndex=String(i);const art=renderSlide({...s,theme:s.theme||draft.theme},-1),number=art.querySelector('.foot span:last-child');if(number)number.textContent=String(i+1).padStart(2,'0');
   card.append(E('strong','',String(i+1)+'. '+s.heading),art);
   if(quality)card.append(E('p',warnings.length?'warn':'muted',warnings.length?warnings.join('; '):'Автоматических замечаний к макету нет'));
   if(editable){const actions=E('div','actions'),up=E('button','','Выше'),down=E('button','','Ниже'),remove=E('button','','Исключить');
   for(const b of [up,down,remove])b.type='button';
   up.disabled=i===0;down.disabled=i===draft.slides.length-1;remove.disabled=draft.slides.length===1;
   up.setAttribute('aria-label','Переместить выше слайд '+(i+1));down.setAttribute('aria-label','Переместить ниже слайд '+(i+1));remove.setAttribute('aria-label','Исключить слайд '+(i+1));
   up.onclick=()=>operate({type:'move',index:i,to:i-1});down.onclick=()=>operate({type:'move',index:i,to:i+1});remove.onclick=()=>{if(confirm('Исключить слайд '+(i+1)+' из черновика?'))operate({type:'remove',index:i})};
   actions.append(up,down,remove);card.append(actions);
   const edit=E('details'),selector=E('select'),input=E('textarea'),save=E('button','','Сохранить текст в черновике'),targets=[];
   edit.append(E('summary','','Уточнить текст'));selector.setAttribute('aria-label','Текстовое поле слайда '+(i+1));input.setAttribute('aria-label','Новый текст слайда '+(i+1));input.rows=4;save.type='button';
   if(s.layout==='free'){
    for(const [j,o] of (s.elements||[]).entries()){const target=window.revisionTarget?.(s,null,j);if(target){targets.push(target);selector.add(new Option((j+1)+'. '+o.text.slice(0,65),String(targets.length-1)))}}
   }else for(const [key,label] of [['heading','Заголовок'],['body','Основной текст']]){const target=window.revisionTarget?.(s,key);if(target){targets.push(target);selector.add(new Option(label,String(targets.length-1)))}}
   function selectTarget(){const target=targets[Number(selector.value)];input.value=target?.original||'';input.maxLength=target?.limit||1}
   selector.onchange=selectTarget;save.onclick=()=>operate({type:'text',index:i,target:targets[Number(selector.value)],value:input.value});selectTarget();
   if(targets.length)edit.append(selector,input,save);else edit.append(E('p','muted','Нет доступных однозначно редактируемых полей.'));
   card.append(edit);}
   const details=E('details'),text=E('div');text.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px';
   const content=s.layout==='free'?(s.elements||[]).filter(o=>o.kind==='text'&&!o.hidden&&(o.opacity??100)>0).map(o=>o.text).join('\n'):s.body;
   text.textContent=['Видимый текст: '+(content||'—'),'Исходный тезис: '+(s.body||'—'),'Источник: '+(s.source||'Не указан'),'Заметки: '+(s.notes||'—')].join('\n\n');
   details.append(E('summary','','Текст, источник, заметки'),text);card.append(details);grid.append(card)
  }
  if(!indices.length)grid.append(E('p','muted','Нет слайдов с замечаниями.'));
  status.textContent=indices.length?(start+1)+'–'+end+' из '+indices.length:'0 из 0';prev.disabled=!start;next.disabled=end===indices.length;
 }
 function finish(ok){
  if(done)return;done=true;d.close();d.remove();
  if(ok&&JSON.stringify(project)!==before){notice('Проект изменился. Создайте презентацию заново.');ok=false}
  resolve(ok?draft:null);
 }
 undo.onclick=()=>{if(history.length){draft=history.pop();feedback.textContent='Последняя правка черновика отменена.';measure();render()}};
 reset.onclick=()=>{if(confirm('Восстановить первоначальный черновик?')){draft=validate(JSON.parse(initial));history=[];page=0;feedback.textContent='Первоначальный черновик восстановлен.';measure();render()}};
 filter.onchange=()=>{page=0;render()};prev.onclick=()=>{page--;render()};next.onclick=()=>{page++;render()};cancel.onclick=()=>finish(false);apply.onclick=()=>finish(true);d.addEventListener('cancel',e=>{e.preventDefault();finish(false)});measure();render();d.showModal();
 });
}
// Check the full project and creation settings at asynchronous boundaries,
// not on every preview paint. Closing/reopening creation invalidates a run.
function createGenerationCommitGuard(readState,isOpen){
 const initial=readState();
 return ()=>isOpen()&&readState()===initial;
}
function commitPrepared(prepared,msg){
 const current=createGenerationCommitGuard(()=>JSON.stringify([project,window.presentationGenerationSession?.()??null,window.presentationGenerationSettings?.()??null]),()=>!$('gen').hidden);
 const reject=()=>{notice('Проект или настройки изменились. Создайте презентацию заново.');return false};
 const apply=(deck,extra='')=>{
  if(!current())return reject();
  const report=[msg,prepared.report,extra].filter(Boolean).join('\n');
  const commit=(finalDeck=deck)=>{
   if(!current())return reject();
   const edited=JSON.stringify(finalDeck)!==JSON.stringify(deck);
   window.lastGeneratedProofEdited=edited;project=finalDeck;selected=0;$('gen').hidden=true;changed();
   if($('notice').textContent==='Сохранено в браузере')notice(report+(edited?'\nЧерновик отредактирован перед применением. Отчёт генерации относится к первоначальному результату.':''));
   return true;
  };
  if($('genProof').checked)return previewGeneratedDeck(deck,report).then(result=>result?commit(result):false);
  return confirm(report+'\n\nЗаменить текущий проект новой презентацией?')?commit():false;
 };
 if($('creationImages').value==='none')return apply(prepared.deck);
 return window.reviewCreationImages(prepared.deck,prepared.imageCandidates).then(r=>r?apply(r.deck,r.report):false);
}
function commitGenerated(raw,max,msg,enabled=$('autoFinish').checked){return commitPrepared(window.finishNewDeck(raw,max,enabled,{rhythm:$('genRhythm').value,templateLayouts:window.PresentationTemplateGeometry?.generationLayouts?.()||[]}),msg)}
$('make').onclick=async()=>{if(window.creationImagesBusy)return;const material=$('material').value.trim(),topic=resolveTopic(),max=Number($('count').value);try{
 if($('genmode').value==='summary'){if(!topic){$('genmsg').textContent='Введите тему или вставьте статью.';return}const r=extractiveDeck(topic,material,max,{distribute:true});const coverage=material?r.documentCoverage.map(c=>c.document+': '+c.used+'/'+c.total).join('; '):'';const msg=material?`Структурный конспект: ${r.used} из ${r.total} фрагментов, охвачено разделов ${r.sectionsUsed} из ${r.sectionsTotal}. Повторов в одном разделе и источнике исключено: ${r.duplicates}. Документы: ${coverage}. Не вошло уникальных фрагментов: ${r.omitted.length}. Длинных фрагментов перенесено в заметки: ${r.shortened}. ${r.shortfall?'Собрано '+r.actual+' из '+r.requested+' слайдов: недостаточно самостоятельных фрагментов для заполнения без повторов. ':''}Отбор по теме и текстовым признакам результатов. Служебные строки исключены. Это выборка, не смысловое резюме ИИ.`:'Без локальной модели будет создан только план для заполнения, не готовый доклад.';await commitGenerated({theme:generatedTheme(),slides:r.deck},max,msg);return}
 if(!topic||!material){$('genmsg').textContent='Введите тему и материал.';return}const chunks=chunkText(material),groups=[];let g=[];for(const c of chunks){if(g.length&&(g.length>=4||g.join('\n').length+c.length>340)){groups.push(g);g=[]}g.push(c)}if(g.length)groups.push(g);if(groups.length+1>max){$('genmsg').textContent=`Материалу требуется ${groups.length+1} слайдов. Выберите больше слайдов или сократите текст. Ничего не отброшено.`;return}
 await commitGenerated({theme:generatedTheme(),slides:[{...blank(),layout:'title',heading:topic,kicker:'Презентация по материалам пользователя'},...groups.map((g,i)=>({...blank(),heading:'Часть '+(i+1),kicker:topic.slice(0,100),body:g.join('\n'),notes:g.join('\n')}))]},max,'Презентация собрана из исходного материала.');
 }catch(e){$('genmsg').textContent=e.message}};
document.addEventListener('keydown',e=>{if(!e.defaultPrevented&&$('show').hidden&&!$('gen').hidden&&e.key==='Escape'&&!document.querySelector('dialog[open]')){e.preventDefault();$('cancelgen').click()}});$('pdf').onclick=()=>{$('printdeck').replaceChildren(...project.slides.map(renderSlide));window.print()};
const col=h=>h.slice(1).toUpperCase();
// Read dimensions only from a valid PNG header or bounded JPEG segments.
function imageDimensions(data,cache){
 if(cache?.has(data))return cache.get(data);
 let result=null;
 try{
  const [type,encoded]=String(data).split(',');
  if(type==='data:image/png;base64'||type==='data:image/jpeg;base64'){
   const raw=atob(type==='data:image/png;base64'?encoded.slice(0,32):encoded);
   const byte=i=>raw.charCodeAt(i),u16=i=>byte(i)*256+byte(i+1),u32=i=>u16(i)*65536+u16(i+2);
   let iw=0,ih=0;
   if(type==='data:image/png;base64'){
    if(raw.length>=24&&[137,80,78,71,13,10,26,10].every((v,i)=>byte(i)===v)&&u32(8)===13&&raw.slice(12,16)==='IHDR'){iw=u32(16);ih=u32(20)}
   }else if(byte(0)===255&&byte(1)===216){
    let i=2;
    while(i+1<raw.length){
     if(byte(i++)!==255)break;
     while(i<raw.length&&byte(i)===255)i++;
     const marker=byte(i++);
     if(marker===0xda||marker===0xd9||marker===0||!Number.isFinite(marker))break;
     if(marker===1||marker>=0xd0&&marker<=0xd7)continue;
     if(i+2>raw.length)break;
     const len=u16(i);if(len<2||i+len>raw.length)break;
     if([0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf].includes(marker)){
      if(len>=8){ih=u16(i+3);iw=u16(i+5)}break;
     }
     i+=len;
    }
   }
   if(Number.isSafeInteger(iw)&&Number.isSafeInteger(ih)&&iw>0&&ih>0&&iw<=100000&&ih<=100000)result={iw,ih};
  }
 }catch{/* Invalid base64 or missing header. */}
 if(cache)cache.set(data,result);
 return result;
}
function imageFit(data,x,y,w,h,cache){
 const size=imageDimensions(data,cache);
 if(!size){
  if(cache)throw Error('Не удалось определить размеры изображения. Замените повреждённую фотографию перед экспортом.');
  return {x,y,w,h};
 }
 const {iw,ih}=size,k=Math.min(w/iw,h/ih),nw=iw*k,nh=ih*k;
 return {x:x+(w-nw)/2,y:y+(h-nh)/2,w:nw,h:nh};
}

// Explicit font sizes make export safer in viewers that ignore OOXML autofit.
let exportMeasureContext=null;
function exportTextFit(value,w,h,preferred,font,bold=false,effects={}){
 const ctx=exportMeasureContext||(exportMeasureContext=document.createElement('canvas').getContext('2d')),v=String(value).replace(/\r\n?/g,'\n').replace(/\t/g,'    ');
 if(!ctx||!Number.isFinite(w)||!Number.isFinite(h)||w<=0||h<=0)return {size:8,fits:false};
 const lineFactor=Math.max(1.3,Number(effects.lineSpacing??115)/100*1.12);
 const tracking=Math.max(0,Number(effects.letterSpacing)||0)*96/72,width=w*96*.88;
 for(let pt=Math.min(64,Math.max(8,Math.floor(preferred)));pt>=8;pt--){
  const maxRows=Math.floor(h*72*.90/(pt*lineFactor));
  if(maxRows<1)continue;
  ctx.font=(effects.italic?'italic ':'')+(bold?'bold ':'')+(pt*96/72)+'px '+JSON.stringify(font);
  const measure=text=>ctx.measureText(text).width+(tracking?Math.max(0,[...text].length-1)*tracking:0);
  let rows=0,failed=false;
  paragraphs: for(const paragraph of v.split('\n')){
   let line='';if(++rows>maxRows){failed=true;break}
   for(const token of paragraph.match(/\s+|\S+/gu)||[]){
    const trial=line+token;
    if(measure(trial)<=width){line=trial;continue}
    if(line){if(++rows>maxRows){failed=true;break paragraphs}line=''}
    if(measure(token)<=width){line=token;continue}
    // An unbreakable word may wrap, but an individual glyph must still fit.
    for(const ch of token){
     if(measure(ch)>width){failed=true;break paragraphs}
     if(line&&measure(line+ch)>width){if(++rows>maxRows){failed=true;break paragraphs}line=''}
     line+=ch;
    }
   }
  }
  if(!failed)return {size:pt,fits:true};
 }
 return {size:8,fits:false};
}
function exportTextSize(value,w,h,preferred,font,bold=false,effects={}){return exportTextFit(value,w,h,preferred,font,bold,effects).size}

// Fallback for ordinary text in the automatic finishing pipeline: editable editorial cards.
window.editorialCandidate=(s,t,variant=0)=>{
 if(s.layout!=='body'||s.image||s.elements?.length||!s.heading.trim())return null;
 const rows=lines(s.body);if(!rows.length||rows.length>3||s.body.length>325||rows.some(v=>v.includes('|')||v==='---'))return null;
 const a=[],fg=t.fg,tint=mix(t.bg,t.ac,.12),ink=contrast(tint,fg)>=4.5?fg:contrast(tint,'#172033')>=4.5?'#172033':'#ffffff',accent=contrast(t.bg,t.ac)>=4.5?t.ac:fg;
 const on=contrast(accent,'#ffffff')>=4.5?'#ffffff':'#000000';
 const rect=(x,y,w,h,color)=>a.push({kind:'rect',x,y,w,h,color});
 let valid=true;const tx=(text,x,y,w,h,preferred,bold,color,min=18)=>{const font=exportTextSize(text,w*13.333333/100,h*7.5/100,preferred,t.font,bold);if(font<min)valid=false;a.push({kind:'text',text,x,y,w,h,font,bold,color})};
 if(s.kicker)tx(s.kicker,6,3,88,7,13,false,fg,10);
 tx(s.heading,6,11,88,17,36,true,fg,22);
 const top=33,bottom=87,step=(bottom-top)/rows.length;
 if(t.art==='minimal'){
  if(variant===1){rows.forEach((v,i)=>{const y=top+i*step;rect(6,y,88,.45,accent);tx(v,8,y+2,84,step-4,rows.length===1?36:27,rows.length===1,fg)})}
  else if(variant===2){rect(6,top,1,54,accent);rows.forEach((v,i)=>tx(v,11,top+i*step+1,83,step-3,rows.length===1?36:27,rows.length===1,fg))}
  else if(variant===3&&rows.length>1){const w=(88-(rows.length-1)*4)/rows.length;rows.forEach((v,i)=>{const x=6+i*(w+4);rect(x,top,w,.7,accent);tx(v,x,top+5,w,47,26,false,fg)})}
  else rows.forEach((v,i)=>{const y=top+i*step,h=step-2;rect(6,y+3,5,5,accent);tx(v,15,y+2,79,h-4,rows.length===1?34:27,rows.length===1,fg)})
 }
 else if(t.art==='bold'){
  if(variant===1){rows.forEach((v,i)=>{const y=top+i*step,h=step-2;rect(6,y,88,h,i%2===0?accent:tint);tx(v,10,y+1,80,h-2,rows.length===1?36:27,rows.length===1,i%2===0?on:ink)})}
  else if(variant===2&&rows.length>1){const w=(88-(rows.length-1)*3)/rows.length;rows.forEach((v,i)=>{const x=6+i*(w+3);rect(x,top,w,54,accent);tx(v,x+3,top+4,w-6,46,26,false,on)})}
  else if(variant===3){rect(6,top,6,54,accent);rect(15,top,79,54,tint);rows.forEach((v,i)=>tx(v,19,top+i*step+1,71,step-3,rows.length===1?36:27,rows.length===1,ink))}
  else {rect(6,top,88,54,accent);rows.forEach((v,i)=>{const y=top+i*step,h=step-2;tx(v,11,y+2,78,h-4,rows.length===1?36:28,i===0,on)})}
 }
 else if(rows.length===1){
  if(variant===5){rect(6,33,18,54,tint);rect(10,38,10,9,accent);rect(10,52,10,2,accent);rect(10,59,10,22,accent);tx(rows[0],29,36,65,47,37,true,fg,21)}
  else if(variant===6){rect(6,33,88,3,accent);rect(6,39,88,43,tint);tx(rows[0],10,43,80,35,37,true,ink,21);rect(6,85,33,2,accent)}
  else if(variant===3){rect(67,30,27,57,tint);rect(73,36,15,20,accent);rect(73,61,15,2,accent);rect(73,67,15,14,accent);tx(rows[0],6,36,57,46,37,true,fg,21)}
  else if(variant===4){rect(6,top,88,1.3,accent);rect(6,85,88,1.3,accent);tx(rows[0],8,39,84,38,39,true,fg,22)}
  else if(variant===1){rect(6,top,5,54,accent);tx(rows[0],15,top+3,79,48,38,true,fg,22)}
  else if(variant===2){rect(6,top,88,54,tint);rect(6,top,88,5,accent);tx(rows[0],11,top+10,78,39,36,true,ink,20)}
  else{rect(6,top,88,54,accent);tx(rows[0],11,top+5,78,44,36,true,on,20)}
 }
 else if(variant===8){const w=(88-(rows.length-1)*3)/rows.length;rows.forEach((v,i)=>{const x=6+i*(w+3);rect(x,33,w,54,tint);rect(x+3,37,w-6,1,accent);tx(v,x+3,42,w-6,39,27,false,ink)})}
 else if(variant===9){rows.forEach((v,i)=>{const y=top+i*step,h=step-2;rect(6,y+1,88,h,tint);rect(6,y+1,1.5,h,accent);tx(v,11,y+2,79,h-2,27,false,ink)})}
 else if(variant===6){const h=54/rows.length;rect(6,top,1,54,accent);rows.forEach((v,i)=>{const y=top+i*h;rect(9,y+3,4,4,accent);tx(v,17,y+1,77,h-3,27,false,fg);if(i<rows.length-1)rect(17,y+h-1,77,.35,tint)})}
 else if(variant===7){const h=54/rows.length;rect(67,top,27,54,tint);rect(73,top+7,15,19,accent);rect(73,top+31,15,2,accent);rect(73,top+37,15,10,accent);rows.forEach((v,i)=>tx(v,6,top+i*h+1,56,h-2,26,i===0,fg))}
 else if(variant===3){rows.forEach((v,i)=>{const y=top+i*step,h=step-2;rect(6,y,13,h,accent);tx(String(i+1).padStart(2,'0'),8,y+1,9,h-2,26,true,on,16);rect(22,y,72,h,tint);tx(v,25,y+1,66,h-2,27,false,ink)})}
 else if(variant===4){const w=rows.length===2?43:48;rect(6,top,85-w,54,tint);tx(rows[0],10,top+4,77-w,46,29,true,ink);const n=rows.length-1,hh=54/n;rows.slice(1).forEach((v,i)=>{const x=94-w,y=top+i*hh;rect(x,y,w,hh-2,accent);tx(v,x+4,y+2,w-8,hh-6,25,false,on)})}
 else if(variant===5){rows.forEach((v,i)=>{const y=top+i*step,h=step-2,fill=i%2===0?tint:accent;rect(6,y,88,h,fill);tx(v,10,y+1,80,h-2,28,false,i%2===0?ink:on)})}
 else if(variant===0){const w=(88-(rows.length-1)*3)/rows.length;rows.forEach((v,i)=>{const x=6+i*(w+3);rect(x,top,w,54,tint);rect(x,top,w,5,accent);tx(v,x+3,top+9,w-6,40,28,false,ink)})}
 else if(variant===1){rows.forEach((v,i)=>{const y=top+i*step,h=step-2;rect(6,y,5,h,accent);tx(v,15,y+1,79,h-2,28,false,fg)})}
 else {const w=rows.length===2?43:48;rect(6,top,w,54,accent);tx(rows[0],10,top+4,w-8,46,29,true,on);const n=rows.length-1,hh=54/n;rows.slice(1).forEach((v,i)=>{const x=6+w+3,y=top+i*hh;rect(x,y,91-x,hh-2,tint);tx(v,x+3,y+2,85-x,hh-6,25,false,ink)})}
 if(s.source)tx(s.source,6,91,88,6,11,false,fg,8);
 return valid?{...s,layout:'free',elements:validElements(a)}:null;
};
function exportFontWarning(text,actual,preferred,role='body'){
 if(!String(text??'').trim())return '';
 const floor=role==='footer'?8:role==='label'?10:role==='heading'?20:16;
 if(actual<floor)return 'Мелкий текст при экспорте ('+actual+' pt, '+roleName(role)+')';
 if(actual<preferred*.7&&preferred-actual>=4)return 'Сильное уменьшение шрифта при экспорте ('+preferred+' → '+actual+' pt, '+roleName(role)+')';
 return '';
 function roleName(r){return {footer:'нижняя подпись',label:'метка',heading:'заголовок',body:'основной текст'}[r]||'текст'}
}
// Optional diagnostics follow the actual native export decisions.
function makePptx(diagnostics=[]){const ppt=new PptxGenJS();ppt.layout='LAYOUT_WIDE';ppt.author='Presentation AI';ppt.subject='Автономная студия презентаций';ppt.title=project.slides[0].heading;const backgrounds=new Map(),pictureSizes=new Map();for(const [i,s] of project.slides.entries()){const t=themeOf(s);const base={fontFace:t.font,color:col(t.fg),margin:0,breakLine:false};const accent=col(t.ac);const p=ppt.addSlide();const warn=message=>{if(message&&!diagnostics.some(r=>r.slide===i+1&&r.message===message))diagnostics.push({slide:i+1,message})};if(hasGradient(t)){const key=[t.bg,t.gradientEnd,t.gradient].join('|');if(!backgrounds.has(key))backgrounds.set(key,gradientPng(t));p.background={data:backgrounds.get(key)}}else p.background={color:col(t.bg)};const text=(v,x,y,w,h,opt={})=>{
 const preferred=Math.round((opt.fontSize||18)*validSize(s.size)/100),fitted=exportTextFit(v,w,h,preferred,t.font,!!opt.bold,opt),actual=fitted.size;
 if(String(v).trim()&&!fitted.fits)warn('Текст может не поместиться даже при 8 pt. Разделите или сократите блок.');
 const role=y>=7?'footer':(v===s.heading?'heading':v===s.kicker?'label':'body');
 warn(exportFontWarning(v,actual,preferred,role));
 p.addText(String(v),{...base,x,y,w,h,fit:'shrink',valign:'mid',...opt,fontSize:actual});
 };const rect=(x,y,w,h,fill,line)=>p.addShape(ppt.ShapeType.rect,{x,y,w,h,fill:fill?{color:fill}:{color:col(t.bg),transparency:100},line:line?{color:line,width:1}:{color:fill||col(t.bg),transparency:100}});if(t.style==='frame')rect(.16,.16,13.01,7.18,null,accent);if(t.style==='stripe')rect(0,0,.24,7.5,accent);if(s.layout==='free'){exportFree(p,ppt,s,t,warn,pictureSizes);if(s.notes)p.addNotes(s.notes);continue}let y;if(s.layout==='title'){text(s.kicker,.69,.65,11.9,.36,{fontSize:12,color:accent,bold:true});text(s.heading,.69,1.35,11.85,2.95,{fontSize:48,bold:true,valign:'mid'});rect(.69,4.52,1.25,.075,accent);y=4.83;}else{if(s.kicker)text(s.kicker,.69,.48,11.9,.38,{fontSize:12,color:accent,bold:true});text(s.heading,.69,.94,11.85,1.12,{fontSize:32,bold:true});rect(.69,2.17,.9,.07,accent);y=2.43;}
const fallback=layoutFallbackReason(s);if(fallback){warn(fallback);text(s.body,.69,y,11.7,Math.max(.6,6.65-y),{fontSize:20,valign:'top'});}else if(s.layout==='body'){const l=lines(s.body).slice(0,8);const h=Math.min(1.35,(6.72-y)/Math.max(1,l.length)),gap=Math.min(.13,h*.12);l.forEach((v,j)=>{p.addShape(ppt.ShapeType.ellipse,{x:.73,y:y+j*h+.20,w:.10,h:.10,fill:{color:accent},line:{color:accent}});text(v,.98,y+j*h,11.5,h-gap,{fontSize:l.length<=3?24:20,valign:'top'})})}else if(s.layout==='metrics'||s.layout==='process'){const arr=pairs(s.body).slice(0,4),w=(11.9-(Math.max(1,arr.length)-1)*.18)/Math.max(1,arr.length);arr.forEach(([a,b],j)=>{const x=.69+j*(w+.18);rect(x,y+.28,w,2.4,null,accent);text(a,x+.18,y+.48,w-.36,.68,{fontSize:26,bold:true,color:accent});text(b,x+.18,y+1.23,w-.36,1.12,{fontSize:16,valign:'top'})})}else if(s.layout==='comparison'){comparisonData(s.body).forEach(([a,b],j)=>{const x=.69+j*6.08;rect(x,y+.12,5.84,Math.max(.5,6.65-y-.12),null,accent);text(a,x+.2,y+.3,5.44,.55,{fontSize:23,bold:true,color:accent});text(b,x+.2,y+1,5.44,Math.max(.5,5.5-y),{fontSize:18,valign:'top'})})}else if(s.layout==='chart'){exportBarChart(p,ppt,s,t,y)}else if(s.layout==='image'){const right=s.imageSide==='right';if(s.image)p.addImage({data:s.image,altText:s.imageAlt||'Иллюстрация',...imageFit(s.image,right?5.5:.69,y+.15,7.0,Math.max(.5,6.73-y-.15),pictureSizes)});text(s.body,right?.69:7.95,y+.18,4.55,Math.max(.5,6.6-y),{fontSize:19,valign:'top'});}else{text(s.body,.69,y,11.7,Math.max(.6,6.65-y),{fontSize:s.layout==='quote'?31:22,bold:s.layout==='quote',valign:'top'})}text(s.source,.69,7.02,11,.22,{fontSize:9});text(String(i+1).padStart(2,'0'),12,7.02,.58,.22,{fontSize:10,align:'right'});if(s.notes)p.addNotes(s.notes)}return ppt}
$('pptx').onclick=async()=>{const b=$('pptx');b.disabled=true;notice('Формирование PowerPoint…');try{if(typeof PptxGenJS==='undefined')throw Error('Отсутствует локальная библиотека экспорта');const diagnostics=[],snapshot=JSON.stringify(project),ppt=makePptx(diagnostics);
 if(diagnostics.length){
  const summary=diagnostics.slice(0,10).map(r=>'Слайд '+r.slide+': '+r.message).join('\n');
  if(!confirm('Проверка формирования PowerPoint: '+diagnostics.length+' замечаний.\n'+summary+(diagnostics.length>10?'\nПоказаны первые 10 замечаний.':'')+'\n\nПродолжить экспорт?')){notice('Экспорт отменён. Уточните размеры текстовых блоков.');return}
 }
 if(JSON.stringify(project)!==snapshot){notice('Проект изменился. Повторите экспорт.');return}
 await ppt.writeFile({fileName:filename()+'.pptx'});notice('PowerPoint сформирован')}catch(e){notice('Ошибка экспорта: '+e.message);console.error(e)}finally{b.disabled=false}};
window.addEventListener('resize',warnings);
