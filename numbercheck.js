'use strict';
(() => {
 const picker = $('numberSlide'), passage = $('numberPassage');
 const result = $('numberResults');
 const marker = /^\s*\[(?:Источник|Страница|Лист)\s*:?\s+[^\]\n]+\]\s*$/u;

 function quantities(line) {
  const numbers = new Map();
  // Keep a sign, decimals, a written percent, and percentage points together.
  const pattern = /(?<![\p{L}\p{N}_])([+−-]?)[ \t\u00a0\u202f]*(\d{1,3}(?:[ \u00a0\u202f]\d{3}(?!\d))+|\d+)([.,]\d+)?(?:[ \t\u00a0\u202f]*(%|п\.[ \t]*п\.|процентн[а-яё]*\s+пункт[а-яё]*|процент(?:а|ов|ы)?(?!\p{L})))?/giu;
  for (const match of line.matchAll(pattern)) {
   const [,sign,integer,fraction='',unit=''] = match;
   const suffix = /пункт|п\./iu.test(unit) ? ' п.п.' : unit ? '%' : '';
   const key = (sign==='-' || sign==='−' ? '-' : '') + integer.replace(/\s/gu,'') + fraction.replace(',','.') + suffix;
   numbers.set(key, match[0].trim());
  }
  return numbers;
 }

 function resetPassage() {
  const slide = project.slides[Number(picker.value)];
  // Only prefill citations explicitly quoted by the generation pipeline.
  const quote = slide.source.match(/^Материал(?: M\d+(?: \([^\n]*\))?| пользователя): «([\s\S]+)»$/u);
  passage.value = quote ? quote[1] : '';
  $('numberSource').textContent = slide.source || 'Источник слайда не указан.';
  result.replaceChildren();
 }

 function open() {
  picker.replaceChildren();
  project.slides.forEach((slide,index)=>picker.add(new Option((index+1)+'. '+slide.heading,index)));
  picker.value=String(selected);
  resetPassage();
 }
 $('audit').addEventListener('click', open);
 picker.onchange=resetPassage;
 passage.oninput=()=>result.replaceChildren();
 $('numberCompare').onclick=()=>{
  result.replaceChildren();
  const slide=project.slides[Number(picker.value)];
  const visible = slide.layout==='free'
   ? slide.elements.filter(e=>e.kind==='text' && !e.hidden && e.opacity!==0 && e.text!==slide.source).map(e=>e.text)
   : [slide.kicker,slide.heading,slide.body];
  const claims = quantities(visible.join('\n'));
  if (!claims.size) { result.textContent='На слайде нет чисел в текстовых объектах.'; return; }
  if (!passage.value.trim()) { result.textContent='Вставьте выдержку из источника.';passage.focus();return; }
  const evidence = new Map();
  for (const line of passage.value.split(/\r?\n/u)) {
   if (marker.test(line)) continue;
   for (const key of quantities(line.replace(/^Строка \d+:\s*/u,'')).keys()) {
    if (!evidence.has(key)) evidence.set(key,line.trim());
   }
  }
  const missing = [...claims.keys()].filter(key=>!evidence.has(key)).length;
  result.append(E('strong','', 'Различных чисел: '+claims.size+' · отсутствуют в выдержке: '+missing));
  for (const [key, label] of claims) {
   const row=E('div','auditrow'), line=evidence.get(key);
   row.append(E('strong','',label+' · '+(line?'есть в выдержке':'отсутствует в выдержке')));
   if (line) row.append(E('div','muted',line));
   result.append(row);
  }
 };
})();
