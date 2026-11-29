// Independent CPU inference backend. Model weights are downloaded locally;
// prompts and documents are processed inside this worker, not sent to an API.
'use strict';
let generator=null,TextStreamer=null,InterruptableStoppingCriteria=null,loading=false,generating=false;
// The package-root CDN entry resolves bare ONNX imports; the raw web build does not.
const RUNTIME='https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.7.4';
async function initialize(){
 if(generator){self.postMessage({kind:'cpu-ready'});return}
 if(loading)return;
 loading=true;
 try{
  const lib=await import(RUNTIME);
  lib.env.allowLocalModels=false;
  // GitHub Pages does not provide cross-origin isolation for WASM threads.
  lib.env.backends.onnx.wasm.numThreads=1;
  TextStreamer=lib.TextStreamer;
  InterruptableStoppingCriteria=lib.InterruptableStoppingCriteria;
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
// Stop on a complete, explicitly requested answer only. The main thread
// still validates every slide, source quote, and duplicate before accepting it.
function compactAnswerComplete(text,prompt){
 const s=String(text||'').trim();
 if(/Ответь на вопрос для слайда\./u.test(prompt)){
  // Wait for two complete sentences, rather than a JSON delimiter the small
  // model may never emit. The main thread checks the complete answer.
  if(s.length<70||s.length>350||/^[{[]/u.test(s)||!/[.!?…]["»”)]?$/u.test(s))return false;
  if(/(?:формат(?:а|ом|е|у)?\s+ответа|формат(?:а|ом|е|у)?\s*,\s*котор(?:ый|ого|ым|ом)|пример(?:ных|ные)? предложени[йя]|(?:^|\n)\s*(?:\*\*)?слайд\s+\d+\s*[:.]|(?:^|\n)\s*\d+\.\s*\*\*)/iu.test(s))return false;
  const sentences=s.replace(/^(?:конечно[!.]\s*|ответ\s*:\s*)/iu,'');
  if(sentences.length<70)return false;
  return (sentences.match(/[.!?…](?=\s|$)/gu)||[]).length>=2;
 }
 if(!/Напиши ОДИН содержательный слайд/u.test(prompt))return false;
 if(/(?:^|\n)ЗАГОЛОВОК:\s*\S/u.test(s)&&/(?:^|\n)ТЕЗИСЫ:\s*\S/u.test(s)&&/(?:^|\n)КОНЕЦ\s*$/u.test(s))return true;
 const json=s.replace(/^\x60\x60\x60(?:json)?\s*/iu,'').replace(/\s*\x60\x60\x60$/u,'');
 try{
  const d=JSON.parse(json),a=d?.slides;
  return Array.isArray(a)&&a.length===1&&typeof a[0]?.heading==='string'&&!!a[0].heading.trim()&&typeof a[0]?.body==='string'&&!!a[0].body.trim();
 }catch{return false}
}
async function generate(d){
 if(!generator||generating){self.postMessage({kind:'cpu-error',id:d.id,message:'Модель не готова или уже отвечает.'});return}
 generating=true;
 try{
  let streamed='',lastHeartbeat=0,tokens=0;
  const userPrompt=d.messages?.at(-1)?.content||'';
  const compact=d.messages?.[0]?.content==='Отвечай на вопросы по-русски кратко и по существу.';
  const prompt=compact?'Ответь на вопрос для слайда.\n'+userPrompt:userPrompt;
  const stopping=new InterruptableStoppingCriteria();
  const streamer=new TextStreamer(generator.tokenizer,{skip_prompt:true,skip_special_tokens:true,
   token_callback_function:values=>{
    tokens+=values.length;
    const now=Date.now();
    if(now-lastHeartbeat>=2000){lastHeartbeat=now;self.postMessage({kind:'cpu-heartbeat',id:d.id,tokens})}
   },
   callback_function:text=>{
    if(typeof text==='string'&&text){
     streamed+=text;self.postMessage({kind:'cpu-delta',id:d.id,text});
     if(compactAnswerComplete(streamed,prompt))stopping.interrupt();
    }
   }
  });
  const result=await generator(d.messages,{max_new_tokens:Math.max(32,Math.min(1800,Number(d.maxTokens)||800)),do_sample:false,return_full_text:false,streamer,stopping_criteria:[stopping],repetition_penalty:1.08});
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
