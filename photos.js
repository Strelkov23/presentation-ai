'use strict';
// Free canvas photographs are embedded in project JSON; no network or object URL required.
let encodeLocalPhoto;
(()=>{
 let intent=null;
 const picker=$('freePhotoFile');
 function choose(replace=false){const target=slide(),item=replace?freeItems()[elementIndex]:null;if(replace&&item?.kind!=='photo')return;intent={target,item};picker.click()}
 $('quickPhoto').onclick=()=>choose();$('addPhoto').onclick=()=>choose();$('replacePhoto').onclick=()=>choose(true);
 $('photoAlt').onchange=()=>{const item=freeItems()[elementIndex];if(item?.kind==='photo'){item.alt=clean($('photoAlt').value,200);changed()}};
 async function encode(file){
  if(!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>15e6)throw Error('Выберите PNG, JPEG или WebP до 15 МБ');
  const bitmap=await createImageBitmap(file);try{
   const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true});let scale=Math.min(1,1400/Math.max(bitmap.width,bitmap.height));
   for(let tries=0;tries<8;tries++){
    canvas.width=Math.max(1,Math.round(bitmap.width*scale));canvas.height=Math.max(1,Math.round(bitmap.height*scale));ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
    const px=ctx.getImageData(0,0,canvas.width,canvas.height).data;let transparent=false;for(let i=3;i<px.length;i+=4){if(px[i]<255){transparent=true;break}}
    const data=canvas.toDataURL(transparent?'image/png':'image/jpeg',.84);if(validImage(data))return {data,width:canvas.width,height:canvas.height};scale*=.72;
   }throw Error('Не удалось уменьшить изображение до лимита хранения');
  }finally{bitmap.close()}
 }
 encodeLocalPhoto=encode;
 picker.onchange=async()=>{const file=picker.files[0],job=intent;picker.value='';intent=null;if(!file||!job)return;try{
   const img=await encode(file);if(!project.slides.includes(job.target)||slide()!==job.target)throw Error('Слайд изменился во время загрузки. Повторите операцию.');
   if(job.item){const ix=freeItems().indexOf(job.item);if(ix<0||job.item.locked||job.item.hidden||job.item.group&&freeItems().some(o=>o.group===job.item.group&&(o.locked||o.hidden)))throw Error('Выбранный объект изменился или защищён');job.item.image=img.data;delete job.item.original;job.item.alt=clean(file.name,200);elementIndex=ix;}
   else{
    if(job.target.layout!=='free'){
     if(project.slides.length>=100)throw Error('Максимум 100 слайдов');
     if(!confirm('Добавить отдельный свободный слайд с фотографией? Текущий слайд будет сохранён.'))return;
     project.slides.splice(++selected,0,{...blank(),layout:'free',heading:'Иллюстрация',elements:[]});elementSlide=slide();
    }
    const arr=freeItems();if(arr.length>=40)throw Error('Максимум 40 элементов на слайде');
    const ratio=img.width/img.height*9/16,w=Math.min(60,55*ratio),h=Math.min(55,60/ratio);
    arr.push(validElements([{kind:'photo',image:img.data,alt:file.name,x:(100-Math.max(w,5))/2,y:(100-Math.max(h,5))/2,w:Math.max(w,5),h:Math.max(h,5)}])[0]);elementIndex=arr.length-1;
   }
   document.querySelector('.workspace').classList.remove('props-closed');changed();
  }catch(e){notice(e.message||'Не удалось загрузить фото')}
 };
})();
// Reversible photo editing: the original is kept separately; export uses the rendered bitmap.
(()=>{
 const open=E('button','','Кадрирование и эффекты');open.type='button';open.id='photoEditOpen';$('replacePhoto').after(open);
 const d=E('dialog');d.id='photoEditDialog';d.setAttribute('aria-labelledby','photoEditTitle');d.style.cssText='width:min(640px,94vw);max-height:90vh;overflow:auto;border:1px solid var(--line);border-radius:14px;background:var(--panel);color:inherit;padding:20px';
 d.innerHTML='<h2 id="photoEditTitle">Редактор фотографии</h2><p class="muted">Обработка выполняется на устройстве. После применения сохраняется исходное изображение; новый результат экспортируется как фотография.</p><canvas id="photoEditPreview" style="width:100%;max-height:300px;object-fit:contain;background:repeating-conic-gradient(#ddd 0% 25%,#fff 0% 50%) 0/16px 16px;border:1px solid var(--line)"></canvas><div class="fields"><label>Кадрирование<select id="photoCrop"><option value="original">Исходные пропорции</option><option value="frame">По рамке объекта</option><option value="square">Квадрат</option><option value="circle">Круглая маска</option></select></label><div id="photoSliders" class="freegrid"></div><label>Фильтр<select id="photoFilter"><option value="none">Без фильтра</option><option value="grayscale(1)">Чёрно-белый</option><option value="sepia(0.8)">Сепия</option><option value="saturate(1.5)">Насыщенный</option></select></label></div><p id="photoEditStatus" role="status" class="muted"></p><div class="actions"><button id="photoEditReset" type="button">Вернуть оригинал</button><button id="photoEditCancel" type="button">Отмена</button><button id="photoEditApply" class="primary" type="button">Применить</button></div>';
 document.body.append(d);
 const specs=[['photoZoom','Приближение',100,300,100],['photoPanX','Положение X',0,100,50],['photoPanY','Положение Y',0,100,50],['photoBrightness','Яркость',50,150,100],['photoContrast','Контраст',50,150,100]];
 for(const [id,title,min,max,value] of specs){const l=E('label','',title+' '),out=E('output','',String(value)),r=E('input');r.type='range';r.id=id;r.min=min;r.max=max;r.value=value;r.style.width='100%';l.append(out,r);$('photoSliders').append(l);r.oninput=()=>{out.textContent=r.value;preview()}}
 const cv=$('photoEditPreview'),ctx=cv.getContext('2d');let job=null,bitmap=null,serial=0;
 function guarded(item){return !item||item.kind!=='photo'||item.locked||item.hidden||item.group&&freeItems().some(o=>o.group===item.group&&(o.locked||o.hidden))}
 function valid(){return job&&slide()===job.slide&&freeItems().includes(job.item)&&!guarded(job.item)&&job.item.image===job.image&&job.item.w===job.w&&job.item.h===job.h}
 function defaults(){for(const [id,title,min,max,value] of specs){$(id).value=value;$(id).previousElementSibling.textContent=value}$('photoCrop').value='original';$('photoFilter').value='none'}
 function preview(){if(!bitmap||!job)return;const mode=$('photoCrop').value,iw=bitmap.naturalWidth,ih=bitmap.naturalHeight,ratio=mode==='original'?iw/ih:mode==='frame'?job.w*16/(job.h*9):1;const w=Math.max(1,Math.round(1000*Math.min(1,ratio))),h=Math.max(1,Math.round(w/ratio));cv.width=w;cv.height=h;const zoom=Number($('photoZoom').value)/100,scale=Math.max(w/iw,h/ih)*zoom,dw=iw*scale,dh=ih*scale;ctx.save();if(mode==='circle'){ctx.beginPath();ctx.arc(w/2,h/2,w/2,0,Math.PI*2);ctx.clip()}ctx.filter='brightness('+Number($('photoBrightness').value)/100+') contrast('+Number($('photoContrast').value)/100+') '+($('photoFilter').value==='none'?'':$('photoFilter').value);ctx.drawImage(bitmap,-(dw-w)*Number($('photoPanX').value)/100,-(dh-h)*Number($('photoPanY').value)/100,dw,dh);ctx.restore()}
 function close(){serial++;job=null;bitmap=null;d.close()}
 open.onclick=async()=>{const item=freeItems()[elementIndex];if(guarded(item)||d.open)return;job={slide:slide(),item,image:item.image,original:item.original||item.image,w:item.w,h:item.h};const n=++serial;defaults();$('photoEditStatus').textContent='Загрузка…';$('photoEditApply').disabled=true;$('photoEditReset').disabled=true;d.showModal();try{const img=new Image();img.src=job.original;await img.decode();if(n!==serial)return;bitmap=img;preview();$('photoEditStatus').textContent='Настройки применяются к оригиналу, а не к предыдущему фильтру.';$('photoEditApply').disabled=false;$('photoEditReset').disabled=false}catch{if(n===serial)$('photoEditStatus').textContent='Не удалось декодировать фотографию.'}};
 $('photoCrop').onchange=$('photoFilter').onchange=preview;$('photoEditCancel').onclick=close;d.addEventListener('cancel',e=>{e.preventDefault();close()});
 $('photoEditReset').onclick=()=>{if(!valid()){close();notice('Объект изменился или защищён');return}job.item.image=job.original;delete job.item.original;close();changed()};
 $('photoEditApply').onclick=()=>{if(!valid()||!bitmap){close();notice('Объект изменился или защищён');return}try{preview();let result=cv.toDataURL('image/png');if(!validImage(result)){let temp=document.createElement('canvas');temp.width=cv.width;temp.height=cv.height;temp.getContext('2d').drawImage(cv,0,0);while(!validImage(result)&&temp.width>64&&temp.height>64){const next=document.createElement('canvas');next.width=Math.round(temp.width*.75);next.height=Math.round(temp.height*.75);next.getContext('2d').drawImage(temp,0,0,next.width,next.height);temp=next;result=temp.toDataURL('image/png')}}if(!validImage(result))throw Error('Изображение превышает лимит хранения');job.item.original=job.original;job.item.image=result;close();changed();notice('Фото обработано; оригинал сохранён')}catch(e){$('photoEditStatus').textContent=e.message}};
})();
