"""Explicit opt-in aggregate-only BigQuery adapter. No default network writes."""
import argparse,csv,json,re,uuid
from datetime import datetime,timedelta,timezone
from pathlib import Path
from research_audit import hash_file

FIELDS=['period','articles','positive','negative','unknown','latest_links']
ORDER={'train':1,'validation':2,'test':3}
def checked_export(folder):
    path=folder/'period_summary.csv'
    audit=json.loads((folder/'warehouse_audit.json').read_text())
    gates=('sqlite_row_reconciliation','archived_reference_reconciliation','independent_year_and_multiplicity_reconciliation','parquet_round_trip_counts')
    if not all(audit.get(k) is True for k in gates) or audit.get('verified_source_hashes')!=7 or audit.get('csv_sha256')!=hash_file(path):
        raise ValueError('Unverified or changed aggregate export')
    with path.open(newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=FIELDS:raise ValueError('Unexpected fields; no row-level data allowed')
        rows=[]
        for r in reader:
            if None in r or any(r[k] is None for k in FIELDS):raise ValueError('Malformed CSV')
            x={'period':r['period'],**{k:int(r[k]) for k in FIELDS[1:]}}
            if x['period'] not in ORDER or min(x[k] for k in FIELDS[1:])<0 or x['articles']!=x['positive']+x['negative']+x['unknown'] or x['latest_links']<x['articles']:raise ValueError('Invalid period totals')
            rows.append(x)
    if len(rows)!=3 or set(x['period'] for x in rows)!=set(ORDER) or sorted(rows,key=lambda x:x['period'])!=sorted(audit['period_summary'],key=lambda x:x['period']):raise ValueError('Unexpected aggregate rows')
    return path,sorted(rows,key=lambda x:ORDER[x['period']])

def main():
    p=argparse.ArgumentParser();p.add_argument('--project',required=True);p.add_argument('--dataset',required=True);p.add_argument('--location',required=True);p.add_argument('--folder',type=Path,default=Path('results/warehouse'));p.add_argument('--execute',action='store_true');a=p.parse_args()
    if not re.fullmatch(r'[a-z][a-z0-9-]{4,61}[a-z0-9]',a.project) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,1023}',a.dataset):raise ValueError('Invalid project/dataset ID')
    path,rows=checked_export(a.folder)
    if not a.execute:
        print(json.dumps({'mode':'local preview only; no cloud calls','project':a.project,'dataset':a.dataset,'location':a.location,'rows':len(rows)},indent=2));return
    from google.cloud import bigquery
    client=bigquery.Client(project=a.project,location=a.location)
    dataset=client.get_dataset(f'{a.project}.{a.dataset}')
    if dataset.location.lower()!=a.location.lower():raise ValueError('Dataset location mismatch')
    dest=f'{a.project}.{a.dataset}.safetylens_period_{uuid.uuid4().hex}'
    schema=[bigquery.SchemaField(k,'STRING' if k=='period' else 'INTEGER',mode='REQUIRED') for k in FIELDS]
    table=bigquery.Table(dest,schema=schema);table.expires=datetime.now(timezone.utc)+timedelta(hours=24)
    client.create_table(table,exists_ok=False)
    cfg=bigquery.LoadJobConfig(schema=schema,source_format=bigquery.SourceFormat.CSV,skip_leading_rows=1,write_disposition=bigquery.WriteDisposition.WRITE_EMPTY)
    with path.open('rb') as f:load=client.load_table_from_file(f,dest,job_config=cfg,location=a.location);load.result()
    if load.output_rows!=3:raise ValueError('Cloud load count mismatch')
    query=f"""WITH ordered AS (
      SELECT *, CASE period WHEN 'train' THEN 1 WHEN 'validation' THEN 2 ELSE 3 END AS seq FROM `{dest}`
    ) SELECT period, articles, positive, negative, unknown, latest_links,
      SUM(articles) OVER (ORDER BY seq ROWS UNBOUNDED PRECEDING) AS cumulative_articles,
      SAFE_DIVIDE(positive, articles) AS serious_fraction
      FROM ordered ORDER BY seq"""
    # Backticks in SQL are literal, not identifiers supplied by the CSV.
    dry=client.query(query,job_config=bigquery.QueryJobConfig(dry_run=True,use_query_cache=False),location=a.location)
    cap=100*1024*1024
    if dry.total_bytes_processed>cap:raise ValueError('Dry-run estimate exceeds 100 MiB cap')
    job=client.query(query,job_config=bigquery.QueryJobConfig(maximum_bytes_billed=cap,use_query_cache=False),location=a.location)
    returned=[dict(r) for r in job.result()]
    if [{k:r[k] for k in FIELDS} for r in returned]!=rows:raise ValueError('Cloud reconciliation failed')
    report={'table':dest,'load_job_id':load.job_id,'query_job_id':job.job_id,'estimated_bytes':dry.total_bytes_processed,'bytes_billed':job.total_bytes_billed,'cloud_reconciliation':True,'rows':returned}
    (a.folder/'bigquery_audit.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
