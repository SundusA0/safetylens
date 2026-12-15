// Deterministic, dependency-free SVG rendering of archived aggregate evidence.
// Run from the repository root: node tools/build_figures.cjs [--check]
const fs=require('node:fs');
const path=require('node:path');
function buildFigures(a,b,m,k){
 const esc=s=>String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
 const ink="#202c36",gray="#53636e",grid="#dce3e8",teal="#176f78",blue="#315b8a",orange="#a85b23",pale="#bac9d3";
 const count=x=>x.toLocaleString("en-US"), pct=x=>(100*x).toFixed(2)+"%", dec=x=>x.toFixed(4);
 const txt=(x,y,s,opt={})=>`<text x="${x}" y="${y}" font-size="${opt.size||16}" fill="${opt.color||ink}" text-anchor="${opt.anchor||"start"}"${opt.bold?' font-weight="700"':''}>${esc(s)}</text>`;
 const line=(x,y,x2,y2,color=grid,width=1,dash="")=>`<line x1="${x}" y1="${y}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${width}"${dash?` stroke-dasharray="${dash}"`:""}/>`;
 const rect=(x,y,w,h,color)=>`<rect x="${x}" y="${y}" width="${Math.max(0,w)}" height="${h}" fill="${color}"/>`;
 const dot=(x,y,color,r=5,outline=false)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${outline?"#ffffff":color}" stroke="${color}" stroke-width="2"/>`;
 const svg=(w,h,title,description,body)=>`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-labelledby="title desc"><title id="title">${esc(title)}</title><desc id="desc">${esc(description)}</desc><rect width="${w}" height="${h}" fill="#fff"/><g font-family="Arial, Helvetica, sans-serif">${body.join("\n")}</g></svg>\n`;
 const files={};
 {const W=960,H=410,body=[txt(34,35,"A. Cohort composition",{size:24,bold:true}),txt(34,61,"Experiment 001 · publication-year split · "+count(a.source_rows)+" articles",{color:gray,size:15})];
 const start=235,scale=540/35000;
 for(let v=0;v<=35000;v+=5000){let x=start+v*scale;body.push(line(x,90,x,310),txt(x,330,count(v),{anchor:"middle",size:13,color:gray}));}
 const order=["train","validation","test"],labels=["Training","Validation","Frozen test"];
 order.forEach((key,i)=>{const r=a.splits[key],y=112+i*74;body.push(txt(34,y+16,labels[i],{bold:true}),txt(34,y+36,r.years.join("–"),{color:gray,size:14}),rect(start,y,r.positive*scale,30,teal),rect(start+r.positive*scale,y,(r.n-r.positive)*scale,30,pale),txt(start+r.n*scale+10,y+13,count(r.n),{bold:true,size:15}),txt(start+r.n*scale+10,y+30,pct(r.positive/r.n)+" positive",{size:12,color:gray}));});
 body.push(txt(505,351,"Publications (count)",{anchor:"middle",color:gray,size:14}),rect(235,374,18,14,teal),txt(260,386,"Serious-linked",{size:14}),rect(425,374,18,14,pale),txt(450,386,"Non-serious-linked",{size:14}));
 files["figure-01-cohort.svg"]=svg(W,H,"Composition of the original retrospective cohort","Stacked publication counts by split, with serious-linked prevalence and total counts labeled. This is a safety-linked cohort, not a sample of general literature.",body);}
 {const W=960,H=460,body=[txt(34,35,"B. High-recall queue performance",{size:24,bold:true}),txt(34,61,"Experiment 001 · original held-out test · n = "+count(a.splits.test.n),{color:gray,size:15})];
 const start=215,end=810,x=v=>start+(v-.85)/.15*(end-start);
 for(let j=0;j<=3;j++){let v=.85+j*.05;body.push(line(x(v),97,x(v),338),txt(x(v),358,Math.round(v*100)+"%",{size:14,anchor:"middle",color:gray}));}
 for(const [i,t] of ["0.95","0.99"].entries()){const v=b.queue[t],target=Number(t),y=135+i*128;
 body.push(txt(34,y+6,"Nominal "+Math.round(target*100)+"%",{bold:true}),line(x(target),y-28,x(target),y+72,orange,2,"5 4"),line(x(.85),y,x(v.test_fixed_threshold_recall),y,teal,4),dot(x(v.test_fixed_threshold_recall),y,teal,5),txt(x(v.test_fixed_threshold_recall)-9,y-10,pct(v.test_fixed_threshold_recall),{anchor:"end",size:15,bold:true,color:teal}),line(x(.85),y+36,x(v.test_fixed_threshold_review_fraction),y+36,blue,4),dot(x(v.test_fixed_threshold_review_fraction),y+36,blue,5,true),txt(x(v.test_fixed_threshold_review_fraction)-9,y+55,pct(v.test_fixed_threshold_review_fraction),{anchor:"end",size:15,bold:true,color:blue}));}
 body.push(txt(510,382,"Fraction (axis starts at 85%)",{anchor:"middle",color:gray,size:14}),dot(220,414,teal),txt(234,419,"Observed recall",{size:14}),dot(410,414,blue,5,true),txt(424,419,"Priority queue",{size:14}),line(600,414,622,414,orange,2,"5 4"),txt(632,419,"Nominal target",{size:14}),txt(34,444,"Both fixed cutoffs missed their targets; all articles still require review.",{size:14,color:gray}));
 files["figure-02-frozen-test.svg"]=svg(W,H,"Fixed-threshold results on the original test","At the 95% target observed recall is 94.92% and queue fraction 93.39%; at the 99% target recall is 98.89% and queue fraction 98.23%. Truncated axis is explicitly labeled.",body);}
 {const W=960,H=410,body=[txt(34,35,"C. Comparative model discrimination",{size:24,bold:true}),txt(34,61,"Experiment 003 · exploratory development validation, 2018–2019 · n = "+count(m.development_validation.validation.n),{color:gray,size:15})];
 const models=[["constant","Prevalence"],["keywords","Keyword count"],["complement_nb","Complement NB"],["logistic","Logistic"],["balanced_logistic","Weighted logistic"]];
 const v=m.development_validation.metrics;
 const panels=[{x:215,w:310,cap:1,key:"roc_auc",title:"ROC-AUC",ticks:[0,.25,.5,.75,1]},{x:610,w:280,cap:.30,key:"ap_non_serious",title:"Non-serious average precision",ticks:[0,.1,.2,.3]}];
 for(const p of panels){body.push(txt(p.x,94,p.title,{bold:true,size:16}));for(const t of p.ticks){const x=p.x+p.w*t/p.cap;body.push(line(x,110,x,325),txt(x,348,t.toFixed(2),{anchor:"middle",size:12,color:gray}));}
 models.forEach(([key,name],i)=>{const y=122+i*40,n=v[key][p.key],x=p.x+p.w*n/p.cap;body.push(rect(p.x,y,x-p.x,21,key==="logistic"?teal:blue),txt(x+6,y+15,dec(n),{size:13,bold:true}));if(p.key==="roc_auc")body.push(txt(34,y+15,name,{size:15}));});}
 body.push(txt(34,387,"Different axis ranges shown explicitly. Estimates are descriptive; no comparative test intervals in this experiment.",{size:14,color:gray}));
 files["figure-03-model-comparison.svg"]=svg(W,H,"Development comparison of five models","Two bar panels show AUROC and non-serious average precision, with different labeled scales. Higher values indicate stronger discrimination.",body);}
 {const W=1040,H=540,body=[txt(34,35,"D. Calibration and conditional uncertainty",{size:24,bold:true}),txt(34,61,"Experiment 004 · exploratory evaluation, 2019 · n = "+count(k.stage_counts.evaluation.n),{color:gray,size:15}),txt(34,100,"a  Probability error (Brier score)",{bold:true}),txt(560,100,"b  Fixed-cutoff recall (95% intervals)",{bold:true})];
 const x0=175, bw=275, xb=v=>x0+bw*v/.1;
 for(let j=0;j<=5;j++){const v=j*.02;body.push(line(xb(v),125,xb(v),335),txt(xb(v),355,v.toFixed(2),{size:12,anchor:"middle",color:gray}));}
 for(const [i,key] of ["logistic","balanced_logistic"].entries()){let y=153+i*90;body.push(txt(34,y+12,i?"Weighted logistic":"Logistic",{size:14,bold:true}));for(const [j,s] of ["raw","sigmoid"].entries()){const v=k.metrics[key+"_"+s].brier;body.push(rect(x0,y+j*28,xb(v)-x0,18,j?teal:blue),txt(xb(v)+5,y+j*28+13,dec(v),{size:12}));}}
 body.push(rect(175,379,17,12,blue),txt(200,390,"Raw",{size:13}),rect(265,379,17,12,teal),txt(290,390,"Sigmoid calibrated",{size:13}),txt(175,415,"Lower is better",{size:13,color:gray}));
 const x=v=>690+(v-.94)/.06*290;
 for(let j=0;j<=3;j++){const v=.94+j*.02;body.push(line(x(v),125,x(v),335),txt(x(v),355,Math.round(v*100)+"%",{size:12,anchor:"middle",color:gray}));}
 for(const [j,t] of ["0.95","0.99"].entries()){
 const target=Number(t),y0=155+j*100;
 body.push(txt(560,y0-15,Math.round(target*100)+"% target",{bold:true,size:13}),line(x(target),y0-8,x(target),y0+50,orange,1.8,"4 3"));
 for(const [i,key] of ["logistic_sigmoid","balanced_logistic_sigmoid"].entries()){const y=y0+i*35,ci=k.bootstrap.intervals[key+"/"+t+"/recall"],v=k.metrics[key].operating[t].recall,col=i?blue:teal;
 body.push(txt(560,y+5,i?"Weighted":"Ordinary",{size:13}),line(x(ci[0]),y,x(ci[1]),y,col,2.4),line(x(ci[0]),y-5,x(ci[0]),y+5,col,1.8),line(x(ci[1]),y-5,x(ci[1]),y+5,col,1.8),dot(x(v),y,col,4,i===1));}}
 body.push(txt(835,380,"Observed recall (axis starts at 94%)",{anchor:"middle",color:gray,size:13}),line(690,401,712,401,orange,2,"4 3"),txt(720,406,"Nominal target",{size:13}),txt(34,470,"Intervals condition on fitted models and 2018 cutoffs; 1,000 group-bootstrap draws.",{size:15,color:gray}),txt(34,496,"No lower recall bound reaches its target; probability calibration is not a safety guarantee.",{size:15,color:gray}));
 files["figure-04-calibration.svg"]=svg(W,H,"Calibration and fixed-cutoff uncertainty","Brier score before and after sigmoid calibration for ordinary and weighted logistic regression, plus 95% conditional percentile bootstrap intervals for recall at fixed thresholds targeting 95 and 99 percent.",body);}
 return files;
}
const root=path.resolve(__dirname,'..');
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const files=buildFigures(read('research/experiment-001/audit.json'),read('research/experiment-001/metrics.json'),read('research/experiment-003/manual.json'),read('research/experiment-004/calibration.json'));
const out=path.join(root,'research','figures');
if(!process.argv.includes('--check'))fs.mkdirSync(out,{recursive:true});
for(const [name,content] of Object.entries(files)){
 const dest=path.join(out,name);
 if(process.argv.includes('--check')){if(fs.readFileSync(dest,'utf8')!==content)throw Error('Figure differs from archive: '+name);}
 else fs.writeFileSync(dest,content);
}
console.log(Object.keys(files).length+' archive-derived figures '+(process.argv.includes('--check')?'verified':'written'));
