'use strict';
const fs=require('fs'),path=require('path'),crypto=require('crypto');
const {chromium}=require(process.env.UI_PLAYWRIGHT);
const fixture=JSON.parse(fs.readFileSync(process.env.UI_FIXTURE,'utf8')),out=process.env.UI_OUT;
fs.mkdirSync(out,{recursive:true});
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
async function main(){
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});const observations=[];
 try{
  for(const [id,end,url] of [['U01','u','/'],['U02','u','/products'],['A02','a','/']]){
   const context=await browser.newContext({viewport:{width:1366,height:768},locale:'zh-CN',reducedMotion:'reduce'});
   await context.addCookies([{name:end==='u'?'CSUCAMPUSCRAFT_USER_SESSION':'CSUCAMPUSCRAFT_ADMIN_SESSION',value:process.env[end==='u'?'UI_USER_COOKIE':'UI_ADMIN_COOKIE'],url:fixture.bases[end]}]);
   const page=await context.newPage();const response=await page.goto(fixture.bases[end]+url,{waitUntil:'networkidle'});
   const text=await response.text();const file=path.join(out,id+'-before-1366.png');await page.screenshot({path:file,animations:'disabled'});
   observations.push({id,end,path:url,status:response.status(),viewport:{width:1366,height:768},bodySha256:hash(Buffer.from(text)),image:path.basename(file),imageSha256:hash(fs.readFileSync(file)),dom:await page.evaluate(()=>({pageId:document.querySelector('[data-page-id]')?.getAttribute('data-page-id'),width:innerWidth,documentWidth:document.documentElement.scrollWidth,h1:document.querySelector('h1')?.textContent.trim()}))});
   await context.close();
  }
  const report={overall:observations.every(x=>x.status===200&&x.dom.pageId===x.id&&x.dom.documentWidth<=1367)?'PASS':'FAIL',observations};fs.writeFileSync(path.join(out,'result.json'),JSON.stringify(report,null,2));if(report.overall!=='PASS')throw Error('Baseline observations failed');
 }finally{await browser.close();}
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
