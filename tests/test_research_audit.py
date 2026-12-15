from research_audit import audit,doi,report_year,latest,label,near_duplicates

def article(p,y,title,abstract,reports,d=''):
    return {'article':{'pmid':p,'pubdate':str(y),'title':title,'abstract':abstract,'doi':d},'reports':reports}
def report(i,v,s,dt=''):
    return {'safetyreportid':i,'safetyreportversion':v,'serious':s,'receivedate':dt}
def test_strict_and_global_latest():
    a=article('1',2017,'a','sample one',[report('r',1,'2','20180101')])
    b=article('2',2020,'b','sample two',[report('r',2,'1','20200101')])
    c=article('3',2019,'c','sample three',[report('x',None,'2')])
    x=audit([a,b,c],near=False)
    assert x['eligible_article_labels']=={'0':1,'1':1,'unknown':1}
    assert x['global_latest_label_transitions']['0->1']==1
    assert x['collisions']['report_id']['cross_period_groups']==1
    assert x['report_date_relations']['receivedate']['after_publication_year']==1
def test_aliases_and_mixed():
    a=article('1',2017,'Same title','same body',[report('a',1,'1'),report('b',1,'2')],'https://doi.org/10.1/x')
    b=article('2',2020,'same TITLE','same body',[report('c',1,'2')],'DOI:10.1/X')
    x=audit([a,b],near=False)
    assert x['counts']['article_mixed_seriousness']==1
    assert x['collisions']['doi']['cross_period_groups']==1
    assert x['collisions']['abstract']['discordant_known_label_groups']==1
def test_missing_and_conflicts():
    assert latest({1:{1,0}}) is None
    assert latest({1:{0},None:{1}}) is None
    assert label([0,None]) is None and label([1,None])==1
    assert report_year('20200230')==(None,'invalid')
    assert report_year('202002')==(2020,'valid')
def test_near_exact_pair():
    s=' '.join('token'+str(i) for i in range(30))
    m=[{'period':'train','label':1},{'period':'test','label':0}]
    x=near_duplicates([s,s],m)
    assert x['qualifying_pairs']==1 and x['discordant_cross_period_pairs']==1
