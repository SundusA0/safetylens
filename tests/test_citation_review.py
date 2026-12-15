import pytest
from citation_review import sample_ids,collect_references,read_decisions,summarize_decisions

def test_sampling_is_stable():
    ids=[str(i) for i in range(200)]
    assert sample_ids(ids)==sample_ids(list(reversed(ids)))
    assert len(set(sample_ids(ids)))==150
    with pytest.raises(ValueError):sample_ids(['1'])

def test_packet_reference_collection_is_label_blind():
    f={'1':{'dois':{'10.1000/a'}},'2':{'dois':{'10.1000/b'}}}
    rows=[('case1',1,'1',['DOI 10.1000/a']),('case2',1,'2',['PMID 1']),('case3',1,'2',['DOI 10.1000/b'])]
    r=collect_references(f,lambda:iter(rows),3)
    assert r=={'1':['DOI 10.1000/a','PMID 1'],'2':['DOI 10.1000/b']}
    assert 'case1' not in str(r)
    with pytest.raises(ValueError):collect_references(f,lambda:iter(rows+[rows[0]]),4)

def test_review_gate_and_disagreement():
    a={str(i):'confirmed' for i in range(150)};b=dict(a)
    b['0']='uncertain';b['1']='incorrect'
    r=summarize_decisions(a,b)
    assert r['joint_confirmed']==148 and r['linkage_gate_passed']
    assert not r['external_evaluation_authorized']
    b['2']='incorrect'
    assert not summarize_decisions(a,b)['linkage_gate_passed']
    with pytest.raises(ValueError):summarize_decisions(a,{})

def test_decision_sheet_requires_real_entries_and_packet_binding(tmp_path):
    p=tmp_path/'decisions.csv'
    header='review_id,packet_sha256,decision\n'
    for line in ('R001,abc,\n','R001,wrong,confirmed\n','R001,abc,confirmed\nR001,abc,confirmed\n'):
        p.write_text(header+line)
        with pytest.raises(ValueError):read_decisions(p,{'R001'},'abc')
    p.write_text(header+'R001,abc,uncertain\n')
    assert read_decisions(p,{'R001'},'abc')=={'R001':'uncertain'}
