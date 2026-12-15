"""Conservative same-quarter case-version label feasibility; not validation."""
import argparse, json, zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
from external_pilot import direct, tag, explicit_ids, code
from citation_feasibility import archive, doi_candidates
from doi_resolution import frame
from doi_full_audit import frame_report_ids, resolve_all, screen
from research_audit import norm, version, hash_file, shingles
from safetylens import records

ROOT=Path(__file__).resolve().parent

def quarter_records(path):
    with zipfile.ZipFile(path) as z:
        members=[m for m in z.infolist() if not m.is_dir() and m.filename.lower().endswith('.xml')]
        if not members or sum(m.file_size for m in members)>6*1024**3:raise ValueError('Archive bounds')
        for m in members:
            with z.open(m) as fp:
                stack=[]
                for event,e in ET.iterparse(fp,events=('start','end')):
                    if event=='start':stack.append(e);continue
                    if tag(e)=='safetyreport':
                        refs=[''.join(x.itertext()).strip() for c in e if tag(c)=='primarysource' for x in c if tag(x)=='literaturereference']
                        ids=direct(e,'safetyreportid');vs=direct(e,'safetyreportversion')
                        rid=norm(ids[0]) if len(ids)==1 else ''
                        v=version(vs[0]) if len(vs)==1 else None
                        yield rid,v,code(direct(e,'serious')),[x for x in refs if x]
                        if len(stack)>1:stack[-2].remove(e)
                        e.clear()
                    stack.pop()

def identify(refs,index):
    tokens=set()
    for ref in refs:
        tokens.update(('pmid',p) for p in explicit_ids(ref))
        tokens.update(('doi',d) for d in doi_candidates(ref))
    hits=set().union(*(index.get(t,set()) for t in tokens))
    clean=next(iter(hits)) if len(refs)==1 and len(hits)==1 and all(index.get(t)==hits for t in tokens) else None
    return hits,clean

