'use strict';
(()=>{
const local=location.protocol==='http:'&&['127.0.0.1','localhost'].includes(location.hostname);
let snapshot='',current=null, busy=false, anchor=0;
const status=s=>$('diagramStatus').textContent=s;
async function request(path,data){if(!local)throw Error('Запустите локальный server.py и Ollama');const response=await fetch(path,{...(data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{}),signal:AbortSignal.timeout(data?200000:6000),cache:'no-store'});const d=await response.json();if(!response.ok)throw Error(d.error||'Ошибка сервера');return d;}
const norm=x=>x.trim().replace(/\s+/gu,' ').toLowerCase();
function validateRelations(rows,material){if(!Array.isArray(rows)||rows.length<1||rows.length>4)throw Error('Нет подходящих связей');const seen=new Set();for(const r of rows){if(!r||!['from','to','label','quote'].every(k=>typeof r[k]==='string'&&r[k].trim()&&r[k].length<=({from:48,to:48,label:38,quote:350})[k]))throw Error('Некорректная связь');const q=norm(r.quote),k=[r.from,r.label,r.to].map(norm).join('\u0000');if(!norm(material).includes(q)||!['from','to','label'].every(k=>q.includes(norm(r[k])))||norm(r.from)===norm(r.to)||seen.has(k))throw Error('Связь не подтверждена цитатой');seen.add(k);}return rows;}
// Strict, offline syntax: every nonempty line must explicitly declare a relation.
function explicitRelations(material){
 const lines=material.split(/\r?\n/u).map(v=>v.trim()).filter(Boolean);
 if(!lines.length||lines.length>4)throw Error('Введите 1–4 строки: узел → отношение → узел.');
 const rows=lines.map(quote=>{const parts=quote.split('→').map(v=>v.trim());if(parts.length!==3||parts.some(v=>!v))throw Error('Каждая строка должна иметь вид: узел → отношение → узел.');return {from:parts[0],label:parts[1],to:parts[2],quote}});
 return validateRelations(rows,material);
}
// Merge nodes only when every edge forms one unbranched, acyclic path.
// Exact labels (apart from whitespace) avoid conflating similarly named concepts.
function chainOrder(rows){
 if(rows.length<2)return null;
 const key=v=>v.trim().replace(/\s+/gu,' '),out=new Map(),incoming=new Set();
 for(const r of rows){const a=key(r.from),b=key(r.to);if(a===b||out.has(a)||incoming.has(b))return null;out.set(a,r);incoming.add(b)}
 const starts=[...out.keys()].filter(a=>!incoming.has(a));if(starts.length!==1)return null;
 const ordered=[],seen=new Set();let at=starts[0];while(out.has(at)){if(seen.has(at))return null;seen.add(at);const r=out.get(at);ordered.push(r);at=key(r.to)}
 return ordered.length===rows.length?ordered:null;
}
// A single rooted tree can share a parent panel across its descendants' rows.
function branchLayout(rows) {
 const key = text => text.trim().replace(/\s+/gu, ' ');
 const children = new Map(), incoming = new Map(), parents = new Map();
 for (const row of rows) {
  const parent = key(row.from), child = key(row.to);
  if (incoming.has(child)) return null;
  incoming.set(child, row.label);parents.set(child,parent);
  if (!children.has(parent)) children.set(parent, []);
  children.get(parent).push(child);
 }
 if (![...children.values()].some(list => list.length > 1)) return null;
 const roots = [...children.keys()].filter(node => !incoming.has(node));
 if (roots.length !== 1) return null;
 const nodes = [];
 let leaves = 0, levels = 0;
 function visit(name, depth) {
  const first = leaves;
  const next = children.get(name);
  if (next) next.forEach(child => visit(child, depth + 1));
  else leaves++;
  nodes.push({name, depth, first, span: leaves - first, label: incoming.get(name), parent:parents.get(name)});
  levels = Math.max(levels, depth + 1);
 }
 visit(roots[0], 0);
 return nodes.length === rows.length + 1 ? {nodes, leaves, levels} : null;
}
// Connect each parent to its actual children through a shared vertical bus.
// Lines are native editable rectangles and arrows, not decorative text glyphs.
function branchGeometry(tree){
 const column=90/tree.levels,row=58/tree.leaves;
 const nodes=tree.nodes.map(n=>{
  const span=row*n.span-2,h=Math.min(span,n.label?22:16);
  return {...n,x:5+n.depth*column,y:27+n.first*row+(span-h)/2,w:column-5,h};
 });
 const edges=[];
 for(const parent of nodes){
  const children=nodes.filter(n=>n.parent===parent.name);
  if(!children.length)continue;
  const start=parent.x+parent.w,bus=start+2,py=parent.y+parent.h/2;
  const centers=children.map(n=>n.y+n.h/2);
  const lo=Math.min(py,...centers),hi=Math.max(py,...centers);
  const pieces=[{kind:'rect',x:start,y:py-.22,w:2,h:.44}];
  if(hi-lo>.44)pieces.push({kind:'rect',x:bus-.22,y:lo,w:.44,h:hi-lo});
  for(const child of children){
   const cy=child.y+child.h/2;
   pieces.push({kind:'rightArrow',x:bus-.22,y:cy-1,w:child.x-bus+.22,h:2});
  }
  edges.push({parent:parent.name,children:children.map(n=>n.name),pieces});
 }
 return {nodes,edges};
}
// A closed cycle is recognized only when every node has one incoming
// and one outgoing explicit relation, and all edges belong to one cycle.
function cycleOrder(rows){
 if(rows.length<2||rows.length>4)return null;
 const key=v=>v.trim().replace(/\s+/gu,' '),out=new Map(),incoming=new Set();
 for(const r of rows){
  const a=key(r.from),b=key(r.to);
  if(a===b||out.has(a)||incoming.has(b))return null;
  out.set(a,r);incoming.add(b);
 }
 if([...out.keys()].some(v=>!incoming.has(v)))return null;
 const first=key(rows[0].from),ordered=[],seen=new Set();let at=first;
 while(out.has(at)&&!seen.has(at)){seen.add(at);const r=out.get(at);ordered.push(r);at=key(r.to)}
 return at===first&&ordered.length===rows.length?ordered:null;
}
window.presentationCycleOrder=cycleOrder;
// Dagre 2.0.0 (MIT), bundled locally. It supplies positions only. The
// native editor retains ownership of labels, edges, source data and export.
// First supported graph family: multiple independent origins, one destination.
function convergentGeometry(rows,engine=typeof dagre!=='undefined'?dagre:null){
 if(!engine?.graphlib?.Graph||!engine.layout||rows.length<2||rows.length>3)return null;
 const key=v=>v.trim().replace(/\s+/gu,' '),target=key(rows[0].to);
 const origins=rows.map(r=>key(r.from));
 if(rows.some(r=>key(r.to)!==target)||new Set(origins).size!==rows.length||origins.includes(target))return null;
 try{
  // Use synthetic IDs to avoid prototype names or normalization collisions.
  const g=new engine.graphlib.Graph();
  g.setGraph({rankdir:'LR',ranksep:150,nodesep:44,marginx:0,marginy:0});
  g.setDefaultEdgeLabel(()=>({}));
  origins.forEach((_,i)=>g.setNode('s'+i,{width:310,height:90}));
  g.setNode('t',{width:300,height:90});
  origins.forEach((_,i)=>g.setEdge('s'+i,'t'));
  engine.layout(g);
  const W=g.graph().width,H=g.graph().height;
  if(!Number.isFinite(W)||!Number.isFinite(H)||W<=0||H<=0)return null;
  const scaleX=88/W,scaleY=56/H;
  const map=(id,name,label)=>{const n=g.node(id);return {name,label,x:6+(n.x-n.width/2)*scaleX,y:28+(n.y-n.height/2)*scaleY,w:n.width*scaleX,h:n.height*scaleY}};
  const nodes=origins.map((v,i)=>map('s'+i,v,rows[i].label));
  const destination=map('t',target,'');
  const end=destination.x,starts=nodes.map(n=>n.x+n.w);
  const bus=(Math.max(...starts)+end)/2,cy=destination.y+destination.h/2;
  if(nodes.some(n=>n.h<12||n.w<20)||end-bus<2||bus-Math.max(...starts)<2)return null;
  return {nodes,destination,bus,cy};
 }catch{return null}
}
window.presentationConvergentGeometry=convergentGeometry;
function build(rows,source,t,automatic=false,allowChain=true){const a=[],fg=contrast(t.bg,t.fg)>=4.5?t.fg:contrast(t.bg,'#000000')>=4.5?'#000000':'#ffffff',ac=contrast(t.bg,t.ac)>=3?t.ac:fg;let tint=mix(t.bg,t.ac,.14);if(contrast(tint,fg)<4.5)tint=t.bg;
 const put=(kind,x,y,w,h,color,text='',font=22,bold=false,group='',align='left')=>a.push({kind,x,y,w,h,color,text,font,bold,group,align});
 const title=automatic?source.heading:'Связи по исходному материалу';
 if(automatic&&source.kicker)put('text',6,2,88,6,fg,source.kicker,12);
 const titleFont=exportTextSize(title,88*13.333333/100,15*7.5/100,32,t.font,true);
 if(titleFont<22)throw Error('Заголовок схемы слишком длинный.');
 put('text',6,9,88,15,fg,title,titleFont,true);
 const chain=allowChain?chainOrder(rows):null;
 const tree=allowChain && !chain ? branchLayout(rows) : null;
 const cycle=allowChain&&!chain&&!tree?cycleOrder(rows):null;
 const merge=allowChain&&!chain&&!tree&&!cycle?convergentGeometry(rows):null;
 if(chain){
  const nodes=[chain[0].from,...chain.map(r=>r.to)],n=nodes.length,nodeH=n===5?7:n===4?10:12,step=(59-nodeH)/(n-1),gap=step-nodeH;
  const panel=mix(t.bg,t.ac,.14),nodeInk=contrast(panel,fg)>=4.5?fg:contrast(panel,'#000000')>=4.5?'#000000':'#ffffff';
  let valid=themeContrast(t,fg)>=4.5;const txt=(v,x,y,w,h,preferred,min,bold=false,color=fg,group='')=>{const font=exportTextSize(v,w*13.333333/100,h*7.5/100,preferred,t.font,bold);if(font<min)valid=false;put('text',x,y,w,h,color,v,font,bold,group,'center')};
  nodes.forEach((v,i)=>{const y=27+i*step,g='chain-node-'+i;put('roundRect',6,y,50,nodeH,panel,'',22,false,g);txt(v,8,y+.2,46,nodeH-.4,24,16,true,nodeInk,g);if(i<chain.length){const cy=y+nodeH;txt('↓',27,cy,8,gap,24,10,true);txt(chain[i].label,60,cy+gap/2-(step-1)/2,34,step-1,19,14)}});
  if(!valid)return build(rows,source,t,automatic,false);
 } else if (tree) {
  const geometry=branchGeometry(tree);
  for(const edge of geometry.edges)for(const p of edge.pieces)put(p.kind,p.x,p.y,p.w,p.h,ac);
  for (const node of geometry.nodes) {
   const {x,y,w:width,h:height}=node;
   const group = 'branch-node-' + a.length;
   const top = node.label ? Math.max(5,height * .39) : 0;
   put('roundRect', x, y, width, height, tint, '', 22, false, group);
   const textBox = (value, ty, th, preferred, minimum, bold) => {
    const font = exportTextSize(value, (width - 3) * 13.333333 / 100, th * 7.5 / 100, preferred, t.font, bold);
    if (font < minimum || th < 5) return false;
    put('text', x+1.5, ty, width-3, th, fg, value, font, bold, group, 'center');
    return true;
   };
   if (node.label) {
    if (!textBox(node.label, y+.5, top, 17, 12, false)) return build(rows,source,t,automatic,false);
   }
   if (!textBox(node.name, y+top+.5, height-top-1, 24, 15, true)) return build(rows,source,t,automatic,false);
  }
 }else if(cycle){
  // Vertical flow plus a distinct return path. All labels are literal;
  // the last edge must explicitly return to the first node.
  const n=cycle.length,nodeH=n===4?9:13,step=(56-nodeH)/(n-1),gap=step-nodeH;
  const top=28+nodeH/2,bottom=28+(n-1)*step+nodeH/2,rail=94;
  let valid=themeContrast(t,fg)>=4.5;
  const txt=(v,x,y,w,h,pref,min,bold=false,group='')=>{
   const font=exportTextSize(v,w*13.333333/100,h*7.5/100,pref,t.font,bold);
   if(font<min||h<5)valid=false;
   put('text',x,y,w,h,fg,v,font,bold,group,'center');
  };
  put('rect',57,top-.25,rail-57,.5,ac);
  put('rect',rail-.25,top,.5,bottom-top,ac);
  put('rect',50,bottom-.25,rail-50,.5,ac);
  txt('←',50,top-4,7,8,24,12,true);
  txt(cycle[n-1].label,72,(top+bottom)/2-10,20,20,18,14,true);
  cycle.forEach((r,i)=>{
   const y=28+i*step,g='cycle-node-'+i;
   put('roundRect',6,y,44,nodeH,tint,'',22,false,g);
   txt(r.from,8,y+.3,40,nodeH-.6,24,16,true,g);
   if(i<n-1){
    txt('↓',22,y+nodeH,8,gap,24,12,true);
    txt(r.label,32,y+nodeH,36,gap,18,14);
   }
  });
  if(!valid)return build(rows,source,t,automatic,false);
 }else if(merge){
  const {nodes,destination,bus,cy}=merge;
  const centers=nodes.map(n=>n.y+n.h/2),lo=Math.min(cy,...centers),hi=Math.max(cy,...centers);
  nodes.forEach((n,j)=>{const start=n.x+n.w;put('rect',start,centers[j]-.25,bus-start,.5,ac)});
  put('rect',bus-.25,lo,.5,hi-lo,ac);
  put('rightArrow',bus-.25,cy-1.6,destination.x-bus+.25,3.2,ac);
  for(const [j,n] of [...nodes,destination].entries()){
   const group='merge-node-'+j,top=n.label?Math.max(5,n.h*.4):0;
   put('roundRect',n.x,n.y,n.w,n.h,tint,'',22,false,group);
   const fitText=(value,y,h,pref,min,bold)=>{
    const font=exportTextSize(value,(n.w-4)*13.333333/100,h*7.5/100,pref,t.font,bold);
    if(h<5||font<min)return false;
    put('text',n.x+2,y,n.w-4,h,fg,value,font,bold,group,'center');return true;
   };
   if(n.label&&!fitText(n.label,n.y+.3,top,18,12,false))return build(rows,source,t,automatic,false);
   if(!fitText(n.name,n.y+top+.6,n.h-top-1.2,24,16,true))return build(rows,source,t,automatic,false);
  }
 }else{
 const h=Math.min(25,57/rows.length);
 rows.forEach((r,i)=>{const y=28+i*h,boxH=h-2;for(const [x,v,side] of [[6,r.from,'a'],[63,r.to,'b']]){const g=`rel-${i}-${side}`;put('roundRect',x,y,31,boxH,tint,'',22,false,g);put('text',x+1,y+.3,29,boxH-.6,fg,v,v.length>30?17:20,true,g,'center');}
 put('text',38,y,24,Math.max(5,boxH*.53),fg,r.label,r.label.length>22?14:17,false,'','center');put('rightArrow',44,y+boxH*.53,12,Math.max(5,boxH*.43),ac);});
 }
 if(source.source)put('text',6,88,88,9,fg,source.source,13);
 const next={...(automatic?source:blank()),layout:'free',heading:title,theme:{...t},body:automatic?source.body:rows.map(r=>`${r.from} → ${r.label} → ${r.to}`).join('\n'),source:source.source,notes:automatic?source.notes:'Проверьте смысл и направление каждой связи.\n'+rows.map((r,i)=>`${i+1}. ${r.from} → ${r.label} → ${r.to}\nЦитата: ${r.quote}`).join('\n\n'),elements:validElements(a)};
 const safe=next.elements.length===a.length&&fits(next)&&(!window.isSafeVisualTransformation||window.isSafeVisualTransformation(next,next,0));
 if(!safe){if(chain||tree||merge||cycle)return build(rows,source,t,automatic,false);throw Error('Схема не помещается без потери текста. Сократите подписи.');}
 return next;
}
function fits(s){const host=E('div','designMeasure');host.setAttribute('aria-hidden','true');const art=renderSlide(s,-1);host.append(art);document.body.append(host);try{return [...art.querySelectorAll('.freeobj.text')].every(e=>e.scrollHeight<=e.clientHeight+3&&e.scrollWidth<=e.clientWidth+3)}finally{host.remove()}}
window.explicitDiagramCandidate=(s,t)=>{if(s.layout!=='body'||s.image||s.elements?.length||!s.heading.trim()||!s.body.includes('→'))return null;try{const next=build(explicitRelations(s.body),s,t,true);return fits(next)?next:null}catch{return null}};
function reset(){current=null;$('diagramPreview').replaceChildren();$('diagramApply').disabled=true;}
function lock(v){busy=v;for(const id of ['diagramMaterial','diagramModel','diagramLoad','diagramRun','diagramExplicit','diagramClose'])$(id).disabled=v;}
$('diagramOpen').onclick=()=>{if(busy)return;anchor=selected;snapshot=JSON.stringify(project);reset();$('diagramMaterial').value=slide().body;$('diagramDialog').hidden=false;status(local?'Выберите модель или задайте связи явно.':'Можно построить схему из явно заданных связей без сервера. Для ИИ требуется локальный сервер.');};
$('diagramClose').onclick=()=>{if(!busy){$('diagramDialog').hidden=true;reset();}};
$('diagramMaterial').oninput=reset;$('diagramModel').onchange=reset;
$('diagramLoad').onclick=async()=>{if(busy)return;lock(true);reset();try{const d=await request('/api/models');$('diagramModel').replaceChildren();for(const name of d.models){const o=E('option','',name);o.value=name;$('diagramModel').append(o);}status(d.models.length?'Выберите модель.':'Нет установленных моделей.');}catch(e){status(e.message)}finally{lock(false)}};
function showCandidate(rows,material){const source=project.slides[anchor];const sameMaterial=norm(material)===norm(source.body);const attribution=sameMaterial?source:{...source,source:'Вставленный материал · источник требует указания'};const next=build(rows,attribution,themeOf(source));if(!fits(next))throw Error('Текст схемы не помещается. Сократите материал.');current=next;const list=$('diagramPreview');list.append(renderSlide(next,-1));for(const r of rows){const block=E('div','');block.append(E('strong','',`${r.from} → ${r.label} → ${r.to}`),E('p','muted',r.quote));list.append(block);}status('Проверьте связи и цитаты, затем подтвердите вставку. В цепочках, циклах, деревьях и схемах с общим получателем повторяющийся узел объединяется, если подписи помещаются.');$('diagramApply').disabled=false;}
const manual=E('button','','Из явных связей · без ИИ');manual.id='diagramExplicit';manual.type='button';$('diagramRun').after(manual);const help=E('p','muted','Без ИИ: 1–4 строки «узел → отношение → узел». Не добавляет и не выводит новые связи.');$('diagramStatus').before(help);
manual.onclick=()=>{if(busy)return;reset();try{if(snapshot!==JSON.stringify(project)||selected!==anchor)throw Error('Проект изменился. Откройте окно заново.');const material=$('diagramMaterial').value.trim();showCandidate(explicitRelations(material),material)}catch(e){status(e.message)}};
$('diagramRun').onclick=async()=>{if(busy)return;reset();const material=$('diagramMaterial').value.trim(),model=$('diagramModel').value;if(!material||!model){status('Введите материал и выберите локальную модель.');return}if(snapshot!==JSON.stringify(project)||selected!==anchor){status('Проект изменился. Откройте окно заново.');return}lock(true);status('Локальная модель извлекает связи…');try{const d=await request('/api/diagram',{material,model});if(snapshot!==JSON.stringify(project)||selected!==anchor)throw Error('Проект изменился. Откройте окно заново.');showCandidate(validateRelations(d.relations,material),material);}catch(e){status(e.message)}finally{lock(false)}};
$('diagramApply').onclick=()=>{if(!current||busy)return;if(snapshot!==JSON.stringify(project)||selected!==anchor){reset();status('Проект изменился. Откройте окно заново.');return}if(project.slides.length>=100){status('Максимум 100 слайдов');return}project.slides.splice(anchor+1,0,current);selected=anchor+1;reset();$('diagramDialog').hidden=true;changed();notice('Добавлена редактируемая схема. Исходный слайд сохранён.');};
})();
