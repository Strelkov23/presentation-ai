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
   if(job.item){const ix=freeItems().indexOf(job.item);if(ix<0||job.item.locked||job.item.hidden||job.item.group&&freeItems().some(o=>o.group===job.item.group&&(o.locked||o.hidden)))throw Error('Выбранный объект изменился или защищён');job.item.image=img.data;job.item.alt=clean(file.name,200);elementIndex=ix;}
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
