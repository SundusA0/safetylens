"""Full-frame identifier and cross-source overlap audit; no model or article labels."""
import argparse, hashlib, json, zipfile
from collections import Counter, defaultdict
from pathlib import Path
from external_pilot import explicit_ids, stream_reports
from citation_feasibility import archive, doi_candidates, date_status
from doi_resolution import frame, search_ids, request_xml, resolve_batch, article_dois
from research_audit import norm, doi, shingles, simhash, hash_file, near_duplicates
from safetylens import records

ROOT=Path(__file__).resolve().parent

def frame_report_ids(path, candidates):
    links=defaultdict(set);missing=set()
    with zipfile.ZipFile(path) as z:
        for member in z.infolist():
            if member.is_dir() or not member.filename.lower().endswith('.xml'):continue
            with z.open(member) as f:
                for report_ids,_,refs in stream_reports(f):
                    refs=[r for r in refs if r]
                    if not refs:continue
                    p=set().union(*(explicit_ids(r) for r in refs))
                    d=set().union(*(doi_candidates(r) for r in refs))
                    if p or len(d)!=1:continue
                    key=next(iter(d))
                    if key not in candidates:raise ValueError('Frame mismatch')
                    if len(report_ids)!=1 or not norm(report_ids[0]):missing.add(key)
                    else:links[key].add(norm(report_ids[0]))
    return links,missing

def feature_record(a):
    title=' '.join(''.join(e.itertext()) for e in a.findall('./MedlineCitation/Article/ArticleTitle'))
    abstract=' '.join(''.join(e.itertext()) for e in a.findall('./MedlineCitation/Article/Abstract/AbstractText'))
    return {'pmid':a.findtext('./MedlineCitation/PMID'),'title':norm(title),'abstract':norm(abstract),'dois':set(doi(x) for x in article_dois(a))}

def resolve_all(candidates, links, missing):
    counts=Counter();resolved=set();date_ok=set();features={};bad=set();errors=Counter();failed=0
    for start in range(0,len(candidates),15):
        batch=candidates[start:start+15]
        try:
            ids=search_ids(batch)
            docs=[request_xml('efetch.fcgi',{'id':','.join(ids[j:j+50]),'retmode':'xml'}) for j in range(0,len(ids),50)]
            out,r,y,f=resolve_batch(batch,ids,docs)
            local={}
            for doc in docs:
                for a in doc.findall('./PubmedArticle'):
                    p=a.findtext('./MedlineCitation/PMID')
                    if p not in f:continue
                    rec=feature_record(a)
                    if not rec['title'] or not rec['abstract']:raise ValueError('Feature accounting')
                    matched={d for d in batch if out[d]=='date_compatible_candidate' and d in article_dois(a)}
                    rec['report_ids']=set().union(*(links.get(d,set()) for d in matched))
                    rec['missing_report_id']=bool(matched&missing)
                    local[p]=rec
            if set(local)!=f:raise ValueError('Candidate accounting')
        except Exception as exc:
            failed+=1;errors[type(exc).__name__]+=1;counts['unavailable']+=len(batch);continue
        counts.update(out.values());resolved.update(r);date_ok.update(y)
        for p,rec in local.items():
            if p in features:
                old=features[p]
                if any(old[key]!=rec[key] for key in ('title','abstract','dois')):bad.add(p)
                old['report_ids'].update(rec['report_ids'])
                old['missing_report_id']|=rec['missing_report_id']
            else:features[p]=rec
    if sum(counts.values())!=len(candidates):raise ValueError('Frame accounting')
    for p in bad:features.pop(p,None)
    keys=('no_exact_pubmed_match','ambiguous_exact_match','date_compatible_candidate','pre_2023_publication_year','after_2024_publication_year','missing_or_ambiguous_publication_year','unavailable')
    single=sum(counts[k] for k in keys[2:6])
    result={'frame_size':len(candidates),'counts':{k:counts[k] for k in keys},'single_exact_doi_matches':single,'distinct_resolved_pmids':len(resolved),'distinct_date_compatible_pmids':len(date_ok),'distinct_feature_candidates':len(features),'inconsistent_feature_pmids_excluded':len(bad),'failed_batches':failed,'error_types':dict(errors),'exact_match_fraction':single/len(candidates) if not failed else None,'status':'completed' if not failed else 'partial_service_failure'}
    return result,features

