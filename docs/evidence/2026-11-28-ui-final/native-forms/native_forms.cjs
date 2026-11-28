"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {chromium} = require(process.env.D5_PLAYWRIGHT);

const netlog=[];
const checks=[];
const bases={u:process.env.D5_USER,a:process.env.D5_ADMIN};
const fixtures={note:process.env.D5_NOTE,gift:process.env.D5_GIFT,missing:process.env.D5_MISSING,cover:process.env.D5_NOGALLERY};
let point="startup";
function check(name, passed, facts={}) {
    checks.push({name, passed:Boolean(passed), facts});
    if(!passed) throw new Error("D4 assertion failed: " + name);
}
function artifact(name,obj) {fs.writeFileSync(path.join(process.env.D5_EVIDENCE,name),JSON.stringify(obj,null,2)+"\n")}
const bp=(url)=>new URL(url).pathname;
const fixtureText="D4 synthetic browser fixture";
function attach(ctx, mode) {
    ctx.on("response", response=>{
        const r=response.request(), u=new URL(r.url());
        if(!Object.values(bases).includes(u.origin))return;
        if(r.isNavigationRequest() || u.pathname.includes("catalog-placeholder") || u.pathname.endsWith("/motion.js")){
            netlog.push({at:new Date().toISOString(),mode,method:r.method(),side:u.origin===bases.u?"user":"admin",
                path:u.pathname,status:response.status()});
        }
    });
}
async function open(page,url) {
    const r=await page.goto(url,{waitUntil:"load"});
    check("GET "+bp(url),r&&r.status()===200);
    return r;
}
async function submit(page, selector, expectedPath, label) {
    const button=page.locator(selector).first();
    const active=await button.evaluate(el=>Boolean(el.form?.querySelector('input[name="_csrf"][value]')?.value));
    check(label+" rendered native CSRF field",active);
    const sent=page.waitForResponse(r=>r.request().method()==="POST" && bp(r.url())===expectedPath,{timeout:10000});
    await button.click();
    const r=await sent;
    const raw=await r.headerValue("location");
    const loc=raw?new URL(raw,r.url()).pathname:null;
    check(label+" POST 303",r.status()===303,{status:r.status(),location:loc});
    await page.waitForURL(url=>url.pathname===loc,{waitUntil:"load"});
    return loc;
}
async function login(page, side, name) {
    await open(page,bases[side]+"/login");
    await page.locator("#username").fill(name);
    await page.locator("#password").fill(process.env.D5_SEED);
    await submit(page,'form[action="/login"] button[type="submit"]',"/login",side+" login");
}
async function layout(page,code) {
    return page.evaluate(code=>{
        const visible = e=>!!e && e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}) && e.getBoundingClientRect().height>0;
        const root=document.querySelector('[data-page-id="'+code+'"]');
        const heading=root?.querySelector("h1") || document.querySelector("main h1");
        const effectCount=document.getAnimations().filter(x=>x.playState==="running").length;
        return {code,visible:visible(root)&&visible(heading),reduce:matchMedia("(prefers-reduced-motion: reduce)").matches,
            coordination:document.documentElement.classList.contains("ef-motion"),running:effectCount,
            motionTag:!!document.querySelector('script[src$="/motion.js"]')};
    },code);
}

