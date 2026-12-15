"""Research-only priority ranking of already safety-linked abstracts."""
import argparse, gzip, hashlib, json, re, sqlite3, unicodedata
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedGroupKFold, GridSearchCV
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss, precision_score, recall_score
from sklearn.dummy import DummyClassifier
import joblib
ROOT=Path(__file__).parent
DATASET='BioDEX/raw_dataset'
SEED=42

def normalized(s):
    return ' '.join(unicodedata.normalize('NFKC',str(s or '')).casefold().split())

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def flag(x):
    return {'1':1,'2':0}.get(str(x))

def year_of(x):
    m=re.match(r'^(\d{4})',str(x or ''))
    return int(m[1]) if m and 1800<=int(m[1])<=2026 else None

def records(path):
    # Source is gzipped JSON; handle a JSON array or newline-delimited objects.
    with gzip.open(path,'rt',encoding='utf-8-sig') as f:
        first=f.read(1)
        while first and first.isspace(): first=f.read(1)
        if first=='[':
            yield from json.loads(first+f.read())
        elif first:
            yield json.loads(first+f.readline())
            for line in f:
                if line.strip(): yield json.loads(line)

def ingest(rows, conn):
    conn.executescript((ROOT/'schema.sql').read_text())
    counts=Counter()
    for row in rows:
        counts['source_rows']+=1
        a=row['article']; pmid=str(a.get('pmid') or '').strip()
        title=str(a.get('title') or '').strip(); abstract=str(a.get('abstract') or '').strip()
        if not pmid or not abstract or a.get('delete') is True:
            counts['missing_id_or_abstract_or_deleted']+=1; continue
        item=(pmid,year_of(a.get('pubdate')),title,abstract,digest(normalized(title+' '+abstract)),normalized(a.get('doi')) or None)
        prev=conn.execute('SELECT * FROM articles WHERE pmid=?',(pmid,)).fetchone()
        if prev is None: conn.execute('INSERT INTO articles VALUES(?,?,?,?,?,?)',item)
        elif tuple(prev)!=item: raise ValueError('Conflicting article metadata for PMID '+pmid)
        for r in row['reports']:
            counts['source_report_links']+=1
            rid=str(r.get('safetyreportid') or '').strip()
            if not rid:
                counts['missing_report_id']+=1
                # retain unknown link to prevent falsely assigning a negative
                rid='missing:'+pmid+':'+str(counts['source_report_links'])
                s=None
            else: s=flag(r.get('serious'))
            try: v=int(r.get('safetyreportversion') or 0)
            except (TypeError,ValueError): v=0
            old=conn.execute('SELECT serious FROM reports WHERE pmid=? AND report_id=? AND version=?',(pmid,rid,v)).fetchone()
            if old is not None:
                counts['duplicate_report_links']+=1
                if old[0]!=s:
                    counts['conflicting_same_version_links']+=1
                    conn.execute('UPDATE reports SET serious=NULL WHERE pmid=? AND report_id=? AND version=?',(pmid,rid,v))
            else: conn.execute('INSERT INTO reports VALUES(?,?,?,?)',(pmid,rid,v,s))
    conn.commit(); return dict(counts)

def cohort(conn):
    df=pd.read_sql_query((ROOT/'cohort.sql').read_text(),conn)
    parent={p:p for p in df.pmid}
    def root(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]; x=parent[x]
        return x
    def link(a,b):
        a,b=root(a),root(b)
        if a!=b: parent[max(a,b)]=min(a,b)
    for col in ('text_hash','doi'):
        for _,g in df.dropna(subset=[col]).groupby(col):
            ids=g.pmid.tolist()
            for p in ids[1:]: link(ids[0],p)
    # Group articles sharing any recorded safety case ID, including unknown labels.
    for _,g in pd.read_sql_query('SELECT DISTINCT pmid, report_id FROM reports',conn).groupby('report_id'):
        ids=[p for p in g.pmid if p in parent]
        for p in ids[1:]: link(ids[0],p)
    df['group']=[root(p) for p in df.pmid]
    return df

def split(df, train_end=2017, val_end=2019):
    a=df.copy(); a['split']=np.select([a.year<=train_end,a.year<=val_end,a.year>val_end],['train','validation','test'],default='unknown')
    # Do not allow known duplicate components across periods, even when labels missing.
    spans=a.groupby('group').split.nunique(); mixed=set(spans[spans>1].index)
    counts={'unknown_label':int(a.label.isna().sum()),'unknown_year':int(a.year.isna().sum()),'cross_period_group_rows':int(a.group.isin(mixed).sum())}
    a=a[a.label.notna() & a.year.notna() & ~a.group.isin(mixed)].copy()
    a['label']=a.label.astype(int); a['text']=a.title+'\n'+a.abstract
    counts['splits']={k:{'n':len(g),'positive':int(g.label.sum()),'groups':int(g.group.nunique()),'years':[int(g.year.min()),int(g.year.max())]} for k,g in a.groupby('split')}
    return a,counts

