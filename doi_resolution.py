"""Bounded exact DOI resolution sample; no clinical or prediction data exported."""
import argparse, hashlib, json, math, time, urllib.parse, urllib.request, zipfile
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
from external_pilot import explicit_ids, stream_reports
from citation_feasibility import archive, date_status, doi_candidates

ROOT=Path(__file__).resolve().parent
BASE='https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
SEED='safetylens-doi-pilot-v1:'
SAMPLE=200
def frame(path,expected):
    candidates=set();n=Counter()
    with zipfile.ZipFile(path) as z:
        members=[m for m in z.infolist() if not m.is_dir() and m.filename.lower().endswith('.xml')]
        if not members or sum(m.file_size for m in members)>6*1024**3:raise ValueError('Unexpected archive')
        for m in members:
            with z.open(m) as f:
                for _,_,refs in stream_reports(f):
                    n['report_records']+=1
                    refs=[r for r in refs if r]
                    if not refs:continue
                    n['literature_records']+=1
                    p=set().union(*(explicit_ids(r) for r in refs))
                    d=set().union(*(doi_candidates(r) for r in refs))
                    if not p and len(d)==1:
                        n['single_doi_only_records']+=1;candidates.update(d)
    if any(n[k]!=expected['counts'][k] for k in ('report_records','literature_records','single_doi_only_records')) or len(candidates)!=expected['unique_single_doi_only_candidates']:
        raise ValueError('DOI frame reconciliation failed')
    return candidates

def sample_dois(candidates,n=SAMPLE):
    if len(candidates)<n:raise ValueError('Frame smaller than planned sample')
    return sorted(candidates,key=lambda d:(hashlib.sha256((SEED+d).encode()).hexdigest(),d))[:n]

def request_xml(endpoint,params):
    data=urllib.parse.urlencode({'db':'pubmed','tool':'safetylens_research',**params}).encode()
    for attempt in range(3):
        try:
            with urllib.request.urlopen(BASE+endpoint,data=data,timeout=45) as r:
                body=r.read(25*1024**2+1)
            if len(body)>25*1024**2:raise ValueError('Response limit')
            root=ET.fromstring(body)
            if root.find('.//ERROR') is not None or root.find('.//ErrorList') is not None:
                raise ValueError('NCBI response error')
            time.sleep(.6)
            return root
        except (OSError,TimeoutError):
            if attempt==2:raise
            time.sleep(3*(attempt+1))

def search_ids(batch):
    # Regex-derived identifiers contain no quotes or square brackets.
    term=' OR '.join('"'+d+'"[lid]' for d in batch)
    root=request_xml('esearch.fcgi',{'term':term,'retmode':'xml','retmax':'500'})
    if root.tag!='eSearchResult':raise ValueError('Unexpected search response')
    count=int(root.findtext('Count','-1'))
    ids=[x.text for x in root.findall('./IdList/Id')]
    if count!=len(ids) or len(set(ids))!=len(ids) or any(not x or not x.isdigit() for x in ids):
        raise ValueError('Incomplete or invalid search IDs')
    return ids

def article_dois(article):
    ids=set()
    for e in article.findall('./PubmedData/ArticleIdList/ArticleId'):
        if e.get('IdType','').lower()=='doi' and e.text:ids.add(e.text.strip().lower())
    for e in article.findall('./MedlineCitation/Article/ELocationID'):
        if e.get('EIdType','').lower()=='doi' and e.get('ValidYN','Y')!='N' and e.text:ids.add(e.text.strip().lower())
    return ids

