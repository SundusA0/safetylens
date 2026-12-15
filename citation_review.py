"""Prepare local, blinded human citation review; never generate reviewer decisions."""
import argparse,csv,hashlib,json,os
from collections import defaultdict,Counter
from pathlib import Path
from citation_feasibility import archive,date_status
from doi_resolution import frame,request_xml,wilson
from doi_full_audit import frame_report_ids,resolve_all,screen,feature_record
from provisional_labels import quarter_records,identify,audit_labels
from research_audit import norm,hash_file,shingles
from safetylens import records

ROOT=Path(__file__).resolve().parent
PRIVATE=ROOT/'data'/'citation_review'
SEED='safetylens-citation-review-v1:'
SAMPLE=150
DECISIONS={'confirmed','incorrect','uncertain'}

def sample_ids(ids,n=SAMPLE):
    if len(set(ids))<n:raise ValueError('Review frame too small')
    return sorted(set(ids),key=lambda p:(hashlib.sha256((SEED+p).encode()).hexdigest(),p))[:n]

def collect_references(features,factory,expected):
    idx=defaultdict(set)
    for p,r in features.items():
        idx['pmid',p].add(p)
        for d in r['dois']:idx['doi',d].add(p)
    by_article=defaultdict(list);seen=set()
    for rid,v,_,refs in factory():
        hits,clean=identify(refs,idx)
        if not hits:continue
        # This exact archived experiment had no multiple records per associated case
        # and no flagged articles. Refuse to generalize silently if that changes.
        if not rid or rid in seen or v is None or not clean:raise ValueError('Unexpected reference or case')
        seen.add(rid);by_article[clean].append(refs[0])
    if len(seen)!=expected or set(by_article)!=set(features):raise ValueError('Review frame changed')
    return by_article

def public_metadata(pmids,features):
    out={}
    for start in range(0,len(pmids),50):
        batch=pmids[start:start+50]
        doc=request_xml('efetch.fcgi',{'id':','.join(batch),'retmode':'xml'})
        if doc.tag!='PubmedArticleSet':raise ValueError('Unexpected metadata response')
        for a in doc:
            p=a.findtext('./MedlineCitation/PMID')
            if a.tag!='PubmedArticle' or p not in batch or p in out:raise ValueError('Unexpected metadata record')
            r=feature_record(a)
            if date_status(a)!='date_compatible_candidate' or any(r[k]!=features[p][k] for k in ('title','abstract','dois')):
                raise ValueError('Metadata changed during review preparation')
            article=a.find('./MedlineCitation/Article')
            authors=[]
            for au in article.findall('./AuthorList/Author'):
                collective=au.findtext('CollectiveName')
                authors.append(collective or ' '.join(x for x in (au.findtext('ForeName'),au.findtext('LastName'),au.findtext('Suffix')) if x))
            dates=[]
            nodes=article.findall('./Journal/JournalIssue/PubDate')+article.findall('./ArticleDate')
            nodes += [e for e in a.findall('./PubmedData/History/PubMedPubDate') if e.get('PubStatus') in ('epublish','ppublish','aheadofprint')]
            for e in nodes:dates.append(' '.join(''.join(x.itertext()) for x in e if x.tag in ('Year','Month','Day','MedlineDate')))
            out[p]={'pmid':p,'dois':sorted(r['dois']),'title':''.join(article.find('ArticleTitle').itertext()),'authors':authors,'journal':article.findtext('./Journal/Title') or article.findtext('./Journal/ISOAbbreviation') or '', 'publication_dates':dates}
    if set(out)!=set(pmids):raise ValueError('Incomplete metadata')
    return out

def safe_directory():
    # Prevent accidentally writing to a symlinked or alternate location.
    data=ROOT/'data'
    if data.is_symlink() or PRIVATE.is_symlink():raise ValueError('Symlinked review path')
    data.mkdir(mode=0o700,exist_ok=True)
    PRIVATE.mkdir(mode=0o700,exist_ok=False)
    os.chmod(PRIVATE,0o700)

def private_write(path,text):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w',encoding='utf-8',newline='') as f:
        f.write(text)

