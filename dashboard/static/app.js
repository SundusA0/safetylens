'use strict';
const el=id=>document.getElementById(id);
const num=x=>Number(x).toLocaleString('en-CA');
const pct=x=>(100*x).toFixed(2)+'%';
const dec=x=>x===null?'—':x.toFixed(4);
const ci=x=>pct(x[0])+' – '+pct(x[1]);
function node(tag,text,cls){
  const n=document.createElement(tag);
  if(text!==undefined)n.textContent=text;
  if(cls)n.className=cls;
  return n;
}
function card(label,value,note){
  const c=node('div',undefined,'kpi');c.append(node('small',label),node('div',value,'value'));
  if(note)c.append(node('small',note));
  return c;
}
function rows(id,values){
  el(id).replaceChildren(...values.map(row=>{
    const tr=node('tr');row.forEach(v=>{const td=node('td');if(v instanceof Node)td.append(v);else td.textContent=v;tr.append(td);});return tr;
  }));
}
function bars(value){
  const wrap=node('span');const track=node('span',undefined,'bartrack');const fill=node('span',undefined,'bar');fill.style.width=Math.max(0,Math.min(100,value*100))+'%';track.append(fill);wrap.append(track,document.createTextNode(pct(value)));return wrap;
}
function reliability(bins){
  const ns='http://www.w3.org/2000/svg';const svg=document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 340 320');svg.setAttribute('role','img');svg.setAttribute('aria-label','Reliability diagram: predicted probability against observed positive fraction. Numeric data in following table.');
  function draw(tag,attrs,text){const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=text;svg.append(n);}
  const x=p=>44+260*p,y=p=>270-240*p;
  for(let k=0;k<=4;k++){const t=k/4;draw('line',{x1:x(t),x2:x(t),y1:y(0),y2:y(1),stroke:'#e1e8ec'});draw('line',{x1:x(0),x2:x(1),y1:y(t),y2:y(t),stroke:'#e1e8ec'});draw('text',{x:x(t),y:287,'text-anchor':'middle','font-size':10,fill:'#526571'},t.toFixed(2));draw('text',{x:38,y:y(t)+3,'text-anchor':'end','font-size':10,fill:'#526571'},t.toFixed(2));}
  draw('line',{x1:x(0),y1:y(0),x2:x(1),y2:y(1),stroke:'#81949d','stroke-dasharray':'5 4'});
  bins.forEach(b=>draw('circle',{cx:x(b.mean_probability),cy:y(b.observed_fraction),r:3+Math.min(6,Math.log10(b.n+1)),fill:'#137c85',opacity:.85}));
  draw('text',{x:174,y:310,'text-anchor':'middle','font-size':12,fill:'#162b36'},'Mean predicted probability');
  draw('text',{x:11,y:150,transform:'rotate(-90 11 150)','text-anchor':'middle','font-size':12,fill:'#162b36'},'Observed positive fraction');
  el('reliability').replaceChildren(svg);
}