def resolve_batch(batch,ids,documents):
    matched=defaultdict(set);records={};seen=set()
    for root in documents:
        if root.tag!='PubmedArticleSet':raise ValueError('Unexpected fetch response')
        # Book records are not journal article matches, but must be accounted for.
        for a in root:
            if a.tag=='PubmedArticle':pmid=a.findtext('./MedlineCitation/PMID')
            elif a.tag=='PubmedBookArticle':pmid=a.findtext('./BookDocument/PMID')
            else:raise ValueError('Unexpected record type')
            if not pmid or pmid not in ids or pmid in seen:raise ValueError('Unexpected or duplicate PMID')
            seen.add(pmid)
            if a.tag!='PubmedArticle':continue
            records[pmid]=a
            for doi in article_dois(a)&set(batch):matched[doi].add(pmid)
    if seen!=set(ids):raise ValueError('Incomplete EFetch response')
    outcomes={};resolved=set();date_ok=set();features=set()
    for d in batch:
        hits=matched[d]
        if not hits:outcomes[d]='no_exact_pubmed_match';continue
        if len(hits)!=1:outcomes[d]='ambiguous_exact_match';continue
        pmid=next(iter(hits));resolved.add(pmid)
        a=records[pmid];status=date_status(a);outcomes[d]=status
        if status=='date_compatible_candidate':
            date_ok.add(pmid)
            if (any(''.join(x.itertext()).strip() for x in a.findall('./MedlineCitation/Article/Abstract/AbstractText')) and
                any(''.join(x.itertext()).strip() for x in a.findall('./MedlineCitation/Article/ArticleTitle'))):
                features.add(pmid)
    return outcomes,resolved,date_ok,features

def wilson(k,n):
    if not n:return None
    z=1.959963984540054;p=k/n;den=1+z*z/n
    center=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,center-half),min(1,center+half)]

def study(sample):
    counts=Counter();resolved=set();date_ok=set();features=set();failed=0;errors=Counter()
    for start in range(0,len(sample),15):
        batch=sample[start:start+15]
        try:
            ids=search_ids(batch);docs=[]
            for j in range(0,len(ids),50):
                docs.append(request_xml('efetch.fcgi',{'id':','.join(ids[j:j+50]),'retmode':'xml'}))
            out,r,y,f=resolve_batch(batch,ids,docs)
        except Exception as exc:
            failed+=1;errors[type(exc).__name__]+=1;counts['unavailable']+=len(batch);continue
        counts.update(out.values());resolved.update(r);date_ok.update(y);features.update(f)
    if sum(counts.values())!=len(sample):raise ValueError('Sample accounting failed')
    keys=('no_exact_pubmed_match','ambiguous_exact_match','date_compatible_candidate','pre_2023_publication_year','after_2024_publication_year','missing_or_ambiguous_publication_year','unavailable')
    single=sum(counts[k] for k in keys[2:6])
    return {'sample_size':len(sample),'counts':{k:counts[k] for k in keys},'single_exact_doi_matches':single,'distinct_resolved_pmids':len(resolved),'distinct_date_compatible_pmids':len(date_ok),'distinct_date_compatible_with_title_and_abstract':len(features),'failed_batches':failed,'error_types':dict(errors),'exact_match_fraction':single/len(sample) if not failed else None,'exact_match_wilson95':wilson(single,len(sample)) if not failed else None,'status':'completed' if not failed else 'partial_service_failure'}

def main():
    p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,default=Path('data/faers_xml_2024q2.zip'));p.add_argument('--out',type=Path,default=Path('results/doi_resolution.json'));a=p.parse_args()
    pilot=json.loads((ROOT/'research/experiment-009/pilot.json').read_text())
    prior=json.loads((ROOT/'research/experiment-010/results.json').read_text())
    digest=archive(a.archive,pilot);candidates=frame(a.archive,prior)
    result=study(sample_dois(candidates))
    result.update({'archive_sha256':digest,'frame_size':len(candidates),'frame_reconciled':True,'sampling_seed':SEED,'scope':'Exact identifier metadata resolution only; no citation adjudication, original overlap audit, article labels or model performance'})
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__':
    try:main()
    except Exception as exc:raise SystemExit('DOI resolution failed: '+type(exc).__name__) from None
