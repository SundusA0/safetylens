import sqlite3
import numpy as np
import pandas as pd
from safetylens import ingest,cohort,split,workload,flag

def row(p,year,rs,text=None):
    return {'article':{'pmid':p,'title':'title '+p,'abstract':text or 'test '+p,'pubdate':str(year)},'reports':[{'safetyreportid':rid,'safetyreportversion':v,'serious':s} for rid,v,s in rs]}

def test_label_and_latest_version():
    with sqlite3.connect(':memory:') as c:
        ingest([row('1',2016,[('a',1,'1'),('a',2,'2')]),row('2',2016,[('b',1,'1'),('c',1,None)]),row('3',2016,[('d',1,'2'),('e',1,None)])],c)
        d=cohort(c).set_index('pmid')
    assert d.loc['1','label']==0 and d.loc['2','label']==1 and pd.isna(d.loc['3','label'])

def test_conflict_and_groups():
    with sqlite3.connect(':memory:') as c:
        ingest([row('1',2016,[('a',1,'1')]),row('2',2020,[('a',1,'1')]),row('3',2019,[('b',1,'1'),('b',1,'2')]),row('4',2017,[('c',1,'2')])],c)
        d=cohort(c)
    a,audit=split(d)
    assert set(a.pmid)=={'4'} and audit['cross_period_group_rows']==2 and audit['unknown_label']==1

def test_ties_and_missing():
    assert flag(None) is None and flag('2')==0
    x=workload([1,0,1,0],[.9,.8,.8,.1],1)
    assert x['review_fraction']==.75 and x['recall']==1

def test_temporal_boundaries():
    with sqlite3.connect(':memory:') as c:
        ingest([row(str(y),y,[(str(y),1,'1')]) for y in (2017,2018,2019,2020)],c)
        a,_=split(cohort(c))
    assert dict(zip(a.year,a.split))=={2017:'train',2018:'validation',2019:'validation',2020:'test'}

def test_training_pipeline(tmp_path):
    # Artificial software-test fixture only; never a scientific result.
    from safetylens import fit
    examples=[]
    for stage,year,n in [('train',2017,30),('validation',2019,12),('test',2020,12)]:
        for i in range(n):
            label=i%2
            examples.append({'text':'urgent adverse event' if label else 'routine mild symptoms','label':label,'group':f'{stage}-{i}','split':stage})
    result=fit(pd.DataFrame(examples),tmp_path,folds=3)
    assert len(result['cv_fold_average_precision'])==3
    assert (tmp_path/'metrics.json').exists() and (tmp_path/'model.joblib').exists()
    assert 0<=result['queue']['0.95']['test_fixed_threshold_recall']<=1

def test_gzip_formats(tmp_path):
    import gzip,json
    from safetylens import records
    rows=[{'a':1},{'a':2}]
    for i,content in enumerate([json.dumps(rows),'\n'.join(map(json.dumps,rows))]):
        path=tmp_path/f'{i}.gz'
        with gzip.open(path,'wt') as f:f.write(content)
        assert list(records(path))==rows