def workload(y,s,target):
    y=np.asarray(y); s=np.asarray(s); need=int(np.ceil(target*y.sum()))
    if not need: raise ValueError('No positives')
    order=np.argsort(-s,kind='stable'); j=np.searchsorted(np.cumsum(y[order]),need)
    threshold=s[order[j]]; selected=s>=threshold # include score ties
    return {'threshold':float(threshold),'review_fraction':float(selected.mean()),'recall':float(y[selected].sum()/y.sum())}

def scores(y,s):
    return {'average_precision':float(average_precision_score(y,s)),'roc_auc':float(roc_auc_score(y,s)),'brier':float(brier_score_loss(y,s))}

def fit(a,out,folds=5):
    train,val,test=(a[a.split==s] for s in ('train','validation','test'))
    for g in (train,val,test):
        if g.label.nunique()!=2: raise ValueError('Every temporal split must contain both classes')
    cv=list(StratifiedGroupKFold(n_splits=folds,shuffle=True,random_state=SEED).split(train.text,train.label,train.group))
    for i,j in cv:
        if train.iloc[i].label.nunique()!=2 or train.iloc[j].label.nunique()!=2: raise ValueError('Both labels required in each fold')
        assert not set(train.iloc[i].group)&set(train.iloc[j].group)
    pipe=Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=100000,sublinear_tf=True)),('lr',LogisticRegression(max_iter=1000,random_state=SEED))])
    search=GridSearchCV(pipe,{'lr__C':[0.1,1,10]},cv=cv,scoring='average_precision',n_jobs=2,error_score='raise')
    search.fit(train.text,train.label)
    baseline=DummyClassifier(strategy='prior').fit(train.text,train.label)
    v=search.predict_proba(val.text)[:,1]; t=search.predict_proba(test.text)[:,1]
    result={'best_params':search.best_params_,'cv_mean_average_precision':float(search.best_score_), 'cv_fold_average_precision':[float(search.cv_results_[f'split{i}_test_score'][search.best_index_]) for i in range(folds)],'validation':scores(val.label,v),'test':scores(test.label,t),'test_prevalence_baseline':scores(test.label,baseline.predict_proba(test.text)[:,1]),'queue':{}}
    for target in (.95,.99):
        plan=workload(val.label,v,target); selected=t>=plan['threshold']; y=test.label.to_numpy()
        result['queue'][str(target)]={'validation_selected_threshold':plan,'test_fixed_threshold_review_fraction':float(selected.mean()),'test_fixed_threshold_recall':float(recall_score(y,selected)),'test_fixed_threshold_precision':float(precision_score(y,selected,zero_division=0)),'test_retrospective_curve':workload(y,t,target),'random_order_expected_recall_at_same_fraction':float(selected.mean())}
    (out/'metrics.json').write_text(json.dumps(result,indent=2)); joblib.dump(search.best_estimator_,out/'model.joblib')
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,default=Path('results')); p.add_argument('--revision',default='eedf569'); p.add_argument('--data-dir',type=Path,default=Path('data')); p.add_argument('--audit-only',action='store_true'); args=p.parse_args()
    from huggingface_hub import HfApi,hf_hub_download
    args.out.mkdir(parents=True,exist_ok=True); args.data_dir.mkdir(parents=True,exist_ok=True)
    rev=HfApi().dataset_info(DATASET,revision=args.revision).sha
    files=[Path(hf_hub_download(DATASET,f'matches_{i}.json.gz',repo_type='dataset',revision=rev,local_dir=args.data_dir)) for i in range(7)]
    hashes={f.name:hashlib.file_digest(f.open('rb'),'sha256').hexdigest() for f in files}
    db=args.data_dir/'cohort.sqlite'
    if db.exists(): db.unlink()
    with sqlite3.connect(db) as conn:
        audit=ingest((r for f in files for r in records(f)),conn); df=cohort(conn)
    a,split_audit=split(df); audit.update(split_audit); audit['revision']=rev; audit['sha256']=hashes; audit['article_count_with_reports']=len(df); audit['label_counts_before_split']={str(k):int(v) for k,v in df.label.value_counts(dropna=False).items()}
    (args.out/'audit.json').write_text(json.dumps(audit,indent=2)); print(json.dumps(audit,indent=2))
    if not args.audit_only: print(json.dumps(fit(a,args.out),indent=2))

if __name__=='__main__': main()
