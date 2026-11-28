// Independent CPU inference backend. Model weights are downloaded locally;
// prompts and documents are processed inside this worker, not sent to an API.
'use strict';
let generator=null,TextStreamer=null,loading=false,generating=false;
async function initialize(){
 if(generator){self.postMessage({kind:'cpu-ready'});return}
 if(loading)return;
 loading=true;
 try{
  const lib=await import('https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.4/dist/transformers.web.js');
  lib.env.allowLocalModels=false;
  // GitHub Pages does not provide cross-origin isolation for WASM threads.
  lib.env.backends.onnx.wasm.numThreads=1;
  TextStreamer=lib.TextStreamer;
  generator=await lib.pipeline('text-generation','onnx-community/Qwen2.5-0.5B-Instruct',{
   device:'wasm',dtype:'q4',
   progress_callback:p=>{
    if(p.status==='progress'&&Number.isFinite(p.progress)){
     self.postMessage({kind:'cpu-progress',message:'Загрузка облегчённой модели: '+Math.round(p.progress)+'%…'});
    }else if(p.status==='done'){self.postMessage({kind:'cpu-progress',message:'Подготовка файлов модели…'})}
   }
  });
  self.postMessage({kind:'cpu-ready'});
 }catch(e){generator=null;self.postMessage({kind:'cpu-init-error',message:String(e?.message||e)})}
 finally{loading=false}
}
async function generate(d){
 if(!generator||generating){self.postMessage({kind:'cpu-error',id:d.id,message:'Модель не готова или уже отвечает.'});return}
 generating=true;
 try{
  let streamed='';
  const streamer=new TextStreamer(generator.tokenizer,{skip_prompt:true,skip_special_tokens:true,callback_function:text=>{
   if(typeof text==='string'&&text){streamed+=text;self.postMessage({kind:'cpu-delta',id:d.id,text})}
  }});
  const result=await generator(d.messages,{max_new_tokens:Math.max(32,Math.min(1800,Number(d.maxTokens)||800)),do_sample:false,return_full_text:false,streamer});
  // Transformers.js chat output may contain either a string or message list.
  if(!streamed.trim()){
   const value=result?.[0]?.generated_text;
   const text=typeof value==='string'?value:Array.isArray(value)?value.filter(m=>m.role==='assistant').at(-1)?.content:'';
   if(typeof text==='string'&&text.trim())self.postMessage({kind:'cpu-delta',id:d.id,text});
  }
  self.postMessage({kind:'cpu-done',id:d.id});
 }catch(e){self.postMessage({kind:'cpu-error',id:d.id,message:String(e?.message||e)})}
 finally{generating=false}
}
self.onmessage=e=>{const d=e.data;if(d?.kind==='cpu-init')void initialize();else if(d?.kind==='cpu-generate')void generate(d)};
