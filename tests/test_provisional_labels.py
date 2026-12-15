import pytest,zipfile
from provisional_labels import audit_labels, identify, quarter_records
def feat(p):
    return {'title':'title '+p,'abstract':'abstract '+p,'dois':{'10.1000/'+p}}
def row(case,v,s,p):
    return (case,v,s,['doi: 10.1000/'+p] if p else [])
def test_latest_observed_and_exclusions():
    f={str(i):feat(str(i)) for i in range(1,8)}
    rows=[row('a',1,'1','1'),row('a',2,'2','1'),row('b',1,'1','2'),
          row('c',1,'2','3'),row('c',2,'2',None),
          row('d',None,'2','4'),row('e',1,'1','5'),row('e',1,'2','5'),
          row('f',1,'2','6'),row('g',1,'2','7')]
    r=audit_labels(f,lambda:iter(rows),{'f'},len(rows))
    assert r['provisional_labels']=={'positive':1,'negative':2}
    assert r['union_excluded_candidates']==4
    assert r['exclusion_reason_counts']['latest_reference_missing_or_ambiguous']==1
    assert r['exclusion_reason_counts']['invalid_case_version']==1
    assert r['exclusion_reason_counts']['latest_seriousness_unknown_or_conflicting']==1
    assert r['exclusion_reason_counts']['additional_original_case_overlap']==1
    assert not r['external_evaluation_authorized']
def test_conflicting_links_not_negative():
    f={'1':feat('1'),'2':feat('2')}
    rows=[row('a',1,'2','1'),row('a',2,'2','2')]
    r=audit_labels(f,lambda:iter(rows),set(),2)
    assert r['exclusion_reason_counts']['shared_case']==2
    assert r['provisional_labels']=={'positive':0,'negative':0}
def test_single_reference_requires_agreement():
    idx={('pmid','123'):{'123'},('doi','10.1000/a'):{'123'}}
    assert identify(['PMID: 123 DOI: 10.1000/a'],idx)==({'123'},'123')
    assert identify(['PMID: 123 DOI: 10.1000/b'],idx)==({'123'},None)
    assert identify(['PMID: 123','other reference'],idx)==({'123'},None)
def test_stream_includes_unlinked_versions(tmp_path):
    path=tmp_path/'fixture.zip'
    with zipfile.ZipFile(path,'w') as z:z.writestr('fixture.xml','<ichicsr><safetyreport><safetyreportid>CASE-X</safetyreportid><safetyreportversion>2</safetyreportversion><serious>2</serious></safetyreport></ichicsr>')
    assert list(quarter_records(path))==[('case-x',2,'2',[])]
def test_count_mismatch():
    with pytest.raises(ValueError,match='Quarter count mismatch'):
        audit_labels({},lambda:iter([]),set(),1)
