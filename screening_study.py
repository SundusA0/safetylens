"""Separate human-labelled review-screening task; never score the frozen BioDEX test.

Outputs only aggregate evidence. Raw sources, embeddings and model weights stay local.
"""
import argparse
import json
import platform
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from compare_models import components
from doi_resolution import wilson
from research_audit import norm, hash_file
from safetylens import workload

SOURCE = {
    'review_revision': '38b35218e4d0f99621cec5a8a25a0147bb88c654',
    'review_sha256': '0c4ed716ef48b958fe5f05fe40a3f59dd444cd196a25c5bb10529ccfe71f326f',
    'gold_sha256': '58ddfec3809b29b7af6fe4d8382806d596e8e08aa3214371e3c6725aa0b597b6',
    'encoder_revision': 'e1354b7a3a09615f6aba48dfad4b7a613eef7062',
}
MODEL_SHA = {
    'config.json': '56bab767c02bc792897638feb8addc06d483d9c73769a5f554bbabea1f5507a1',
    'pytorch_model.bin': 'ad7bbb66376cfd6b2db3447192b034efe016337cbef135c35c411fd61b13c193',
    'tokenizer_config.json': '53b6f42b8b8daddbdc6d3532c324187a92b46c1602bd6e8d4ad5a413b4fc90e1',
    'vocab.txt': '79489a52be45e6fa033521e8ce8e4f62aedc0a742ee2aa6fc04667e5b0b1454d',
}
TARGETS = (.95, .99)
REASONS = {'1':'foreign_language','2':'wrong_outcome','3':'wrong_drug',
           '4':'wrong_population','5':'wrong_publication_type','6':'wrong_study_design',
           '7':'wrong_study_duration','8':'background_article','9':'abstract_only',
           'E':'unspecified_exclusion'}


def verify_hash(path, expected):
    if hash_file(path) != expected:
        raise ValueError('Unexpected source or checkpoint digest: ' + path.name)


def reconcile(frame, gold):
    """Require exact source keys and independently reconcile both labels."""
    a = frame.copy()
    g = gold[gold.topic == 'AtypicalAntipsychotics'].copy()
    a['pmid'] = a.pubmedID.astype(str)
    g['pmid'] = g.pmid.astype(str)
    if a.pmid.duplicated().any() or g.pmid.duplicated().any() or set(a.pmid) != set(g.pmid):
        raise ValueError('Publication identities differ across sources')
    a = a.merge(g[['pmid','abstract_code','article_code']], on='pmid', validate='one_to_one')
    for column, code in [('label_abstract_screening','abstract_code'),('label_included','article_code')]:
        if not a[code].isin(['I', *REASONS]).all():
            raise ValueError('Unknown original screening code')
        if not a[column].eq(a[code].eq('I').astype(int)).all():
            raise ValueError('Derived labels do not match published annotations')
    a['label'] = a.label_abstract_screening.astype(int)
    return a


def partition(frame):
    a = frame.copy()
    a['title'] = a.title.fillna('')
    a['abstract'] = a.abstract.fillna('')
    a['text'] = a.title + '\n' + a.abstract
    a['year'] = pd.to_numeric(a.year, errors='coerce')
    missing_text = ~a.text.map(norm).astype(bool)
    eligible = ~missing_text & a.year.notna()
    rejected = a[~eligible]
    a = a[eligible].copy()
    a['group'] = [('title:'+norm(t)) if norm(t) else ('pmid:'+p) for t,p in zip(a.title,a.pmid)]
    a['doi'] = ''
    a, near = components(a)
    a['stage'] = np.select([a.year<=2000,a.year==2001,a.year>=2002],
                           ['train','validation','test'],default='unknown')
    mixed = a.groupby('group').stage.nunique()
    excluded = a.group.isin(mixed[mixed>1].index)
    stages = [a[~excluded & a.stage.eq(s)].copy() for s in ('train','validation','test')]
    if any(set(x.label) != {0,1} for x in stages):
        raise ValueError('Both classes are required in each period')
    if any(set(x.group) & set(y.group) for i,x in enumerate(stages) for y in stages[i+1:]):
        raise ValueError('Cross-period group leakage')
    return stages, {'source_n':len(frame),'source_positive':int(frame.label.sum()),
                    'unscorable_or_unknown_year':len(rejected),
                    'unscorable_or_unknown_year_positive':int(rejected.label.sum()),
                    'cross_stage_group_rows_removed':int(excluded.sum()),'near_screen':near}


