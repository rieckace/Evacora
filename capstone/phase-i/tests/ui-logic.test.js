// Lightweight DOM/canvas contract harness, not a real browser or visual test.
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),E=require('../src/engine');
const html=fs.readFileSync(path.join(__dirname,'../index.html'),'utf8'),js=fs.readFileSync(path.join(__dirname,'../src/app.js'),'utf8');
function harness(){
 const nodes=new Map(),memory=new Map(),nav=[],pages=[],canvas=new Proxy({},{get:()=>()=>{}});
 class El{
  constructor(){this.value='';this.children=[];this.style={};this.dataset={};this.disabled=false;this.textContent='';this.innerHTML='';this.classes=new Set();this.classList={toggle:(x,b)=>b?this.classes.add(x):this.classes.delete(x),add:x=>this.classes.add(x),remove:x=>this.classes.delete(x)}}
  append(...c){this.children.push(...c)}replaceChildren(...c){this.children=c}setAttribute(){}getContext(){return canvas}getBoundingClientRect(){return {width:560,height:360,left:0,top:0}}addEventListener(type,fn){this[type]=fn}createTHead(){let e=new El();this.append(e);return e}createTBody(){let e=new El();this.append(e);return e}insertRow(){let e=new El();this.append(e);return e}insertCell(){let e=new El();this.append(e);return e}click(){return this.onclick?.()}
 }
 for(const m of html.matchAll(/id="([^"]+)"/g))nodes.set(m[1],new El());
 for(const [k,v] of Object.entries({population:'80',mobility:'15',seed:'42',policy:'adaptive',maxTime:'240',layout:'campus',trials:'2',benchLayout:'current',eventTime:'12',layoutName:'Test',speed:'3'}))nodes.get(k).value=v;
 for(const p of ['sim','editor','lab','history','about']){const e=new El();e.dataset.page=p;e.textContent=p;nav.push(e);let x=nodes.get(p);x.id=p;pages.push(x)}
 const doc={getElementById:id=>nodes.get(id),createElement:()=>new El(),documentElement:new El(),querySelectorAll:q=>q==='.page'?pages:q==='#tools button'?nodes.get('tools').children:nav};
 const ctx={window:{Evacora:E,addEventListener(){}},document:doc,devicePixelRatio:1,HTMLElement:El,localStorage:{getItem:k=>memory.get(k),setItem:(k,v)=>memory.set(k,v)},performance,clearTimeout(){},setTimeout(fn,ms){if(ms===0)setImmediate(fn);return 1},clearInterval(){},setInterval(){return 1},requestAnimationFrame(fn){fn()},console,confirm:()=>true,Blob,URL};
 vm.createContext(ctx);vm.runInContext(js,ctx);return {nodes,nav,memory,ctx};
}
test('UI startup, step, finish and storage using DOM contract',()=>{const {nodes,memory}=harness();assert.match(nodes.get('evacMetric').innerHTML,/0 <sub>\/ 80/);nodes.get('step').click();assert.match(nodes.get('timeMetric').innerHTML,/1 <sub>/);for(let i=0;i<240&&!nodes.get('step').disabled;i++)nodes.get('step').click();assert.equal(nodes.get('step').disabled,true);assert.equal(JSON.parse(memory.get('evacora:history')).length,1)});
test('UI editor save, theme switch and paired benchmark using DOM contract',async()=>{const {nodes,nav,memory,ctx}=harness();nav.find(n=>n.dataset.page==='editor').click();nodes.get('layoutName').value='My test';nodes.get('saveLayout').click();assert.match(nodes.get('mapInfo').textContent,/My test/);assert.equal(JSON.parse(memory.get('evacora:custom')).name,'My test');nodes.get('theme').click();assert.equal(ctx.document.documentElement.dataset.theme,'dark');nav.find(n=>n.dataset.page==='lab').click();await nodes.get('runBenchmark').click();assert.match(nodes.get('benchStatus').textContent,/Completed 6/);assert.equal(nodes.get('exportBench').disabled,false)});
