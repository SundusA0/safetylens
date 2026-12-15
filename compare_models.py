"""Development-only retrospective model comparison; original test remains frozen."""
import argparse,json,re,sqlite3
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.metrics import average_precision_score,roc_auc_score,brier_score_loss
from safetylens import ingest,cohort,records,split,workload
from research_audit import norm,doi,near_duplicates,report_year,hash_file,BASE

KEYWORDS=re.compile(r'\b(?:death|died|fatal(?:ity)?|life[- ]threatening|hospitali[sz](?:ed|ation)|disability|congenital anomaly|overdose|intensive care|anaphylaxis|cardiac arrest)\b',re.I)

def components(df):
    a=df.reset_index(drop=True).copy()
    parent=list(range(len(a)))
    def root(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def link(i,j):
        x,y=root(i),root(j)
        if x!=y:parent[max(x,y)]=min(x,y)
    def connect(values):
        first={}
        for i,v in enumerate(values):
            if v in (None,''):continue
            if v in first:link(first[v],i)
            else:first[v]=i
    connect(a.group)
    connect(a.abstract.map(norm))
    connect(a.doi.fillna('').map(doi))
    # Do not inspect labels, even when constructing duplicate metadata.
    near=near_duplicates(a.abstract.tolist(),[{'period':'unknown','label':None} for _ in range(len(a))],on_pair=link)
    a['group']=[root(i) for i in range(len(a))]
    return a,near

def availability(row,cutoff=2017):
    rs=row['reports']
    if not rs:return False
    for r in rs:
        for key in ('receivedate','receiptdate','transmissiondate'):
            y,status=report_year(r.get(key))
            if status!='valid' or y>cutoff:return False
    return True

def temporal_fold(a,cutoff):
    train=a[a.year<=cutoff].copy(); val=a[a.year==cutoff+1].copy()
    overlap=set(train.group)&set(val.group)
    train=train[~train.group.isin(overlap)];val=val[~val.group.isin(overlap)]
    return train,val,len(overlap)

def describe(a):
    return {'n':len(a),'positive':int(a.label.sum()),'groups':int(a.group.nunique())}

def model(name):
    classifier={'logistic':lambda:LogisticRegression(C=1,max_iter=1500,random_state=42),
                'balanced_logistic':lambda:LogisticRegression(C=1,class_weight='balanced',max_iter=1500,random_state=42),
                'complement_nb':lambda:ComplementNB(alpha=1)}[name]()
    return Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=100000,sublinear_tf=True)),('classifier',classifier)])

def measure(y,s,probability):
    y=np.asarray(y);s=np.asarray(s)
    if set(np.unique(y))!={0,1}:raise ValueError('Both classes required')
    result={'roc_auc':float(roc_auc_score(y,s)),'ap_serious':float(average_precision_score(y,s)),'ap_non_serious':float(average_precision_score(1-y,-s)),'queue_at_target':{str(r):workload(y,s,r) for r in (.95,.99)}}
    if probability:result['brier']=float(brier_score_loss(y,s))
    return result

def compare(train,val,names=('constant','keywords','logistic','balanced_logistic','complement_nb')):
    if set(train.label.unique())!={0,1} or set(val.label.unique())!={0,1}:raise ValueError('Both classes required in both cohorts')
    if set(train.group)&set(val.group):raise ValueError('Group leakage')
    if train.year.max()>=val.year.min():raise ValueError('Temporal overlap')
    if max(train.year.max(),val.year.max())>2019:raise ValueError('Frozen original test cannot be scored')
    out={}
    for name in names:
        if name=='constant':s=np.full(len(val),float(train.label.mean()))
        elif name=='keywords':s=np.array([len(KEYWORDS.findall(x)) for x in val.text])
        else:s=model(name).fit(train.text,train.label).predict_proba(val.text)[:,1]
        out[name]=measure(val.label,s,name!='keywords')
    return {'train':describe(train),'validation':describe(val),'metrics':out}

def run(paths,out):
    available={}
    def source():
        for f in paths:
            for row in records(f):
                key=str(row['article'].get('pmid') or '').strip()
                if key:available[key]=available.get(key,True) and availability(row)
                yield row
    db=out.parent/'comparison.sqlite'
    if db.exists():db.unlink()
    with sqlite3.connect(db) as c:
        ingest(source(),c);df=cohort(c)
    a,near=components(df)
    # Only group membership and year of test rows are needed for exclusions.
    # Mask their labels before constructing the eligible development cohort.
    a.loc[a.year>2019,'label']=None
    a,counts=split(a)
    dev=a[a.year<=2019].copy()
    result={'near_screen':near,'cross_period_group_rows_removed':counts['cross_period_group_rows'],'development_counts':{k:describe(g) for k,g in dev.groupby('split')},'rolling_folds':{}}
    for cutoff in (2015,2016):
        train,val,n=temporal_fold(dev,cutoff)
        result['rolling_folds'][str(cutoff)]={'overlap_groups_excluded':n,**compare(train,val)}
    train=dev[dev.year<=2017];val=dev[dev.year.between(2018,2019)]
    result['development_validation']=compare(train,val)
    strict=train[train.pmid.map(available).fillna(False).astype(bool)]
    result['date_sensitivity']={'excluded_training_rows':len(train)-len(strict),**compare(strict,val,('logistic',))}
    out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True))
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('results/development_comparison.json'));a=p.parse_args()
    from huggingface_hub import hf_hub_download
    base=json.loads(BASE.read_text());files=[]
    for name,h in base['sha256'].items():
        f=Path(hf_hub_download('BioDEX/raw_dataset',name,repo_type='dataset',revision=base['revision'],local_dir=a.data_dir))
        if hash_file(f)!=h:raise ValueError('Source hash mismatch '+name)
        files.append(f)
    a.out.parent.mkdir(parents=True,exist_ok=True);run(files,a.out)
if __name__=='__main__':main()
