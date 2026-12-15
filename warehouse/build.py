"""Local-only row-level warehouse, aggregate-only export."""
import argparse,csv,json,sqlite3
from pathlib import Path
import duckdb,pandas as pd
from safetylens import ingest,records,ROOT
from research_audit import hash_file,BASE

HERE=Path(__file__).parent
FIELDS=['period','articles','positive','negative','unknown','latest_links']

def require(ok,msg):
    if not ok:raise ValueError(msg)

def build(conn,out,reference=None,independent=None):
    out.mkdir(parents=True,exist_ok=True)
    # Only minimum columns needed for analytical label reconstruction.
    articles=pd.read_sql_query('SELECT pmid,year FROM articles',conn)
    reports=pd.read_sql_query('SELECT pmid,report_id,version,serious FROM reports',conn)
    expected=pd.read_sql_query((ROOT/'cohort.sql').read_text(),conn)
    cols=['pmid','year','n_reports','n_known','n_serious','label']
    with duckdb.connect() as db:
        db.register('article_frame',articles);db.register('report_frame',reports)
        db.execute('CREATE TABLE articles AS SELECT * FROM article_frame')
        db.execute('CREATE TABLE reports AS SELECT * FROM report_frame')
        db.execute('CREATE TABLE cohort AS '+(HERE/'cohort.sql').read_text())
        actual=db.execute('SELECT '+','.join(cols)+' FROM cohort ORDER BY pmid').df()
        pd.testing.assert_frame_equal(actual,expected[cols].sort_values('pmid').reset_index(drop=True),check_dtype=False)
        rows=[dict(zip(FIELDS,row)) for row in db.execute((HERE/'gold.sql').read_text()).fetchall()]
        year_rows=db.execute("SELECT year,label,COUNT(*) FROM cohort GROUP BY year,label").fetchall()
        band_rows=db.execute("""SELECT CASE WHEN n_reports=1 THEN '1' WHEN n_reports<=5 THEN '2-5' WHEN n_reports<=20 THEN '6-20' ELSE '21+' END AS band,label,COUNT(*) FROM cohort GROUP BY band,label""").fetchall()
        def nested(xs):
            result={}
            for k,label,n in xs:
                result.setdefault(str(k),{})['unknown' if pd.isna(label) else str(int(label))]=int(n)
            return result
        if reference is not None:
            require(len(actual)==reference['article_count_with_reports'],'Reference article count mismatch')
            require(len(reports)==reference['source_report_links'],'Reference report-link count mismatch')
            require({x['period']:x['articles'] for x in rows}=={k:v['n'] for k,v in reference['splits'].items()},'Period counts mismatch')
            require({x['period']:x['positive'] for x in rows}=={k:v['positive'] for k,v in reference['splits'].items()},'Positive counts mismatch')
        if independent is not None:
            require(nested(year_rows)==independent['eligible_by_year'],'Independent year counts mismatch')
            require(nested(band_rows)==independent['eligible_by_report_count'],'Independent multiplicity counts mismatch')
        # Verify Parquet round trip. These local files never enter the CI artifact.
        for table in ('articles','reports','cohort'):
            path=out/(table+'.parquet')
            if path.exists():path.unlink()
            db.table(table).write_parquet(str(path))
            restored=db.read_parquet(str(path))
            # Fully exhaust both results: DuckDB 2 rejects new work with an unfinished cursor.
            restored_count=restored.aggregate('count(*)').fetchall()
            source_count=db.execute(f'SELECT COUNT(*) FROM {table}').fetchall()
            require(restored_count == source_count, 'Parquet count mismatch')
        with (out/'period_summary.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
    return {'duckdb_version':duckdb.__version__,'articles':len(actual),'normalized_report_links':len(reports),
            'sqlite_row_reconciliation':True,'archived_reference_reconciliation':reference is not None,
            'independent_year_and_multiplicity_reconciliation':independent is not None,'parquet_round_trip_counts':True,
            'period_summary':rows,'csv_sha256':hash_file(out/'period_summary.csv')}

def main():
    p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('results/warehouse'));a=p.parse_args()
    from huggingface_hub import hf_hub_download
    base=json.loads(BASE.read_text());ind=json.loads((ROOT/'research/experiment-002/integrity_audit.json').read_text())
    paths=[]
    for name,h in base['sha256'].items():
        f=Path(hf_hub_download('BioDEX/raw_dataset',name,repo_type='dataset',revision=base['revision'],local_dir=a.data_dir))
        require(hash_file(f)==h,'Source hash mismatch '+name);paths.append(f)
    with sqlite3.connect(':memory:') as conn:
        counts=ingest((row for f in paths for row in records(f)),conn)
        require(counts['source_rows']==base['source_rows'],'Source row count mismatch')
        require(counts['source_report_links']==base['source_report_links'],'Source link count mismatch')
        result=build(conn,a.out,base,ind)
    result['source_revision']=base['revision'];result['verified_source_hashes']=len(paths)
    (a.out/'warehouse_audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':main()
