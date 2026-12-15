import zipfile
from citation_feasibility import doi_candidates, inventory, summarize_metadata

def test_doi_candidates():
    assert doi_candidates('doi: 10.1002/PDS.5555. (https://doi.org/10.1000/a(b))')=={'10.1002/pds.5555','10.1000/a(b)'}
    assert doi_candidates('PMID: 12345678; 2024; 10.25/invalid')==set()

def test_inventory_and_reconciliation(tmp_path):
    def row(flag,ref):
        return f'<safetyreport><serious>{flag}</serious><primarysource><literaturereference>{ref}</literaturereference></primarysource></safetyreport>'
    xml='<ichicsr>'+row('1','PMID: 11111111')+row('2','doi: 10.1000/abc')+row('1','PMID: 22222222; doi: 10.1000/abc')+row('2','title only')+'</ichicsr>'
    p=tmp_path/'fixture.zip'
    with zipfile.ZipFile(p,'w') as z:z.writestr('fixture.xml',xml)
    a,ids=inventory(p,{'counts':{'report_records':4,'records_with_reference':4,'records_with_single_explicit_pmid':2},'unique_single_candidate_pmids':2})
    assert a['counts']['doi_only']==a['counts']['pmid_only']==a['counts']['both']==a['counts']['neither']==1
    assert a['single_doi_only_record_seriousness']=={'1':0,'2':1,'unknown':0}
    assert a['unique_doi_candidates']==1 and ids=={'11111111','22222222'}
    assert '10.1000/abc' not in str(a) and '11111111' not in str(a)

def test_metadata_dates_and_missing():
    def item(p,year,extra=''):
        return f'<PubmedArticle><MedlineCitation><PMID>{p}</PMID><Article><Journal><JournalIssue><PubDate>{year}</PubDate></JournalIssue></Journal>{extra}<Abstract><AbstractText>fixture text</AbstractText></Abstract></Article></MedlineCitation></PubmedArticle>'
    data='<PubmedArticleSet>'+item('1','<Year>2024</Year>')+item('2','<Year>2024</Year>','<ArticleDate><Year>2022</Year></ArticleDate>')+item('3','<MedlineDate>2023-24</MedlineDate>')+item('4','<Year>2025</Year>')+'</PubmedArticleSet>'
    a=summarize_metadata({'1','2','3','4','5'},[data])
    assert a['counts']['date_compatible_candidate']==a['counts']['pre_2023_publication_year']==a['counts']['missing_or_ambiguous_publication_year']==a['counts']['after_2024_publication_year']==a['counts']['unresolved_or_non_journal_article']==1
    assert a['date_compatible_with_abstract']==1 and 'fixture text' not in str(a)
