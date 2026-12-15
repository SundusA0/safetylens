import pytest
from xml.etree import ElementTree as ET
from doi_resolution import sample_dois, resolve_batch, wilson, study

def article(p,doi,year='2024',valid='Y'):
    return f'<PubmedArticle><MedlineCitation><PMID>{p}</PMID><Article><ArticleTitle>Fixture</ArticleTitle><Journal><JournalIssue><PubDate><Year>{year}</Year></PubDate></JournalIssue></Journal><ELocationID EIdType="doi" ValidYN="{valid}">{doi}</ELocationID><Abstract><AbstractText>Fixture</AbstractText></Abstract></Article></MedlineCitation></PubmedArticle>'

def test_sample_stable():
    candidates={f'10.1000/{i}' for i in range(250)}
    assert sample_dois(candidates)==sample_dois(list(reversed(sorted(candidates))))
    assert len(set(sample_dois(candidates)))==200
    with pytest.raises(ValueError):sample_dois({'10.1000/a'})

def test_exact_resolution():
    batch=['10.1000/a','10.1000/b','10.1000/c','10.1000/d','10.1000/e']
    doc=ET.fromstring('<PubmedArticleSet>'+article('1','10.1000/A')+article('2','10.1000/b')+article('3','10.1000/b')+article('4','10.1000/c','2022')+article('5','10.1000/d',valid='N')+'</PubmedArticleSet>')
    o,r,y,f=resolve_batch(batch,['1','2','3','4','5'],[doc])
    assert o=={batch[0]:'date_compatible_candidate',batch[1]:'ambiguous_exact_match',batch[2]:'pre_2023_publication_year',batch[3]:'no_exact_pubmed_match',batch[4]:'no_exact_pubmed_match'}
    assert r=={'1','4'} and y==f=={'1'}
    with pytest.raises(ValueError,match='Incomplete'):resolve_batch(batch,['1','2','3','4','5','6'],[doc])

def test_failure_not_no_match(monkeypatch):
    def fail(batch):raise OSError('fixture failure')
    monkeypatch.setattr('doi_resolution.search_ids',fail)
    a=study(['10.1000/a','10.1000/b'])
    assert a['status']=='partial_service_failure' and a['counts']['unavailable']==2
    assert a['exact_match_fraction'] is None and a['exact_match_wilson95'] is None
    assert '10.1000/a' not in str(a)

def test_wilson():
    lo,hi=wilson(100,200)
    assert .42<lo<.5<hi<.58
