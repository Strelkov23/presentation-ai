'use strict';
const libraryKey='presentation-ai-library-v3', templateKey='presentation-ai-themes-v3';
function storedArray(key){try{const arr=JSON.parse(localStorage.getItem(key)||'[]');return Array.isArray(arr)?arr:[]}catch{return []}}
function writeArray(key,data){try{localStorage.setItem(key,JSON.stringify(data));return true}catch{return false}}
// Compare with the last loaded copy before modifying the archive. A broken
// archive must never be treated as an empty writable library.
function createLibraryStore(read,write){
 let baseline=null,known=false,items=[],status='unavailable';
 function reload(){
  try{
   const raw=read(),next=raw===null?[]:JSON.parse(raw);
   if(!Array.isArray(next)||next.length>50||next.some(x=>!x||typeof x.name!=='string'||typeof x.id!=='string'||!x.id||!x.project||typeof x.project!=='object'||Array.isArray(x.project))||new Set(next.map(x=>x.id)).size!==next.length){
    known=false;status='invalid';return false;
   }
   items=next;baseline=raw;known=true;status='ready';return true;
  }catch(e){known=false;status=e instanceof SyntaxError?'invalid':'unavailable';return false}
 }
 function save(next){
  if(!known)return false;
  try{
   if(read()!==baseline){known=false;status='conflict';return false}
   const value=JSON.stringify(next);write(value);baseline=value;items=next;status='saved';return true;
  }catch(e){status='unavailable';return false}
 }
 reload();
 return {reload,save,get items(){return items},get status(){return status}};
}
const libraryStore=createLibraryStore(()=>localStorage.getItem(libraryKey),v=>localStorage.setItem(libraryKey,v));
let library=libraryStore.items;
let customThemes=storedArray(templateKey).filter(t=>t&&typeof t.id==='string'&&t.id.startsWith('own-')).slice(0,100).map(t=>({...validTheme(t),family:'own'}));
function uniqueId(){return Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,10)}
const ownOption=E('option','','Мои шаблоны');ownOption.value='own';$('family').append(ownOption);
function syncCustom(){for(let i=themes.length-1;i>=0;i--)if(themes[i].family==='own')themes.splice(i,1);themes.push(...customThemes);themePanel()}
$('saveTheme').onclick=()=>{const name=prompt('Название вашего дизайна',activeTheme().name||'Мой дизайн')?.trim();if(!name)return;if(customThemes.length>=100){notice('Достигнут лимит 100 собственных шаблонов');return}const t={...validTheme(activeTheme()),id:'own-'+uniqueId(),name:name.slice(0,80),family:'own'};const next=[...customThemes,t];if(!writeArray(templateKey,next)){notice('Не удалось сохранить шаблон: хранилище недоступно или заполнено');return}customThemes=next;$('family').value='own';$('themeSearch').value='';syncCustom();applyTheme(t);notice('Собственный дизайн сохранён')};
$('deleteTheme').onclick=()=>{const t=activeTheme();if(!customThemes.some(x=>x.id===t.id)){notice('Сначала примените собственный шаблон');return}if(!confirm('Удалить дизайн из библиотеки? Оформление существующих слайдов сохранится.'))return;const next=customThemes.filter(x=>x.id!==t.id);if(!writeArray(templateKey,next)){notice('Не удалось удалить шаблон');return}customThemes=next;syncCustom();notice('Дизайн удалён из библиотеки')};
function libMsg(t){$('libraryMessage').textContent=t}
function libraryFailure(){return libraryStore.status==='conflict'?'Библиотека изменилась в другой вкладке. Закройте и снова откройте «Мои проекты».':libraryStore.status==='invalid'?'Сохранённая библиотека повреждена. Она защищена от перезаписи.':'Хранилище браузера заполнено или недоступно. Скачайте проект JSON.'}
function renderLibrary(){const list=$('libraryList');list.replaceChildren();if(!library.length)list.append(E('p','muted','Пока нет сохранённых копий.'));for(const item of [...library].reverse()){const row=E('div','libraryentry');row.append(E('strong','',item.name));const open=E('button','','Открыть'),remove=E('button','danger','Удалить'),exportBtn=E('button','','JSON');open.onclick=()=>{try{const next=validate(item.project);if(!confirm('Открыть сохранённую копию? Текущий черновик будет заменён.'))return;project=next;selected=0;$('libraryDialog').hidden=true;changed();notice('Открыта копия: '+item.name)}catch(e){libMsg('Не удалось открыть: '+e.message)}};remove.onclick=()=>{if(!confirm('Удалить сохранённую копию?'))return;const next=library.filter(x=>x.id!==item.id);if(!libraryStore.save(next)){libMsg(libraryFailure());return}library=next;renderLibrary();libMsg('Копия удалена')};exportBtn.onclick=()=>{try{download(JSON.stringify(validate(item.project),null,2),'application/json',item.name.replace(/[\\/:*?"<>|\x00-\x1f]/g,'_')+'.json')}catch(e){libMsg(e.message)}};row.append(open,exportBtn,remove);list.append(row)}}
$('library').onclick=()=>{$('projectName').value=(project.slides[0].heading||'Презентация').slice(0,80);const loaded=libraryStore.reload();library=libraryStore.items;libMsg(loaded?'':libraryFailure());renderLibrary();$('libraryDialog').hidden=false};$('closeLibrary').onclick=()=>$('libraryDialog').hidden=true;
$('archive').onclick=()=>{const name=$('projectName').value.trim();if(!name){libMsg('Введите название');return}const existing=library.find(x=>x.name===name);if(existing&&!confirm('Заменить сохранённую копию с таким названием?'))return;if(!existing&&library.length>=50){libMsg('Достигнут лимит 50 копий');return}const item={id:existing?.id||uniqueId(),name,project:validate(project),updated:new Date().toISOString()};const next=[...library.filter(x=>x.id!==item.id),item];if(!libraryStore.save(next)){libMsg(libraryFailure());return}library=next;renderLibrary();libMsg('Копия сохранена')};
document.addEventListener('keydown',e=>{if(e.key==='Escape')$('libraryDialog').hidden=true;if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'&&$('show').hidden){e.preventDefault();$('save').click()}});
syncCustom();

// Brand kits are separate from personal palette presets and never leave the browser.
(()=>{
 const key='presentation-ai-brand-kits-v1',limit=30;
 function parseKit(raw){
  if(!raw||typeof raw.name!=='string'||!raw.name.trim()||raw.name.length>80||!raw.theme||typeof raw.theme!=='object')throw Error('Некорректный фирменный стиль');
  const t=raw.theme;if(!['bg','fg','ac'].every(k=>hex(t[k]))||!fonts.includes(t.font)||!['classic','frame','stripe'].includes(t.style)||!['editorial','minimal','bold'].includes(t.art)||t.gradient!==undefined&&(!['horizontal','vertical'].includes(t.gradient)||!hex(t.gradientEnd)))throw Error('Некорректные цвета, шрифт или композиция');
  if (raw.logo !== undefined && (!validImage(raw.logo) || raw.logo.length > 160000)) throw Error('Некорректное изображение логотипа');
  return {name:raw.name.trim(),theme:validTheme(t),...(raw.logo ? {logo:raw.logo} : {})};
 }
 let kits=[];for(const raw of storedArray(key).slice(0,limit)){try{if(typeof raw.id==='string'&&/^brand-[a-z0-9-]{1,23}$/.test(raw.id)&&!kits.some(k=>k.id===raw.id)){const k=parseKit(raw);kits.push({...k,id:raw.id})}}catch{}}
 window.brandThemes=()=>kits.map(k=>({...k.theme,id:k.id,name:'Фирменный стиль · '+k.name,family:'brand'}));
 const open=E('button','','Брендбук');open.id='brandOpen';open.type='button';open.style.cssText='width:100%;margin-bottom:10px';$('smartDesign').after(open);
 const d=E('dialog');d.id='brandDialog';d.setAttribute('aria-labelledby','brandTitle');d.style.cssText='width:min(650px,94vw);max-height:90vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:18px';
 d.innerHTML='<h2 id="brandTitle">Брендбук</h2><p class="muted">Фирменные палитры, шрифты и композиции для повторного использования. Хранятся только в этом браузере; для переноса скачайте JSON.</p><label for="brandSelect">Сохранённые стили</label><select id="brandSelect"></select><div class="actions" style="margin:8px 0"><button type="button" id="brandCapture">Взять текущий дизайн</button><button type="button" id="brandDelete">Удалить выбранный</button><button type="button" id="brandImport">Импорт JSON</button><input id="brandFile" type="file" accept=".json,application/json" hidden></div><div class="fields"><label>Название<input id="brandName" maxlength="80"></label><div class="colors"><label>Фон<input id="brandBg" type="color"></label><label>Текст<input id="brandFg" type="color"></label><label>Акцент<input id="brandAc" type="color"></label></div><label>Шрифт<select id="brandFont"></select></label><label>Композиция<select id="brandStyle"><option value="classic">Классическая</option><option value="frame">Контур</option><option value="stripe">Боковая полоса</option></select></label><label>Художественное направление<select id="brandArt"><option value="editorial">Редакционное</option><option value="minimal">Минималистичное</option><option value="bold">Контрастное</option></select></label><label>Фон<select id="brandGradient"><option value="solid">Однотонный</option><option value="horizontal">Горизонтальный градиент</option><option value="vertical">Вертикальный градиент</option></select></label><label>Второй цвет<input id="brandEnd" type="color"></label></div><fieldset><legend>Логотип</legend><input type="file" id="brandLogoFile" aria-label="Загрузить логотип" accept="image/png,image/jpeg,image/webp"><div class="actions"><button id="brandLogoRemove" type="button">Убрать логотип</button><button id="brandLogoInsert" type="button">Вставить на свободный слайд</button><button id="brandCover" type="button">Создать фирменную обложку</button></div></fieldset><div id="brandPreview" style="margin:12px 0;padding:16px;border:1px solid var(--line);border-radius:8px"><img id="brandLogoPreview" alt="Логотип" hidden style="max-height:44px;max-width:110px;object-fit:contain;margin-right:12px"><strong style="font-size:24px">Заголовок доклада</strong><p style="margin-bottom:0">Пример основного текста</p></div><p id="brandContrast" class="muted" role="status"></p><p id="brandStatus" role="status"></p><div class="actions"><button id="brandSave" type="button">Сохранить стиль</button><button id="brandExport" type="button">Скачать JSON</button><button id="brandApply" type="button">Применить к презентации</button><button id="brandGenerate" class="primary" type="button">Использовать в генераторе</button><button id="brandClose" type="button">Закрыть</button></div>';
 document.body.append(d);for(const f of fonts)$('brandFont').add(new Option(f,f));
 let editing='';const status=v=>$('brandStatus').textContent=v;
 let logo='', logoRevision=0;
 function setLogo(value) {
  logoRevision++;
  logo=value;
  const image=$('brandLogoPreview');
  image.hidden=!logo;
  if (logo) image.src=logo; else image.removeAttribute('src');
  $('brandLogoRemove').disabled=!logo;
  $('brandLogoInsert').disabled=!logo || slide().layout!=='free' || slide().elements.length>=40;
  $('brandCover').disabled=!logo || project.slides.length>=100;
 }
 $('brandLogoRemove').onclick=()=>setLogo('');
 $('brandLogoFile').onchange=async()=>{
  const input=$('brandLogoFile'), file=input.files[0], revision=++logoRevision;
  input.value='';
  if (!file) return;
  try {
   const result=await encodeLocalPhoto(file, 480, 160000);
   if (d.open && revision===logoRevision) setLogo(result.data);
  } catch (error) { if (revision===logoRevision) status(error.message); }
 };
 function logoElement(name) {
  return {kind:'photo',image:logo,alt:'Логотип · '+name,x:73,y:8,w:20,h:15};
 }
 $('brandLogoInsert').onclick=()=>run(()=>{
  if (!logo || slide().layout!=='free' || slide().elements.length>=40) return;
  const item=validElements([logoElement($('brandName').value.trim())])[0];
  slide().elements.push(item);
  elementIndex=slide().elements.length-1;
  d.close();changed();
 });
 $('brandCover').onclick=()=>run(()=>{
  if (!logo || project.slides.length>=100) return;
  const kit=read(), t=kit.theme;
  if (!good(t)) throw Error('Исправьте контраст перед созданием обложки.');
  const heading='Название доклада';
  const elements=validElements([
   logoElement(kit.name),
   {kind:'text',text:kit.name,x:7,y:8,w:60,h:14,font:21,color:t.ac,bold:true},
   {kind:'text',text:heading,x:7,y:32,w:86,h:28,font:46,color:t.fg,bold:true},
   {kind:'rect',x:7,y:66,w:12,h:5,color:t.ac},
   {kind:'text',text:'Автор и организация',x:7,y:77,w:84,h:12,font:21,color:t.fg}
  ]);
  project.slides.splice(++selected,0,{...blank(),layout:'free',heading,theme:t,elements});
  d.close();changed();
 });
 function formTheme(){return validTheme({bg:$('brandBg').value,fg:$('brandFg').value,ac:$('brandAc').value,font:$('brandFont').value,style:$('brandStyle').value,art:$('brandArt').value,gradient:$('brandGradient').value,gradientEnd:$('brandEnd').value})}
 function good(t){return themeContrast(t,t.fg)>=4.5&&themeContrast(t,t.ac)>=4.5}
 function preview(){const t=formTheme(),p=$('brandPreview');p.style.background=themeBackground(t);p.style.color=t.fg;p.style.fontFamily=t.font;p.style.borderLeft='6px solid '+t.ac;$('brandEnd').disabled=!hasGradient(t);$('brandContrast').textContent=good(t)?'Контраст текста и акцента достаточен по 9 пробам.':'Недостаточный контраст текста или акцента. Измените цвета перед применением.';$('brandApply').disabled=$('brandGenerate').disabled=!good(t)}
 function fill(k){setLogo(k.logo||'');const t=validTheme(k.theme);$('brandName').value=k.name;for(const [id,value] of Object.entries({brandBg:t.bg,brandFg:t.fg,brandAc:t.ac,brandFont:t.font,brandStyle:t.style,brandArt:t.art,brandGradient:t.gradient||'solid',brandEnd:t.gradientEnd||mix(t.bg,t.ac,.12)}))$(id).value=value;preview()}
 function list(){const s=$('brandSelect');s.replaceChildren(new Option('Новый стиль',''));for(const k of kits)s.add(new Option(k.name,k.id));s.value=editing;$('brandDelete').disabled=!editing}
 function capture(){editing='';list();fill({name:'Мой фирменный стиль',theme:activeTheme()});status('')}
 function read(){return parseKit({name:$('brandName').value.trim(),theme:formTheme(),...(logo ? {logo} : {})})}
 function save(){const k=read();if(!editing&&kits.length>=limit)throw Error('Максимум 30 фирменных стилей');const id=editing||'brand-'+uniqueId();const next=[...kits.filter(x=>x.id!==id),{...k,id}];if(!writeArray(key,next))throw Error('Хранилище недоступно. Скачайте стиль в JSON.');kits=next;editing=id;list();status('Фирменный стиль сохранён.');return id}
 function run(fn){try{fn()}catch(e){status(e.message)}}
 open.onclick=()=>{capture();d.showModal()};$('brandClose').onclick=()=>d.close();$('brandCapture').onclick=capture;
 $('brandSelect').onchange=()=>{editing=$('brandSelect').value;const k=kits.find(x=>x.id===editing);if(k){fill(k);list();status('')}else capture()};
 for(const id of ['brandBg','brandFg','brandAc','brandFont','brandStyle','brandArt','brandGradient','brandEnd'])$(id).addEventListener('input',preview);
 $('brandSave').onclick=()=>run(save);
 $('brandDelete').onclick=()=>run(()=>{if(!editing||!confirm('Удалить стиль из брендбука? Существующие презентации не изменятся.'))return;const next=kits.filter(x=>x.id!==editing);if(!writeArray(key,next))throw Error('Не удалось удалить стиль');kits=next;capture();status('Стиль удалён')});
 $('brandExport').onclick=()=>run(()=>{const k=read();download(JSON.stringify({format:'presentation-ai-brand',version:1,...k},null,2),'application/json',k.name.replace(/[\\/:*?"<>|\x00-\x1f]/g,'_')+'.brand.json');status('Файл подготовлен')});
 $('brandImport').onclick=()=>$('brandFile').click();$('brandFile').onchange=async()=>{const f=$('brandFile').files[0];$('brandFile').value='';if(!f)return;const revision=++logoRevision;try{if(f.size>200000)throw Error('Файл брендбука слишком большой');const raw=JSON.parse(await f.text());if(raw.format!=='presentation-ai-brand'||raw.version!==1)throw Error('Неподдерживаемый формат брендбука');const k=parseKit(raw);if(k.logo){const image=new Image();image.src=k.logo;await image.decode()}if(!d.open||revision!==logoRevision)return;editing='';list();fill(k);status('Стиль импортирован в форму. Нажмите «Сохранить стиль».')}catch(e){status('Импорт не выполнен: '+e.message)}};
 $('brandApply').onclick=()=>run(()=>{const k=read(),t=k.theme;if(!good(t))throw Error('Исправьте контраст');const inherited=project.slides.filter(s=>!s.theme&&s.layout!=='free'&&!s.elements?.length).length;const protectedCount=project.slides.length-inherited;if(!confirm('Применить к '+inherited+' наследующим слайдам? '+protectedCount+' индивидуальных или свободных слайдов сохранят оформление.'))return;const old=validTheme(project.theme);for(const s of project.slides)if(!s.theme&&(s.layout==='free'||s.elements?.length))s.theme={...old};project.theme=validTheme({...t,id:'brand-active',name:k.name,family:'brand'});d.close();changed();notice('Фирменный стиль применён: '+inherited+' слайдов; защищено '+protectedCount)});
 $('brandGenerate').onclick=()=>run(()=>{if(!good(formTheme()))throw Error('Исправьте контраст');const id=save();d.close();$('generate').click();$('genTheme').value=id;$('genTheme').dispatchEvent(new Event('change'))});
 capture();
})();
