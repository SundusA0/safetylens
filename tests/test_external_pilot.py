import zipfile
import pytest
from external_pilot import explicit_ids,audit_archive

def test_explicit_markers_only():
    assert explicit_ids('2024;14:1987. PMID: 12345678.')=={'12345678'}
    assert explicit_ids('https://pubmed.ncbi.nlm.nih.gov/12345678/')=={'12345678'}
    assert explicit_ids('https://www.ncbi.nlm.nih.gov/pubmed/12345678')=={'12345678'}
    assert explicit_ids('10.1234/12345678; 2024; 12345678')==set()
    assert explicit_ids('PMID 1234567890')==set()

def row(r,serious,ref):
    return f'<safetyreport><safetyreportid>{r}</safetyreportid><serious>{serious}</serious><primarysource><literaturereference>{ref}</literaturereference></primarysource></safetyreport>'

def test_aggregate_only(tmp_path):
    p=tmp_path/'fixture.zip'
    xml='<ichicsr>'+row('case-A','1','PMID: 12345678')+row('case-A','2','PMID: 12345678')+row('case-B','','PMID: 22222222; PMID: 33333333')+row('case-C','2','citation only')+row('case-D','1','')+'</ichicsr>'
    with zipfile.ZipFile(p,'w') as z:z.writestr('fixture.XML',xml)
    a=audit_archive(p)
    assert a['counts']['report_records']==5 and a['counts']['records_with_reference']==4
    assert a['counts']['records_with_single_explicit_pmid']==2 and a['counts']['records_with_multiple_explicit_pmids']==1
    assert a['unique_single_candidate_pmids']==1 and a['unique_report_ids_among_single_candidates']==1
    assert a['single_candidate_record_seriousness']=={'1':1,'2':1,'unknown':0}
    assert '12345678' not in str(a) and 'case-A' not in str(a)
def test_empty_archive_fails(tmp_path):
    p=tmp_path/'empty.zip'
    with zipfile.ZipFile(p,'w') as z:z.writestr('empty.xml','<ichicsr/>')
    with pytest.raises(ValueError,match='No safetyreport'):audit_archive(p)
