'use strict';
// Free canvas photographs are embedded in project JSON; no network or object URL required.
let encodeLocalPhoto;
(()=>{
 let intent=null,uploadSerial=0;
 const picker=$('freePhotoFile');
 function choose(replace=false){const target=slide(),item=replace?freeItems()[elementIndex]:null;if(replace&&item?.kind!=='photo')return;intent={target,item,before:JSON.stringify(target),serial:++uploadSerial};picker.click()}
 $('quickPhoto').onclick=()=>choose();$('addPhoto').onclick=()=>choose();$('replacePhoto').onclick=()=>choose(true);
 $('photoAlt').onchange=()=>{const item=freeItems()[elementIndex];if(item?.kind==='photo'){item.alt=clean($('photoAlt').value,200);changed()}};
 async function encode(file, maxEdge=1400, maxLength=1000000){
  if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>15e6)throw Error('Выберите PNG, JPEG или WebP до 15 МБ');
  const bitmap=await createImageBitmap(file);try{
   const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true});let scale=Math.min(1,maxEdge/Math.max(bitmap.width,bitmap.height));
   for(let tries=0;tries<8;tries++){
    canvas.width=Math.max(1,Math.round(bitmap.width*scale));canvas.height=Math.max(1,Math.round(bitmap.height*scale));ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
    const px=ctx.getImageData(0,0,canvas.width,canvas.height).data;let transparent=false;for(let i=3;i<px.length;i+=4){if(px[i]<255){transparent=true;break}}
    const data=canvas.toDataURL(transparent?'image/png':'image/jpeg',.84);if(data.length<=maxLength && validImage(data))return {data,width:canvas.width,height:canvas.height};scale*=.72;
   }throw Error('Не удалось уменьшить изображение до лимита хранения');
  }finally{bitmap.close()}
 }
 encodeLocalPhoto=encode;
 picker.onchange=async()=>{const file=picker.files[0],job=intent;picker.value='';intent=null;if(!file||!job)return;try{
   const img=await encode(file);if(job.serial!==uploadSerial)return;if(!project.slides.includes(job.target)||slide()!==job.target||JSON.stringify(job.target)!==job.before)throw Error('Слайд изменился во время загрузки. Повторите операцию.');
   if(job.item){const ix=freeItems().indexOf(job.item);if(ix<0||job.item.locked||job.item.hidden||job.item.group&&freeItems().some(o=>o.group===job.item.group&&(o.locked||o.hidden)))throw Error('Выбранный объект изменился или защищён');job.item.image=img.data;delete job.item.original;job.item.alt=clean(file.name,200);elementIndex=ix;}
   else{
    if(job.target.layout!=='free'){
     if(project.slides.length>=100)throw Error('Максимум 100 слайдов');
     if(!confirm('Добавить отдельный свободный слайд с фотографией? Текущий слайд будет сохранён.'))return;
     project.slides.splice(++selected,0,{...blank(),layout:'free',heading:'Иллюстрация',elements:[]});elementSlide=slide();
    }
    const result=photoInsertion(slide(),img,file.name);if(result.overlap&&!confirm('На слайде нет достаточно свободного места. Добавить фотографию поверх существующих объектов?'))return;Object.assign(slide(),result.next);elementIndex=result.index;
   }
   document.querySelector('.workspace').classList.remove('props-closed');changed();
  }catch(e){if(job.serial===uploadSerial)notice(e.message||'Не удалось загрузить фото')}
 };
})();
// Reversible photo editing: the original is kept separately; export uses the rendered bitmap.
(()=>{
 const open=E('button','','Кадрирование и эффекты');open.type='button';open.id='photoEditOpen';$('replacePhoto').after(open);
 const d=E('dialog');d.id='photoEditDialog';d.setAttribute('aria-labelledby','photoEditTitle');d.style.cssText='width:min(640px,94vw);max-height:90vh;overflow:auto;border:1px solid var(--line);border-radius:14px;background:var(--panel);color:inherit;padding:20px';
 d.innerHTML='<h2 id="photoEditTitle">Редактор фотографии</h2><p class="muted">Обработка выполняется на устройстве. После применения сохраняется исходное изображение; новый результат экспортируется как фотография.</p><canvas id="photoEditPreview" style="width:100%;max-height:300px;object-fit:contain;background:repeating-conic-gradient(#ddd 0% 25%,#fff 0% 50%) 0/16px 16px;border:1px solid var(--line)"></canvas><div class="fields"><label>Основа обработки<select id="photoEditBase"><option value="original">Исходная фотография</option><option value="current">Текущий результат</option></select></label><div class="freegrid"><label>Поворот<select id="photoRotation"><option value="0">0°</option><option value="90">90°</option><option value="180">180°</option><option value="270">270°</option></select></label><label>Отражение<select id="photoMirror"><option value="none">Нет</option><option value="horizontal">По горизонтали</option><option value="vertical">По вертикали</option></select></label></div><label>Кадрирование<select id="photoCrop"><option value="original">Исходные пропорции</option><option value="frame">По рамке объекта</option><option value="square">Квадрат</option><option value="circle">Круглая маска</option></select></label><div id="photoSliders" class="freegrid"></div><label>Фильтр<select id="photoFilter"><option value="none">Без фильтра</option><option value="grayscale(1)">Чёрно-белый</option><option value="sepia(0.8)">Сепия</option><option value="saturate(1.5)">Насыщенный</option></select></label></div><p id="photoEditStatus" role="status" class="muted"></p><div class="actions"><button id="photoEditReset" type="button">Вернуть оригинал</button><button id="photoEditCancel" type="button">Отмена</button><button id="photoEditApply" class="primary" type="button">Применить</button></div>';
 document.body.append(d);
 const specs=[['photoZoom','Приближение',100,300,100],['photoPanX','Положение X',0,100,50],['photoPanY','Положение Y',0,100,50],['photoBrightness','Яркость',50,150,100],['photoContrast','Контраст',50,150,100]];
 for(const [id,title,min,max,value] of specs){const l=E('label','',title+' '),out=E('output','',String(value)),r=E('input');r.type='range';r.id=id;r.min=min;r.max=max;r.value=value;r.style.width='100%';l.append(out,r);$('photoSliders').append(l);r.oninput=()=>{out.textContent=r.value;preview()}}
 const cv=$('photoEditPreview'),ctx=cv.getContext('2d');let job=null,bitmap=null,serial=0,baseSerial=0;
 function guarded(item){return !item||item.kind!=='photo'||item.locked||item.hidden||item.group&&freeItems().some(o=>o.group===item.group&&(o.locked||o.hidden))}
 function valid(){return job&&slide()===job.slide&&freeItems().includes(job.item)&&!guarded(job.item)&&job.item.image===job.image&&job.item.w===job.w&&job.item.h===job.h}
 function defaults(){for(const [id,title,min,max,value] of specs){$(id).value=value;$(id).previousElementSibling.textContent=value}$('photoCrop').value='original';$('photoFilter').value='none';$('photoRotation').value='0';$('photoMirror').value='none';$('photoEditBase').value='original'}
 function preview(){
  if(!bitmap||!job)return;
  // Transform the input before fitting/cropping; the exported image uses exactly this preview.
  const degrees=Number($('photoRotation').value),mirror=$('photoMirror').value,sw=bitmap.naturalWidth,sh=bitmap.naturalHeight,quarter=degrees===90||degrees===270;
  let input=bitmap,iw=sw,ih=sh;
  if(degrees||mirror!=='none'){
   const temp=document.createElement('canvas');iw=temp.width=quarter?sh:sw;ih=temp.height=quarter?sw:sh;
   const tc=temp.getContext('2d');tc.translate(iw/2,ih/2);tc.scale(mirror==='horizontal'?-1:1,mirror==='vertical'?-1:1);tc.rotate(degrees*Math.PI/180);tc.drawImage(bitmap,-sw/2,-sh/2);input=temp;
  }
  const mode=$('photoCrop').value,ratio=mode==='original'?iw/ih:mode==='frame'?job.w*16/(job.h*9):1;
  const w=Math.max(1,Math.round(1000*Math.min(1,ratio))),h=Math.max(1,Math.round(1000*Math.min(1,1/ratio)));
  cv.width=w;cv.height=h;
  const zoom=Number($('photoZoom').value)/100,scale=Math.max(w/iw,h/ih)*zoom,dw=iw*scale,dh=ih*scale;
  ctx.save();if(mode==='circle'){ctx.beginPath();ctx.arc(w/2,h/2,w/2,0,Math.PI*2);ctx.clip()}
  ctx.filter='brightness('+Number($('photoBrightness').value)/100+') contrast('+Number($('photoContrast').value)/100+') '+($('photoFilter').value==='none'?'':$('photoFilter').value);
  ctx.drawImage(input,-(dw-w)*Number($('photoPanX').value)/100,-(dh-h)*Number($('photoPanY').value)/100,dw,dh);ctx.restore()
 }
 function close(){serial++;baseSerial++;job=null;bitmap=null;d.close()}
 async function loadBase(){
  if(!job)return;const n=serial,bn=++baseSerial,current=$('photoEditBase').value==='current',data=current?job.image:job.original;
  bitmap=null;$('photoEditStatus').textContent='Загрузка…';$('photoEditApply').disabled=true;$('photoEditReset').disabled=true;
  try{
   const img=new Image();img.src=data;await img.decode();if(n!==serial||bn!==baseSerial)return;
   bitmap=img;preview();$('photoEditStatus').textContent=current?'Обработка текущего результата. Исходная фотография сохраняется.':'Настройки применяются к оригиналу, а не к предыдущему фильтру.';
   $('photoEditApply').disabled=false;$('photoEditReset').disabled=false
  }catch{if(n===serial&&bn===baseSerial)$('photoEditStatus').textContent='Не удалось декодировать фотографию.'}
 }
 open.onclick=()=>{const item=freeItems()[elementIndex];if(guarded(item)||d.open)return;job={slide:slide(),item,image:item.image,original:item.original||item.image,w:item.w,h:item.h};serial++;defaults();d.showModal();loadBase()};
 $('photoEditBase').onchange=loadBase;$('photoRotation').onchange=$('photoMirror').onchange=preview;
 $('photoCrop').onchange=$('photoFilter').onchange=preview;$('photoEditCancel').onclick=close;d.addEventListener('cancel',e=>{e.preventDefault();close()});
 $('photoEditReset').onclick=()=>{if(!valid()){close();notice('Объект изменился или защищён');return}job.item.image=job.original;delete job.item.original;close();changed()};
 $('photoEditApply').onclick=()=>{if(!valid()||!bitmap){close();notice('Объект изменился или защищён');return}try{preview();let result=cv.toDataURL('image/png');if(!validImage(result)){let temp=document.createElement('canvas');temp.width=cv.width;temp.height=cv.height;temp.getContext('2d').drawImage(cv,0,0);while(!validImage(result)&&Math.max(temp.width,temp.height)>64){const next=document.createElement('canvas');next.width=Math.max(1,Math.round(temp.width*.75));next.height=Math.max(1,Math.round(temp.height*.75));next.getContext('2d').drawImage(temp,0,0,next.width,next.height);temp=next;result=temp.toDataURL('image/png')}}if(!validImage(result))throw Error('Изображение превышает лимит хранения');job.item.original=job.original;job.item.image=result;close();changed();notice('Фото обработано; оригинал сохранён')}catch(e){$('photoEditStatus').textContent=e.message}};
})();
// Local background removal for flat, edge-connected colors. No model or network.
(()=>{
 const open=E('button','','Удалить фон');open.id='backgroundOpen';open.type='button';$('photoEditOpen').after(open);
 const d=E('dialog');d.id='backgroundDialog';d.setAttribute('aria-labelledby','backgroundTitle');d.style.cssText='width:min(650px,94vw);max-height:90vh;overflow:auto;background:var(--panel);color:inherit;border:1px solid var(--line);border-radius:14px;padding:18px';
 d.innerHTML='<h2 id="backgroundTitle">Удаление однотонного фона</h2><p class="muted">Выберите цвет фона или нажмите на исходное фото. Чтобы убрать фон в отверстии объекта, выберите режим точки и нажмите внутри отверстия. Сложные фоны, волосы и полупрозрачные детали требуют другой обработки.</p><div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px"><div><strong>Исходное фото</strong><canvas id="backgroundSource" style="width:100%;height:auto;cursor:crosshair"></canvas></div><div><strong>Результат</strong><canvas id="backgroundPreview" style="width:100%;height:auto;background:repeating-conic-gradient(#ddd 0% 25%,#fff 0% 50%) 0/16px 16px"></canvas></div></div><label for="backgroundMode">Область удаления</label><select id="backgroundMode"><option value="edges">Фон у краёв фото</option><option value="point">Только область в выбранной точке</option></select><label for="backgroundColor">Цвет фона</label><input id="backgroundColor" type="color" value="#ffffff"><label for="backgroundTolerance">Допуск цвета (0–100)</label><input id="backgroundTolerance" type="range" min="0" max="100" value="18"><output id="backgroundToleranceValue">18</output><p id="backgroundStatus" class="muted" role="status"></p><div class="actions"><button id="backgroundCancel" type="button">Отмена</button><button id="backgroundApply" class="primary" type="button">Применить прозрачность</button></div>';
 document.body.append(d);const src=$('backgroundSource'),out=$('backgroundPreview'),sc=src.getContext('2d',{willReadFrequently:true}),oc=out.getContext('2d');let job=null,source=null,serial=0,removed=0;
 function guarded(o){return !o||o.kind!=='photo'||o.hidden||o.locked||o.group&&freeItems().some(x=>x.group===o.group&&(x.hidden||x.locked))}
 function valid(){return job&&slide()===job.slide&&freeItems().includes(job.item)&&!guarded(job.item)&&job.item.image===job.image}
 function status(s){$('backgroundStatus').textContent=s}
 function close(){serial++;job=null;source=null;d.close()}
 let seed=null;
 function colorAt(x,y){const i=(y*src.width+x)*4;return '#'+Array.from(source.data.slice(i,i+3),v=>v.toString(16).padStart(2,'0')).join('')}
 function preview(){if(!source)return;const w=source.width,h=source.height,n=w*h,p=new Uint8ClampedArray(source.data),rgb=$('backgroundColor').value.match(/[\da-f]{2}/gi).map(x=>parseInt(x,16)),tol=Number($('backgroundTolerance').value),limit=(255*tol/100)**2*3;
  $('backgroundToleranceValue').textContent=String(tol);const seen=new Uint8Array(n),queue=new Int32Array(n);let head=0,tail=0;removed=0;
  function visit(k){if(seen[k])return;seen[k]=1;const i=k*4;if(p[i+3]&&((p[i]-rgb[0])**2+(p[i+1]-rgb[1])**2+(p[i+2]-rgb[2])**2)>limit)return;if(p[i+3]){p[i+3]=0;removed++}queue[tail++]=k}
  if ($('backgroundMode').value === 'point') {
   if (!seed) {
    oc.putImageData(source, 0, 0);
    $('backgroundApply').disabled = true;
    status('Нажмите в области, которую нужно удалить.');
    return;
   }
   visit(seed.y * w + seed.x);
  } else {
   for(let x=0;x<w;x++){visit(x);visit((h-1)*w+x)}
   for(let y=0;y<h;y++){visit(y*w);visit(y*w+w-1)}
  }
  while(head<tail){const k=queue[head++],x=k%w;if(x>0)visit(k-1);if(x<w-1)visit(k+1);if(k>=w)visit(k-w);if(k<n-w)visit(k+w)}
  oc.putImageData(new ImageData(p,w,h),0,0);let visible=0;for(let i=3;i<p.length;i+=4)if(p[i])visible++;$('backgroundApply').disabled=!removed||!visible;status(!visible?'Весь видимый объект удалён. Уменьшите допуск.':!removed?'Подходящий фон не найден. Выберите другой цвет или увеличьте допуск.':'Удалено '+Math.round(removed/n*100)+'% площади изображения. Проверьте края объекта.');
 }
 open.onclick=async()=>{const item=freeItems()[elementIndex];if(guarded(item)||d.open)return;job={slide:slide(),item,image:item.image};source=null;seed=null;$('backgroundMode').value='edges';const id=++serial;$('backgroundApply').disabled=true;$('backgroundTolerance').value=18;$('backgroundToleranceValue').textContent='18';src.width=out.width=1;src.height=out.height=1;status('Загрузка…');d.showModal();try{const im=new Image();im.src=job.image;await im.decode();if(id!==serial)return;const scale=Math.min(1,1400/Math.max(im.naturalWidth,im.naturalHeight));src.width=out.width=Math.max(1,Math.round(im.naturalWidth*scale));src.height=out.height=Math.max(1,Math.round(im.naturalHeight*scale));sc.drawImage(im,0,0,src.width,src.height);source=sc.getImageData(0,0,src.width,src.height);$('backgroundColor').value=colorAt(0,0);preview()}catch{if(id===serial)status('Не удалось открыть фото')}};
 src.onclick=e=>{if(!source)return;const r=src.getBoundingClientRect(),x=Math.max(0,Math.min(src.width-1,Math.floor((e.clientX-r.left)*src.width/r.width))),y=Math.max(0,Math.min(src.height-1,Math.floor((e.clientY-r.top)*src.height/r.height)));seed={x,y};$('backgroundColor').value=colorAt(x,y);preview()};
 $('backgroundMode').onchange=preview;
 $('backgroundColor').oninput=preview;$('backgroundTolerance').oninput=()=>{$('backgroundToleranceValue').textContent=$('backgroundTolerance').value};$('backgroundTolerance').onchange=preview;$('backgroundCancel').onclick=close;d.addEventListener('cancel',e=>{e.preventDefault();close()});
 $('backgroundApply').onclick=()=>{if(!valid()||!source){close();notice('Объект изменился или защищён');return}try{preview();if($('backgroundApply').disabled)return;let cv=out,result=cv.toDataURL('image/png');while(!validImage(result)&&Math.max(cv.width,cv.height)>64){const next=document.createElement('canvas');next.width=Math.max(1,Math.round(cv.width*.75));next.height=Math.max(1,Math.round(cv.height*.75));next.getContext('2d').drawImage(cv,0,0,next.width,next.height);cv=next;result=cv.toDataURL('image/png')}if(!validImage(result))throw Error('Превышен лимит размера изображения');job.item.original=job.item.original||job.item.image;job.item.image=result;close();changed();notice('Фон удалён; оригинал сохранён')}catch(e){status(e.message)}};
})();
