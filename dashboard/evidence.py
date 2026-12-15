"""Read-only, explicit aggregate projections from archived research outputs."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'baseline':'research/experiment-001/metrics.json',
 'cohort':'research/experiment-001/audit.json',
 'integrity':'research/experiment-002/integrity_audit.json',
 'comparison':'research/experiment-003/manual.json',
 'calibration':'research/experiment-004/calibration.json',
 'warehouse':'research/experiment-006/warehouse_audit.json',
}
MODEL_NAMES={'constant':'Constant prevalence','keywords':'Keyword count','complement_nb':'Complement NB','logistic':'Logistic regression','balanced_logistic':'Weighted logistic'}
CAL_NAMES={'logistic_raw':'Logistic · raw','logistic_sigmoid':'Logistic · calibrated','balanced_logistic_raw':'Weighted · raw','balanced_logistic_sigmoid':'Weighted · calibrated'}
LIMITATIONS=[
 'Retrospective safety-linked publications only; not a general PubMed screening cohort.',
 'Seriousness is the classification of linked historical reports, not drug causation or clinical severity.',
 'All publications require qualified human review; lower rank is not a safe exclusion.',
 'The original test was viewed in Experiment 001; subsequent model comparisons and calibration are exploratory development analyses.',
 'Bootstrap intervals condition on fitted models and selected cutoffs; they exclude retraining and future distribution shift.',
 'No independent external validation, clinical deployment, actual labor savings or authenticated BigQuery run has been demonstrated.',
 'Duplicate screening is heuristic and incomplete. Reporting delays prevent prospective interpretation.',
 'Experiment 003 repeated runs differed slightly; the cause is unresolved.',
]
def load_evidence(root=ROOT):
    data={};provenance=[]
    for name,rel in SOURCES.items():
        raw=(root/rel).read_bytes()
        data[name]=json.loads(raw)
        provenance.append({'name':name,'path':rel,'sha256':hashlib.sha256(raw).hexdigest()})
    b,c,i,m,k,w=(data[x] for x in ('baseline','cohort','integrity','comparison','calibration','warehouse'))
    if not (c['article_count_with_reports']==i['counts']['source_rows']==w['articles'] and c['source_report_links']==i['counts']['source_report_links']==w['normalized_report_links'] and w['source_revision']==i['revision']==c['revision']):
        raise ValueError('Archived source totals or revision disagree')
    if i['eligible_article_labels']!=c['label_counts_before_split'] or not all(i['reconciliation'].values()) or not all(w[x] is True for x in ('sqlite_row_reconciliation','archived_reference_reconciliation','independent_year_and_multiplicity_reconciliation','parquet_round_trip_counts')) or w['verified_source_hashes']!=7:
        raise ValueError('Archived integrity checks disagree')
    periods=[]
    for x in sorted(w['period_summary'],key=lambda x:('train','validation','test').index(x['period'])):
        ref=c['splits'][x['period']]
        if x['articles']!=ref['n'] or x['positive']!=ref['positive'] or x['positive']+x['negative']+x['unknown']!=x['articles']:
            raise ValueError('Period totals disagree')
        periods.append({j:x[j] for j in ('period','articles','positive','negative','unknown','latest_links')})
    if len(periods)!=3 or {x['period'] for x in periods}!={'train','validation','test'}:
        raise ValueError('Unexpected period rows')
    models=[]
    for key,label in MODEL_NAMES.items():
        v=m['development_validation']['metrics'][key]
        models.append({'id':key,'name':label,'auc':v['roc_auc'],'ap_non_serious':v['ap_non_serious'],'brier':v.get('brier'),'queue95':v['queue_at_target']['0.95']['review_fraction']})
    calibration=[]
    for key,label in CAL_NAMES.items():
        v=k['metrics'][key]
        operating={}
        for target in ('0.95','0.99'):
            o=v['operating'][target]
            operating[target]={j:o[j] for j in ('recall','queue_fraction','precision')}
            for measure in ('recall','queue_fraction'):
                operating[target][measure+'_ci']=k['bootstrap']['intervals'][key+'/'+target+'/'+measure]
        calibration.append({'id':key,'name':label,'auc':v['roc_auc'],'brier':v['brier'],'ece':v['reliability']['ece'],
                            'bins':[{j:r[j] for j in ('n','mean_probability','observed_fraction')} for r in v['reliability']['bins']],
                            'operating':operating})
    year_series=[]
    for year,counts in sorted(i['eligible_by_year'].items(),key=lambda x:int(x[0])):
        n=sum(counts.values())
        year_series.append({'year':int(year),'articles':n,'positive':counts.get('1',0)})
    labels=c['label_counts_before_split']
    return {
      'schema_version':1,'scope':'Research-only aggregate evidence; not a clinical screening tool',
      'cohort':{'articles':w['articles'],'report_links':w['normalized_report_links'],'positive':labels['1'],'negative':labels['0'],'revision':w['source_revision'],'periods':periods,'years':year_series},
      'baseline':{'stage':'Original frozen retrospective test, 2020–2022','n':c['splits']['test']['n'],'auc':b['test']['roc_auc'],'ap':b['test']['average_precision'],'baseline_ap':b['test_prevalence_baseline']['average_precision'],'brier':b['test']['brier'],'operating':{t:{'recall':v['test_fixed_threshold_recall'],'queue_fraction':v['test_fixed_threshold_review_fraction']} for t,v in b['queue'].items()}},
      'integrity':{'verified_hashes':w['verified_source_hashes'],'missing_doi':i['missing_and_invalid']['article_missing_doi'],'mixed_label_articles':i['counts']['article_mixed_seriousness'],'cross_period_exact_abstract_groups':i['collisions']['abstract']['cross_period_groups'],'cross_period_near_pairs':i['near_duplicates']['cross_period_pairs'],'discordant_cross_period_near_pairs':i['near_duplicates']['discordant_cross_period_pairs'],'receivedate_after_publication_year':i['report_date_relations']['receivedate']['after_publication_year'],'cross_engine_reconciliation':True,'parquet_count_check':True},
      'comparison':{'stage':'Exploratory development validation, 2018–2019; manual run','n':m['development_validation']['validation']['n'],'models':models,'repeatability':'Small numerical differences between runs; cause unresolved.'},
      'calibration':{'stage':'Exploratory 2019 evaluation; calibration fitted on 2018 only','n':k['stage_counts']['evaluation']['n'],'bootstrap_replicates':k['bootstrap']['attempted'],'models':calibration,'paired_auc_ci':k['bootstrap']['intervals']['balanced_minus_logistic/sigmoid/auc']},
      'status':{'external_validation':'Blocked: compatible independent labels not verified','bigquery':'Adapter implemented; authenticated execution unverified'},
      'limitations':LIMITATIONS,'provenance':provenance,
    }