function chartSvg(id,width,height,label){
  const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox','0 0 '+width+' '+height);svg.setAttribute('role','img');svg.setAttribute('aria-label',label);
  el(id).replaceChildren(svg);
  const draw=(tag,attrs,text,parent=svg)=>{const n=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(text!==undefined)n.textContent=text;parent.append(n);return n;};
  return {svg,draw};
}
function annualChart(years,metric){
  const count=metric==='articles', label=count?'Publication count':'Serious-linked share';
  const {draw}=chartSvg('year-chart',740,235,label+' by publication year; exact values in the table.');
  const min=years[0].year,max=years[years.length-1].year;
  const cap=count?Math.ceil(Math.max(...years.map(x=>x.articles))/2000)*2000:1;
  const x=year=>55+650*(year-min)/Math.max(1,max-min), y=v=>190-158*v/cap;
  for(let j=0;j<=4;j++){const v=cap*j/4;draw('line',{x1:55,x2:705,y1:y(v),y2:y(v),stroke:'#dce6ea'});draw('text',{x:48,y:y(v)+4,'text-anchor':'end',class:'chart-label'},count?num(v):Math.round(v*100)+'%');}
  const values=years.map(r=>({year:r.year,value:count?r.articles:r.positive/r.articles,n:r.articles}));
  const gap=years.length<=12?1:Math.ceil((max-min)/8);
  for(let yr=min;yr<=max;yr+=gap)draw('text',{x:x(yr),y:210,'text-anchor':'middle',class:'chart-label'},yr);
  if((max-min)%gap!==0)draw('text',{x:x(max),y:222,'text-anchor':'end',class:'chart-label'},max);
  draw('polyline',{points:values.map(r=>x(r.year)+','+y(r.value)).join(' '),fill:'none',stroke:'#137c85','stroke-width':2.2,'stroke-linejoin':'round'});
  const detail=r=>{el('year-detail').textContent=r.year+' · '+(count?num(r.value)+' publications':pct(r.value)+' · n='+num(r.n));};
  values.forEach(r=>{const p=draw('circle',{cx:x(r.year),cy:y(r.value),r:years.length>20?3:5,fill:'#137c85',tabindex:0,'aria-label':r.year+': '+(count?num(r.value):pct(r.value))});p.addEventListener('focus',()=>detail(r));p.addEventListener('pointerenter',()=>detail(r));draw('title',{},r.year+': '+(count?num(r.value):pct(r.value)),p);});
  detail(values[values.length-1]);
}
function modelChart(models,metric){
  const names={auc:'ROC-AUC',ap_non_serious:'Non-serious average precision',brier:'Brier score (lower is better)',queue95:'Priority queue share at retrospective 95% recall'};
  const {draw}=chartSvg('model-chart',740,205,names[metric]+' by model; exact values in the table.');
  const cap=metric==='brier'?Math.max(.1,Math.ceil(Math.max(...models.map(m=>m[metric]??0))*10)/10):1;
  for(let j=0;j<=4;j++){const v=cap*j/4, x=165+520*j/4;draw('line',{x1:x,x2:x,y1:5,y2:175,stroke:'#dce6ea'});draw('text',{x,y:194,'text-anchor':'middle',class:'chart-label'},metric==='queue95'?Math.round(v*100)+'%':v.toFixed(2));}
  models.forEach((m,i)=>{const y=12+i*33,v=m[metric];draw('text',{x:155,y:y+14,'text-anchor':'end',class:'chart-label'},m.name);if(v===null){draw('text',{x:174,y:y+14,class:'chart-label'},'Not applicable');return;}const bar=draw('rect',{x:165,y,width:520*v/cap,height:19,rx:3,fill:m.id==='logistic'?'#137c85':'#7494a0'});draw('title',{},m.name+' · '+(metric==='queue95'?pct(v):dec(v)),bar);draw('text',{x:700,y:y+14,'text-anchor':'end',class:'chart-value'},metric==='queue95'?pct(v):dec(v));});
}

