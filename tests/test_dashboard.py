import json,shutil
import pytest
pytest.importorskip('fastapi')
from fastapi.testclient import TestClient
from dashboard.api import app
from dashboard.evidence import load_evidence,SOURCES,ROOT

def test_archived_evidence():
    d=load_evidence()
    assert d['cohort']['articles']==65648 and d['cohort']['report_links']==256240
    assert sum(x['articles'] for x in d['cohort']['periods'])==d['cohort']['articles']
    assert d['baseline']['operating']['0.95']['recall']<.95
    assert d['calibration']['n']==7467 and d['calibration']['bootstrap_replicates']==1000
    for m in d['calibration']['models']:
        for o in m['operating'].values():
            assert o['recall_ci'][0]<=o['recall']<=o['recall_ci'][1]
    assert d['status']['external_validation'].startswith('Blocked')

def test_api_and_static():
    with TestClient(app) as c:
        assert c.get('/health').json()['status']=='ok'
        r=c.get('/api/v1/evidence')
        assert r.status_code==200 and r.json()==load_evidence()
        assert 'SafetyLens' in c.get('/').text
        assert c.get('/assets/app.js').status_code==200
        assert c.post('/api/v1/predict',json={'text':'fixture'}).status_code==404
        assert c.get('/api/v1/raw').status_code==404
        assert 'runtime' not in r.json()['calibration']
        assert len(r.json()['provenance'])==6

def test_inconsistent_archive_fails(tmp_path):
    for rel in SOURCES.values():
        dest=tmp_path/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,dest)
    p=tmp_path/SOURCES['warehouse'];d=json.loads(p.read_text());d['articles']+=1;p.write_text(json.dumps(d))
    with pytest.raises(ValueError,match='disagree'):load_evidence(tmp_path)

def test_downloads_and_icon():
    with TestClient(app) as c:
        r=c.get('/api/v1/export/json')
        assert r.json()==load_evidence() and 'attachment' in r.headers['content-disposition']
        r=c.get('/api/v1/export/markdown')
        assert r.status_code==200 and 'attachment' in r.headers['content-disposition']
        assert '65,648' in r.text and '94.92%' in r.text
        assert 'No independent external validation' in r.text and 'conditional bootstrap' in r.text
        assert c.get('/favicon.ico').status_code==200
