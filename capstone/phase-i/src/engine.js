/* Evacora: deterministic, discrete graph evacuation research simulator.
   All units are abstract model seconds/cells, not a certified physical model. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.Evacora=api})(globalThis,()=>{
'use strict';
const POLICIES=['shortest','risk','adaptive'];
const TYPES=['wall','floor','exit','accessible-exit','stairs'];
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function rng(seed){let s=seed>>>0;return()=>{s=(s+0x6D2B79F5)>>>0;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296}}
function preset(name='campus'){
 const width=28,height=18,cells=Array(width*height).fill('floor'),idx=(x,y)=>y*width+x;
 const set=(x,y,t)=>cells[idx(x,y)]=t;
 for(let y=0;y<height;y++)for(let x=0;x<width;x++)if(x===0||y===0||x===width-1||y===height-1)set(x,y,'wall');
 const wallRow=(y,doors)=>{for(let x=1;x<width-1;x++)if(!doors.includes(x))set(x,y,'wall')};
 const wallCol=(x,ya,yb,doors)=>{for(let y=ya;y<=yb;y++)if(!doors.includes(y))set(x,y,'wall')};
 if(name==='hospital'){wallRow(6,[4,10,17,23]);wallRow(12,[4,10,17,23]);for(let x of [7,14,21]){wallCol(x,1,5,[]);wallCol(x,13,16,[])}}
 else if(name==='office'){wallRow(5,[4,13,23]);wallRow(12,[4,13,23]);wallCol(9,1,4,[]);wallCol(18,1,4,[]);wallCol(9,13,16,[]);wallCol(18,13,16,[]);wallCol(14,6,11,[8,10]);}
 else {wallRow(6,[4,13,23]);wallRow(12,[4,13,23]);for(let x of [9,18]){wallCol(x,1,5,[]);wallCol(x,13,16,[])}}
 set(0,9,'accessible-exit');set(27,9,'accessible-exit');set(13,0,'exit');set(13,1,'stairs');set(13,17,'accessible-exit');
 return {name,width,height,cells,hazards:[{cell:idx(name==='office'?22:13,9),start:12}],closures:[{cell:idx(27,9),time:35}]};
}
function validate(layout,config={}){
 if(!layout||!Number.isInteger(layout.width)||!Number.isInteger(layout.height)||layout.width<5||layout.height<5||layout.width>60||layout.height>40||!Array.isArray(layout.cells)||layout.cells.length!==layout.width*layout.height||layout.cells.some(x=>!TYPES.includes(x)))throw Error('Invalid layout grid');
 if(typeof layout.name!=='string'||layout.name.length>80)throw Error('Invalid layout name');
 if(!layout.cells.some(x=>x==='exit'||x==='accessible-exit'))throw Error('Add at least one exit');
 if(!layout.cells.some(x=>x==='floor'))throw Error('Add at least one floor cell');
 for(const [list,key] of [[layout.hazards,'start'],[layout.closures,'time']]){
  if(!Array.isArray(list)||list.length>20||list.some(e=>!e||!Number.isInteger(e.cell)||e.cell<0||e.cell>=layout.cells.length||layout.cells[e.cell]==='wall'||!Number.isInteger(e[key])||e[key]<0||e[key]>600))throw Error('Invalid scenario event');
 }
 const c={population:80,mobility:15,seed:42,maxTime:240,policy:'adaptive',...config};
 for(const [k,min,max] of [['population',1,250],['mobility',0,100],['seed',0,2147483647],['maxTime',10,600]])if(!Number.isInteger(c[k])||c[k]<min||c[k]>max)throw Error('Invalid '+k);
 if(!POLICIES.includes(c.policy))throw Error('Unknown policy');
 return c;
}
function graph(layout){const {width:w,height:h,cells}=layout;return cells.map((t,i)=>{if(t==='wall')return [];let x=i%w,y=Math.floor(i/w);return [[x-1,y],[x+1,y],[x,y-1],[x,y+1]].filter(([a,b])=>a>=0&&a<w&&b>=0&&b<h).map(([a,b])=>b*w+a).filter(j=>cells[j]!=='wall')})}
function distances(adj,source){const d=new Float64Array(adj.length).fill(Infinity),q=[source];d[source]=0;for(let i=0;i<q.length;i++){const u=q[i];for(const v of adj[u])if(d[v]===Infinity){d[v]=d[u]+1;q.push(v)}}return d}
class Heap{constructor(){this.a=[]}push(pair){const a=this.a;a.push(pair);let i=a.length-1;while(i>0){let p=(i-1)>>1;if(a[p][0]<=pair[0])break;a[i]=a[p];i=p}a[i]=pair}pop(){const a=this.a,top=a[0],last=a.pop();if(a.length){let i=0;while(i*2+1<a.length){let j=i*2+1;if(j+1<a.length&&a[j+1][0]<a[j][0])j++;if(a[j][0]>=last[0])break;a[i]=a[j];i=j}a[i]=last}return top}get size(){return this.a.length}}
function routeField(adj,cells,blocked,hazard,occupancy,policy,mobility){
 const n=cells.length,dist=new Float64Array(n).fill(Infinity),next=new Int32Array(n).fill(-1),heap=new Heap();
 const permitted=i=>!blocked[i]&&cells[i]!=='wall'&&(!mobility||!['stairs','exit'].includes(cells[i]));
 const exit=i=>cells[i]==='exit'||cells[i]==='accessible-exit';
 const cost=i=>1+(policy==='shortest'?0:7*hazard[i])+(policy==='adaptive'?2.8*occupancy[i]+(exit(i)?1.5*occupancy[i]:0):0);
 for(let i=0;i<n;i++)if(exit(i)&&permitted(i)){dist[i]=0;heap.push([0,i])}
 while(heap.size){const [d,u]=heap.pop();if(d!==dist[u])continue;for(const v of adj[u])if(permitted(v)){const nd=d+cost(u);if(nd<dist[v]){dist[v]=nd;next[v]=u;heap.push([nd,v])}}}
 return {dist,next};
}
class Simulation{
 constructor(layout,config){this.config=validate(layout,config);this.layout=JSON.parse(JSON.stringify(layout));this.adj=graph(this.layout);this.n=layout.cells.length;this.hazard=new Float64Array(this.n);this.blocked=new Uint8Array(this.n);this.occupancy=new Uint16Array(this.n);this.visits=new Uint32Array(this.n);this.sources=layout.hazards.map(h=>({...h,dist:distances(this.adj,h.cell)}));this.time=0;this.agents=[];this.history=[];this.events=[];this.routeMs=0;this.routeCalls=0;this.evacuated=0;this.exposure=0;this.totalMoves=0;this.totalWait=0;this.peakOccupancy=0;this.done=false;
 const random=rng(this.config.seed),floors=layout.cells.flatMap((t,i)=>t==='floor'?[i]:[]);
 for(let id=0;id<this.config.population;id++){const cell=floors[Math.floor(random()*floors.length)],mobility=random()*100<this.config.mobility;this.agents.push({id,cell,mobility,status:'active',exposure:0,moves:0,wait:0,exitTime:null});this.occupancy[cell]++}
 this.peakOccupancy=Math.max(...this.occupancy);this.record();
 }
 record(){this.history.push({time:this.time,evacuated:this.evacuated,active:this.config.population-this.evacuated,exposure:this.exposure,congested:Array.from(this.occupancy).filter(x=>x>=3).length})}
 step(){
 if(this.done)return;
 this.time++;const {cells,closures}=this.layout,t=this.time,policy=this.config.policy;
 this.hazard.fill(0);this.blocked.fill(0);
 for(const source of this.sources){if(t<source.start)continue;const elapsed=t-source.start;for(let i=0;i<this.n;i++){const h=clamp((elapsed+9-source.dist[i]*5)/45,0,1);if(h>this.hazard[i])this.hazard[i]=h}if(t===Math.max(1,source.start))this.events.push({time:t,message:'Abstract hazard activated'})}
 for(const c of closures){if(t>=c.time)this.blocked[c.cell]=1;if(t===Math.max(1,c.time))this.events.push({time:t,message:'Scheduled cell closure'})}
 for(let i=0;i<this.n;i++)if(this.hazard[i]>=0.95)this.blocked[i]=1;
 const start=performance.now(),normal=routeField(this.adj,cells,this.blocked,this.hazard,this.occupancy,policy,false),limited=routeField(this.adj,cells,this.blocked,this.hazard,this.occupancy,policy,true);this.routeMs+=performance.now()-start;this.routeCalls+=2;
 const used=new Map(),exitUse=new Map(),active=this.agents.filter(a=>a.status==='active');
 // Rotate priority to avoid permanently favouring low IDs.
 if(active.length){const offset=t%active.length;active.push(...active.splice(0,offset))}
 for(const a of active){
  const cell=a.cell,field=a.mobility?limited:normal;this.visits[cell]++;a.exposure+=this.hazard[cell];this.exposure+=this.hazard[cell];
  let next=field.next[cell];
  // Agents caught in a newly blocked cell can leave it but cannot enter another blocked cell.
  if(this.blocked[cell]){let best=Infinity;next=-1;for(const v of this.adj[cell])if(!this.blocked[v]&&field.dist[v]<best&&(!a.mobility||!['stairs','exit'].includes(cells[v]))){best=field.dist[v];next=v}}
  const isExit=c=>cells[c]==='exit'||cells[c]==='accessible-exit';
  if(isExit(cell)&&!this.blocked[cell]&&(!a.mobility||cells[cell]==='accessible-exit')&&(exitUse.get(cell)||0)<2){exitUse.set(cell,(exitUse.get(cell)||0)+1);a.status='evacuated';a.exitTime=t;this.occupancy[cell]--;this.evacuated++;continue}
  const key=next<0?'':Math.min(cell,next)+':'+Math.max(cell,next);
  if(next>=0&&(!a.mobility||t%2===a.id%2)&&!this.blocked[next]&&(used.get(key)||0)<1&&this.occupancy[next]<4){
   this.occupancy[cell]--;this.occupancy[next]++;used.set(key,1);a.cell=next;a.moves++;this.totalMoves++;
   this.peakOccupancy=Math.max(this.peakOccupancy,this.occupancy[next]);
  }else{a.wait++;this.totalWait++}
 }
 this.record();this.done=this.evacuated===this.config.population||t>=this.config.maxTime;
 }
 metrics(){const times=this.agents.filter(a=>a.exitTime!==null).map(a=>a.exitTime).sort((a,b)=>a-b),restricted=this.agents.filter(a=>a.mobility);return {policy:this.config.policy,seed:this.config.seed,population:this.config.population,evacuated:this.evacuated,remaining:this.config.population-this.evacuated,successRate:100*this.evacuated/this.config.population,elapsed:this.time,completionTime:this.evacuated===this.config.population?this.time:null,meanExitTime:times.length?times.reduce((a,b)=>a+b,0)/times.length:null,p90ExitTime:times.length?times[Math.ceil(.9*times.length)-1]:null,meanExposure:this.exposure/this.config.population,meanWait:this.totalWait/this.config.population,meanMoves:this.totalMoves/this.config.population,restrictedTotal:restricted.length,restrictedEvacuated:restricted.filter(a=>a.status==='evacuated').length,peakOccupancy:this.peakOccupancy,meanRouteMs:this.routeCalls?this.routeMs/this.routeCalls:0,routeCalls:this.routeCalls}}
 run(){while(!this.done)this.step();return this.metrics()}
 export(){return {version:1,layout:this.layout,config:this.config,metrics:this.metrics(),history:this.history,events:this.events,agents:this.agents}}
}
function benchmark(layout,config,seeds=[42,43,44]){const rows=[];for(const seed of seeds)for(const policy of POLICIES)rows.push(new Simulation(layout,{...config,seed,policy}).run());return rows}
function csv(rows){if(!rows.length)return '';const keys=Object.keys(rows[0]);const cell=v=>{if(v===null)return '';if(typeof v!=='string')return String(v);let s=/^[=+@-]/.test(v)?"'"+v:v;return '"'+s.replaceAll('"','""')+'"'};return [keys.join(','),...rows.map(r=>keys.map(k=>cell(r[k])).join(','))].join('\n')}
return {POLICIES,TYPES,preset,validate,graph,distances,routeField,Simulation,benchmark,csv};
});
