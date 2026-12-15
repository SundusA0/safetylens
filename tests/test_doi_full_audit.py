import pytest
from doi_full_audit import screen, resolve_all

def candidate(p,title,abstract,dois=(),reports=(),missing=False):
    return {'pmid':p,'title':title,'abstract':abstract,'dois':set(dois),'report_ids':set(reports),'missing_report_id':missing}

def test_overlap_union():
    text=' '.join('word'+str(i) for i in range(30))
    other=' '.join('different'+str(i) for i in range(30))
    f={'1':candidate('1','shared title',text,['10.1000/a'],['case-x']),
       '2':candidate('2','unrelated',other,['10.1000/b'],['case-y']),
       '3':candidate('3','third',other+' extra',['10.1000/c'],['case-z'],True)}
    rows=[{'article':{'pmid':'1','doi':'https://doi.org/10.1000/a','title':'Shared title','abstract':text},'reports':[{'safetyreportid':'case-y'}]}]
    a=screen(f,rows,{'source_rows':1,'source_report_links':1})
    assert a['reason_counts']['pmid']==a['reason_counts']['doi']==a['reason_counts']['near_abstract']==1
    assert a['reason_counts']['report_id']==1 and a['union_cross_source_overlap']==2
    assert a['union_overlap_or_screening_flags']==3 and a['candidates_without_detected_overlap_or_screening_flags']==0
    assert 'case-y' not in str(a) and '10.1000/a' not in str(a)

def test_reconciliation_fails():
    with pytest.raises(ValueError,match='counts disagree'):
        screen({},[],{'source_rows':1,'source_report_links':0})

def test_service_failure(monkeypatch):
    def unavailable(batch):raise OSError('fixture')
    monkeypatch.setattr('doi_full_audit.search_ids',unavailable)
    r,f=resolve_all(['10.1000/a'],{},set())
    assert r['counts']['unavailable']==1 and r['exact_match_fraction'] is None and not f
