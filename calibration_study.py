"""Exploratory calibration on development years; conditional paired group bootstrap."""
import argparse, json, platform, sqlite3, sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss, log_loss
from threadpoolctl import threadpool_info, threadpool_limits
from importlib.metadata import version
from compare_models import components, model
from safetylens import ingest, cohort, records, workload
from research_audit import BASE, hash_file

def partition(df):
    a=df.copy()
    a['stage']=np.select([a.year<=2017,a.year==2018,a.year==2019,a.year>=2020],['train','calibration','evaluation','frozen'],default='unknown')
    mixed=a.groupby('group').stage.nunique()
    bad=set(mixed[mixed>1].index)
    dev=a[~a.group.isin(bad)&a.stage.isin(['train','calibration','evaluation'])&a.label.notna()].copy()
    dev['label']=dev.label.astype(int);dev['text']=dev.title+'\n'+dev.abstract
    stages=[dev[dev.stage==s].copy() for s in ('train','calibration','evaluation')]
    for s in stages:
        if s.label.nunique()!=2:raise ValueError('Each stage needs both classes')
    return stages,int(a.group.isin(bad).sum())

def sigmoid_fit(y,p):
    # Fit on held-out calibration data only, never evaluation.
    return LogisticRegression(C=1e6,max_iter=1000,random_state=42).fit(logit(np.clip(p,1e-8,1-1e-8)).reshape(-1,1),y)

def sigmoid_apply(m,p):
    return m.predict_proba(logit(np.clip(p,1e-8,1-1e-8)).reshape(-1,1))[:,1]

def reliability(y,p):
    y=np.asarray(y);p=np.asarray(p)
    bins=np.minimum((p*10).astype(int),9)
    rows=[];ece=0.
    for k in range(10):
        mask=bins==k;n=int(mask.sum())
        if not n:continue
        observed=float(y[mask].mean());pred=float(p[mask].mean())
        ece+=n/len(y)*abs(observed-pred)
        rows.append({'bin':k,'n':n,'mean_probability':pred,'observed_fraction':observed})
    return {'ece':ece,'bins':rows}

def operating(y,p,threshold):
    y=np.asarray(y);selected=np.asarray(p)>=threshold
    return {'recall':float(y[selected].sum()/y.sum()),'queue_fraction':float(selected.mean()),'precision':float(y[selected].mean()) if selected.any() else None}

def summary(y,p,thresholds):
    return {'roc_auc':float(roc_auc_score(y,p)),'ap_serious':float(average_precision_score(y,p)),
            'ap_non_serious':float(average_precision_score(1-y,-p)),'brier':float(brier_score_loss(y,p)),
            'log_loss':float(log_loss(y,p,labels=[0,1])),'reliability':reliability(y,p),
            'operating':{k:{'threshold':v,**operating(y,p,v)} for k,v in thresholds.items()}}

def intervals(y,groups,pred,thresholds,n_boot=1000,seed=42):
    y=np.asarray(y);rng=np.random.default_rng(seed)
    ix=default_groups(groups);samples={};skipped=0
    for _ in range(n_boot):
        idx=np.concatenate([ix[j] for j in rng.integers(0,len(ix),len(ix))])
        z=y[idx]
        if len(np.unique(z))<2:skipped+=1;continue
        for name,p in pred.items():
            s=p[idx]
            add(samples,name+'/brier',brier_score_loss(z,s))
            for target,t in thresholds[name].items():
                v=operating(z,s,t)
                add(samples,name+'/'+target+'/recall',v['recall'])
                add(samples,name+'/'+target+'/queue_fraction',v['queue_fraction'])
        for suffix in ('raw','sigmoid'):
            a=pred['logistic_'+suffix][idx];b=pred['balanced_logistic_'+suffix][idx]
            add(samples,'balanced_minus_logistic/'+suffix+'/auc',roc_auc_score(z,b)-roc_auc_score(z,a))
            add(samples,'balanced_minus_logistic/'+suffix+'/brier',brier_score_loss(z,b)-brier_score_loss(z,a))
    if not samples:raise ValueError('No valid bootstrap draws')
    return {'attempted':n_boot,'skipped_single_class':skipped,'intervals':{k:[float(x) for x in np.quantile(v,[.025,.975])] for k,v in samples.items()}}

def add(d,k,v):d.setdefault(k,[]).append(float(v))
def default_groups(groups):
    d={}
    for i,g in enumerate(groups):d.setdefault(g,[]).append(i)
    return [np.array(v,dtype=int) for v in d.values()]

def study(train,cal,ev,n_boot=1000):
    for left,right in ((train,cal),(train,ev),(cal,ev)):
        if set(left.group)&set(right.group):raise ValueError('Group overlap')
        if left.year.max()>=right.year.min():raise ValueError('Temporal overlap')
    if train.year.max()>2017 or not cal.year.eq(2018).all() or not ev.year.eq(2019).all():raise ValueError('Frozen test or unexpected dates')
    yc=cal.label.to_numpy();ye=ev.label.to_numpy()
    pred={};cuts={};metrics={}
    for name in ('logistic','balanced_logistic'):
        m=model(name).fit(train.text,train.label);pc=m.predict_proba(cal.text)[:,1];pe=m.predict_proba(ev.text)[:,1]
        sigmoid=sigmoid_fit(yc,pc)
        for suffix,c,e in [('raw',pc,pe),('sigmoid',sigmoid_apply(sigmoid,pc),sigmoid_apply(sigmoid,pe))]:
            k=name+'_'+suffix;pred[k]=e
            cuts[k]={str(target):workload(yc,c,target)['threshold'] for target in (.95,.99)}
            metrics[k]=summary(ye,e,cuts[k])
        metrics[name+'_sigmoid']['calibration_slope']=float(sigmoid.coef_[0,0])
        metrics[name+'_sigmoid']['calibration_intercept']=float(sigmoid.intercept_[0])
    metrics['prevalence']=summary(ye,np.full(len(ye),float(train.label.mean())),{})
    return {'metrics':metrics,'bootstrap':intervals(ye,ev.group,pred,cuts,n_boot),'stage_counts':{k:{'n':len(a),'positive':int(a.label.sum()),'groups':int(a.group.nunique())} for k,a in zip(('train','calibration','evaluation'),(train,cal,ev))}}

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path('results/calibration.json'));p.add_argument('--data-dir',type=Path,default=Path('data'));args=p.parse_args()
    from huggingface_hub import hf_hub_download
    base=json.loads(BASE.read_text());paths=[]
    for name,h in base['sha256'].items():
        f=Path(hf_hub_download('BioDEX/raw_dataset',name,repo_type='dataset',revision=base['revision'],local_dir=args.data_dir))
        if hash_file(f)!=h:raise ValueError('Source hash mismatch')
        paths.append(f)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    db=args.out.parent/'calibration.sqlite'
    if db.exists():db.unlink()
    with sqlite3.connect(db) as c:
        ingest((r for f in paths for r in records(f)),c);df=cohort(c)
    with threadpool_limits(limits=1):
        df,near=components(df)
        df.loc[df.year>=2020,'label']=None
        stages,removed=partition(df)
        result=study(*stages)
        result['cross_stage_rows_excluded']=removed;result['near_screen']=near
        result['runtime']={'python':sys.version,'platform':platform.platform(),'processor':platform.processor(),'packages':{k:version(k) for k in ('numpy','scipy','pandas','scikit-learn','joblib','threadpoolctl')},'threadpools':threadpool_info()}
    args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