function render(d){
  const c=d.cohort,i=d.integrity,b=d.baseline;
  el('kpis').replaceChildren(card('Publications',num(c.articles)),card('Report links',num(c.report_links)),card('Serious-linked',pct(c.positive/c.articles),'Historical article labels'),card('Source hashes',i.verified_hashes+'/7','Verified in warehouse run'));
  rows('periods',c.periods.map(x=>[x.period,num(x.articles),num(x.positive),num(x.negative),num(x.latest_links)]));
  function years(){const min=Number(el('year-filter').value);const filtered=c.years.filter(x=>x.year>=min);rows('years',filtered.map(x=>[String(x.year),num(x.articles),bars(x.positive/x.articles)]));annualChart(filtered,el('year-metric').value);}
  el('year-filter').addEventListener('change',years);el('year-metric').addEventListener('change',years);years();
  el('baseline').textContent=b.stage+' · '+num(b.n)+' publications · ROC-AUC '+dec(b.auc)+' · AP '+dec(b.ap)+' (prevalence baseline '+dec(b.baseline_ap)+')';
  rows('baseline-operating',Object.entries(b.operating).map(([t,o])=>[pct(Number(t)),pct(o.recall),pct(o.queue_fraction)]));
  el('comparison-note').textContent=d.comparison.stage+' · '+num(d.comparison.n)+' publications. '+d.comparison.repeatability;
  rows('models',d.comparison.models.map(x=>[x.name,dec(x.auc),dec(x.ap_non_serious),dec(x.brier),pct(x.queue95)]));
  const updateModels=()=>modelChart(d.comparison.models,el('model-metric').value);el('model-metric').addEventListener('change',updateModels);updateModels();
  el('cal-note').textContent=d.calibration.stage+' · '+num(d.calibration.n)+' publications · '+num(d.calibration.bootstrap_replicates)+' conditional group-bootstrap replicates.';
  el('cal-model').replaceChildren(...d.calibration.models.map(x=>{const o=node('option',x.name);o.value=x.id;return o;}));el('cal-model').value='logistic_sigmoid';
  function operating(){
    const model=d.calibration.models.find(x=>x.id===el('cal-model').value);const target=el('target').value;const o=model.operating[target];
    el('operating').replaceChildren(card('Observed recall',pct(o.recall),'95% interval: '+ci(o.recall_ci)),card('Priority queue share',pct(o.queue_fraction),'95% interval: '+ci(o.queue_fraction_ci)),card('Brier score',dec(model.brier),'Lower is better'),card('ROC-AUC',dec(model.auc)));
    el('target-note').textContent=(o.recall>=Number(target)?'Point recall reached the nominal target. ':'Point recall fell below the nominal target. ')+(o.recall_ci[0]>=Number(target)?'The conditional lower interval bound reaches the target in this cohort. ':'The conditional lower interval bound falls below the target. ')+'This is exploratory evidence, not a safety guarantee; every article remains subject to review.';
    el('cal-insight').replaceChildren(node('h3','Reading the calibration plot'),node('p','Expected calibration error: '+pct(model.ece)+'. This is a bin-dependent descriptive statistic, not proof of calibration.'),node('p','Largest bin: '+num(Math.max(...model.bins.map(x=>x.n)))+' of '+num(d.calibration.n)+' publications. Low-count bins should be interpreted cautiously.'));
    reliability(model.bins);rows('bins',model.bins.map(x=>[pct(x.mean_probability),pct(x.observed_fraction),num(x.n)]));
  }
  el('target').addEventListener('change',operating);el('cal-model').addEventListener('change',operating);operating();
  el('paired').textContent='Paired AUROC difference (weighted minus ordinary, calibrated), 95% interval: ['+d.calibration.paired_auc_ci.map(dec).join(', ')+'].';
  el('quality').replaceChildren(card('Missing DOI',num(i.missing_doi)),card('Mixed seriousness labels',num(i.mixed_label_articles)),card('Cross-period exact abstract groups',num(i.cross_period_exact_abstract_groups)),card('Cross-period near pairs',num(i.cross_period_near_pairs),'All discordant labels in audit'),card('Report links dated after publication year',num(i.receivedate_after_publication_year)),card('SQL reconciliation',i.cross_engine_reconciliation?'Passed':'Not verified'));
  el('limits').replaceChildren(...d.limitations.map(x=>node('li',x)));
  el('status').textContent='External validation: '+d.status.external_validation+'. BigQuery: '+d.status.bigquery+'.';
  el('provenance').replaceChildren(...d.provenance.map(x=>node('li',x.path+' · '+x.sha256)));
  el('content').hidden=false;el('loading').hidden=true;
}
fetch('/api/v1/evidence',{headers:{Accept:'application/json'}}).then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json();}).then(render).catch(()=>{el('loading').textContent='Archived evidence could not be loaded. Check the API health endpoint and server logs.';});
