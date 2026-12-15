import csv,json,sqlite3
import pytest
pytest.importorskip('duckdb')
from safetylens import ingest
from warehouse.build import build
from warehouse.bigquery_export import checked_export
from research_audit import hash_file

def sample():
    return [{'article':{'pmid':str(i),'title':'test','abstract':'software fixture','pubdate':str(y)},'reports':[{'safetyreportid':str(i),'safetyreportversion':1,'serious':s}]} for i,(y,s) in enumerate([(2017,'1'),(2019,'2'),(2020,None)],1)]

def test_warehouse_roundtrip(tmp_path):
    with sqlite3.connect(':memory:') as c:
        ingest(sample(),c);r=build(c,tmp_path)
    assert r['sqlite_row_reconciliation'] and r['parquet_round_trip_counts']
    assert sum(x['articles'] for x in r['period_summary'])==3
    assert sum(x['unknown'] for x in r['period_summary'])==1
    import duckdb
    with duckdb.connect() as db:
        for name, expected in [('articles',3),('reports',3),('cohort',3)]:
            assert db.read_parquet(str(tmp_path/(name+'.parquet'))).aggregate('count(*)').fetchall()==[(expected,)]

def test_cloud_export_rejects_unverified_and_tampered(tmp_path):
    with sqlite3.connect(':memory:') as c:
        ingest(sample(),c);r=build(c,tmp_path)
    f=tmp_path/'warehouse_audit.json';f.write_text(json.dumps(r))
    with pytest.raises(ValueError,match='Unverified'):checked_export(tmp_path)
    # Synthetic audit metadata only exercises validation logic.
    r.update(archived_reference_reconciliation=True,independent_year_and_multiplicity_reconciliation=True,verified_source_hashes=7)
    f.write_text(json.dumps(r))
    _,rows=checked_export(tmp_path);assert len(rows)==3
    with (tmp_path/'period_summary.csv').open('a') as o:o.write('bad')
    with pytest.raises(ValueError,match='Unverified'):checked_export(tmp_path)

def test_sequential_counts_exhaust_results():
    import duckdb
    with duckdb.connect() as db:
        db.execute('CREATE TABLE counts AS SELECT * FROM range(3)')
        for _ in range(3):
            assert db.execute('SELECT COUNT(*) FROM counts').fetchall()==[(3,)]
            assert db.table('counts').aggregate('count(*)').fetchall()==[(3,)]