def describe(a):
    return {'n':len(a),'positive':int(a.label.sum()),'groups':int(a.group.nunique()),
            'years':[int(a.year.min()),int(a.year.max())]}


def encode(stages, directory, max_tokens=256, batch_size=16):
    """Fixed pretrained encoder + mean pooling; no fine-tuning or label access."""
    import torch
    from transformers import AutoModel, AutoTokenizer
    for name, sha in MODEL_SHA.items():
        verify_hash(directory/name, sha)
    torch.set_num_threads(min(8, torch.get_num_threads()))
    torch.manual_seed(42)
    torch.use_deterministic_algorithms(True)
    tok = AutoTokenizer.from_pretrained(directory, local_files_only=True)
    enc = AutoModel.from_pretrained(directory, local_files_only=True).eval()
    embeddings, timings, truncation = [], [], []
    for stage in stages:
        start = time.perf_counter()
        texts = stage.text.tolist()
        lengths = [len(x) for x in tok(texts, add_special_tokens=True, truncation=False,
                                        verbose=False)['input_ids']]
        truncation.append(sum(x>max_tokens for x in lengths))
        vectors = []
        with torch.inference_mode():
            for i in range(0,len(texts),batch_size):
                x = tok(texts[i:i+batch_size], padding=True, truncation=True,
                        max_length=max_tokens, return_tensors='pt')
                h = enc(**x).last_hidden_state
                mask = x['attention_mask'].unsqueeze(-1)
                vectors.append(((h*mask).sum(1)/mask.sum(1)).numpy())
        embeddings.append(np.concatenate(vectors))
        timings.append(time.perf_counter()-start)
        print(f'Encoded {len(texts)} articles', flush=True)
    return embeddings, {'embedding_seconds':timings,'max_tokens':max_tokens,
                        'truncated_articles':truncation,'weights_verified':len(MODEL_SHA),
                        'checkpoint_sha256':MODEL_SHA,'torch_threads':torch.get_num_threads()}


def at_cutoff(y, p, cutoff):
    y=np.asarray(y,dtype=int)
    selected=np.asarray(p)>=cutoff
    tp=int(y[selected].sum()); fp=int(selected.sum())-tp
    fn=int(y.sum())-tp; tn=len(y)-tp-fp-fn
    recall=tp/int(y.sum())
    return {'threshold':float(cutoff),'reviewed':int(selected.sum()),'n':len(y),
            'true_positive':tp,'false_positive':fp,'false_negative':fn,'true_negative':tn,
            'recall':recall,'recall_wilson95_descriptive':wilson(tp,int(y.sum())),
            'queue_fraction':float(selected.mean()),
            'random_expected_recall_at_same_queue_share':float(selected.mean()),
            'precision':tp/(tp+fp) if tp+fp else None,
            'early_queue_minutes_at_assumed_2_min_each':int(selected.sum())*2,
            'all_review_minutes_at_assumed_2_min_each':len(y)*2}


def errors(test, p, cutoff, minimum=10):
    """Aggregate errors by *human exclusion reason*, not inferred causal explanations."""
    selected=np.asarray(p)>=cutoff
    y=test.label.to_numpy()
    reasons={}
    for code, label in REASONS.items():
        mask=test.abstract_code.eq(code).to_numpy()
        n=int(mask.sum())
        if n>=minimum:
            reasons[label]={'n':n,'false_positive':int((mask&selected).sum())}
    text_bins={}
    length=test.abstract.str.split().str.len().to_numpy()
    for low,high,label in [(0,1,'title_only'),(1,150,'1_to_149_words'),(150,300,'150_to_299_words'),(300,np.inf,'300_plus_words')]:
        mask=(length>=low)&(length<high)
        if int(mask.sum())>=minimum:
            text_bins[label]={'n':int(mask.sum()),'positive':int((mask&(y==1)).sum()),
                              'false_negative':int((mask&(y==1)&~selected).sum()),
                              'false_positive':int((mask&(y==0)&selected).sum())}
    return {'human_exclusion_reasons_min_n_10':reasons,'abstract_length_min_n_10':text_bins}