def prepare():
    read=lambda rel:json.loads((ROOT/rel).read_text())
    pilot=read('research/experiment-009/pilot.json');prior=read('research/experiment-010/results.json')
    base=read('research/experiment-001/audit.json');full=read('research/experiment-012/results.json')
    expected=read('research/experiment-013/results.json')
    data=ROOT/'data'
    if data.is_symlink() or PRIVATE.exists() or PRIVATE.is_symlink():raise ValueError('Review directory already exists or is unsafe')
    source=data/'faers_xml_2024q2.zip';digest=archive(source,pilot)
    candidates=frame(source,prior);links,missing=frame_report_ids(source,candidates)
    resolution,features=resolve_all(sorted(candidates),links,missing)
    if resolution!=full['resolution'] or resolution['status']!='completed':raise ValueError('Resolution aggregate changed')
    from huggingface_hub import hf_hub_download
    paths=[]
    for name,h in base['sha256'].items():
        p=Path(hf_hub_download('BioDEX/raw_dataset',name,repo_type='dataset',revision=base['revision'],local_dir=data/'biodex'))
        if hash_file(p)!=h:raise ValueError('Source hash changed')
        paths.append(p)
    original_ids=set()
    def original():
        for p in paths:
            for row in records(p):
                original_ids.update(norm(r.get('safetyreportid')) for r in row['reports'] if norm(r.get('safetyreportid')))
                yield row
    overlap=screen(features,original(),base)
    if overlap!=full['overlap'] or overlap['union_cross_source_overlap'] or overlap['union_overlap_or_screening_flags']!=overlap['reason_counts']['short_candidate_abstract']:raise ValueError('Overlap changed')
    keep={p:r for p,r in features.items() if shingles(r['abstract'])}
    if len(keep)!=expected['candidate_articles']:raise ValueError('Candidate count changed')
    factory=lambda:quarter_records(source)
    current=audit_labels(keep,factory,original_ids,pilot['counts']['report_records'])
    if current['union_excluded_candidates']!=0 or any(current[k]!=expected[k] for k in current):raise ValueError('Label feasibility aggregate changed')
    refs=collect_references(keep,factory,expected['case_counts']['associated_cases'])
    selected=sample_ids(keep);metadata=public_metadata(selected,keep)
    packet={'protocol':'experiment-014','seed':SEED,'archive_sha256':digest,'articles':[{'review_id':f'R{i:03d}',**metadata[p],'references':sorted(refs[p])} for i,p in enumerate(selected,1)]}
    text=json.dumps(packet,indent=2,ensure_ascii=False,sort_keys=True)+'\n'
    digest=hashlib.sha256(text.encode()).hexdigest()
    safe_directory()
    private_write(PRIVATE/'evidence.json',text)
    template='review_id,packet_sha256,decision\n'+''.join(f'R{i:03d},{digest},\n' for i in range(1,SAMPLE+1))
    for name in ('reviewer_1.csv','reviewer_2.csv'):private_write(PRIVATE/name,template)
    print(json.dumps({'review_packet_created':True,'sample_size':SAMPLE,'location':'data/citation_review/','human_review_completed':False,'external_evaluation_authorized':False}))

def read_decisions(path,expected_ids,digest):
    with path.open(newline='',encoding='utf-8-sig') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=['review_id','packet_sha256','decision']:raise ValueError('Unexpected decision sheet fields')
        out={}
        for row in reader:
            k=row['review_id'];d=row['decision']
            if None in row or k not in expected_ids or k in out or row['packet_sha256']!=digest or d not in DECISIONS:raise ValueError('Incomplete or invalid decision sheet')
            out[k]=d
    if set(out)!=set(expected_ids):raise ValueError('Missing review decisions')
    return out

def summarize_decisions(a,b):
    if set(a)!=set(b) or not a or any(x not in DECISIONS for x in (*a.values(),*b.values())):raise ValueError('Incomplete or invalid review')
    n=len(a);joint=sum(a[k]==b[k]=='confirmed' for k in a)
    interval=wilson(joint,n)
    return {'sample_size':n,'reviewer_1_counts':{k:sum(x==k for x in a.values()) for k in sorted(DECISIONS)},'reviewer_2_counts':{k:sum(x==k for x in b.values()) for k in sorted(DECISIONS)},'exact_agreement':sum(a[k]==b[k] for k in a)/n,'joint_confirmed':joint,'joint_confirmation_fraction':joint/n,'joint_confirmation_wilson95':interval,'linkage_gate_passed':n==SAMPLE and interval[0]>=.95,'human_review_attested_by_caller':True,'external_evaluation_authorized':False}

def summarize():
    if PRIVATE.is_symlink() or (ROOT/'data').is_symlink():raise ValueError('Unsafe review path')
    path=PRIVATE/'evidence.json';digest=hash_file(path)
    packet=json.loads(path.read_text())
    expected={f'R{i:03d}' for i in range(1,SAMPLE+1)}
    if packet.get('protocol')!='experiment-014' or {r['review_id'] for r in packet['articles']}!=expected or len(packet['articles'])!=SAMPLE:raise ValueError('Unexpected review packet')
    a=read_decisions(PRIVATE/'reviewer_1.csv',expected,digest)
    b=read_decisions(PRIVATE/'reviewer_2.csv',expected,digest)
    print(json.dumps(summarize_decisions(a,b),indent=2,sort_keys=True))

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('prepare');a.add_argument('--acknowledge-approved-local-review',action='store_true',required=True)
    b=sub.add_parser('summarize');b.add_argument('--confirm-two-independent-human-reviews',action='store_true',required=True)
    x=p.parse_args()
    if os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS'):raise ValueError('Private review execution prohibited in CI')
    if x.command=='prepare':prepare()
    else:summarize()
if __name__=='__main__':
    try:main()
    except Exception as exc:raise SystemExit('Citation review failed: '+type(exc).__name__) from None
