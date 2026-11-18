/* Independent source-level theme race tests; not browser/HTTP acceptance. */
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const crypto = require('node:crypto');
const stage = path.resolve(__dirname, '..');
const inputRoot = process.argv[2] ? path.resolve(process.argv[2]) : path.join(stage, 'candidate');
const outputName = process.argv[3] || 'audit-theme-vm';
assert.match(outputName,/^[A-Za-z0-9-]+$/);
const code = fs.readFileSync(path.join(inputRoot, 'csucampuscraft-user/src/main/resources/static/js/motion.js'), 'utf8');
const app = fs.readFileSync(path.join(inputRoot, 'csucampuscraft-user/src/main/resources/static/js/app.js'), 'utf8');
const results = [];
const defer = () => { let resolve, reject; const promise = new Promise((a,b) => { resolve=a; reject=b; }); return {promise,resolve,reject}; };
const tick = async () => { await Promise.resolve(); await Promise.resolve(); await Promise.resolve(); };

function setup(mode='pending') {
  const classes = new Set();
  const root = { dataset:{theme:'light',efMotion:'full'}, style:{removeProperty(){},setProperty(){}}, classList:{add(...x){x.forEach(v=>classes.add(v));},remove(...x){x.forEach(v=>classes.delete(v));},contains(x){return classes.has(x);}} };
  const transitions=[]; const animations=[]; const mediaListeners=[]; const events={};
  const reduce={matches:false,addEventListener(t,fn){mediaListeners.push(fn);}};
  const fine={matches:false,addEventListener(){}};
  const buttonEvents={},attributes={},label={textContent:''};
  const button={hidden:true,querySelector:()=>label,setAttribute(k,v){attributes[k]=v;},getBoundingClientRect:()=>({left:100,top:40,width:70,height:30}),addEventListener(t,fn){buttonEvents[t]=fn;}};
  const document={documentElement:root,hidden:false,readyState:'loading',body:{},querySelector(){return null;},querySelectorAll(q){return q==='.ef-theme-toggle'?[button]:[];},getElementById(){return null;},addEventListener(t,fn){(events[t] ||= []).push(fn);}};
  root.animate=()=>{const done=defer();const a={finished:done.promise,cancel(){done.reject(new Error('cancelled'));}};animations.push(a);return a;};
  if(mode!=='no-api') document.startViewTransition = update => {
    if(mode==='throw-before') throw new Error('unsupported');
    if(mode==='throw-after') { update(); throw new Error('after update'); }
    const ready=defer(),finished=defer();
    const tr={ready:ready.promise,finished:finished.promise,update,readyCtl:ready,finishedCtl:finished,skipTransition(){update();ready.reject(new Error('skipped'));finished.resolve();}};
    transitions.push(tr);return tr;
  };
  const window={location:{href:'http://localhost/',origin:'http://localhost',pathname:'/'},matchMedia:q=>q.includes('reduce')?reduce:fine,addEventListener(){},setTimeout(){},};
  let writes=0;
  const localStorage={setItem(k,v){assert.equal(k,'csucampuscraft.theme');writes++;}};
  const sandbox={window,document,localStorage,Element:class{},HTMLElement:class{},innerWidth:1366,innerHeight:768,performance:{now:()=>0},requestAnimationFrame(){return 1;},cancelAnimationFrame(){},URLSearchParams,console};
  vm.runInNewContext(code,sandbox,{filename:'motion.js'});
  vm.runInNewContext(app,sandbox,{filename:'app.js'});
  events.DOMContentLoaded.forEach(fn=>fn());
  return {click(){buttonEvents.click();},root,transitions,animations,reduce,mediaListeners,get writes(){return writes;},attributes,label};
}

(async()=>{
  for(const count of [2,3]){
    const s=setup();for(let i=0;i<count;i++)s.click();
    // The platform may still invoke callbacks belonging to skipped transitions.
    s.transitions.forEach(t=>t.update());
    s.transitions.forEach(t=>{t.readyCtl.resolve();t.finishedCtl.resolve();});await tick();
    assert.equal(s.writes,count);assert.equal(s.root.dataset.theme,count%2?'dark':'light');assert.equal(s.attributes['aria-pressed'],String(Boolean(count%2)));assert.equal(s.label.textContent,count%2?'浅色外观':'深色外观');
    results.push({case:`rapid-${count}-clicks-stale-platform-callbacks`,pass:true,writes:s.writes,theme:s.root.dataset.theme});
  }
  for(const mode of ['throw-before','throw-after','no-api']){
    const s=setup(mode);s.click();await tick();assert.equal(s.writes,1);assert.equal(s.root.dataset.theme,'dark');
    results.push({case:mode,pass:true,writes:s.writes});
  }
  for(const event of ['ready','finished']){
    const s=setup();s.click();const tr=s.transitions[0];tr[event+'Ctl'].reject(new Error('platform rejection'));await tick();tr.update();tr.update();await tick();
    assert.equal(s.writes,1);assert.equal(s.root.dataset.theme,'dark');
    results.push({case:event+'-reject-late-repeated-update',pass:true,writes:s.writes});
  }
  {
    const s=setup();s.click();s.reduce.matches=true;s.mediaListeners.forEach(fn=>fn());s.transitions[0].update();await tick();
    assert.equal(s.writes,1);assert.equal(s.root.dataset.theme,'dark');assert.equal(s.root.classList.contains('ef-motion'),false);
    results.push({case:'dynamic-reduce-cancels-pending-transition-without-dropping-theme',pass:true,writes:s.writes});
  }
  {
    const s=setup();s.click();s.transitions[0].update();s.transitions[0].readyCtl.resolve();await tick();
    s.click();s.transitions[1].update();s.transitions[1].readyCtl.resolve();await tick();
    s.transitions[0].finishedCtl.resolve();await tick();assert.equal(s.root.classList.contains('ef-theme-transition'),true);
    s.transitions[1].finishedCtl.resolve();await tick();assert.equal(s.root.classList.contains('ef-theme-transition'),false);assert.equal(s.writes,2);
    results.push({case:'stale-finish-cannot-scrub-new-generation',pass:true,writes:s.writes});
  }
  const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
  const report={kind:'independent-source-vm-check',inputRoot,scope:'Actual app.js theme click plus motion.js under deterministic API mocks. Counts localStorage commits and aria/label values. Not a browser, network or business acceptance result.',sources:{'motion.js':hash(code),'app.js':hash(app)},cases:results};
  fs.writeFileSync(path.join(__dirname,outputName+'.json'),JSON.stringify(report,null,2)+'\n');
  process.stdout.write(JSON.stringify(report,null,2)+'\n');
})().catch(e=>{console.error(e.stack);process.exitCode=1;});