def linear_explanation(model, text):
    """Local-only exact logit decomposition; no individual output in CLI."""
    v=model.named_steps['tfidf']
    lr=model.named_steps['classifier']
    x=v.transform([text]).tocsr()
    terms=v.get_feature_names_out()
    values=x.data*lr.coef_[0,x.indices]
    return float(lr.intercept_[0]), {str(terms[i]):float(c) for i,c in zip(x.indices,values)}


def evaluate(stages, embeddings=None):
    train,val,test=stages
    result={}
    lr=lambda:LogisticRegression(C=1,random_state=42,max_iter=1500)
    methods={'dummy_prior':(DummyClassifier(strategy='prior'),[s.text for s in stages]),
             'tfidf_logistic':(Pipeline([('tfidf',TfidfVectorizer(ngram_range=(1,2),min_df=2,
                           max_features=100000,sublinear_tf=True)),('classifier',lr())]),
                           [s.text for s in stages])}
    if embeddings is not None:
        methods['frozen_biomedbert_logistic']=(lr(),embeddings)
    for name,(m,x) in methods.items():
        start=time.perf_counter();m.fit(x[0], train.label);fit_sec=time.perf_counter()-start
        pc=m.predict_proba(x[1])[:,1]
        # Lock thresholds on validation before predicting the test cohort.
        cuts={str(t):workload(val.label,pc,t)['threshold'] for t in TARGETS}
        start=time.perf_counter();p=m.predict_proba(x[2])[:,1];score_sec=time.perf_counter()-start
        y=test.label.to_numpy()
        result[name]={'roc_auc':float(roc_auc_score(y,p)), 'average_precision':float(average_precision_score(y,p)),
                      'brier':float(brier_score_loss(y,p)),
                      'fit_seconds':fit_sec,'test_score_seconds':score_sec,
                      'operating':{k:at_cutoff(y,p,v) for k,v in cuts.items()},
                      'error_analysis_at_95':errors(test,p,cuts['0.95'])}
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--data-dir',type=Path,default=Path('data/v2'))
    parser.add_argument('--out',type=Path,default=Path('results/screening_study.json'))
    parser.add_argument('--encoder',action='store_true')
    args=parser.parse_args()
    csv=args.data_dir/'antipsychotics.csv'; gold=args.data_dir/'cohen-gold.tsv'
    verify_hash(csv,SOURCE['review_sha256']);verify_hash(gold,SOURCE['gold_sha256'])
    raw=pd.read_csv(csv)
    reference=pd.read_csv(gold,sep='\t',header=None,dtype=str,
                         names=['topic','endnote','pmid','abstract_code','article_code'])
    a=reconcile(raw,reference)
    with threadpool_limits(limits=1):
        stages,audit=partition(a)
        print(json.dumps({'audit':audit,'stages':[describe(s) for s in stages]}),flush=True)
        inputs,encoder=None,None
        if args.encoder:
            inputs,encoder=encode(stages,args.data_dir/'biomedbert')
        results=evaluate(stages,inputs)
    report={'task':'Cohen 2006 atypical antipsychotic systematic-review abstract inclusion',
            'not_external_biodex_validation':True,'not_prospective_or_clinical':True,
            'source':SOURCE,'audit':audit,'stage_counts':{k:describe(s) for k,s in zip(('train','validation','test'),stages)},
            'encoder':encoder,'metrics':results,
            'runtime':{'python':platform.python_version(),'packages':{k:version(k) for k in
                         ('numpy','pandas','scikit-learn',*(['torch','transformers'] if args.encoder else []))}}}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print('Aggregate study complete',flush=True)


if __name__=='__main__':
    main()
