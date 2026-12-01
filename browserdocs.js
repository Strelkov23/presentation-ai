'use strict';
(()=>{
 const LIMIT=20000,XML_LIMIT=4*1024*1024,NS='http://schemas.openxmlformats.org/wordprocessingml/2006/main';
 function distributedDocumentExcerpt(raw,cap){
  if(raw.length<=cap)return raw;
  const gap='\n[Пропуск: часть документа]\n';
  if(cap<900||raw.includes('|')||/^\s*\[(?:Источник|Страница|Лист|Пропуск)[^\]\r\n]*\]\s*$/mu.test(raw))return null;
  const available=cap-2*gap.length,first=Math.floor(available*.42),middle=Math.floor(available*.26),last=available-first-middle;
  // Use whole words at every boundary; do not splice fragments into a false sentence.
  function piece(start,end){
   let a=start,z=end;
   if(a>0&&!/\s/u.test(raw[a-1]||'')&&!/\s/u.test(raw[a]||'')){
    const next=raw.slice(a,z).search(/\s/u);if(next<0)return '';a+=next+1;
   }
   if(z<raw.length&&!/\s/u.test(raw[z-1]||'')&&!/\s/u.test(raw[z]||'')){
    const cut=raw.slice(a,z).search(/\s+\S*$/u);if(cut<0)return '';z=a+cut;
   }
   return raw.slice(a,z).trim().replace(/^[\uDC00-\uDFFF]|[\uD800-\uDBFF]$/gu,'');
  }
  const midpoint=Math.floor((raw.length-middle)/2);
  const chunks=[piece(0,first),piece(midpoint,midpoint+middle),piece(raw.length-last,raw.length)];
  if(chunks.some(v=>v.length<30))return null;
  const result=chunks.join(gap);
  return result.length<=cap?result:null;
 }
 window.distributedDocumentExcerpt=distributedDocumentExcerpt;
 function collect(){
  let value='',truncated=false;
  return {add(line){
   const text=String(line||'').trim();if(!text)return;
   const joined=(value?'\n':'')+text;
   if(value.length+joined.length>LIMIT)truncated=true;
   value+=(joined.slice(0,Math.max(0,LIMIT-value.length)));
  },full(){return value.length>=LIMIT},result(warnings=[]){if(!value.trim())throw Error('Не найден читаемый текст.');return {text:value,warnings:[...warnings,...(truncated?['Выдержка ограничена 20 000 символами.']:[])]}}};
 }
 function wordXml(xml){
  const doc=new DOMParser().parseFromString(xml,'application/xml');
  if(doc.querySelector('parsererror')||doc.doctype)throw Error('Некорректный XML документа Word.');
  const body=doc.getElementsByTagNameNS(NS,'body')[0];if(!body)throw Error('Документ Word не содержит основного текста.');
  const output=collect(),prose=[],paragraph=p=>Array.from(p.getElementsByTagNameNS(NS,'t')).map(e=>e.textContent).join('');
  for(const node of body.children){
   if(node.localName==='p'){const value=paragraph(node);output.add(value);prose.push(value)}
   if(node.localName==='tbl')for(const row of node.getElementsByTagNameNS(NS,'tr')){
    const value=Array.from(row.children).filter(e=>e.localName==='tc').map(c=>Array.from(c.getElementsByTagNameNS(NS,'p')).map(paragraph).join(' ')).join(' | ');output.add(value);prose.push(value);
   }
  }
  const sampled=distributedDocumentExcerpt(prose.filter(v=>v.trim()).join('\n'),LIMIT);
  if(sampled&&sampled.includes('[Пропуск: часть документа]'))return {text:sampled,warnings:['Текст Word сокращён: сохранены начало, середина и конец. Пропуски отмечены; выдержка не заменяет полный документ.']};
  return output.result(output.full()?['Текст Word ограничен 20 000 символами.']:[]);
 }
 async function zipText(zip,entry){
  if(!zip.file(entry))throw Error('В архиве отсутствует основной XML документа.');
  return new Promise((resolve,reject)=>{
   const stream=zip.file(entry).internalStream('uint8array'),chunks=[];let total=0,stopped=false;
   stream.on('data',data=>{
    if(stopped)return;total+=data.length;
    if(total>XML_LIMIT){stopped=true;stream.pause();reject(Error('XML документа слишком большой. Сократите документ.'));return}
    chunks.push(data);
   }).on('error',reject).on('end',()=>{
    if(stopped)return;const bytes=new Uint8Array(total);let offset=0;
    for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length}
    try{resolve(new TextDecoder('utf-8',{fatal:true}).decode(bytes))}catch(e){reject(e)}
   }).resume();
  });
 }
 async function word(bytes){
  const {default:JSZip}=await import('https://cdn.jsdelivr.net/npm/jszip@3.10.1/+esm');
  const zip=await JSZip.loadAsync(bytes);
  if(Object.keys(zip.files).length>3000)throw Error('Документ содержит слишком много файлов.');
  return wordXml(await zipText(zip,'word/document.xml'));
 }
 function sheetRows(workbook,utils){
  const out=collect(),warnings=['Формулы не вычисляются: используются сохранённые значения ячеек.'],sheets=workbook.SheetNames;
  if(sheets.length>20)warnings.push('Количество листов ограничено 20.');
  for(const name of sheets.slice(0,20)){
   const sheet=workbook.Sheets[name];if(!sheet?.['!ref'])continue;
   const range=utils.decode_range(sheet['!ref']),lastRow=Math.min(range.e.r,range.s.r+199),lastCol=Math.min(range.e.c,range.s.c+29);
   if(lastRow<range.e.r||lastCol<range.e.c||sheet['!fullref'])warnings.push('Лист «'+name+'» ограничен 200 строками и 30 столбцами.');
   out.add('[Лист '+name.replace(/[\[\]\r\n]/g,' ')+']');
   for(let r=range.s.r;r<=lastRow;r++){
    const values=[];for(let c=range.s.c;c<=lastCol;c++){const v=sheet[utils.encode_cell({r,c})];values.push(v?.v===undefined?'':String(v.w??v.v).replace(/[\r\n]+/g,' ').slice(0,1000))}
    if(values.some(Boolean))out.add(values.join(' | '));
    if(out.full())break;
   }
   if(out.full())break;
  }
  if(out.full())warnings.push('Табличный материал ограничен 20 000 символами.');
  return out.result(warnings);
 }
 async function excel(bytes){
  const xlsx=await import('https://cdn.sheetjs.com/xlsx-0.20.3/package/xlsx.mjs');
  return sheetRows(xlsx.read(bytes,{type:'array',sheetRows:201,cellFormula:false,cellHTML:false,bookVBA:false}),xlsx.utils);
 }
 async function pdf(bytes){
  const base='https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/';
  const lib=await import('https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.mjs');
  lib.GlobalWorkerOptions.workerSrc=base+'build/pdf.worker.mjs';
  const task=lib.getDocument({data:bytes,isEvalSupported:false,enableXfa:false,cMapUrl:base+'cmaps/',cMapPacked:true,standardFontDataUrl:base+'standard_fonts/'});
  const out=collect(),warnings=[];let readable=0;
  try{
   const doc=await task.promise;
   if(doc.numPages>100)warnings.push('PDF ограничен первыми 100 страницами.');
   for(let n=1;n<=Math.min(doc.numPages,100);n++){
    const page=await doc.getPage(n);const content=await page.getTextContent();
    const text=content.items.map(item=>typeof item.str==='string'?item.str+(item.hasEOL?'\n':' '):'').join('').trim();
    if(text){out.add('[Страница '+n+']');out.add(text);readable++}
    else warnings.push('Страница '+n+': текст не найден; для сканов нужен OCR.');
    page.cleanup();
    if(out.full()){warnings.push('Текст PDF ограничен 20 000 символами.');break}
   }
   if(!readable)throw Error('В PDF нет читаемого текста. Для сканов требуется OCR.');
   return out.result(warnings);
  }finally{await task.destroy()}
 }
 async function extract(file){
  const bytes=new Uint8Array(await file.arrayBuffer());
  if(/\.(txt|md|csv|tsv)$/i.test(file.name)){
   let text;
   try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}catch{text=new TextDecoder('windows-1251').decode(bytes)}
   if(!text.trim()||text.includes('\0'))throw Error('Требуется читаемый текст.');
   if(/\.tsv$/i.test(file.name))text=text.replace(/\t/g,' | ');
   const sampled=/\.(txt|md)$/i.test(file.name)&&text.length>LIMIT?distributedDocumentExcerpt(text,LIMIT):null;
   return {text:sampled??text.slice(0,LIMIT),warnings:text.length>LIMIT?[sampled?'Текст сокращён: начало, середина и конец; пропуски отмечены.':'Выдержка ограничена 20 000 символами.']:[]};
  }
  if(/\.docx$/i.test(file.name))return word(bytes);
  if(/\.xlsx$/i.test(file.name))return excel(bytes);
  if(/\.pdf$/i.test(file.name))return pdf(bytes);
  throw Error('Неподдерживаемый формат.');
 }
 window.PresentationBrowserDocuments={extract,wordXml,sheetRows};
})();
