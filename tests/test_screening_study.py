import numpy as np
import pandas as pd
import pytest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from screening_study import at_cutoff, errors, evaluate, linear_explanation, partition, reconcile
from safetylens import workload


def pair():
    frame=pd.DataFrame({'pubmedID':[1,2], 'label_abstract_screening':[1,0], 'label_included':[0,0]})
    gold=pd.DataFrame({'topic':['AtypicalAntipsychotics']*2,'pmid':['1','2'],
                       'abstract_code':['I','5'],'article_code':['5','5']})
    return frame,gold


def test_reconcile_matches_human_decisions():
    a,g=pair()
    x=reconcile(a,g)
    assert x.label.tolist()==[1,0]
    a.loc[0,'label_abstract_screening']=0
    with pytest.raises(ValueError,match='labels'):
        reconcile(a,g)


def test_reconcile_rejects_unmatched_or_duplicate_keys():
    a,g=pair()
    with pytest.raises(ValueError,match='identities'):
        reconcile(a,g.iloc[:1])
    with pytest.raises(ValueError,match='identities'):
        reconcile(pd.concat([a,a.iloc[:1]]),g)


def test_unknown_reviewer_code_fails():
    a,g=pair()
    g.loc[1,'abstract_code']='?'
    with pytest.raises(ValueError,match='Unknown'):
        reconcile(a,g)


def test_threshold_counts_and_ties():
    y=[1,0,1,0];p=[.8,.5,.5,.1]
    threshold=workload(y,p,1)['threshold']
    r=at_cutoff(y,p,threshold)
    assert r['reviewed']==3 and r['recall']==1
    assert r['true_positive']==2 and r['false_positive']==1
    assert r['false_negative']==0 and r['true_negative']==1
    assert r['all_review_minutes_at_assumed_2_min_each']==8
    assert r['early_queue_minutes_at_assumed_2_min_each']==6


def test_partition_excludes_cross_stage_duplicate_and_missing_data():
    frame=pd.DataFrame({'pmid':list(map(str,range(9))),
                        'title':['a','b','c','d','e','f','same','same',''],
                        'abstract':['one','two','three','four','five','six','duplicate','duplicate',''],
                        'year':[2000,2000,2001,2001,2002,2003,2000,2002,np.nan],
                        'label':[0,1,0,1,0,1,1,1,0]})
    stages,info=partition(frame)
    assert [len(s) for s in stages]==[2,2,2]
    assert info['cross_stage_group_rows_removed']==2
    assert info['unscorable_or_unknown_year']==1


def test_local_explanation_sums_to_logit():
    texts=['drug treatment improves condition','drug treatment outcomes improve',
           'irrelevant animal model','irrelevant animal research']
    m=Pipeline([('tfidf',TfidfVectorizer()),('classifier',LogisticRegression())]).fit(texts,[1,1,0,0])
    intercept, terms=linear_explanation(m,texts[0])
    assert intercept+sum(terms.values())==pytest.approx(m.decision_function([texts[0]])[0])


def test_error_slices_suppress_small_cells():
    frame=pd.DataFrame({'label':[0]*12+[1]*3, 'abstract_code':['5']*10+['2']*2+['I']*3,
                        'abstract':['text']*15})
    e=errors(frame,np.ones(15),.5)
    assert e['human_exclusion_reasons_min_n_10']=={'wrong_publication_type':{'n':10,'false_positive':10}}
    assert 'wrong_outcome' not in e['human_exclusion_reasons_min_n_10']


def test_dummy_and_logistic_score_using_three_distinct_periods():
    stages=[]
    for yr in (2000,2001,2002):
        stages.append(pd.DataFrame({'label':[0,0,1,1],'text':['animal irrelevant','animal research','treatment trial','treatment results'],
                                    'abstract':['example']*4,'abstract_code':['5','5','I','I'],'year':[yr]*4}))
    output=evaluate(stages)
    assert output['dummy_prior']['roc_auc']==.5
    assert output['dummy_prior']['operating']['0.95']['reviewed']==4
    assert output['tfidf_logistic']['roc_auc']==1
