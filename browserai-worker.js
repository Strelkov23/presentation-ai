// Load inference in a dedicated worker, keeping the editor responsive.
(async()=>{
 try{
  let runtime;
  try{runtime=await import('https://esm.run/@mlc-ai/web-llm@0.2.86')}
  catch{runtime=await import('https://cdn.jsdelivr.net/npm/@mlc-ai/web-llm@0.2.86/+esm')}
  const handler=new runtime.WebWorkerMLCEngineHandler();
  self.onmessage=event=>handler.onmessage(event);
  self.postMessage({kind:'presentation-worker-ready'});
 }catch(e){self.postMessage({kind:'presentation-worker-error',message:String(e?.message||e)})}
})();
