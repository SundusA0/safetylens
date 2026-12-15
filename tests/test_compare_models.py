import pandas as pd
import pytest
from compare_models import components,availability,temporal_fold,compare,measure
def test_abstract_groups():
    d=pd.DataFrame({'group':['a','b','c'],'abstract':['Same abstract','same ABSTRACT','different'],'doi':['','',None]})
    a,_=components(d)
    assert a.group.iloc[0]==a.group.iloc[1] and a.group.iloc[1]!=a.group.iloc[2]
def test_availability():
    r={'receivedate':'20171231','receiptdate':'2017','transmissiondate':'201711'}
    assert availability({'reports':[r]})
    assert not availability({'reports':[dict(r,transmissiondate='20180101')]})
    assert not availability({'reports':[dict(r,receiptdate='')]})
def test_rolling_overlap():
    a=pd.DataFrame({'year':[2015,2015,2016,2016],'group':['a','b','a','c']})
    t,v,n=temporal_fold(a,2015)
    assert n==1 and list(t.group)==['b'] and list(v.group)==['c']
def sample(year,group):
    return pd.DataFrame({'year':[year]*8,'group':[group+str(i) for i in range(8)],'label':[0,1]*4,'text':['routine observation','fatal adverse event']*4})
def test_compare_and_frozen_test():
    t,v=sample(2016,'t'),sample(2017,'v')
    r=compare(t,v,('constant','keywords','logistic','balanced_logistic','complement_nb'))
    assert r['metrics']['constant']['roc_auc']==.5
    assert 'brier' not in r['metrics']['keywords']
    with pytest.raises(ValueError,match='Frozen'):
        compare(t,sample(2020,'x'))
def test_tie_aware_baseline():
    r=measure([0,1,0,1],[.5]*4,True)
    assert r['queue_at_target']['0.95']['review_fraction']==1
