'use strict';
// A narrow data-format adapter for Presenton Template V2 fixed text regions.
// No upstream images, demo text, external fonts or URLs. The fixed-size
// wrapping adapter is inspired by Presenton's wrappedFlexLayout.ts (Apache-2.0);
// upstream source and full attribution are retained in autovisual.js.
(()=>{
 const W=1280,H=720,MAX_LAYOUTS=80,MAX_VISITED=2000;
 const finite=(...v)=>v.every(Number.isFinite);
 const position=v=>v==null?{x:0,y:0}:finite(v.x,v.y)?v:null;
 const cleanLabel=(v,limit)=>typeof v==='string'?v.slice(0,limit):'';
 // Fixed-size containers only. Never guess dimensions from demo content.
 function containerPositions(e){
  const children=e.children,w=e.size?.width,h=e.size?.height;
  if(!Array.isArray(children)||!children.length||children.length>16||!finite(w,h)||w<=0||h<=0||
     children.some(c=>!c||!finite(c.size?.width,c.size?.height)||c.size.width<=0||c.size.height<=0))return null;
  const inside=(c,p)=>finite(p.x,p.y)&&p.x>=0&&p.y>=0&&p.x+c.size.width<=w+.5&&p.y+c.size.height<=h+.5;
  // Some Template V2 grids already supply fully resolved child positions.
  if(children.every(c=>c.position!=null&&position(c.position))){
   const explicit=children.map(c=>position(c.position));
   if(explicit.every((p,i)=>inside(children[i],p))&&explicit.every((p,i)=>explicit.slice(i+1).every((q,j)=>{
    const a=children[i].size,b=children[i+j+1].size;
    return p.x+a.width<=q.x+.5||q.x+b.width<=p.x+.5||p.y+a.height<=q.y+.5||q.y+b.height<=p.y+.5;
   })))return explicit;
   return null;
  }
  if(children.some(c=>c.position!=null))return null;
  const gap=(v)=>v==null?0:Number.isFinite(v)&&v>=0?v:NaN;
  function offset(space,alignment){
   if(space<-.5)return NaN;
   if(alignment==='center')return Math.max(0,space)/2;
   if(alignment==='flex-end'||alignment==='end')return Math.max(0,space);
   if(alignment==null||['flex-start','start','stretch'].includes(alignment))return 0;
   return NaN;
  }
  let out=[];
  if(e.type==='grid'){
   const cols=e.columns,rows=e.rows??Math.ceil(children.length/cols);
   if(!Number.isInteger(cols)||cols<1||cols>8||!Number.isInteger(rows)||rows<1||rows>8||children.length>rows*cols)return null;
   const gx=gap(e.column_gap??e.gap),gy=gap(e.row_gap??e.gap),cw=(w-(cols-1)*gx)/cols,ch=(h-(rows-1)*gy)/rows;
   if(!finite(cw,ch)||cw<=0||ch<=0)return null;
   out=children.map((c,i)=>({x:i%cols*(cw+gx)+offset(cw-c.size.width,e.justify_items),y:Math.floor(i/cols)*(ch+gy)+offset(ch-c.size.height,e.align_items)}));
  }else if(e.type==='flex'&&e.wrap===true&&['row','column'].includes(e.direction)){
   // Port only the fixed-size packing subset. Do not silently interpret
   // dynamic size constraints, per-child alignment, or nonzero padding.
   if(e.padding!=null&&(typeof e.padding!=='object'||Array.isArray(e.padding)||
       Object.entries(e.padding).some(([k,v])=>!['top','right','bottom','left'].includes(k)||v!==0)))return null;
   if(children.some(c=>c.layout!=null&&
       (typeof c.layout!=='object'||Array.isArray(c.layout)||Object.keys(c.layout).length)))return null;
   const vertical=e.direction==='column',main=vertical?'height':'width',cross=vertical?'width':'height';
   const span=vertical?h:w,across=vertical?w:h;
   const mainGap=gap((vertical?e.row_gap??e.rowGap:e.column_gap??e.columnGap)??e.gap);
   const crossGap=gap((vertical?e.column_gap??e.columnGap:e.row_gap??e.rowGap)??e.gap);
   if(!finite(mainGap,crossGap))return null;
   // Presenton uses greedy line packing. Retain the supplied child sizes
   // exactly rather than stretch or shrink text slots during import.
   const rows=[];
   for(const c of children){
    const basis=c.size[main];
    if(basis>span+.001)return null;
    let line=rows.at(-1);
    if(!line){line=[];rows.push(line)}
    const used=line.reduce((sum,entry)=>sum+entry.size[main],0)+mainGap*line.length;
    if(line.length&&used+basis>span+.001){line=[];rows.push(line)}
    line.push(c);
   }
   const lineCrosses=rows.map(line=>Math.max(...line.map(c=>c.size[cross])));
   const usedCross=lineCrosses.reduce((sum,v)=>sum+v,0)+crossGap*(rows.length-1);
   if(usedCross>across+.001)return null;
   let crossCursor=0;
   for(const [i,line] of rows.entries()){
    const used=line.reduce((sum,c)=>sum+c.size[main],0)+mainGap*(line.length-1);
    let at=offset(span-used,e.justify_content);
    for(const c of line){
     const side=crossCursor+offset(lineCrosses[i]-c.size[cross],e.align_items);
     out.push(vertical?{x:side,y:at}:{x:at,y:side});
     at+=c.size[main]+mainGap;
    }
    crossCursor+=lineCrosses[i]+crossGap;
   }
  }else if(e.type==='flex'&&e.wrap!==true&&['row','column'].includes(e.direction)){
   const vertical=e.direction==='column',main=vertical?'height':'width',cross=vertical?'width':'height';
   const span=vertical?h:w,across=vertical?w:h,g=gap(e.gap);
   const used=children.reduce((sum,c)=>sum+c.size[main],0)+(children.length-1)*g;
   let at=offset(span-used,e.justify_content);
   for(const c of children){
    const side=offset(across-c.size[cross],e.align_items);
    out.push(vertical?{x:side,y:at}:{x:at,y:side});
    at+=c.size[main]+g;
   }
  }else return null;
  return out.length===children.length&&out.every((p,i)=>inside(children[i],p))?out:null;
 }
 // A repeat may contract only when all original children expose the same
 // explicitly named editable field structure. Ignore sample values entirely.
 function repeatSignature(children){
  const signature=e=>{
   if(!e||typeof e.name!=='string'||!e.name||e.name.length>80||e.rotation!=null&&e.rotation!==0||e.flip_h||e.flip_v)return null;
   const name=e.name.replace(/_\d+$/u,'');
   const field=v=>v?.type==='text'&&v.decorative===false&&typeof v.name==='string'&&v.name.length<=80?v.name.replace(/_\d+$/u,''):null;
   if(e.type==='text'){const key=field(e);return key?JSON.stringify(['text',key]):null}
   if(e.type!=='group'||!Array.isArray(e.children)||e.children.length>16)return null;
   const fields=[];
   for(const c of e.children){
    if(c?.type==='text'&&c.decorative===false){const key=field(c);if(!key)return null;fields.push(key)}
    else if(!c||!['text','image','vector'].includes(c.type))return null;
   }
   return fields.length?JSON.stringify(['group',name,fields]):null;
  };
  if(!Array.isArray(children)||children.length<2||children.length>16)return false;
  const first=signature(children[0]);return !!first&&children.every(c=>signature(c)===first);
 }
 function extract(data){
  if(!data||!Array.isArray(data.layouts)||!data.layouts.length||data.layouts.length>MAX_LAYOUTS)
   throw Error('Нужен файл Template V2 с 1–80 макетами.');
  let visited=0,variantVisits=0;
  const output=[],variations=[];
  function read(layout,index,variation=null){
   if(!layout||!Array.isArray(layout.components))return null;
   const slots=[];let ignored=0,invalid=false;
   const tick=()=>{if(variation){if(++variantVisits>MAX_VISITED)return false}else if(++visited>MAX_VISITED)throw Error('Файл содержит слишком много элементов.');return true};
   function visit(e,ox,oy,depth,resolved=null){
    if(!tick()){invalid=true;return}
    if(!e||typeof e!=='object'||depth>6){invalid=true;return}
    const pos=resolved||position(e.position);
    if(!pos||e.rotation!=null&&e.rotation!==0||e.flip_h===true||e.flip_v===true){ignored++;return}
    const x=ox+pos.x,y=oy+pos.y;
    if(e.type==='group'){
     if(!Array.isArray(e.children)){invalid=true;return}
     e.children.forEach(child=>visit(child,x,y,depth+1));return;
    }
    if(e.type==='grid'||e.type==='flex'){
     const current=variation?.node===e?{...e,children:e.children.slice(0,variation.count)}:e;
     const positions=containerPositions(current);
     if(!positions){ignored++;if(variation?.node===e)invalid=true;return}
     if(!variation&&variations.length<24){
      const min=e.min_children,max=e.max_children,n=e.children.length;
      if(Number.isInteger(min)&&Number.isInteger(max)&&min>=1&&min<n&&n<=max&&repeatSignature(e.children)){
       for(const count of [...new Set([n-1,min])])if(variations.length<24)variations.push({layout,index,node:e,count});
      }
     }
     current.children.forEach((child,i)=>visit(child,x,y,depth+1,positions[i]));return;
    }
    if(e.type!=='text'||e.decorative!==false){ignored++;return}
    const w=e.size?.width,h=e.size?.height,font=e.font?.size;
    if(!finite(x,y,w,h,font)||x<0||y<0||w<64||h<36||x+w>W+.001||y+h>H+.001||font<13||font>120){ignored++;return}
    // Text capacities come from the template, never its example content.
    const limit=Number.isInteger(e.max_length)&&e.max_length>0?Math.min(e.max_length,500):500;
    const minimum=Number.isInteger(e.min_length)&&e.min_length>=0?e.min_length:0;
    if(minimum>limit){ignored++;return}
    // Presenton's certified fields carry a semantic name and length limits.
    // Recognize only explicit heading identifiers, not demo text or subtitles.
    const role=typeof e.name==='string'&&/^(?:(?:slide_)?(?:title|heading|headline)(?:_text)?)$/i.test(e.name)?'heading':'';
    const verticalAlign=({top:'top',middle:'mid',center:'mid',bottom:'bottom'})[e.alignment?.vertical]||'mid';
    slots.push({x:x/W*100,y:y/H*100,w:w/W*100,h:h/H*100,
      font:Math.max(10,Math.min(64,font*.75)),bold:e.font?.bold===true,
      align:['left','center','right'].includes(e.alignment?.horizontal)?e.alignment.horizontal:'left',
      limit,minimum,role,verticalAlign});
   }
   for(const c of layout.components){
    if(!tick()){invalid=true;break}
    const pos=position(c?.position);
    if(!pos||!Array.isArray(c?.elements)){invalid=true;break}
    c.elements.forEach(e=>visit(e,pos.x,pos.y,0));
   }
   if(invalid||!slots.length||slots.length>16)return null;
   // Largest text region is the heading only if it lies in the upper half.
   const explicit=slots.filter(v=>v.role==='heading'&&v.y<50);
   const heading=explicit.length===1?explicit[0]:slots.filter(v=>v.y<50).sort((a,b)=>b.font-a.font||a.y-b.y||a.x-b.x)[0];
   if(!heading)return null;
   const body=slots.filter(v=>v!==heading).sort((a,b)=>a.y-b.y||a.x-b.x);
   const label=cleanLabel(layout.id,80)||'Макет '+(index+1);
   return {index,label:variation?label+' · блоков: '+variation.count:label,heading,body,ignored,...(variation?{repeatCount:variation.count}:{})};
  }
  const baseByIndex=new Map();
  for(const [index,layout] of data.layouts.entries()){
   const item=read(layout,index);if(item){output.push(item);baseByIndex.set(index,item)}
  }
  // Preserve all original candidates first; add only bounded contractions of
  // certified repetitions. Never clone extra cards or extrapolate dimensions.
  for(const v of variations){
   if(output.length>=MAX_LAYOUTS||variantVisits>=MAX_VISITED)break;
   const base=baseByIndex.get(v.index);if(!base)continue;
   const item=read(v.layout,v.index,v);
   if(item&&item.body.length&&item.body.length<base.body.length&&JSON.stringify(item.heading)===JSON.stringify(base.heading))output.push(item);
  }
  return output;
 }
 // Native layout definitions, not copied from upstream templates. Each
 // family has different text geometry; palette remains the user's theme.
 function builtInLayouts(){
  const out=[],box=(x,y,w,h,font=22,limit=500)=>({x,y,w,h,font,limit,bold:false,align:'left'});
  const header=()=>box(6,12,88,17,36,180);
  function add(label,n,heading,body,decoration){
   out.push({label,index:out.length,heading,body,ignored:0,builtin:true,decoration,count:n});
  }
  add('Акцентная колонка',1,box(6,20,36,55,34,180),[box(49,22,44,52,27)],'rail');
  add('Центральный тезис',1,header(),[box(19,37,62,38,30)],'card');
  add('Широкая редакционная полоса',1,header(),[box(6,38,88,43,26)],'line');
  for(let n=2;n<=6;n++){
   const columns=n>=5?3:2,rows=Math.ceil(n/columns),height=(51-(rows-1)*3)/rows,grid=[];
   for(let j=0;j<rows;j++){
    const count=Math.min(columns,n-j*columns),w=(88-(count-1)*3)/count;
    for(let k=0;k<count;k++)grid.push(box(6+k*(w+3),35+j*(height+3),w,height,n>=5?20:23,240));
   }
   add('Карточная сетка · '+n,n,header(),grid,'card');
   const stacked=[],sh=(52-(n-1)*1.8)/n;
   for(let j=0;j<n;j++)stacked.push(box(11,34+j*(sh+1.8),80,sh,n>=5?17:22,260));
   add('Редакционный список · '+n,n,header(),stacked,'rail');
   const asymmetric=[],levels=Math.ceil(n/2),ah=(51-(levels-1)*3)/levels;
   for(let j=0;j<levels;j++){
    const y=35+j*(ah+3),left=j%2?50:35;
    if(j*2+1===n)asymmetric.push(box(6,y,88,ah,22,320));
    else asymmetric.push(box(6,y,left,ah,22,240),box(9+left,y,85-left,ah,22,240));
   }
   add('Асимметричная композиция · '+n,n,header(),asymmetric,'line');
  }
  // Additional genuinely different reading paths: side headings, featured
  // first thesis, and a narrow centered text column. No invented captions.
  add('Заголовок справа',1,box(59,19,35,57,34,180),[box(6,23,46,49,26)],'line');
  add('Вертикальная редакционная колонка',1,box(21,12,58,22,32,180),[box(24,41,52,40,26)],'rail');
  for(let n=2;n<=6;n++){
   const columns=n>=4?2:1,levels=Math.ceil(n/columns),height=(64-(levels-1)*3)/levels,side=[];
   for(let j=0;j<n;j++){
    const row=Math.floor(j/columns),col=j%columns,w=columns===1?57:27;
    side.push(box(37+col*30,20+row*(height+3),w,height,n>=4?19:22,240));
   }
   add('Боковой заголовок · '+n,n,box(6,20,27,64,30,180),side,'line');
   const featured=[];
   if(n<=3){
    featured.push(box(6,35,44,48,25,320));
    const height=(48-(n-2)*3)/(n-1);
    for(let j=1;j<n;j++)featured.push(box(54,35+(j-1)*(height+3),40,height,21,240));
   }else{
    featured.push(box(6,34,88,17,23,320));
    const rows=Math.ceil((n-1)/2),height=(31-(rows-1)*2)/rows;
    for(let j=0;j<n-1;j++){
     const row=Math.floor(j/2),col=j%2;
     const last=j===n-2&&j%2===0;
     featured.push(box(6+col*45,55+row*(height+2),last?88:43,height,n===6?17:20,240));
    }
   }
   add('Главный тезис и детали · '+n,n,header(),featured,n>=4?'line':'card');
  }
  return out;
 }
 // Conservative, language-aware ranking of native text geometries.
 // This is a presentation hint, not a classifier of factual relationships.
 // Never reorder the original rows or manufacture captions, values or arrows.
 function rankedBuiltInLayouts(source){
  const rows=String(source?.body||'').split(/\r?\n/u).map(v=>v.trim()).filter(Boolean);
  const title=String(source?.heading||'').trim().toLocaleLowerCase('ru');
  const bank=builtInLayouts().filter(v=>v.count===rows.length);
  if(!rows.length||!bank.length)return bank;
  const longest=Math.max(...rows.map(v=>v.length)),shortest=Math.min(...rows.map(v=>v.length));
  const comparison=/^(?:(?:сравнени[ея]|сопоставлени[ея]|сравнительн\p{L}*\s+анализ|comparison|compare|pros and cons|преимущества и недостатки)(?:\s|[:.—–-]|$))/iu.test(title);
  const summary=/^(?:главный тезис|ключевой вывод|основной вывод|главная мысль|key takeaway|main conclusion)(?:\s|[:.—–-]|$)/iu.test(title);
  const long=longest>100;
  const family=v=>v.label.split(' · ')[0];
  let order=[];
  if(rows.length===1){
   order=long?['Широкая редакционная полоса','Вертикальная редакционная колонка','Центральный тезис']:
    summary?['Центральный тезис','Акцентная колонка','Вертикальная редакционная колонка']:[];
  }else if(comparison){
   // Do not visually privilege one side of an explicit comparison.
   order=long||longest>2.2*shortest?['Редакционный список','Карточная сетка','Боковой заголовок']:
    ['Карточная сетка','Редакционный список','Боковой заголовок'];
   return order.flatMap(name=>bank.filter(v=>family(v)===name));
  }else if(summary&&rows.length<=3&&!long){
   order=['Главный тезис и детали','Редакционный список','Карточная сетка'];
  }else if(long){
   order=['Редакционный список','Боковой заголовок','Карточная сетка'];
  }
  const priority=v=>{const i=order.indexOf(family(v));return i<0?order.length:i};
  return bank.slice().sort((a,b)=>priority(a)-priority(b)||a.index-b.index);
 }
 // A bounded preflight ranks imported layouts before rendering. Keep the
 // semantic order of native families; never rewrite or shorten source fields.
 function assignment(source,template){
  const rows=source.body.split(/\r?\n/u).map(v=>v.trim()).filter(Boolean),slots=template?.body,heading=template?.heading;
  if(!Array.isArray(slots)||!slots.length||!heading||source.heading.length>heading.limit||source.heading.length<(heading.minimum||0))return null;
  if(template.builtin&&(rows.length!==template.count||rows.some(v=>/[|→]/u.test(v)||/^\s*(?:\d+[.)]|[IVX]+[.)])\s+/iu.test(v))))return null;
  const values=slots.length===1?[source.body]:rows.length===slots.length?rows:null;
  if(!values||values.some((v,i)=>v.length>slots[i].limit||v.length>500||v.length<(slots[i].minimum||0)))return null;
  return {slots,values};
 }
 // Template V2 separates certified content limits from slide geometry.
 // Follow that contract: estimate fit with the same renderer's typography,
 // plus a modest reserve, rather than judging by example/demo text.
 function measuredSlot(value,box,preferred,bold,theme,minimum){
  const w=box.w*13.333333/100,h=box.h*7.5/100;
  const exact=exportTextFit(value,w,h,preferred,theme.font,bold);
  if(!exact.fits||!Number.isFinite(exact.size)||exact.size<minimum)return null;
  const reserve=exportTextFit(value,w*.93,h*.93,preferred,theme.font,bold);
  return {size:exact.size,reserve:reserve.fits?reserve.size:0};
 }
 function rankImportedLayouts(source,theme,layouts){
  const out=[];
  for(const [index,template] of layouts.slice(0,80).entries()){
   const assigned=assignment(source,template);if(!assigned)continue;
   const {slots,values}=assigned,heading=template.heading;
   const titleFit=measuredSlot(source.heading,heading,Math.max(22,heading.font),true,theme,22);
   if(!titleFit)continue;
   const bodyFits=slots.map((box,i)=>measuredSlot(values[i],box,Math.max(17,box.font),box.bold,theme,16));
   if(bodyFits.some(v=>!v))continue;
   const titleSize=titleFit.size,sizes=bodyFits.map(v=>v.size);
   const min=Math.min(...sizes),max=Math.max(...sizes),mean=sizes.reduce((a,b)=>a+b,0)/sizes.length;
   const reservePenalty=bodyFits.reduce((n,v)=>n+Math.min(8,Math.max(0,v.size-v.reserve)),0)/bodyFits.length+
    Math.min(8,Math.max(0,titleFit.size-titleFit.reserve))*.5;
   // Prefer readable body type and heading hierarchy to gratuitous size.
   // Avoid treating a long multiline body as one field when separate
   // certified fields can retain all rows at a similarly readable size.
   const combined=slots.length===1&&values[0].includes('\n');
   const cost=3*Math.max(0,22-min)+.35*Math.max(0,24-mean)+Math.max(0,max-min-5)+
     2*Math.max(0,max+2-titleSize)+(combined?2:0)+Math.min(3,(template.ignored||0)*.15)+reservePenalty;
   out.push({template,cost,index});
  }
  return out.sort((a,b)=>a.cost-b.cost||a.index-b.index).map(v=>v.template);
 }
 function candidates(source,theme,layouts,index=0){
  if(!source||source.layout!=='body'||source.image||source.elements?.length||!source.heading?.trim()||!source.body?.trim()||
      theme.gradient||!window.isSafeVisualTransformation)return [];
  const out=[];
  const ordered=layouts.some(v=>v.builtin)?layouts:rankImportedLayouts(source,theme,layouts);
  for(const template of ordered){
   if(out.length>=12)break;
   const assigned=assignment(source,template);if(!assigned)continue;
   const {slots:selected,values}=assigned;
   const elements=[],fg=contrast(theme.bg,theme.fg)>=4.5?theme.fg:contrast(theme.bg,'#000000')>=4.5?'#000000':'#ffffff';
   let failed=false;
   function text(value,box,preferred,minimum,bold=false,align='left'){
    if(!value)return null;
    const fit=exportTextFit(value,box.w*13.333333/100,box.h*7.5/100,preferred,theme.font,bold),font=fit.size;
    if(!fit.fits||!Number.isFinite(font)||font<minimum||value.length>500){failed=true;return null}
    const element={kind:'text',x:box.x,y:box.y,w:box.w,h:box.h,color:fg,text:value,font,bold,align,verticalAlign:box.verticalAlign||'mid'};
    elements.push(element);return element;
   }
   // Source metadata stays visible and is not placed inside imported fields.
   if(source.kicker)text(source.kicker,{x:6,y:2,w:88,h:5},14,10);
   const heading=text(source.heading,template.heading,Math.max(22,template.heading.font),22,true,template.heading.align);
   const bodyText=[],featured=template.builtin&&template.label.startsWith('Главный тезис и детали · ');
   const comparison=/^(?:\d+(?:\.\d+)*\.?\s+)?(?:сравнени[ея]|сопоставлени[ея]|сравнительный анализ|comparison|compare)(?:\s|[:.—–-]|$)/iu.test(source.heading.trim());
   selected.forEach((v,i)=>{
    if(!template.builtin){const element=text(values[i],v,Math.max(17,v.font),16,comparison?false:v.bold,v.align);if(element)bodyText.push(element);return}
    const accent=theme.ac,mode=template.decoration;
    const lead=featured&&i===0,bold=lead||v.bold;
    // Maintain hierarchy without shrinking any text below the readable floor.
    const preferred=Math.min(Math.max(17,v.font),Math.max(16,(heading?.font||22)-(lead?2:4)));
    let area=v;
    if(mode==='card'){
     const fill=mix(theme.bg,accent,lead ? .15 : .07),fgOn=contrast(fill,fg)>=4.5;
     if(fgOn)elements.push({kind:'roundRect',x:v.x,y:v.y,w:v.w,h:v.h,color:fill});
     elements.push({kind:'rect',x:v.x,y:v.y,w:v.w,h:lead ? .7 : .45,color:accent});
     area={x:v.x+2,y:v.y+1.6,w:v.w-4,h:v.h-3.2};
    }else if(mode==='rail'){
     elements.push({kind:'rect',x:v.x-2,y:v.y,w:.6,h:v.h,color:accent});
    }else{
     elements.push({kind:'rect',x:v.x,y:v.y-.6,w:v.w,h:lead ? .65 : .35,color:accent});
     area={...v,y:v.y+.8,h:v.h-.8};
    }
    const element=text(values[i],area,preferred,16,bold,v.align);
    if(element)bodyText.push(element);
   });
   // Peer statements must have the same type scale, especially comparisons:
   // a shorter sentence must not look more important just because it fits.
   // Featured compositions intentionally keep the first statement distinct.
   if((template.builtin||comparison)&&bodyText.length>1){
    const peers=featured?bodyText.slice(1):bodyText;
    const peerSize=Math.min(...peers.map(v=>v.font),featured?Math.max(16,bodyText[0].font-2):Infinity);
    for(const element of peers)element.font=peerSize;
   }
   if(source.source)text(source.source,{x:6,y:91,w:88,h:6},12,10);
   if(failed)continue;
   // A local accent is added only in genuinely unused space, not over text.
   const accent={x:6,y:9,w:10,h:.45};
   const overlaps=(x,y)=>x.x<y.x+y.w&&x.x+x.w>y.x&&x.y<y.y+y.h&&x.y+x.h>y.y;
   if(!elements.some(e=>overlaps(e,accent)))elements.unshift({kind:'rect',...accent,color:theme.ac});
   const next={...source,layout:'free',theme:{...theme},elements:validElements(elements)};
   if(next.elements.length!==elements.length||!window.isSafeVisualTransformation(source,next,index))continue;
   out.push({label:template.label,ignored:template.ignored,next});
  }
  return out;
 }
 // Only normalized coordinates and bounded labels are retained in memory.
 // Never keep the imported raw JSON, images, demo text or remote asset URLs.
 let generationBank=[],generationVersion=0,loadTicket=0;
 const genFile=$('genTemplateFile'),genUse=$('genTemplateUse'),genClear=$('genTemplateClear'),genStatus=$('genTemplateStatus');
 const generationLayouts=()=>genUse?.checked?generationBank.map(v=>JSON.parse(JSON.stringify(v))):[];
 const generationToken=()=>[generationVersion,!!genUse?.checked];
 function clearGeneration(message){
  loadTicket++;generationVersion++;generationBank=[];
  if(genUse){genUse.checked=false;genUse.disabled=true}
  if(genClear)genClear.disabled=true;
  if(genStatus)genStatus.textContent=message;
 }
 if(genFile&&genUse&&genClear&&genStatus){
  genClear.onclick=()=>{genFile.value='';clearGeneration('Макеты удалены. Используются встроенные варианты.')};
  genFile.onchange=async()=>{
   clearGeneration('Чтение файла…');
   const file=genFile.files?.[0],ticket=loadTicket;
   if(!file){genStatus.textContent='Не выбран файл.';return}
   if(!file.size||file.size>2*1024*1024){genStatus.textContent='Допустимый размер файла — до 2 МБ.';return}
   try{
    const layouts=extract(JSON.parse(await file.text())).filter(l=>l.body.length);
    if(ticket!==loadTicket)return;
    const seen=new Set();
    generationBank=layouts.filter(l=>{
     const key=JSON.stringify([l.heading,l.body]);if(seen.has(key))return false;
     seen.add(key);return true;
    }).slice(0,32);
    generationVersion++;
    genUse.checked=!!generationBank.length;genUse.disabled=!generationBank.length;
    genClear.disabled=!generationBank.length;
    genStatus.textContent=generationBank.length?'Загружено макетов: '+generationBank.length+'. Подходящие варианты будут использованы при автооформлении.':'В файле нет совместимых текстовых макетов.';
   }catch(e){if(ticket===loadTicket)genStatus.textContent=e.message||'Не удалось прочитать файл.'}
  };
 }
 window.PresentationTemplateGeometry=Object.freeze({extract,candidates,containerPositions,builtInLayouts,rankedBuiltInLayouts,rankImportedLayouts,generationLayouts,generationToken});
 const open=$('templateGeometryOpen');if(!open)return;
 const dialog=E('dialog');dialog.id='templateGeometryDialog';dialog.setAttribute('aria-labelledby','templateGeometryTitle');
 dialog.style.cssText='width:min(920px,94vw);max-height:90vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:16px';
 dialog.innerHTML='<h2 id="templateGeometryTitle">Макет из файла</h2><p class="muted">Выберите JSON-шаблон Presenton Template V2. Используются только совместимые текстовые области; цвета и шрифты остаются от вашей темы. Фотографии, сложные элементы и демонстрационный текст не переносятся.</p><label for="templateGeometryFile">Файл шаблона</label><input id="templateGeometryFile" type="file" accept=".json,application/json"><p id="templateGeometryStatus" role="status"></p><div id="templateGeometryResults" class="stack"></div><div class="actions"><button id="templateGeometryApply" type="button" class="primary" disabled>Применить макет</button><button id="templateGeometryClose" type="button">Закрыть</button></div>';
 document.body.append(dialog);
 let snapshot='',anchor=-1,serial=0,options=[],choice=-1;
 const status=v=>$('templateGeometryStatus').textContent=v;
 function reset(){serial++;options=[];choice=-1;$('templateGeometryResults').replaceChildren();$('templateGeometryApply').disabled=true}
 const current=()=>selected===anchor&&snapshot===JSON.stringify(project);
 open.onclick=()=>{
  if(dialog.open)return;
  if(slide().layout!=='body'||slide().image||slide().elements?.length||!slide().body?.trim()){notice('Выберите обычный текстовый слайд без изображения.');return}
  reset();anchor=selected;snapshot=JSON.stringify(project);$('templateGeometryFile').value='';
  status('Выберите файл макета. Текущий слайд не изменится без подтверждения.');dialog.showModal();
 };
 $('templateGeometryFile').onchange=async()=>{
  reset();const token=serial,file=$('templateGeometryFile').files?.[0];if(!file)return;
  if(!file.size||file.size>2*1024*1024){status('Допустимый размер файла — до 2 МБ.');return}
  try{
   const data=JSON.parse(await file.text());
   if(token!==serial||!dialog.open||!current())return;
   const layouts=extract(data);
   options=candidates(slide(),themeOf(slide()),layouts,anchor);
   status('Совместимых вариантов: '+options.length+' из '+layouts.length+'. '+(options.length?'Сравните слайд и выберите вариант.':'Ни один макет не вместил весь текст без потерь.'));
   options.forEach((option,i)=>{
    const card=E('section','designPreviewCard'),button=E('button','','Выбрать: '+option.label);button.type='button';button.dataset.templateGeometry=String(i);
    const preview=E('div','designPreviews');preview.append(renderSlide(slide(),-1),renderSlide(option.next,-1));
    card.append(button,preview);$('templateGeometryResults').append(card);
    button.onclick=()=>{choice=i;$('templateGeometryResults').querySelectorAll('button').forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));$('templateGeometryApply').disabled=false};
   });
  }catch(e){if(token===serial)status(e.message||'Не удалось прочитать макет.')}
 };
 $('templateGeometryApply').onclick=()=>{
  if(!current()||!options[choice]){reset();status('Проект изменился. Откройте окно заново.');return}
  project.slides[anchor]=options[choice].next;dialog.close();changed();notice('Макет применён.');
 };
 $('templateGeometryClose').onclick=()=>dialog.close();dialog.addEventListener('close',reset);
})();
