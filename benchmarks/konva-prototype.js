'use strict';
// Isolated evaluation adapter. Not loaded by the production editor.
// Keep the existing project format as the single source of truth.
(()=>{
 const W=960,H=540;
 const supported=new Set(['text','rect','ellipse','roundRect','photo']);
 const clone=x=>JSON.parse(JSON.stringify(x));
 const finite=(...n)=>n.every(Number.isFinite);
 const visible=o=>!o.hidden&&(o.opacity??100)>0;
 const round=n=>Math.round(n*10000)/10000;
 const px=(v,axis)=>v*axis/100;
 function safePhoto(url){
  return typeof url==='string'&&url.length<=8000000&&/^data:image\/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=]+$/i.test(url);
 }
 function supportedSlide(slide,theme){
  return slide?.layout==='free'&&Array.isArray(slide.elements)&&slide.elements.length<=40&&
   !theme.gradient&&slide.elements.every(o=>!visible(o)||supported.has(o.kind)&&
    (!o.shadow||o.shadow==='none')&&!o.appearStep&&finite(o.x,o.y,o.w,o.h)&&
    o.x>=0&&o.y>=0&&o.w>0&&o.h>0&&o.x+o.w<=100.001&&o.y+o.h<=100.001&&
    (o.kind!=='photo'||safePhoto(o.image)));
 }
 function imageLoad(url){
  if(!safePhoto(url))return Promise.reject(Error('Only embedded raster images are supported'));
  return new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(img);img.onerror=()=>reject(Error('Invalid embedded image'));img.src=url});
 }
 function selectionFor(elements,indices){
  if(!Array.isArray(indices)||indices.some(i=>!Number.isInteger(i)||i<0||i>=elements.length))return [];
  const selected=new Set();
  for(const i of indices){
   const o=elements[i],members=o.group?elements.map((m,j)=>m.group===o.group?j:-1).filter(j=>j>=0):[i];
   if(members.some(j=>!visible(elements[j])||elements[j].locked))continue;
   members.forEach(j=>selected.add(j));
  }
  return [...selected].sort((a,b)=>a-b);
 }
 function geometryProposal(source,changes){
  const next=clone(source);
  const selected=selectionFor(source.elements,changes.map(c=>c.index));
  if(selected.length!==changes.length||new Set(changes.map(c=>c.index)).size!==changes.length||
      changes.some(c=>!selected.includes(c.index)))throw Error('Protected or incomplete selection');
  for(const c of changes){
   const o=source.elements[c.index],min=['text','photo'].includes(o.kind)?5:.2;
   if(!finite(c.x,c.y,c.w,c.h)||c.w<min||c.h<min||c.x<0||c.y<0||c.x+c.w>100.0001||c.y+c.h>100.0001)
    throw Error('Object would leave slide or become too small');
   Object.assign(next.elements[c.index],{x:round(c.x),y:round(c.y),w:round(c.w),h:round(c.h)});
  }
  return next;
 }
 async function create(container,source,theme){
  const K=window.Konva;
  if(!K||!supportedSlide(source,theme))throw Error('Unsupported slide or missing Konva');
  const original=clone(source),snapshot=JSON.stringify(source),images=new Map(),nodes=new Map();
  await Promise.all(source.elements.map(async(o,i)=>{if(visible(o)&&o.kind==='photo')images.set(i,await imageLoad(o.image))}));
  const stage=new K.Stage({container,width:W,height:H}),layer=new K.Layer();
  stage.add(layer);layer.add(new K.Rect({width:W,height:H,fill:theme.bg,listening:false}));
  let selected=[],pending=null;
  for(const [i,o] of original.elements.entries()){
   if(!visible(o))continue;
   const box=new K.Group({x:px(o.x,W),y:px(o.y,H),width:px(o.w,W),height:px(o.h,H),
       draggable:false,opacity:(o.opacity??100)/100});
   const w=box.width(),h=box.height();
   // An invisible hit rectangle gives consistent selection even for small text.
   box.add(new K.Rect({width:w,height:h,fill:'rgba(0,0,0,0.001)'}));
   if(o.kind==='text'){
    box.add(new K.Text({text:o.text,width:w,height:h,padding:0,fill:o.color,fontSize:(o.font||24)/9.6*W/100,
      fontFamily:o.fontFace||theme.font,fontStyle:[o.italic?'italic':'',o.bold?'bold':''].filter(Boolean).join(' ')||'normal',
      textDecoration:o.underline?'underline':'',align:o.align||'left',
      verticalAlign:o.verticalAlign==='mid'?'middle':o.verticalAlign||'middle',lineHeight:(o.lineSpacing??115)/100,
      letterSpacing:(o.letterSpacing??0)/9.6*W/100,wrap:'word',listening:false}));
   }else if(o.kind==='ellipse'){
    box.add(new K.Ellipse({x:w/2,y:h/2,radiusX:w/2,radiusY:h/2,fill:o.color,listening:false}));
   }else if(o.kind==='photo'){
    const img=images.get(i),scale=Math.min(w/img.naturalWidth,h/img.naturalHeight);
    const iw=img.naturalWidth*scale,ih=img.naturalHeight*scale;
    box.add(new K.Image({x:(w-iw)/2,y:(h-ih)/2,width:iw,height:ih,image:img,listening:false}));
   }else{
    box.add(new K.Rect({width:w,height:h,fill:o.color,cornerRadius:o.kind==='roundRect'?Math.min(w,h)*.15:0,listening:false}));
   }
   layer.add(box);nodes.set(i,box);
   box.on('click tap',event=>{event.cancelBubble=true;select(event.evt?.shiftKey?[...selected,i]:[i])});
  }
  const transformer=new K.Transformer({rotateEnabled:false,flipEnabled:false,keepRatio:false,
   enabledAnchors:['top-left','top-right','bottom-left','bottom-right'],
   boundBoxFunc:(oldBox,newBox)=>newBox.width<5||newBox.height<5||newBox.x<0||newBox.y<0||
       newBox.x+newBox.width>W||newBox.y+newBox.height>H?oldBox:newBox});
  layer.add(transformer);
  function select(indices){
   selected=selectionFor(original.elements,indices);
   transformer.nodes(selected.map(i=>nodes.get(i)));
   for(const [i,n] of nodes)n.draggable(selected.length===1&&selected[0]===i);
   layer.batchDraw();
   return selected.slice();
  }
  function changesFromNodes(){
   return [...nodes.keys()].map(index=>{
    const n=nodes.get(index);
    return {index,x:n.x()/W*100,y:n.y()/H*100,w:n.width()*n.scaleX()/W*100,h:n.height()*n.scaleY()/H*100};
   }).filter(c=>{const o=original.elements[c.index];return ['x','y','w','h'].some(k=>Math.abs(c[k]-o[k])>.00001)});
  }
  function restore(deck=original){
   for(const [i,n] of nodes){const o=deck.elements[i];n.position({x:px(o.x,W),y:px(o.y,H)});n.scale({x:o.w/original.elements[i].w,y:o.h/original.elements[i].h})}
   transformer.forceUpdate();layer.batchDraw();
  }
  function propose(){
   try{
    const changes=changesFromNodes(),byId=new Map(changes.map(c=>[c.index,c]));
    // If one member of a group changed, include every group member.
    const all=selectionFor(original.elements,changes.map(c=>c.index));
    for(const i of all)if(!byId.has(i)){const {x,y,w,h}=original.elements[i];byId.set(i,{index:i,x,y,w,h})}
    pending=geometryProposal(original,[...byId.values()]);return clone(pending)
   }catch(e){restore(pending||original);throw e}
  }
  // Prototype never edits the live document. The caller must explicitly apply
  // a validated proposal after checking the exact original snapshot.
  for(const n of nodes.values())n.on('dragend transformend',()=>{try{propose()}catch{}});
  stage.on('click tap',event=>{if(event.target===stage||event.target===layer.children[0])select([])});
  function moveSelection(dx,dy){
   if(!finite(dx,dy)||!selected.length)throw Error('Select objects first');
   selected.forEach(i=>{const n=nodes.get(i);n.position({x:n.x()+px(dx,W),y:n.y()+px(dy,H)})});
   return propose();
  }
  function accept(current){
   if(JSON.stringify(current)!==snapshot)throw Error('Source changed during preview');
   if(!pending)throw Error('No valid proposal');
   return clone(pending);
  }
  layer.draw();
  return {stage,layer,nodes,select,moveSelection,propose,accept,
    discard:()=>{pending=null;restore()},destroy:()=>stage.destroy()};
 }
 window.KonvaPrototype=Object.freeze({create,supportedSlide,selectionFor,geometryProposal});
})();
