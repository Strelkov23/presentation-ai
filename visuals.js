'use strict';
(()=>{
const catalog=[['process','Процесс · 3 этапа','процесс этапы алгоритм'],['timeline','Хронология','время история таймлайн'],['compare','Сравнение · 2 колонки','сравнение альтернативы'],['matrix','Матрица 2 × 2','матрица swot анализ'],['hierarchy','Иерархия','структура организация дерево'],['metrics','Панель показателей','kpi статистика показатели'],['cycle','Цикл обратной связи','цикл система обратная связь'],['pyramid','Пирамида приоритетов','пирамида уровни стратегия'],
 ['roadmap','Дорожная карта','проект план сроки контроль', 'business'],
 ['evidence','Тезис и доказательства','наука исследование аргументы источник','research'],
 ['method','Методология исследования','наука выборка метод проверка','research'],
 ['risk','Риски и меры','управление риск профилактика контроль','business'],
 ['lesson','План занятия','образование урок обучение задачи','education'],
 ['glossary','Карта понятий','образование термины определения','education'],
 ['balance','Ресурсы и потребности','экономика баланс ресурсы планирование','business'],
 ['findings','Результаты и ограничения','наука выводы ограничения исследование','research']];
const categories={process:'business',timeline:'education',compare:'business',matrix:'business',hierarchy:'business',metrics:'business',cycle:'research',pyramid:'education'};
const normal=v=>String(v||'').toLocaleLowerCase('ru').replace(/ё/g,'е').trim();
function filteredCatalog(query,category){
 const tokens=normal(query).split(/\s+/u).filter(Boolean);
 return catalog.filter(([id,title,keys,cat])=>(category==='all'||category===(cat||categories[id]))&&tokens.every(q=>normal(title+' '+keys).includes(q)));
}
function build(id,t){const a=[],g=()=>`v-${a.length}-${id}`;const put=(kind,x,y,w,h,color,text='',font=22,bold=false,group='')=>a.push({kind,x,y,w,h,color,text,font,bold,group});const text=(v,x,y,w,h,font=22,bold=false,group='')=>put('text',x,y,w,h,t.fg,v,font,bold,group);const shape=(k,x,y,w,h,color=t.ac,group='')=>put(k,x,y,w,h,color,'',24,false,group);const tint=mix(t.bg,t.ac,.22);const header=catalog.find(c=>c[0]===id)[1];text(header,6,5,88,14,32,true);shape('rect',6,20,16,5);const card=(x,y,w,h,title,detail)=>{const key=g();shape('roundRect',x,y,w,h,tint,key);text(title,x+3,y+3,w-6,9,23,true,key);text(detail,x+3,y+14,w-6,h-17,17,false,key)};
if(id==='process'){for(let i=0;i<3;i++){card(6+i*31,35,25,42,`Этап ${i+1}`,'Описание этапа');if(i<2)shape('rightArrow',32+i*31,51,5,10)}}
if(id==='timeline'){shape('rect',8,48,84,5);for(let i=0;i<4;i++){const x=8+i*23;shape('ellipse',x,43,6,11);text(`Дата ${i+1}`,x,31,20,10,19,true);text('Событие',x,59,20,18,18)}}
if(id==='compare'){card(6,32,42,55,'Вариант A','Критерии и аргументы');card(52,32,42,55,'Вариант B','Критерии и аргументы')}
if(id==='matrix'){for(let i=0;i<4;i++)card(6+i%2*45,28+Math.floor(i/2)*34,43,31,['Сильные стороны','Слабые стороны','Возможности','Риски'][i],'Заполните тезис')}
if(id==='hierarchy'){card(33,28,34,25,'Уровень 1','Руководство');shape('rect',47.5,53,5,10);shape('rect',18,60,64,5);for(let i=0;i<3;i++)card(6+i*31,68,26,26,`Блок ${i+1}`,'Функция')}
if(id==='metrics'){for(let i=0;i<3;i++){const x=6+i*31;card(x,34,27,42,'—','Показатель '+(i+1))}text('Укажите единицы измерения и источник данных',6,82,88,10,17)}
if(id==='cycle'){card(7,35,35,25,'Вход','Данные');card(58,35,35,25,'Выход','Результат');shape('rightArrow',45,42,10,10);card(32,69,36,25,'Оценка','Обратная связь');text('↶',14,68,12,16,36,true);text('↙',75,68,12,16,36,true)}
if(id==='pyramid'){for(let i=0;i<3;i++){const w=30+i*20,x=(100-w)/2;shape('roundRect',x,30+i*19,w,16,tint);text(`Приоритет ${i+1}`,x+3,32+i*19,w-6,12,21,true)}}
// New templates are empty editorial scaffolds, not fabricated facts.
const panel=(x,y,w,h,title,detail,accent=false)=>{
 const key=g(),fill=accent?mix(t.bg,t.ac,.14):tint;
 const fg=contrast(fill,t.fg)>=4.5?t.fg:contrast(fill,'#000000')>=4.5?'#000000':'#ffffff';
 shape('rect',x,y,w,h,fill,key);shape('rect',x,y,1,h,t.ac,key);
 put('text',x+3,y+2,w-6,9,fg,title,22,true,key);
 put('text',x+3,y+12,w-6,h-14,fg,detail,17,false,key);
};
const rule=(x,y,w)=>shape('rect',x,y,w,.5);
if(id==='roadmap'){
 const phases=['Подготовка','Реализация','Проверка','Итог'];
 for(let i=0;i<4;i++){
  const x=6+i*22.5;
  text(phases[i],x,30,20,10,19,true);rule(x,42,20);
  panel(x,47,20,35,'Срок','Результат');
 }
 text('Укажите ответственных и контрольные даты',6,87,88,7,17);
}
if(id==='evidence'){
 panel(6,29,34,56,'Тезис','Сформулируйте утверждение',true);
 panel(44,29,50,25,'Доказательство 1','Данные или цитата');
 panel(44,59,50,26,'Доказательство 2','Данные или цитата');
 text('Источник и условия применимости',6,89,88,7,16);
}
if(id==='method'){
 panel(6,29,42,27,'Объект','Что исследуется');
 panel(52,29,42,27,'Данные','Выборка и источники');
 panel(6,60,42,28,'Метод','Как проводится анализ');
 panel(52,60,42,28,'Проверка','Критерии достоверности');
}
if(id==='risk'){
 text('Риск',6,28,40,9,21,true);text('Мера снижения',52,28,42,9,21,true);
 for(let i=0;i<3;i++){
  const y=40+i*16,key=g();
  shape('rect',6,y,88,13,tint,key);
  put('text',9,y+1,36,11,t.fg,'Опишите риск',18,false,key);
  put('text',53,y+1,37,11,t.fg,'Укажите меру',18,false,key);
  shape('rect',47,y+1,.5,11,t.ac,key);
 }
}
if(id==='lesson'){
 panel(6,29,88,20,'Цель','Ожидаемый результат',true);
 panel(6,54,27,34,'Начало','Введение');
 panel(36,54,28,34,'Практика','Задание');
 panel(67,54,27,34,'Итог','Рефлексия');
}
if(id==='glossary'){
 for(let i=0;i<3;i++){
  const y=29+i*20,key=g();
  shape('rect',6,y,30,16,tint,key);
  put('text',8,y+1,26,14,t.fg,'Понятие '+(i+1),22,true,key);
  put('text',40,y+1,54,14,t.fg,'Дайте определение',20,false,key);
  rule(40,y+16,54);
 }
}
if(id==='balance'){
 panel(6,29,40,48,'Ресурсы','Укажите наличие и единицы');
 panel(54,29,40,48,'Потребности','Укажите спрос и единицы');
 text('Сопоставление · период · источник',6,83,88,9,18,true);
}
if(id==='findings'){
 panel(6,29,88,23,'Основной результат','Сформулируйте подтверждённый вывод',true);
 panel(6,57,42,30,'Ограничения','Границы применимости');
 panel(52,57,42,30,'Дальнейшая работа','Что требует проверки');
}
return validElements(a)}
function preview(elements,t){const holder=E('div','visual-preview');const canvas=renderSlide({...blank(),layout:'free',theme:t,elements},-1);holder.append(canvas);return holder}
function insert(id){if(project.slides.length>=100){notice('Максимум 100 слайдов');return}const t={...themeOf(slide())},entry=catalog.find(c=>c[0]===id);if(!entry)return;project.slides.splice(++selected,0,{...blank(),layout:'free',heading:entry[1],theme:t,elements:build(id,t)});changed();notice('Добавлен новый слайд. Разгруппируйте карточку для редактирования её частей.')}
let lastRender='';
function render(){
 const q=$('visualSearch').value,category=$('visualCategory').value,panel=$('visualCards'),t=themeOf(slide());
 const key=JSON.stringify([normal(q),category,t]);
 if(key===lastRender&&panel.children.length)return;
 lastRender=key;panel.replaceChildren();
 const matches=filteredCatalog(q,category);
 $('visualCount').textContent='Композиции: '+matches.length+' из '+catalog.length;
 for(const [id,title] of matches){
  const b=E('button');b.dataset.visual=id;b.append(preview(build(id,t),t),E('span','',title));b.onclick=()=>insert(id);panel.append(b);
 }
 if(!matches.length)panel.append(E('p','muted','Ничего не найдено'));
}
$('visualCategory').onchange=render;$('visualSearch').oninput=render;
const prior=refresh;refresh=function(...args){prior(...args);render()};render();
})();