def screen(features, original_rows, expected):
    indices={k:defaultdict(set) for k in ('pmid','doi','title','abstract','report_id')}
    reasons={k:set() for k in (*indices,'near_abstract','missing_candidate_report_id','short_candidate_abstract')}
    bands=defaultdict(set);grams={}
    for p,r in features.items():
        for k,vals in [('pmid',[norm(p)]),('doi',r['dois']),('title',[r['title']]),('abstract',[r['abstract']]),('report_id',r['report_ids'])]:
            for v in vals:
                if v:indices[k][v].add(p)
        if r['missing_report_id']:reasons['missing_candidate_report_id'].add(p)
        g=shingles(r['abstract'])
        if not g:reasons['short_candidate_abstract'].add(p);continue
        grams[p]=g;h=simhash(g)
        for b in range(4):bands[b,(h>>(16*b))&65535].add(p)
    n=Counter()
    for row in original_rows:
        a=row['article'];rs=row['reports'];n['rows']+=1;n['report_links']+=len(rs)
        for k,vals in [('pmid',[norm(a.get('pmid'))]),('doi',[doi(a.get('doi'))]),('title',[norm(a.get('title'))]),('abstract',[norm(a.get('abstract'))]),('report_id',[norm(r.get('safetyreportid')) for r in rs])]:
            for v in vals:
                if v:reasons[k].update(indices[k].get(v,()))
        g=shingles(a.get('abstract'))
        if not g:n['short_original_abstracts']+=1;continue
        h=simhash(g);hits=set()
        for b in range(4):hits.update(bands.get((b,(h>>(16*b))&65535),()))
        for p in hits:
            n['cross_candidate_pairs']+=1
            other=grams[p]
            if len(g&other)/len(g|other)>=.85:
                reasons['near_abstract'].add(p);n['cross_qualifying_pairs']+=1
    if n['rows']!=expected['source_rows'] or n['report_links']!=expected['source_report_links']:
        raise ValueError('Original source counts disagree')
    overlap=set().union(*(reasons[k] for k in (*indices,'near_abstract')))
    flagged=set().union(*reasons.values())
    # Within-frame ambiguity is descriptive only; no final grouping or label construction.
    ps=sorted(features)
    internal=near_duplicates([features[p]['abstract'] for p in ps],[{'period':'candidate','label':None} for p in ps])
    return {'original_articles':n['rows'],'original_report_links':n['report_links'],'candidate_articles':len(features),'reason_counts':{k:len(v) for k,v in reasons.items()},'union_cross_source_overlap':len(overlap),'union_overlap_or_screening_flags':len(flagged),'candidates_without_detected_overlap_or_screening_flags':len(features)-len(flagged),'cross_source_near_screen':{k:n[k] for k in ('short_original_abstracts','cross_candidate_pairs','cross_qualifying_pairs')},'within_candidate_near_screen':internal,'original_counts_reconciled':True}

def main():
    p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('results/doi_full_audit.json'));a=p.parse_args()
    pilot=json.loads((ROOT/'research/experiment-009/pilot.json').read_text())
    prior=json.loads((ROOT/'research/experiment-010/results.json').read_text())
    base=json.loads((ROOT/'research/experiment-001/audit.json').read_text())
    source=a.data_dir/'faers_xml_2024q2.zip';digest=archive(source,pilot)
    candidates=frame(source,prior);links,missing=frame_report_ids(source,candidates)
    resolution,features=resolve_all(sorted(candidates),links,missing)
    from huggingface_hub import hf_hub_download
    paths=[]
    for name,expected in base['sha256'].items():
        path=Path(hf_hub_download('BioDEX/raw_dataset',name,repo_type='dataset',revision=base['revision'],local_dir=a.data_dir/'biodex'))
        if hash_file(path)!=expected:raise ValueError('Original source hash mismatch')
        paths.append(path)
    overlap=screen(features,(r for f in paths for r in records(f)),base)
    result={'archive_sha256':digest,'original_revision':base['revision'],'verified_original_hashes':len(paths),'frame_reconciled':True,'resolution':resolution,'overlap':overlap,'scope':'Identifier and heuristic overlap feasibility only; no adjudicated citation, independent labels, model scores or external validity'}
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True,indent=2))

if __name__=='__main__':
    try:main()
    except Exception as exc:raise SystemExit('Full DOI audit failed: '+type(exc).__name__) from None
