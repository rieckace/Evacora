const fs=require('node:fs'),path=require('node:path'),E=require('./src/engine');
const layouts=['campus','hospital','office'].map(E.preset),seeds=Array.from({length:10},(_,i)=>42+i),config={population:100,mobility:20,maxTime:240};
const rows=layouts.flatMap(layout=>E.benchmark(layout,config,seeds).map(r=>({layout:layout.name,...r})));
const result={version:1,environment:{node:process.version,platform:process.platform,arch:process.arch},config,layouts,seeds,rows};
const dir=path.join(__dirname,'results');fs.mkdirSync(dir,{recursive:true});fs.writeFileSync(path.join(dir,'benchmark.json'),JSON.stringify(result,null,2));fs.writeFileSync(path.join(dir,'benchmark.csv'),E.csv(rows));
const summary=E.POLICIES.map(policy=>{let a=rows.filter(r=>r.policy===policy),completed=a.filter(r=>r.completionTime!==null),mean=k=>a.reduce((s,x)=>s+x[k],0)/a.length;return {policy,trials:a.length,completed:completed.length,successRate:mean('successRate'),meanExposure:mean('meanExposure'),meanWait:mean('meanWait'),meanCompleteTime:completed.length?completed.reduce((s,x)=>s+x.completionTime,0)/completed.length:null,meanRouteMs:mean('meanRouteMs')}});
fs.writeFileSync(path.join(dir,'summary.json'),JSON.stringify(summary,null,2));console.table(summary);
