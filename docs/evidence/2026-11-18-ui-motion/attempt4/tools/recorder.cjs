/* Records real Edge CDP screencast frames and encodes their original timing with native MediaRecorder. */
'use strict';
const fs=require('fs'),path=require('path'),crypto=require('crypto'),{performance}=require('perf_hooks');
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function encode(browser,frames,duration,width,height){
 const context=await browser.newContext();const page=await context.newPage();
 try{return await page.evaluate(async({frames,duration,width,height})=>{
  const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;document.body.append(canvas);
  const ctx=canvas.getContext('2d'),images=await Promise.all(frames.map(f=>new Promise((resolve,reject)=>{const i=new Image();i.onload=()=>resolve(i);i.onerror=reject;i.src='data:image/jpeg;base64,'+f.data;})));
  const mime=['video/webm;codecs=vp9','video/webm;codecs=vp8','video/webm'].find(m=>MediaRecorder.isTypeSupported(m));if(!mime)throw Error('Native WebM MediaRecorder unavailable');
  ctx.drawImage(images[0],0,0,width,height);const chunks=[],stream=canvas.captureStream(30),recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:650000});
  const stopped=new Promise(r=>recorder.onstop=r);recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};recorder.start(100);
  const started=performance.now();for(let n=1;n<frames.length;n++){const left=frames[n].relativeMs-(performance.now()-started);if(left>0)await new Promise(r=>setTimeout(r,left));ctx.drawImage(images[n],0,0,width,height);}
  const left=duration-(performance.now()-started);if(left>0)await new Promise(r=>setTimeout(r,left));recorder.stop();await stopped;stream.getTracks().forEach(t=>t.stop());
  const raw=new Uint8Array(await new Blob(chunks,{type:mime}).arrayBuffer());let binary='';for(let i=0;i<raw.length;i+=8192)binary+=String.fromCharCode(...raw.subarray(i,i+8192));
  return{base64:btoa(binary),mime,bytes:raw.length};
 },{frames,duration,width,height});}finally{await context.close();}
}
async function record(browser,page,out,name,action,duration=1800){
 const cdp=await page.context().newCDPSession(page),frames=[],events=[];const start=performance.now();let firstTime;
 cdp.on('Page.screencastFrame',event=>{
  const timestamp=event.metadata.timestamp||performance.now()/1000;firstTime??=timestamp;
  frames.push({data:event.data,relativeMs:Math.max(0,(timestamp-firstTime)*1000),timestamp,observedMs:performance.now()-start,sha256:hash(Buffer.from(event.data,'base64')),metadata:event.metadata});
  cdp.send('Page.screencastFrameAck',{sessionId:event.sessionId}).catch(()=>{});
 });
 await cdp.send('Page.startScreencast',{format:'jpeg',quality:83,maxWidth:960,maxHeight:540,everyNthFrame:1});
 await wait(60);events.push({type:'trigger-start',atMs:performance.now()-start});const info=await action(events,start);events.push({type:'trigger-complete',atMs:performance.now()-start});
 const remaining=duration-(performance.now()-start);if(remaining>0)await wait(remaining);
 await cdp.send('Page.stopScreencast');await cdp.detach();if(!frames.length)throw Error('No actual CDP screencast frame: '+name);
 const extent=await page.evaluate(()=>({width:innerWidth,height:innerHeight}));const width=Math.min(960,extent.width),height=Math.round(width/extent.width*extent.height);
 const length=Math.max(duration,frames[frames.length-1].relativeMs+80),encoded=await encode(browser,frames,length,width,height);fs.mkdirSync(out,{recursive:true});
 const video=path.join(out,name+'.webm');fs.writeFileSync(video,Buffer.from(encoded.base64,'base64'));
 const keys=[0,Math.floor((frames.length-1)/2),frames.length-1];for(const e of events.filter(e=>e.type==='capture-checkpoint')){let nearest=0;for(let n=1;n<frames.length;n++)if(Math.abs(frames[n].observedMs-e.atMs)<Math.abs(frames[nearest].observedMs-e.atMs))nearest=n;keys.push(nearest);e.nearestOriginalFrame=nearest;}const unique=[...new Set(keys)],keyFrames=[];
 for(let i=0;i<unique.length;i++){const n=unique[i],file=name+'-frame-'+i+'.jpg';fs.writeFileSync(path.join(out,file),Buffer.from(frames[n].data,'base64'));keyFrames.push({path:file,frame:n,relativeMs:frames[n].relativeMs,sha256:frames[n].sha256});}
 const metadata={name,video:path.basename(video),videoSha256:hash(fs.readFileSync(video)),bytes:encoded.bytes,mime:encoded.mime,width,height,durationMs:length,frameCount:frames.length,uniqueVisualFrames:new Set(frames.map(f=>f.sha256)).size,events,keyFrames,info,method:'Actual Edge CDP screencast JPEG frames; native Edge MediaRecorder encoding at recorded frame timestamps. No synthetic UI frames or interpolated states. Original timestamps and frame hashes preserved.',frames:frames.map(({data,...f})=>f)};
 fs.writeFileSync(path.join(out,name+'.json'),JSON.stringify(metadata,null,2));return metadata;
}
module.exports={record,wait,hash};
