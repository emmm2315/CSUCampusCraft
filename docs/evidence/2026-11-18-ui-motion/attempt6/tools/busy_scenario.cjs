'use strict';
const fs=require('fs'),path=require('path');const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const pendingState=()=>({busy:document.querySelector('form.is-submitting')?.getAttribute('aria-busy'),label:document.querySelector('[data-submitting-control]')?.textContent,mirror:document.querySelector('[data-submitting-control]')?.getAttribute('data-ef-label'),motion:document.getAnimations().filter(a=>a.playState==='running').map(a=>({name:a.animationName||a.id||'WAAPI',iterations:String(a.effect?.getComputedTiming().iterations)}))});
async function performBusy(page,options={}){
 const events=[],start=Date.now(),mark=type=>{events.push({type,atMs:Date.now()-start});options.onEvent?.(events);};
 const form=page.locator('form[data-cart-action=quantity]').first(),action=await form.getAttribute('action');await form.locator('button[type=submit]').scrollIntoViewIfNeeded();const box=await form.locator('button[type=submit]').boundingBox(),oldDocumentOrigin=await page.evaluate(()=>performance.timeOrigin),cdp=await page.context().newCDPSession(page);
 let heldResolve,releaseRequest;const heldSignal=new Promise(resolve=>heldResolve=resolve),releaseSignal=new Promise(resolve=>releaseRequest=resolve);const failOpen=setTimeout(()=>{mark('gate-fail-open-timeout');releaseRequest();},5000);
 await page.context().route('**/*',async route=>{if(route.request().method()==='POST'&&new URL(route.request().url()).pathname===action){mark('route-held');heldResolve();await Promise.all([wait(650),releaseSignal]);mark('route-continue');}await route.continue();});
 const responsePromise=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname===action).then(response=>({response}),error=>({error:String(error)}));
 try{
  await page.mouse.move(box.x+box.width/2,box.y+box.height/2);await page.mouse.down();mark('mouse-down');const mouseUp=page.mouse.up().then(()=>{mark('mouse-up-returned');return{ok:true};},error=>({error:String(error)}));
  await Promise.race([heldSignal,wait(5000).then(()=>{throw Error('Actual POST route not held within5s');})]);await wait(140);mark('pending-evaluate-requested');const evaluated=await cdp.send('Runtime.evaluate',{expression:'('+pendingState.toString()+')()',returnByValue:true});if(evaluated.exceptionDetails)throw Error('Pending Runtime.evaluate failed');const state=evaluated.result.value;mark('pending-evaluate-completed');options.onObserved?.(state);
  if(options.screenshot){const shot=await cdp.send('Page.captureScreenshot',{format:'png',clip:{x:box.x,y:box.y,width:box.width,height:box.height,scale:1}});fs.writeFileSync(options.screenshot,Buffer.from(shot.data,'base64'));}
  releaseRequest();clearTimeout(failOpen);const got=await responsePromise;if(got.error)throw Error(got.error);const clickResult=await mouseUp;await page.waitForFunction(previous=>performance.timeOrigin!==previous,oldDocumentOrigin,{timeout:10000});await page.waitForLoadState('networkidle');const after=await page.evaluate(()=>({busyCount:document.querySelectorAll('form.is-submitting').length,documentOrigin:performance.timeOrigin}));mark('new-document-settled');return{delayFixtureMinimumMs:650,state,actualPostStatus:got.response.status(),clickResult,oldDocumentOrigin,after,events};
 }finally{releaseRequest();clearTimeout(failOpen);await cdp.detach().catch(()=>{});}
}
module.exports={performBusy};