async function run() {
    const browser=await chromium.launch({headless:true,executablePath:"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"});
    try {
        point="reduce";
        const reduced=await browser.newContext({reducedMotion:"reduce",viewport:{width:1366,height:768}});
        attach(reduced,"reduce");
        const q=await reduced.newPage();
        for(const [url,code] of [[bases.u+"/","U01"],[bases.u+"/products/"+fixtures.missing,"U03"],[bases.a+"/login","A01"]]){
            await open(q,url);
            const obs=await layout(q,code);
            check(code+" reduced motion visible and static",obs.visible&&obs.reduce&&obs.motionTag&&!obs.coordination&&obs.running===0,obs);
            if(code==="U03"){
                const img=q.locator("[data-cover-image] img").first();
                await q.waitForFunction(()=>{const e=document.querySelector("[data-cover-image] img");return e?.complete&&e.naturalWidth>0});
                const coverPath=await img.evaluate(e=>new URL(e.currentSrc).pathname);
                check("TST-04 browser missing cover fallback",coverPath==="/images/catalog-placeholder.svg",{path:coverPath});
            }
        }
        await open(q,bases.u+"/products/"+fixtures.cover);
        await q.waitForFunction(()=>{const e=document.querySelector("[data-cover-image] img");return e?.complete&&e.naturalWidth>0;});
        const imgState=await q.locator("[data-cover-image] img").evaluate(e=>({path:new URL(e.currentSrc).pathname,width:e.naturalWidth}));
        check("TST-04 no gallery renders loaded cover",await q.locator("[data-gallery-empty]").count()===1&&imgState.width>0,
            {loaded:imgState.path,width:imgState.width});
        await reduced.close();

        point="native forms no JavaScript";
        const nojs=await browser.newContext({javaScriptEnabled:false,viewport:{width:1366,height:768}});
        attach(nojs,"no-js");
        const blocked = new Set();
        await nojs.route(url => url.pathname.startsWith("/js/"), route => {
            blocked.add(new URL(route.request().url()).pathname);
            return route.abort();
        });
        const u=await nojs.newPage(), a=await nojs.newPage();
        for (const page of [u,a]) {
            const cdp = await nojs.newCDPSession(page);
            await cdp.send("Emulation.setScriptExecutionDisabled", {value: true});
        }
        await login(u,"u","alice");
        const notStarted=await layout(u,"U01");
        check("actual-disabled app: original theme switch hidden; no JavaScript responses",
            await u.locator(".ef-theme-toggle").getAttribute("hidden")!==null &&
            !(await u.locator(".ef-theme-toggle").isVisible()) &&
            !netlog.some(row=>row.mode==="no-js" && row.path.startsWith("/js/")), {blockedPaths:[...blocked],servedAppScripts:0});
        check("no-JS home content and native state",notStarted.visible&&notStarted.motionTag&&!notStarted.coordination&&notStarted.running===0,notStarted);
        await login(a,"a","admin");
        for(const [p,n] of [[fixtures.note,"2"],[fixtures.gift,"1"]]){
            await open(u,bases.u+"/products/"+p);
            await u.locator("input[name=quantity]").fill(n);
            await submit(u,"[data-add-cart] button[type=submit]","/cart/items","add "+n);
        }
        await open(u,bases.u+"/checkout");
        const amount=await u.locator('[data-page-id="U06"]').getAttribute("data-checkout-total");
        check("no-JS real U06 total 85.00",amount==="85.00",{amount});
        await u.locator("#receiverName").fill(fixtureText);
        await u.locator("#receiverPhone").fill("00000");
        await u.locator("#receiverAddress").fill(fixtureText);
        const order=await submit(u,"[data-submit-order]","/orders","commit 85 yuan order");
        const orderRoot=u.locator('[data-page-id="U08"]').first();
        check("order redirects to PENDING_PAYMENT",/^\/orders\/[A-Za-z0-9_-]+$/.test(order)
            && await orderRoot.getAttribute("data-order-status")==="PENDING_PAYMENT",{order});
        await open(u,bases.u+order+"/payment");
        await submit(u,'[data-payment-result="SUCCESS"]',order+"/payment","mock payment");
        check("payment updates U08 to PAID",await orderRoot.getAttribute("data-order-status")==="PAID");
        await open(a,bases.a+order);
        await a.locator("[data-ship-confirmation] summary").click();
        await submit(a,"[data-confirm-ship]",order+"/ship","admin shipment");
        check("A07 reflects SHIPPED",await a.locator('[data-page-id="A07"]').getAttribute("data-order-status")==="SHIPPED");
        await open(u,bases.u+order);
        check("U08 reflects SHIPPED",await orderRoot.getAttribute("data-order-status")==="SHIPPED");
        await u.locator("[data-receipt-confirmation] summary").click();
        await submit(u,"[data-confirm-receipt]",order+"/receipt","receipt across P0 and P1");
        check("U08 reflects COMPLETED",await orderRoot.getAttribute("data-order-status")==="COMPLETED");
        await open(a,bases.a+"/orders?status=COMPLETED");
        const number=order.split("/").at(-1);
        check("A06 original state filter includes completed flow",
            await a.locator('[data-order-no="'+number+'"][data-order-status="COMPLETED"]').count()===1);
        await open(a,bases.a+order);
        check("A07 still renders completed details",await a.locator('[data-page-id="A07"]').getAttribute("data-order-status")==="COMPLETED");
        await nojs.close();
        artifact("browser-result.json",{overall:"PASS",browser:browser.version(),checks,order:order.split("/").at(-1),
            execution:"Native forms with CDP script execution disabled, explicit local script blocking and hidden theme state verified. Separate reducedMotion=reduce context."});
    } finally {await browser.close();}
}
run().catch(err=>{
    // Only static step/exception metadata leave the test process. Playwright call logs can include field values.
    const first=err.message.startsWith("D4 assertion failed:")?err.message:null;
    artifact("browser-result.json",{overall:"FAIL",point,exception:err.name,assertion:first,checks});
    process.exitCode=1;
}).finally(()=>fs.writeFileSync(path.join(process.env.D5_EVIDENCE,"browser-http.jsonl"),
    netlog.map(x=>JSON.stringify(x)).join("\n")+"\n"));