def audit_labels(features, factory, original_ids, expected_records):
    idx=defaultdict(set);collision=defaultdict(set)
    for p,r in features.items():
        idx['pmid',p].add(p)
        for d in r['dois']:idx['doi',d].add(p)
        for key in ('title','abstract'):
            if r[key]:collision[key,r[key]].add(p)
        for d in r['dois']:collision['doi',d].add(p)
    flags=defaultdict(set);case_articles=defaultdict(set);n=Counter()
    for group in collision.values():
        if len(group)>1:flags['within_candidate_exact_collision'].update(group)
    for rid,v,s,refs in factory():
        n['first_pass_records']+=1
        hits,clean=identify(refs,idx)
        if not hits:continue
        n['records_referencing_candidates']+=1
        if not rid:
            flags['missing_case_id'].update(hits);continue
        case_articles[rid].update(hits)
        if clean is None:flags['ambiguous_reference'].update(hits)
        if v is None:flags['invalid_case_version'].update(hits)
    if n['first_pass_records']!=expected_records:raise ValueError('Quarter count mismatch')
    histories=defaultdict(list)
    for rid,v,s,refs in factory():
        n['second_pass_records']+=1
        if rid not in case_articles:continue
        hits,clean=identify(refs,idx)
        histories[rid].append((v,s,clean))
    if n['second_pass_records']!=expected_records or set(histories)!=set(case_articles):raise ValueError('Case history reconciliation')
    codes=defaultdict(list);case_counts=Counter()
    for rid,articles in case_articles.items():
        h=histories[rid];case_counts['associated_cases']+=1
        if len(h)>1:case_counts['cases_with_multiple_records']+=1
        if rid in original_ids:flags['additional_original_case_overlap'].update(articles)
        if len(articles)!=1:
            flags['shared_case'].update(articles);continue
        if any(v is None for v,_,_ in h):
            flags['invalid_case_version'].update(articles);continue
        vmax=max(v for v,_,_ in h);latest=[(s,c) for v,s,c in h if v==vmax]
        p=next(iter(articles))
        if any(c!=p for _,c in latest):
            flags['latest_reference_missing_or_ambiguous'].add(p);continue
        serious={s for s,_ in latest}
        if len(serious)!=1 or not serious<= {'1','2'}:
            flags['latest_seriousness_unknown_or_conflicting'].add(p);continue
        case_counts['cases_with_consistent_latest_observed_record']+=1
        codes[p].append(next(iter(serious)))
    for p in features:
        if not codes[p]:flags['no_eligible_observed_case'].add(p)
    keys=('within_candidate_exact_collision','missing_case_id','ambiguous_reference','invalid_case_version','additional_original_case_overlap','shared_case','latest_reference_missing_or_ambiguous','latest_seriousness_unknown_or_conflicting','no_eligible_observed_case')
    blocked=set().union(*flags.values());c=Counter()
    for p in set(features)-blocked:
        c['positive' if '1' in codes[p] else 'negative']+=1
    assert sum(c.values())+len(blocked)==len(features)
    return {'candidate_articles':len(features),'quarter_record_count':expected_records,
            'records_referencing_candidates':n['records_referencing_candidates'],
            'case_counts':{k:case_counts[k] for k in ('associated_cases','cases_with_multiple_records','cases_with_consistent_latest_observed_record')},
            'exclusion_reason_counts':{k:len(flags[k]) for k in keys},
            'union_excluded_candidates':len(blocked),'provisional_labels':{k:c[k] for k in ('positive','negative')},
            'planning_gate_100_per_class':min(c['positive'],c['negative'])>=100,
            'human_citation_review_completed':False,'external_evaluation_authorized':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=Path('data'));p.add_argument('--out',type=Path,default=Path('results/provisional_labels.json'));a=p.parse_args()
    read=lambda rel:json.loads((ROOT/rel).read_text())
    pilot=read('research/experiment-009/pilot.json');prior=read('research/experiment-010/results.json')
    base=read('research/experiment-001/audit.json');full=read('research/experiment-012/results.json')
    source=a.data_dir/'faers_xml_2024q2.zip';digest=archive(source,pilot)
    candidates=frame(source,prior);links,missing=frame_report_ids(source,candidates)
    resolution,features=resolve_all(sorted(candidates),links,missing)
    if resolution!=full['resolution'] or resolution['status']!='completed':raise ValueError('Resolution aggregate changed or incomplete')
    from huggingface_hub import hf_hub_download
    paths=[]
    for name,h in base['sha256'].items():
        path=Path(hf_hub_download('BioDEX/raw_dataset',name,repo_type='dataset',revision=base['revision'],local_dir=a.data_dir/'biodex'))
        if hash_file(path)!=h:raise ValueError('Original hash mismatch')
        paths.append(path)
    original_ids=set()
    def original():
        for path in paths:
            for row in records(path):
                original_ids.update(norm(r.get('safetyreportid')) for r in row['reports'] if norm(r.get('safetyreportid')))
                yield row
    overlap=screen(features,original(),base)
    if overlap!=full['overlap'] or overlap['union_cross_source_overlap'] or overlap['reason_counts']['missing_candidate_report_id'] or overlap['union_overlap_or_screening_flags']!=overlap['reason_counts']['short_candidate_abstract']:
        raise ValueError('Overlap aggregate changed or unsupported exclusion')
    keep={p:r for p,r in features.items() if shingles(r['abstract'])}
    if len(keep)!=overlap['candidates_without_detected_overlap_or_screening_flags']:raise ValueError('Selection mismatch')
    result=audit_labels(keep,lambda:quarter_records(source),original_ids,pilot['counts']['report_records'])
    result.update({'archive_sha256':digest,'verified_original_hashes':len(paths),'resolution_and_overlap_aggregate_reconciled':True,'scope':'Provisional same-quarter labels from syntactic links only; human citation review, complete observation window and independent evaluation pending'})
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':
    try:main()
    except Exception as exc:raise SystemExit('Provisional label audit failed: '+type(exc).__name__) from None
