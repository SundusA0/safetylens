import numpy as np
import pandas as pd
import pytest
from calibration_study import reliability,operating,partition,study,sigmoid_fit,sigmoid_apply

def test_reliability_edges():
    r=reliability([0,1],[0.,1.])
    assert r['ece']==0 and [x['bin'] for x in r['bins']]==[0,9]

def test_fixed_threshold():
    assert operating([0,1,1],[.7,.7,.1],.7)=={'recall':.5,'queue_fraction':2/3,'precision':.5}

def test_sigmoid():
    p=np.array([.2,.3,.6,.7]);m=sigmoid_fit([0,0,1,1],p)
    assert np.all(np.diff(sigmoid_apply(m,p))>0)

def frame(year):
    return pd.DataFrame({'year':[year]*12,'group':[f'{year}-{i}' for i in range(12)],'label':[0,1]*6,'text':['routine mild observation','serious fatal event']*6})

def test_study_bootstrap():
    r=study(frame(2017),frame(2018),frame(2019),n_boot=20)
    assert r['bootstrap']['attempted']==20
    assert 'balanced_minus_logistic/raw/auc' in r['bootstrap']['intervals']
    with pytest.raises(ValueError,match='Frozen'):
        study(frame(2017),frame(2018),frame(2020),n_boot=2)

def test_partition_excludes_cross_stage():
    a=pd.DataFrame({'year':[2017,2017,2017,2018,2018,2019,2019,2020],'group':['shared','a','b','c','d','e','f','shared'],'label':[1,0,1,0,1,0,1,None],'title':['title']*8,'abstract':['text']*8})
    stages,n=partition(a)
    assert n==2 and sum(len(x) for x in stages)==6
